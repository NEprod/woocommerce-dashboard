"""Order Fulfilment: local state machine, frozen BOMs and authoritative ledger issues.

All mutators share SQLite's existing inventory writer fence; caller owns commit.
No function in this module calls Shopify, sends mail or purchases shipping.
"""
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal, ROUND_CEILING
import json
import re
from uuid import uuid4

from sqlalchemy import func, select
from app import db
from app.models import Product, ShopifyOrder, ShopifyOrderLine, ShopifyProductIdentity
from app.order_work_models import OrderWorkLine, WorkRequirement, WorkEvent, WorkProof, WorkPick, WorkPlan, WorkOutbound, WorkPrint
from app.inventory import service as stock, product_bom
from app.inventory.models import Item, Location, Movement, ProductionBatch, Transaction

TYPES={'card':'Greeting card','print':'Direct 3D print','assembly':'3D / component assembly',
       'laser':'Laser cutting / engraving','stock':'Ready-made stock','mixed':'Multi-process production'}
LABELS={k:v for k,v in [('new','New Order'),('needs_configuration','Needs Configuration'),('awaiting_proof','Awaiting Proof'),
    ('proof_preparing','Proof Preparing'),('proof_sent','Proof Sent'),('changes_requested','Changes Requested'),
    ('proof_approved','Proof Approved'),('ready','Ready for Production'),('picking','Picking Started'),
    ('waiting','Waiting for Components'),('production','Production Started'),('assembly','Assembly / Finishing'),
    ('quality','Quality Check'),('ready_pack','Ready to Pack'),('packing','Packing'),
    ('ready_dispatch','Ready for Dispatch'),('dispatched','Dispatched'),('hold','On Hold / Needs Attention'),('cancelled','Cancelled')]}
TERMINAL={'cancelled','dispatched'}
PAYMENT={'PAID','PARTIALLY_REFUNDED'}
MANUAL_STAGES={'new':'New Order','printed':'Printed (pick sheet)','awaiting_proof':'Awaiting Proof',
    'proof_sent':'Proof Sent','proof_approved':'Proof Approved','picking':'Picking Started','picked':'Picked',
    'production':'In Production','produced':'Produced','quality_checked':'Quality Checked',
    'packed':'Packed','ready_dispatch':'Ready for Dispatch','dispatched':'Dispatched','hold':'On Hold'}
LABELS.update({k:v for k,v in MANUAL_STAGES.items() if k not in LABELS})


def manual_status(work,line,data,actor,reason):
    """Operator stages share the existing history; never post inventory movements."""
    target=data.get('status')
    if target not in MANUAL_STAGES:raise ValueError('Choose a supported order stage.')
    _guard(work,line)
    if target=='printed':return dict(print_milestone=True)
    proof=latest_proof(line.id)
    if target in {'awaiting_proof','proof_sent','proof_approved'}:
        if work.committed_at:raise ValueError('Production is committed; reconcile proof requirements explicitly before changing them.')
        work.proof_required=True
        if target=='awaiting_proof' and proof and proof.state=='approved':
            raise ValueError('This proof is already approved. Record a revised Proof Sent to begin a new approval cycle; historical approval is retained.')
        if target=='proof_sent':
            reference=stock.clean(data.get('reference') or f'PROOF-{uuid4().hex}','Private proof reference',100,required=True)
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{2,99}',reference):raise ValueError('Use an opaque private proof reference, not a URL or path.')
            method=stock.clean(data.get('method') or 'Operator recorded proof sent externally','Proof communication channel',100,required=True)
            if proof and proof.state=='preparing' and proof.file_data:
                proof.state='sent';proof.method=method;proof.sent_at=now();proof.evidence=reason;proof.actor=actor
            else:
                proof=WorkProof(line_id=line.id,version=proof.version+1 if proof else 1,reference=reference,
                    state='sent',method=method,actor=actor,created_at=now(),sent_at=now(),evidence=reason)
                db.session.add(proof)
        elif target=='proof_approved':
            if not proof or proof.state!='sent':raise ValueError('Record the current proof sent before recording actual customer approval.')
            if data.get('approval_received')!='yes':raise ValueError('Explicitly confirm actual customer approval was received.')
            proof.state='approved';proof.approved_at=now();proof.actor=actor;proof.evidence=reason
            proof.method=stock.clean(data.get('method') or 'Operator recorded actual customer approval','Approval channel',100,required=True)
    elif target not in {'new','hold','picking','picked'} and work.proof_required and (not proof or proof.state!='approved'):
        raise ValueError('Awaiting Proof Approval: record actual approval before picking or production.')
    if target in {'picked','produced','quality_checked','packed','ready_dispatch','dispatched'} and any(remaining(r) for r in requirements(line.id)):
        raise ValueError('Confirm outstanding materials/components first; changing status never deducts stock.')
    if target in {'packed','ready_dispatch','dispatched'}:
        allowed={'packed','ready_dispatch','dispatched'} if target=='dispatched' else {'quality_checked','packed','ready_dispatch','dispatched','ready_pack','packing'}
        if any((db.session.get(OrderWorkLine,l.id).state if db.session.get(OrderWorkLine,l.id) else '') not in allowed
               for l in line.order.lines if l.id!=line.id and l.is_current and l.current_quantity>0):
            raise ValueError('All applicable order lines must be ready before whole-order packing/dispatch.')
    details=dict(manual_stage=True)
    if target in {'production','produced'} and not work.committed_at:
        work.committed_at=now();work.committed_by=actor
    if target=='dispatched':
        details.update(carrier=stock.clean(data.get('carrier') or 'Operator recorded dispatched','Actual carrier handoff',100,required=True),
            tracking=stock.clean(data.get('tracking'),'Tracking / dispatch reference',160),
            handoff_at=now().isoformat(),shopify_fulfilled=False)
    if target=='hold':work.prior_state=work.state;work.hold_reason=reason;_release(work)
    work.state=target
    return details


def now(): return datetime.now(UTC).replace(tzinfo=None)
def dumps(value): return json.dumps(value,sort_keys=True,separators=(',',':'))
def actor_text(value): return stock.clean(str(value),'Operator',160,required=True)


def validate_policy(value):
    if not isinstance(value,dict) or set(value)-{'type','proof_required','personalised','needs_picking','stock_item_id','files','adaptive','maintain','seasonal'}:
        raise ValueError('Workflow supports type, proof/personalisation/picking flags and a registered finished-stock item.')
    if 'type' in value and value['type'] not in TYPES:
        raise ValueError('Choose a supported manufacturing workflow; do not infer it from the product name.')
    if 'stock_item_id' in value and (type(value['stock_item_id']) is not int or value['stock_item_id']<=0):raise ValueError('Choose a registered finished-stock inventory ID.')
    if 'files' in value:
        from app.inventory.production_files import relative, EXTENSIONS
        files = value['files']
        if not isinstance(files,list) or len(files)>30 or any(
                relative(f)!=f or not f.lower().endswith(EXTENSIONS) for f in files):
            raise ValueError('Choose up to 30 relative production file paths.')
    if any(type(v) is not bool for k,v in value.items() if k not in {'type','stock_item_id','files'}):
        raise ValueError('Workflow/proof flags must be true or false, not text.')


def fingerprint(line):
    order=line.order
    refund=json.loads(order.money_json).get('totalRefundedSet',{}).get('shopMoney',{})
    return stock.digest(dict(product=line.product_id,variant=line.variant_id,sku=line.sku,
        quantity=line.current_quantity,current=line.is_current,properties=json.loads(line.properties_json),
        payment=order.financial_status,cancelled=str(order.cancelled_at),redacted=str(order.redacted_at),
        refunded=(refund.get('currencyCode'),str(Decimal(refund.get('amount','0')).normalize()))))


def local_product(line):
    links=ShopifyProductIdentity.query.filter_by(store_id=line.order.store_id,shopify_product_id=line.product_id,
        state='verified',verification_state='verified').all() if line.product_id else []
    if len(links)!=1:raise ValueError('No unique verified store-bound local product mapping. Review Product Review & Sync.')
    link=links[0];product=db.session.get(Product,link.product_id)
    if not product or product.catalogue_status!='active':raise ValueError('The mapped local product is missing/inactive.')
    from app.shopify_drafts import evidence as identity_evidence
    from app.shopify_connection import ShopifyError
    try:
        evidence=identity_evidence(link)
    except ShopifyError as exc:
        raise ValueError(str(exc)) from exc
    if product.product_type=='variable':
        matches=[v for v in product.variations if v.catalogue_status=='active' and v.sku==line.sku
            and evidence.get('variant_maps',{}).get(v.source_identity,{}).get('id')==line.variant_id]
        if len(matches)!=1:raise ValueError('Retained Shopify variant identity does not resolve uniquely. Review identity reconciliation.')
    elif product.sku!=line.sku or evidence.get('variant_id')!=line.variant_id:
        raise ValueError('Retained Shopify variant/SKU differs from this purchased line. Review identity reconciliation.')
    return product


def preparation(line,*,proof_override=None):
    """Read-only preparation used by old imported orders too; never selects a BOM manually."""
    product=local_product(line)
    shared,local=product_bom.authored(product)
    policy={}
    for layer in (shared.get('production',{}),local.get('production',{}),
                  shared.get('production',{}).get('variants',{}).get(line.sku,{}),
                  local.get('production',{}).get('variants',{}).get(line.sku,{})):
        changes = layer.get('workflow',{})
        validate_policy(changes)
        files = list(dict.fromkeys(policy.get('files',[]) + changes.get('files',[])))
        policy.update(changes)
        if files:
            policy['files'] = files
    # Each authored layer is validated above before combining file links.
    # Route is optional reference metadata, not an order eligibility gate.
    policy.setdefault('needs_picking',policy.get('type') in {'assembly','stock'})
    policy.setdefault('proof_required',False);policy.setdefault('personalised',False)
    finished=stock.item_for(policy['stock_item_id']) if policy.get('stock_item_id') else None
    if finished:
        if finished.kind=='material' or finished.unit!='piece':raise ValueError('Finished stock must be a registered component stocked in pieces.')
        policy['needs_picking']=True;policy['source']='finished_stock'
    personal=json.loads(line.personalisation_json)
    preference=personal.get('proof') or {}
    if preference.get('choice') in {'required','yes','no'}:
        policy['proof_required']=preference['choice']!='no'
        policy['proof_source']='Validated purchased customer choice: '+preference['choice']
    else:
        policy['proof_source']='No validated purchased proof choice; legacy/default policy applies. Review original purchase details if uncertain.'
    if proof_override is not None:
        policy['proof_required']=proof_override
        policy['proof_source']='Audited operator override'
    if proof_override is None and any('proof' in str(w).lower() for w in personal.get('warnings',[])):
        raise ValueError('Purchase-time proof preference needs review; configure an audited proof override before proceeding.')
    projections=product_bom.product_costs(product,documents=(shared,local))
    resolved=projections.get(line.sku) or projections.get(product.sku)
    if not finished and resolved and resolved['conflicts']:raise ValueError('Effective BOM has conflicting option/variant requirements. Repair the source BOM.')
    requirements=defaultdict(int)
    for row in ([] if finished else (resolved or {}).get('rows',[])):
        if row['excluded']:continue
        item=stock.item_for(row['item_id'])
        amount=stock.converted(stock.number(row['quantity'],'BOM quantity',positive=True),row['unit'],item.unit)
        requirements[item.id]+=amount*line.current_quantity
        if requirements[item.id]>stock.MAX_QTY:raise ValueError('Order requirement exceeds the inventory range.')
    if finished:requirements[finished.id]=line.current_quantity*stock.SCALE
    if policy.get('type')=='stock':
        if len(requirements)!=1:raise ValueError('Ready-stock workflow must identify one finished inventory item, not an assembly recipe.')
        selected=stock.item_for(next(iter(requirements)))
        if selected.kind=='material' or selected.unit!='piece':raise ValueError('Ready-stock picking requires a finished component stocked in pieces.')
        policy['source']='finished_stock'
    return product,policy,dict(requirements),dict(projection=resolved,sku=line.sku,quantity=line.current_quantity,
        product_id=line.product_id,variant_id=line.variant_id,properties_digest=stock.digest(json.loads(line.properties_json)))


def eligible(line):
    if line.order.redacted_at:return 'Order personal data has been redacted; operator reconciliation is required.'
    if line.order.cancelled_at or not line.is_current or line.current_quantity<=0:return 'Shopify cancelled or removed this purchased line.'
    if line.order.financial_status not in PAYMENT:return 'Payment/refund state requires operator review in Shopify.'
    return ''


def latest_proof(line_id):
    return WorkProof.query.filter_by(line_id=line_id).order_by(WorkProof.version.desc()).first()


def picked(requirement):
    return db.session.scalar(select(func.coalesce(func.sum(WorkPick.quantity),0)).where(WorkPick.requirement_id==requirement.id))


def requirements(line_id):return WorkRequirement.query.filter_by(line_id=line_id,active=True).order_by(WorkRequirement.id).all()
def remaining(r):return max(0,r.quantity-picked(r))
def reserved(item_id):return db.session.scalar(select(func.coalesce(func.sum(WorkRequirement.reserved),0)).where(WorkRequirement.item_id==item_id))
def available(item_id):return max(0,stock.balance(item_id)-reserved(item_id))


def _event(work,key,action,previous,actor,reason,details,digest):
    event=WorkEvent(id=key,line_id=work.line_id,action=action,previous=previous,state=work.state,
        actor=actor,at=now(),reason=reason,details=dumps(details),digest=digest)
    db.session.add(event);db.session.flush()
    # Durable disabled status outbox; customer communications are out of scope.
    base=dict(order_id=work.order_id,line_id=work.line_id,state=work.state,version=work.version)
    db.session.add(WorkOutbound(event_id=key,channel='shopify',state='disabled',attempts=0,
        payload=dumps(base),error='Outbound production status sync is not activated.'))
    return event


def initialise(line,*,actor='order_import'):
    existing=db.session.get(OrderWorkLine,line.id)
    if existing:return existing
    reason='';policy={};bom={};req={};product=None
    try:product,policy,req,bom=preparation(line)
    except (ValueError,TypeError,KeyError) as exc:reason=str(exc)
    state='needs_configuration' if reason else 'awaiting_proof' if policy.get('proof_required') else 'ready'
    problem=eligible(line)
    if problem:state='hold';reason=problem
    work=OrderWorkLine(line_id=line.id,order_id=line.order_id,product_id=product.id if product else None,
        state=state,policy_json=dumps(policy),bom_json=dumps(bom),source_digest=fingerprint(line),
        version=1,proof_required=bool(policy.get('proof_required')),hold_reason=reason)
    db.session.add(work);db.session.flush()
    for item_id,amount in req.items():db.session.add(WorkRequirement(line_id=line.id,item_id=item_id,
        quantity=amount,reserved=0,unit=stock.item_for(item_id).unit))
    _event(work,uuid4().hex,'import','new',actor_text(actor),reason or 'Purchase requirements resolved locally.',{},work.source_digest)
    return work


def reconcile(order):
    """Called inside the existing complete-order import transaction, never from scans/printing."""
    for line in order.lines:
        from app.orders_workspace import order_allowed
        if not order_allowed(order) and not db.session.get(OrderWorkLine,line.id):continue
        work=initialise(line)
        changed=work.source_digest!=fingerprint(line)
        early_fulfilment=line.unfulfilled_quantity<line.current_quantity and work.state not in TERMINAL
        if changed or early_fulfilment and work.state!='hold':
            prior=work.state
            work.prior_state=prior;work.state='hold';work.version+=1
            work.hold_reason='Shopify order/quantity/refund/customisation changed; reconcile frozen requirements and picked stock.' if changed else 'Shopify fulfilment changed before local dispatch; reconcile the physical parcel.'
            work.source_digest=fingerprint(line)
            for r in requirements(work.line_id):r.reserved=0
            _event(work,uuid4().hex,'commerce_changed',prior,'order_import',work.hold_reason,{},work.source_digest)


def _guard(work,line):
    from app.orders_workspace import require_order
    require_order(line.order)
    problem=eligible(line)
    if problem:raise ValueError(problem)
    if work.source_digest!=fingerprint(line):raise ValueError('Shopify snapshot changed. Reconcile this line before progressing.')
    if work.state in {'hold','needs_configuration','cancelled','dispatched'}:raise ValueError('This line is blocked or complete; use an explicit reconciliation/correction.')


def _release(work):
    for r in requirements(work.line_id):r.reserved=0


def _reserve(work):
    for r in requirements(work.line_id):
        extra=min(max(0,remaining(r)-r.reserved),available(r.item_id))
        r.reserved+=extra
        db.session.flush()


def scan(code):
    """Shared lookup only; no status transition, reservation or ledger write."""
    raw=str(code or '').strip()
    if len(raw)>160:return []
    if re.fullmatch(r'TLC-ORDER-[1-9][0-9]{0,17}',raw.upper()):
        row=db.session.get(ShopifyOrder,int(raw.rsplit('-',1)[-1]))
        from app.orders_workspace import order_allowed
        return [row] if row and order_allowed(row) else []
    from app.orders_workspace import operational_query
    query=operational_query()
    exact=query.filter(ShopifyOrder.name.in_([raw,'#'+raw.lstrip('#')])).order_by(ShopifyOrder.created_at.desc()).limit(25).all()
    if exact:return exact
    numeric=raw.lstrip('#')
    if numeric.isdigit():
        # Shopify display prefixes/suffixes are configurable; never equate a
        # numeric display number with a local database ID or choose ambiguities.
        candidates=query.filter(ShopifyOrder.name.contains(numeric,autoescape=True)).all()
        return [o for o in candidates if re.findall(r'\d+',o.name)==[numeric]][:25]
    return []


def token(order):return f'TLC-ORDER-{order.id}'


def act(line_id,action,data,key,*,actor,version,proof_image=None):
    actor=actor_text(actor)
    if not re.fullmatch(r'[a-f0-9]{32}',str(key)):raise ValueError('A stable action reference is required.')
    from hashlib import sha256
    signature=stock.digest(dict(line_id=line_id,action=action,data=data,actor=actor,version=version,
        **({'proof_image':sha256(proof_image).hexdigest()} if proof_image is not None else {})))
    stock.writer_lock()
    previous_event=db.session.get(WorkEvent,key)
    if previous_event:
        if previous_event.digest!=signature:raise ValueError('This action reference belongs to different submitted values.')
        return db.session.get(OrderWorkLine,line_id)
    line=db.session.get(ShopifyOrderLine,line_id)
    if not line:raise ValueError('Purchased line no longer exists.')
    from app.orders_workspace import require_order
    require_order(line.order)
    work=db.session.get(OrderWorkLine,line_id)
    if work and version is None:raise ValueError('Reload this existing workflow to obtain its current revision before confirming.')
    work=work or initialise(line,actor=actor)
    if version is not None and work.version!=int(version):raise ValueError('This workflow changed in another session. Reload before confirming.')
    if data.get('confirmed')!='yes':raise ValueError('Explicit operator confirmation is required; scanning alone never starts work.')
    reason=data.get('reason')
    if not str(reason or '').strip() and action in {'status','pick','refresh','attach_proof'}:
        reason={'status':'Operator updated order stage: '+MANUAL_STAGES.get(data.get('status'),''),
            'pick':'Operator confirmed materials/components used or picked.',
            'refresh':'Refresh uncommitted order from saved local requirements.',
            'attach_proof':'Operator attached a private proof image.'}[action]
    reason=stock.clean(reason,'Reason / evidence',400,required=True)
    prior=work.state;details={};new_pick=None
    if action=='status':
        details=manual_status(work,line,data,actor,reason)
        if details.get('print_milestone'):confirm_print([line.order],key,actor)
    elif action=='attach_proof':
        _guard(work,line)
        if work.committed_at:raise ValueError('Attach or revise the proof before production starts; earlier proof history is retained.')
        if not proof_image or len(proof_image)>4*1024*1024:raise ValueError('Choose a valid proof image up to 4 MB after optimisation.')
        previous=latest_proof(line_id)
        proof=WorkProof(line_id=line_id,version=previous.version+1 if previous else 1,
            reference=f'PROOF-{key}',state='preparing',actor=actor,created_at=now(),
            method='',evidence=reason,file_data=proof_image)
        db.session.add(proof);details=dict(proof_version=proof.version,attached=True,sent=False)
        if work.proof_required:work.state='awaiting_proof'
    elif action in {'refresh','replan'}:
        if action=='replan' and (work.state not in {'cancelled','hold'} or data.get('exception')!='yes'):
            raise ValueError('Re-planning requires an authorised held/cancelled-work correction.')
        if (work.committed_at and action!='replan') or any(picked(r) for r in requirements(line_id)):
            raise ValueError('Committed/picked work cannot be rebuilt. Resolve physical stock and use an audited reconciliation.')
        if eligible(line):raise ValueError(eligible(line))
        product,policy,req,bom=preparation(line)
        details=dict(previous_bom=json.loads(work.bom_json),previous_policy=json.loads(work.policy_json),
                     previous_commitment=str(work.committed_at),previous_operator=work.committed_by)
        _release(work)
        old={r.item_id:r for r in WorkRequirement.query.filter_by(line_id=line_id).all()}
        for r in old.values():r.active=r.item_id in req
        for iid,amount in req.items():
            if iid in old:old[iid].quantity=amount;old[iid].active=True
            else:db.session.add(WorkRequirement(line_id=line_id,item_id=iid,quantity=amount,reserved=0,active=True,unit=stock.item_for(iid).unit))
        work.product_id=product.id;work.policy_json=dumps(policy);work.bom_json=dumps(bom)
        work.proof_required=policy.get('proof_required',False);work.state='awaiting_proof' if work.proof_required else 'ready'
        work.hold_reason='';work.source_digest=fingerprint(line)
        if action=='replan':work.committed_at=None;work.committed_by=None
    elif action=='proof_override':
        if work.committed_at:raise ValueError('Cannot change proof requirements after production commitment.')
        if data.get('required') not in {'yes','no'}:raise ValueError('Choose an explicit proof requirement.')
        if work.state not in {'ready','awaiting_proof','needs_configuration','proof_approved'}:raise ValueError('Proof override is unavailable at this stage.')
        if work.state=='needs_configuration':
            if any(picked(r) for r in requirements(line_id)):raise ValueError('Reconcile picked stock before rebuilding requirements.')
            product,policy,req,bom=preparation(line,proof_override=data['required']=='yes')
            work.product_id=product.id;work.policy_json=dumps(policy);work.bom_json=dumps(bom)
            for r in requirements(line_id):db.session.delete(r)
            db.session.flush()
            for iid,amount in req.items():db.session.add(WorkRequirement(line_id=line_id,item_id=iid,quantity=amount,reserved=0,unit=stock.item_for(iid).unit))
            work.source_digest=fingerprint(line)
        work.proof_required=data['required']=='yes';work.state='awaiting_proof' if work.proof_required else 'ready'
        policy=json.loads(work.policy_json);policy['proof_source']='Audited operator override';work.policy_json=dumps(policy)
        details=dict(required=work.proof_required,method='Operator override',evidence=reason)
    elif action=='cancel':
        if work.state in TERMINAL:raise ValueError('Completed/cancelled work requires explicit reconciliation, not routine cancellation.')
        if work.committed_at or any(picked(r) for r in requirements(line_id)):
            if data.get('exception')!='yes' or len(reason)<12 or not data.get('reconciliation'):
                raise ValueError('Production/picking is committed. An authorised exception with stock, batch and refund reconciliation is required.')
            details=dict(exception=True,reconciliation=stock.clean(data['reconciliation'],'Stock/refund reconciliation',400,required=True))
        work.state='cancelled';_release(work)
        details['commercial_order_cancelled']=False
    elif action=='hold':
        if work.state in TERMINAL:raise ValueError('This work is already complete/cancelled.')
        work.prior_state=work.state;work.state='hold';work.hold_reason=reason;_release(work)
    elif action=='resume':
        if work.state!='hold' or eligible(line):raise ValueError(eligible(line) or 'Only a reconciled hold can be resumed.')
        if data.get('exception')!='yes':raise ValueError('An explicit authorised reconciliation acknowledgement is required.')
        if work.prior_state not in LABELS or work.prior_state in TERMINAL|{'needs_configuration','hold'}:raise ValueError('Refresh the uncommitted workflow instead.')
        # A changed purchase quantity/identity must not reuse an obsolete BOM.
        snapshot=json.loads(work.bom_json)
        if (snapshot.get('quantity')!=line.current_quantity or snapshot.get('sku')!=line.sku
                or snapshot.get('product_id')!=line.product_id or snapshot.get('variant_id')!=line.variant_id
                or snapshot.get('properties_digest')!=stock.digest(json.loads(line.properties_json))):
            raise ValueError('Frozen BOM differs from the current line. Return picked stock and cancel/re-plan explicitly.')
        work.state=work.prior_state;work.hold_reason='';work.source_digest=fingerprint(line)
    elif action=='return_pick':
        original=db.session.get(WorkPick,data.get('pick_id'))
        if not original or original.quantity<=0 or db.session.get(WorkRequirement,original.requirement_id).line_id!=line_id:
            raise ValueError('Choose a positive pick from this order line.')
        if WorkPick.query.filter_by(reverses_id=original.id).first():raise ValueError('This pick was already returned.')
        if work.state=='dispatched':raise ValueError('Dispatched stock requires a separate physical returns workflow.')
        payload=dict(original=original.transaction_id,reason=reason)
        plan=stock.plan('reversal',payload,order_pick_return=True)
        tx=stock.post('reversal',payload,key,stock.digest(plan),actor=actor,order_pick_return=True)
        new_pick=WorkPick(id=key,requirement_id=original.requirement_id,transaction_id=tx.id,quantity=-original.quantity,reverses_id=original.id)
        work.prior_state=prior;work.state='hold';work.hold_reason='Picked stock returned; reconcile the work before restarting.'
        _release(work);details=dict(original_pick=original.id,transaction=tx.id)
    else:
        _guard(work,line)
        proof=latest_proof(line_id)
        if action in {'prepare_proof','send_proof','approve_proof','changes','contact'}:
            if not work.proof_required:raise ValueError('This line does not require a proof.')
            if action=='prepare_proof':
                if prior not in {'awaiting_proof','changes_requested'}:raise ValueError('Prepare a proof only from Awaiting Proof or Changes Requested.')
                reference=str(data.get('reference') or '')
                if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{2,99}',reference):raise ValueError('Use an opaque private proof reference, not a URL, file path or customer token.')
                proof=WorkProof(line_id=line_id,version=(proof.version+1 if proof else 1),reference=reference,
                    state='preparing',actor=actor,created_at=now(),method='',evidence='')
                db.session.add(proof);work.state='proof_preparing'
            elif action=='send_proof':
                if prior!='proof_preparing' or not proof or data.get('reviewed')!='yes':raise ValueError('Review the prepared proof and explicitly confirm it was sent through an approved private channel.')
                proof.method=stock.clean(data.get('method'),'Approved communication method',100,required=True)
                proof.sent_at=now();proof.state='sent';proof.evidence=reason;work.state='proof_sent'
            elif action=='approve_proof':
                if prior!='proof_sent' or not proof:raise ValueError('A sent current proof is required; delivery/opening is never approval.')
                proof.method=stock.clean(data.get('method'),'Approval channel',100,required=True)
                proof.approved_at=now();proof.state='approved';proof.evidence=reason;proof.actor=actor;work.state='proof_approved'
            elif action=='changes':
                if prior!='proof_sent' or not proof:raise ValueError('Changes must refer to the currently sent proof.')
                proof.state='changes_requested';proof.evidence=reason;work.state='changes_requested'
            else:
                if prior not in {'proof_sent','proof_preparing'} or not proof:raise ValueError('Contact required applies to an active proof.')
                details['contact_required']=True
            details['proof_version']=proof.version
        else:
            if action!='pick' and work.proof_required and (not proof or proof.state!='approved'):
                raise ValueError('Awaiting Proof Approval: the current proof must be explicitly approved before picking or production.')
            policy=json.loads(work.policy_json)
            if action=='ready':
                if prior!='proof_approved':raise ValueError('Only Proof Approved can advance to Ready for Production.')
                work.state='ready'
            elif action=='start_picking':
                if prior not in {'ready','proof_approved','waiting'}:raise ValueError('Picking can start only from a ready/waiting workflow.')
                if not requirements(line_id):raise ValueError('No inventory requirements are configured for picking.')
                _reserve(work);work.state='waiting' if any(r.reserved<remaining(r) for r in requirements(line_id)) else 'picking'
            elif action=='pick':
                if prior not in {'new','ready','awaiting_proof','proof_preparing','proof_sent','changes_requested','proof_approved','picking','waiting','production','picked','produced','quality','quality_checked','ready_pack'}:raise ValueError('Resolve the blocked/completed order before confirming a stock issue.')
                r=db.session.get(WorkRequirement,int(data.get('requirement_id','0')))
                if not r or r.line_id!=line_id:raise ValueError('Choose a requirement from this purchased line.')
                code=str(data.get('code') or '').strip().upper()
                batch=ProductionBatch.query.filter_by(code=code).first()
                identity=stock.lookup(code)
                if (batch.component_id if batch else identity.id if identity and identity.kind=='item' else None)!=r.item_id:
                    raise ValueError('Wrong component/batch scanned; no stock was changed. Tub barcodes identify locations, not components.')
                item=stock.item_for(r.item_id)
                amount=stock.converted(stock.number(data.get('quantity'),'Picked quantity',positive=True),r.unit,item.unit)
                if amount>remaining(r):raise ValueError('Picked quantity exceeds the remaining order requirement.')
                if amount>available(r.item_id)+r.reserved:raise ValueError('Stock is reserved for another order; not enough available.')
                r.reserved=max(0,r.reserved-amount);db.session.flush()
                location_id=int(data.get('location_id','0'))
                if not batch and item.kind=='manufactured':
                    batched=db.session.scalar(select(func.coalesce(func.sum(Movement.qty),0)).where(
                        Movement.item_id==item.id,Movement.location_id==location_id,Movement.batch_id.isnot(None)))
                    if amount>stock.balance(item.id,location_id)-batched:
                        raise ValueError('Scan the specific production batch for batched stock; permanent codes can issue only unbatched opening stock.')
                if batch:
                    tx=stock.remove_from_batch(batch.id,stock.quantity_text(amount),location_id,f'Order {line.order.name}: {reason}'[:400],key,actor=actor)
                else:
                    payload=dict(item_id=str(item.id),qty=stock.quantity_text(amount),source=str(location_id),reason=f'Order {line.order.name}: {reason}'[:400])
                    planned=stock.plan('use',payload);tx=stock.post('use',payload,key,stock.digest(planned),actor=actor)
                new_pick=WorkPick(id=key,requirement_id=r.id,transaction_id=tx.id,quantity=amount)
                details=dict(requirement_id=r.id,item_id=item.id,batch_id=batch.id if batch else None,transaction=tx.id,quantity=amount)
            elif action=='finish_picking':
                if prior not in {'picking','waiting'} or any(remaining(r) for r in requirements(line_id)):
                    raise ValueError('Every required quantity must be confirmed; planned production is not picked stock.')
                work.state='quality' if policy.get('source')=='finished_stock' or policy.get('type')=='stock' else 'ready'
            elif action=='start_production':
                if prior not in {'ready','proof_approved'}:raise ValueError('Production starts only from a ready or approved line.')
                if policy.get('needs_picking') and any(remaining(r) for r in requirements(line_id)):
                    raise ValueError('Finish picking the actual component requirements first.')
                work.state='production'
                if not work.committed_at:work.committed_at=now();work.committed_by=actor
                details=dict(type=policy.get('type'),personalised=policy.get('personalised',False),
                             policy='Internal review lock only; statutory remedies and external Shopify authority remain unchanged.')
            elif action in {'assembly','quality','ready_pack','packing','ready_dispatch','dispatch'}:
                edges={'assembly':{'production'},'quality':{'production','assembly'},'ready_pack':{'quality'},
                       'packing':{'ready_pack'},'ready_dispatch':{'packing'},'dispatch':{'ready_dispatch'}}
                if prior not in edges[action]:raise ValueError('This transition skips a required production/quality/packing stage.')
                if action in {'packing','ready_dispatch','dispatch'}:
                    acceptable={'ready_dispatch','dispatched'} if action=='dispatch' else {'ready_pack','packing','ready_dispatch','dispatched'}
                    if any((db.session.get(OrderWorkLine,l.id).state if db.session.get(OrderWorkLine,l.id) else 'new') not in acceptable
                           for l in line.order.lines if l.is_current and l.current_quantity>0):
                        raise ValueError('All applicable order lines must be ready before whole-order packing/dispatch.')
                if action in {'assembly','quality'} and any(remaining(r) for r in requirements(line_id)):
                    raise ValueError('Confirm actual material/component issues before completing production.')
                work.state='dispatched' if action=='dispatch' else action
                if action=='dispatch':
                    details=dict(carrier=stock.clean(data.get('carrier'),'Carrier / handoff method',100,required=True),
                        tracking=stock.clean(data.get('tracking'),'Tracking / dispatch reference',160,required=True),
                        handoff_at=now().isoformat(),shopify_fulfilled=False)
                    _release(work)
            else:raise ValueError('Unknown order workflow action.')
    work.version+=1
    _event(work,key,action,prior,actor,reason,details,signature)
    if new_pick:db.session.add(new_pick)
    db.session.flush()
    return work


def summary(order):
    active=[l for l in order.lines if l.is_current and l.current_quantity>0]
    states=[(db.session.get(OrderWorkLine,l.id).state if db.session.get(OrderWorkLine,l.id) else line_view(l)['state']) for l in active]
    if not states:return 'No current lines'
    if all(s=='dispatched' for s in states):return 'Dispatched locally'
    if all(s=='cancelled' for s in states):return 'Local work cancelled — verify Shopify separately'
    if 'cancelled' in states:return 'Needs Attention'
    if any(s in {'hold','needs_configuration'} for s in states):return 'Needs Attention'
    if all(s in {'ready_dispatch','dispatched'} for s in states):return 'Ready for Dispatch'
    reqs=[r for l in active for r in requirements(l.id)]
    total=sum(r.quantity for r in reqs);done=sum(picked(r) for r in reqs)
    if len(set(states))==1:
        if states[0] in {'ready','picking','waiting'} and total and done:
            return 'Picked' if done>=total else 'Partially Picked'
        return LABELS[states[0]]
    completed={'produced','quality','quality_checked','ready_pack','packing','packed','ready_dispatch','dispatched'}
    if any(s in completed for s in states):return 'Partially Completed' if all(s in completed for s in states) else 'Partially Produced'
    if any(s in {'production','assembly'} for s in states):return 'Partially Produced'
    if done or any(s in {'picking','picked'} for s in states):return 'Partially Picked'
    return 'Mixed — see individual lines'


ORDER_FILTERS=['New','Printed','Awaiting Proof','Proof Preparing','Proof Sent','Changes Requested','Proof Approved','Ready for Production','Picking','Partially Picked','Picked','In Production','Assembly / Finishing','Partially Produced','Partially Completed','Quality Check','Ready to Pack','Packed','Ready for Dispatch','Dispatched','Needs Attention']


def print_history(order):
    return WorkPrint.query.filter_by(order_id=order.id).order_by(WorkPrint.at.desc(),WorkPrint.id.desc()).all()


def matches_status(order,status):
    if status=='Printed':return bool(print_history(order))
    if status=='Picked':
        reqs=[r for line in order.lines if line.is_current and line.current_quantity>0 for r in requirements(line.id)]
        return (bool(reqs) and all(remaining(r)==0 for r in reqs)) or summary(order)=='Picked'
    if status=='New':
        return not order.cancelled_at and order.outstanding_quantity>0 and not print_history(order) and not WorkEvent.query.join(OrderWorkLine).filter(
            OrderWorkLine.order_id==order.id,WorkEvent.action.notin_(['import','commerce_changed'])).first()
    value=summary(order)
    if status=='Packed':return value in {'Packed','Ready for Dispatch'}
    return value=={'Picking':'Picking Started','In Production':'Production Started','Dispatched':'Dispatched locally'}.get(status,status)


def confirm_print(orders,key,actor):
    if not re.fullmatch(r'[a-f0-9]{32}',str(key)):raise ValueError('A stable print confirmation reference is required.')
    actor=actor_text(actor);ids=sorted(o.id for o in orders)
    signature=stock.digest(dict(orders=ids,actor=actor))
    stock.writer_lock()
    existing=WorkPrint.query.filter_by(request_id=key).all()
    if existing:
        if any(p.selection_digest!=signature for p in existing):raise ValueError('Print reference already belongs to another selection.')
        return
    from app.orders_workspace import require_order
    for order in orders:
        require_order(order)
        db.session.add(WorkPrint(order_id=order.id,request_id=key,selection_digest=signature,actor=actor,at=now()))
    db.session.flush()


def requirement_view(r):
    item=db.session.get(Item,r.item_id)
    balance=stock.balance(item.id)
    return dict(row=r,item=item,required=r.quantity,picked=picked(r),remaining=remaining(r),reserved=r.reserved,
        on_hand=balance,available=available(item.id),shortage=max(0,remaining(r)-r.reserved-available(item.id)),
        locations=stock.item_balances(item.id),batches=ProductionBatch.query.filter_by(component_id=item.id,status='completed').all())


def line_view(line):
    work=db.session.get(OrderWorkLine,line.id)
    purchased_proof=(json.loads(line.personalisation_json).get('proof') or {}).get('choice')
    if not work:
        try:
            product,policy,req,bom=preparation(line)
            state='hold' if eligible(line) else 'awaiting_proof' if policy['proof_required'] else 'ready'
            issue=eligible(line)
        except (ValueError,TypeError,KeyError) as exc:state='needs_configuration';issue=str(exc);policy={}
        previews=[]
        if policy:
            for iid,amount in req.items():
                transient=WorkRequirement(line_id=line.id,item_id=iid,quantity=amount,reserved=0,active=True,unit=stock.item_for(iid).unit)
                previews.append(requirement_view(transient))
        return dict(line=line,work=None,state=state,issue=issue,policy=policy,requirements=previews,proofs=[],events=[],picks=[],purchased_proof=purchased_proof)
    return dict(line=line,work=work,state=work.state,issue=work.hold_reason,policy=json.loads(work.policy_json),purchased_proof=purchased_proof,
        requirements=[requirement_view(r) for r in requirements(line.id)],
        proofs=WorkProof.query.filter_by(line_id=line.id).order_by(WorkProof.version.desc()).all(),
        events=WorkEvent.query.filter_by(line_id=line.id).order_by(WorkEvent.at.desc()).limit(100).all(),
        picks=WorkPick.query.join(WorkRequirement).filter(WorkRequirement.line_id==line.id).all())


def stock_health():
    """Ledger physical balance, separate reservations/demand, and separately labelled plans."""
    from app.inventory.manufacturing import recommend
    rows=[];counts=dict(total=0,healthy=0,low=0,out=0,manufacture=0,order=0)
    from collections import Counter
    from app.orders_workspace import include_test_orders

    items = Item.query.filter_by(active=True).order_by(Item.name).all()
    if not items:
        return dict(rows=rows, counts=counts)
    # Keep each ledger independent. Joining picks directly to movements would
    # multiply quantities when a requirement spans multiple locations.
    balances = dict(db.session.execute(select(Movement.item_id, func.sum(Movement.qty))
                    .group_by(Movement.item_id)).all())
    reservations = dict(db.session.execute(select(WorkRequirement.item_id, func.sum(WorkRequirement.reserved))
                        .group_by(WorkRequirement.item_id)).all())
    picked_totals = select(WorkPick.requirement_id, func.sum(WorkPick.quantity).label('taken')).group_by(
        WorkPick.requirement_id).subquery()
    demands = (select(WorkRequirement.item_id, WorkRequirement.quantity, picked_totals.c.taken)
               .join(OrderWorkLine, WorkRequirement.line_id == OrderWorkLine.line_id)
               .join(ShopifyOrder, OrderWorkLine.order_id == ShopifyOrder.id)
               .outerjoin(picked_totals, picked_totals.c.requirement_id == WorkRequirement.id)
               .where(WorkRequirement.active.is_(True),
                      OrderWorkLine.state.notin_(['cancelled','dispatched','hold','needs_configuration'])))
    if not include_test_orders():
        demands = demands.where(ShopifyOrder.test.is_(False))
    outstanding_by_item = Counter()
    for iid, quantity, taken in db.session.execute(demands):
        outstanding_by_item[iid] += max(0, quantity - (taken or 0))
    inbound = Counter()
    for iid, pieces in db.session.execute(select(ProductionBatch.component_id, func.sum(ProductionBatch.planned_good))
            .where(ProductionBatch.status == 'planned').group_by(ProductionBatch.component_id)):
        inbound[iid] += pieces * stock.SCALE
    purchases = WorkPlan.query.join(Item, WorkPlan.item_id == Item.id).filter(
            Item.active.is_(True), WorkPlan.kind == 'purchase', WorkPlan.state != 'cancelled').all()
    for plan, remaining in purchase_balances(purchases):
        inbound[plan.item_id] += remaining
    for item in items:
        on_hand = balances.get(item.id, 0)
        committed = reservations.get(item.id, 0)
        avail = max(0, on_hand - committed)
        outstanding = outstanding_by_item[item.id]
        uncovered = max(0, outstanding - on_hand)
        incoming = inbound[item.id]
        target=item.reorder if item.reorder is not None else item.minimum
        if not item.tracks_minimum: target=0
        low = stock.at_or_below_minimum(item, avail)
        need = max(0, target + outstanding - on_hand - incoming) if low or uncovered else 0
        health='out' if avail==0 else 'low' if low else 'healthy'
        action='manufacture' if item.kind=='manufactured' else 'order'
        counts['total']+=1;counts[health]+=1
        if need:counts[action]+=1
        suggestion = recommend(item, need) if need and item.kind=='manufactured' else None
        batches = suggestion['count'] if suggestion else None
        try:pack=stock.converted(item.pack_qty,item.pack_unit,item.unit) if item.pack_qty and item.pack_unit else None
        except ValueError:pack=None  # incompatible legacy units are unknown, never guessed
        packs=int((Decimal(need)/pack).to_integral_value(rounding=ROUND_CEILING)) if need and pack else None
        rows.append(dict(item=item,on_hand=on_hand,reserved=committed,available=avail,demand=outstanding,
            uncovered=uncovered,incoming=incoming,need=need,health=health,action=action,batches=batches,packs=packs,suggestion=suggestion))
    return dict(rows=rows,counts=counts)


def plan_replenishment(item_id,key,*,actor,requirement_id=None):
    if not re.fullmatch(r'[a-f0-9]{32}',str(key)):raise ValueError('A stable planning reference is required.')
    stock.writer_lock();item=stock.item_for(item_id)
    signature=stock.digest(dict(item_id=item.id,requirement_id=requirement_id,actor=actor))
    prior=db.session.get(WorkPlan,key)
    if prior:
        if prior.digest!=signature:raise ValueError('This planning reference belongs to another request.')
        return prior
    if requirement_id:
        requirement=db.session.get(WorkRequirement,requirement_id)
        if not requirement or requirement.item_id!=item.id:raise ValueError('Shortage must reference this exact requirement.')
        from app.orders_workspace import require_order
        require_order(db.session.get(ShopifyOrder,db.session.get(OrderWorkLine,requirement.line_id).order_id))
    row=next(r for r in stock_health()['rows'] if r['item'].id==item.id)
    if not row['need']:raise ValueError('No uncovered replenishment is required after existing planned/incoming work.')
    if item.kind=='manufactured':
        if not row['batches']:raise ValueError('No usable production run. Check the component recipe and machine.')
        count=min(40,row['batches'])
        batches=stock.reserve_batches(item.id,count,key,configuration=row['suggestion']['key'])
        quantity=sum(b.planned_good for b in batches)*stock.SCALE
        details=dict(batch_ids=[b.id for b in batches],estimate=True)
        kind='manufacturing'
    else:
        quantity=row['packs']*stock.converted(item.pack_qty,item.pack_unit,item.unit) if row['packs'] else row['need']
        details=dict(packs=row['packs'],supplier=item.supplier,expected_only=True,received=False)
        kind='purchase'
    plan=WorkPlan(id=key,requirement_id=requirement_id,item_id=item.id,kind=kind,quantity=quantity,
        document=dumps(details),state='planned',actor=actor_text(actor),created_at=now(),digest=signature)
    db.session.add(plan);db.session.flush();return plan


def purchase_balances(purchases):
    """One outstanding quantity per plan, including receipts reopened by reversal."""
    links = [(plan, json.loads(plan.document).get('receipts', [])) for plan in purchases]
    identities = sorted({identity for _, ids in links for identity in ids})
    receipts = {}
    for start in range(0, len(identities), 500):
        totals = (select(Movement.transaction_id, Movement.item_id, func.sum(Movement.qty))
                  .where(Movement.transaction_id.in_(identities[start:start + 500]), Movement.qty > 0,
                         ~select(Transaction.id).where(Transaction.reverses_id == Movement.transaction_id).exists())
                  .group_by(Movement.transaction_id, Movement.item_id))
        receipts.update({(tid, iid): qty for tid, iid, qty in db.session.execute(totals)})
    for plan, ids in links:
        received = sum(receipts.get((tid, plan.item_id), 0) for tid in ids)
        yield plan, max(0, plan.quantity - received)


def purchase_incoming(plan):
    return next(purchase_balances([plan]))[1]


def expected_deliveries(item_id, receipt=None):
    plans = WorkPlan.query.filter_by(item_id=item_id, kind='purchase').order_by(WorkPlan.created_at).all()
    if receipt and any(receipt in json.loads(p.document).get('receipts', []) for p in plans):
        return []
    return [(p, left) for p, left in purchase_balances(p for p in plans if p.state != 'cancelled') if left]


def delivery_review(item_id, plan_id, quantity):
    plan = db.session.get(WorkPlan, plan_id) if re.fullmatch('[a-f0-9]{32}', plan_id) else None
    if not plan or plan.kind != 'purchase' or plan.item_id != item_id or plan.state == 'cancelled':
        raise ValueError('Choose an open purchase plan for this item.')
    remaining = purchase_incoming(plan)
    if not remaining or quantity > remaining:
        raise ValueError('Delivery exceeds the outstanding quantity. Check the plan and record extra stock separately.')
    return dict(purchase_plan=plan.id, expected_before=remaining, expected_after=remaining - quantity)


def reconcile_purchase(plan_id,receipt_id,key,*,actor,reason,cancel=False):
    stock.writer_lock();plan=db.session.get(WorkPlan,plan_id)
    if not plan or plan.kind!='purchase':raise ValueError('Choose a saved purchase plan.')
    if not re.fullmatch(r'[a-f0-9]{32}',str(key)):raise ValueError('A stable receipt-link action reference is required.')
    reason=stock.clean(reason,'Receiving/reconciliation evidence',400,required=True)
    document=json.loads(plan.document);signature=stock.digest(dict(receipt=receipt_id,actor=actor,reason=reason,cancel=cancel))
    prior=next((e for e in document.get('audit',[]) if e['id']==key),None)
    if prior:
        if prior['digest']!=signature:raise ValueError('This action reference was already used.')
        return plan
    if plan.state == 'cancelled':
        raise ValueError('This purchase plan has already been cancelled.')
    if cancel:plan.state='cancelled'
    else:
        tx=db.session.get(Transaction,receipt_id)
        if not tx or tx.kind!='receive' or tx.item_id!=plan.item_id or Transaction.query.filter_by(reverses_id=receipt_id).first():
            raise ValueError('Choose an unreversed Receive Stock receipt for this exact item.')
        for other in WorkPlan.query.filter_by(item_id=plan.item_id,kind='purchase').all():
            if receipt_id in json.loads(other.document).get('receipts',[]):raise ValueError('That receipt is already linked to a purchase plan.')
        document.setdefault('receipts',[]).append(receipt_id)
        plan.document=dumps(document);plan.state='received' if purchase_incoming(plan)==0 else 'planned'
    document.setdefault('audit',[]).append(dict(id=key,digest=signature,actor=str(actor),at=now().isoformat(),reason=reason,receipt=receipt_id,cancel=cancel))
    plan.document=dumps(document);db.session.flush();return plan
