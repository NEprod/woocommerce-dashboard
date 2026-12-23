"""Decimal-safe workshop stock planning and posting within SQLite."""
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP, localcontext
from hashlib import sha256
import json
import re
from uuid import uuid4
from urllib.parse import urlsplit

from sqlalchemy import func, select, text
from app import db
from .models import Identity, Item, Location, Movement, ProductionBatch, RecipeMaterial, Transaction

SCALE = 1_000_000
UNASSIGNED_ID = 0
UNASSIGNED = "unassigned"
MAX_QTY = 10**14          # 100 million stock units
MAX_COST = 10**15         # £1 billion per recorded transaction
KINDS = {"material": "Material", "purchased": "Purchased component", "manufactured": "Manufactured component"}
STEPS = {"opening": "Opening Stock", "receive": "Receive Stock", "production": "Complete Production",
         "move": "Move Stock", "count": "Stock Check", "reversal": "Reverse Transaction", "use": "Use / Remove Stock"}
UNITS = {"piece": ("piece", 1), "sheet": ("sheet", 1), "g": ("mass", 1), "kg": ("mass", 1000),
         "ml": ("volume", 1), "l": ("volume", 1000), "mm": ("length", 1), "m": ("length", 1000),
         "mm2": ("area", 1), "cm2": ("area", 100), "m2": ("area", 1000000)}
CODE = re.compile(r"[A-Z0-9][A-Z0-9-]{0,23}\Z", re.ASCII | re.IGNORECASE)


def quantity_text(value):
    if value is None:
        return ""
    return format(Decimal(value) / SCALE, "f")


def recipe_piece_text(qty, good):
    """Form precision only; unchanged legacy batch totals remain authoritative."""
    return format((Decimal(qty) / SCALE / good).quantize(
        Decimal('.000001'), rounding=ROUND_HALF_UP), 'f')


def money_text(value):
    if value is None:
        return "Not known"
    amount = (Decimal(value) / SCALE).quantize(Decimal(".000001")).normalize()
    return "£" + format(amount, ".2f" if amount.as_tuple().exponent >= -2 else "f")


def number(raw, label, *, optional=False, positive=False, bound=MAX_QTY):
    value = str(raw if raw is not None else "").strip()
    if optional and not value:
        return None
    if not re.fullmatch(r"\d{1,12}(\.\d{1,6})?",value):
        raise ValueError(f"{label}: enter a non-negative number with up to six decimal places.")
    scaled = int(Decimal(value)*SCALE)
    if scaled > bound or positive and not scaled:
        raise ValueError(f"{label}: enter a quantity within range{' and above zero' if positive else ''}.")
    return scaled


def cost_number(raw, label="Total cost", *, optional=True):
    return number(raw, label, optional=optional, bound=MAX_COST)


def converted(qty, source, target):
    if source not in UNITS or target not in UNITS or UNITS[source][0] != UNITS[target][0]:
        raise ValueError(f"Cannot convert {source or 'missing unit'} to {target}. Use a compatible unit.")
    value, remainder = divmod(qty*UNITS[source][1], UNITS[target][1])
    if remainder or value > MAX_QTY:
        raise ValueError("Converted quantity is outside the supported range or precision.")
    if target == "piece" and value % SCALE:
        raise ValueError("Pieces must be whole numbers.")
    return value


def clean(value, label, limit, *, required=False):
    value = str(value if value is not None else "").strip()
    if len(value)>limit or required and not value:
        raise ValueError(f"{label}: {'enter 1 to' if required else 'use at most'} {limit} characters.")
    return value


def identifier(raw):
    value = str(raw or "").strip()
    if not CODE.fullmatch(value):
        raise ValueError("Use a stable code of 1–24 letters, digits or hyphens, starting with a letter or digit.")
    return value.upper()


def lookup(raw):
    return db.session.scalar(select(Identity).where(Identity.code == identifier(raw)))


def item_barcode_conflict(identity):
    owner = db.session.get(Location if identity.kind == "location" else Item, identity.id)
    if owner is not None:
        label = "location" if identity.kind == "location" else KINDS[owner.kind].lower()
        return f"Barcode {identity.code} is already assigned to {label} “{owner.name}”. Choose a different code."
    return "That barcode is already assigned, including archived records. Choose a different code."


def _new_identity(raw, kind):
    if kind == 'item' and not str(raw or '').strip():
        raw = 'TLC-' + uuid4().hex[:20].upper()
    code = identifier(raw)
    if db.session.scalar(select(ProductionBatch.id).where(ProductionBatch.code == code)):
        raise ValueError("That barcode is already reserved for a permanent production batch.")
    existing = lookup(code)
    if existing is not None:
        if kind == "item":
            raise ValueError(item_barcode_conflict(existing))
        raise ValueError("That barcode is already assigned, including archived records. Choose a different code.")
    return Identity(code=code,kind=kind)


def writer_lock():
    # Force SQLite's writer lock before reading balances, rules or idempotency
    # state. No data changes here; the surrounding transaction owns the lock.
    db.session.execute(text("UPDATE inventory_item SET version=version WHERE 0"))


def reserve_batches(component_id, count, request_id, *, planned_good=None, configuration=None):
    """Allocate permanent identities atomically; an identical retry returns its plan.

    The caller owns the transaction. No inventory movement is posted here.
    """
    if not re.fullmatch(r"[a-f0-9]{32}", request_id):
        raise ValueError("A stable production-plan request ID is required.")
    if type(count) is not int or not 1 <= count <= 40:
        raise ValueError("Create between one and 40 batches at a time.")
    writer_lock()
    component = item_for(component_id)
    if component.kind != "manufactured" or not component.yield_qty:
        raise ValueError("Choose a manufactured component with an expected batch yield.")
    run = None
    if (component.manufacturing or {}).get('runs') and planned_good is not None:
        raise ValueError('Select a saved production configuration instead of overriding its output.')
    if not configuration and (component.manufacturing or {}).get('runs'):
        configuration = f'{component.id}-{component.version}-0'
    if configuration:
        from .manufacturing import validate_machine
        choices = (component.manufacturing or {}).get('runs', [])
        run = next((r for i,r in enumerate(choices) if configuration == f'{component.id}-{component.version}-{i}'), None)
        if not run or run['draft'] or planned_good is not None:
            raise ValueError('Select a current complete configuration without a quantity override.')
        run = dict(run, label=validate_machine(component, run).label, method=component.manufacturing['method'])
        planned_good = run['pieces']
    good = component.yield_qty if planned_good is None else planned_good
    if type(good) is not int or not 1 <= good <= 1000000:
        raise ValueError("Planned good pieces must be a positive whole number.")
    existing = db.session.scalars(select(ProductionBatch).where(
        ProductionBatch.allocation_id == request_id).order_by(ProductionBatch.allocation_ordinal)).all()
    if existing:
        if len(existing) != count or any(row.component_id != component.id or row.run_snapshot != run or row.planned_good != good for row in existing):
            raise ValueError("This production-plan request ID was already used for different batches.")
        return existing
    last = db.session.scalar(select(func.max(ProductionBatch.sequence)).where(
        ProductionBatch.component_id == component.id)) or 0
    rows = []
    for ordinal in range(1, count + 1):
        sequence = last + ordinal
        code = f"{component.identity.code}-{sequence:04d}"
        if db.session.scalar(select(Identity.id).where(Identity.code == code)):
            raise ValueError(f"Batch barcode {code} is already assigned to a permanent inventory identity.")
        rows.append(ProductionBatch(component_id=component.id, sequence=sequence, code=code,
                                    planned_good=good, run_snapshot=run, planned_recipe=json.dumps([
                                        dict(material_id=r.material_id, quantity=run["amounts"][str(r.material_id)] if run else quantity_text(r.qty), unit=r.unit)
                                        for r in component.materials]), allocation_id=request_id,
                                    allocation_ordinal=ordinal, status="planned",
                                    created_at=datetime.now(UTC).replace(tzinfo=None)))
    db.session.add_all(rows)
    db.session.flush()
    return rows


def balance(item_id, location_id=None):
    query=select(func.coalesce(func.sum(Movement.qty),0)).where(Movement.item_id==item_id)
    if location_id is not None:
        query=query.where(Movement.location_id==location_id)
    return db.session.scalar(query)


def page_balances(item_ids):
    """Same signed ledger as balance(), including zero for items without movements."""
    totals = dict.fromkeys(item_ids, 0)
    if totals:
        totals.update(db.session.execute(
            select(Movement.item_id, func.sum(Movement.qty))
            .where(Movement.item_id.in_(list(totals))).group_by(Movement.item_id)
        ).all())
    return totals


def item_balances(item_id):
    amount=func.sum(Movement.qty)
    return db.session.execute(select(Location,amount).join(Movement,Movement.location_id==Location.id)
        .where(Movement.item_id==item_id).group_by(Location.id).having(amount!=0).order_by(Location.name)).all()


def receipt_locations(item_id):
    """Active physical locations with current stock or real movement history."""
    return db.session.execute(select(Location, func.sum(Movement.qty))
        .join(Movement, Movement.location_id == Location.id)
        .where(Movement.item_id == item_id, Location.id != UNASSIGNED_ID, Location.active.is_(True))
        .group_by(Location.id)).all()


def location_balances(location_id):
    amount=func.sum(Movement.qty)
    return db.session.execute(select(Item,amount).join(Movement,Movement.item_id==Item.id)
        .where(Movement.location_id==location_id).group_by(Item.id).having(amount!=0).order_by(Item.name)).all()


def purchase_unit_rate(pack_qty, pack_unit, pack_price, unit):
    """Purchase-basis GBP per stock unit, shared by saved costs and editor preview."""
    quantity = converted(pack_qty, pack_unit, unit)
    if quantity <= 0:
        raise ValueError('Enter a positive purchase pack quantity.')
    return None if pack_price is None else Decimal(pack_price) / quantity


def rate(item):
    """Current configured cost. Receipt and opening costs stay on their transactions."""
    if item.kind == "manufactured":
        return recipe_estimate(item)
    if item.pack_price is not None and item.pack_qty:
        return purchase_unit_rate(item.pack_qty, item.pack_unit, item.pack_price, item.unit)
    return None


def value_at(qty, unit_rate):
    if unit_rate is None:
        return None
    value=int((qty*unit_rate).to_integral_value(rounding=ROUND_HALF_UP))
    if not 0<=value<=MAX_COST:
        raise ValueError("Calculated cost is outside the supported range.")
    return value


def recipe_estimate(item):
    if not item.materials or not item.yield_qty:
        return None
    with localcontext() as ctx:
        ctx.prec = 40
        batch = Decimal(0)
        for line in item.materials:
            basis = rate(line.material)
            if basis is None:
                return None
            batch += converted(line.qty, line.unit, line.material.unit) * basis
        return batch / (item.yield_qty * SCALE)


def _id(raw,label):
    if not re.fullmatch(r"[1-9][0-9]{0,12}",str(raw or "")):
        raise ValueError(f"Choose {label}.")
    return int(raw)


def item_for(raw, *, active=True):
    row=db.session.get(Item,_id(raw,"an item"))
    if not row or active and not row.active:
        raise ValueError("Choose an active inventory item.")
    return row


def location_for(raw, *, active=True):
    row=db.session.get(Location,_id(raw,"a location"))
    if not row or active and not row.active:
        raise ValueError("Choose an active storage location.")
    return row


def unassigned_location():
    row = db.session.get(Location, UNASSIGNED_ID)
    if not row or not row.active or row.identity.kind != "system":
        raise ValueError("The built-in Unassigned stock destination is not available.")
    return row


def scan_verified_location(data):
    loc = location_for(data.get("destination"))
    if str(loc.id) != data.get("verified_destination"):
        raise ValueError("Scan the physical destination’s barcode before reviewing this transaction.")
    return loc


def _check_version(row, data):
    if row and str(row.version)!=data.get("version"):
        raise ValueError("This record changed in another session. Reload it before making edits.")


def _archive_allowed(row, dependent):
    if row.active and dependent:
        raise ValueError("Move counted stock out and remove active dependencies before archiving this record.")


def save_item(kind, data, *, row=None, requirements=(), image=None, remove_image=False):
    """Caller holds the writer lock and owns commit/rollback."""
    if kind not in KINDS:
        raise ValueError("Choose a valid item type.")
    if kind == 'material' and row is None and not data.get('profile_type'):
        raise ValueError('Choose a material type. Use Other material if none of the listed types fit.')
    if kind == 'purchased' and row is None and not data.get('profile_type'):
        raise ValueError('Choose a component type. Use Other component if none of the listed types fit.')
    _check_version(row,data)
    corrected_code = None
    if row and 'code' in data:
        corrected_code = identifier(data['code'])
        if corrected_code != row.identity.code:
            if data.get('confirm_barcode') != 'yes':
                raise ValueError('Confirm the barcode correction and replacement of old item labels before saving.')
            _new_identity(corrected_code, 'item')
    active=data.get("active")=="yes"
    if row and not active:
        referenced=db.session.scalar(select(RecipeMaterial.id).join(Item,Item.id==RecipeMaterial.component_id)
            .where(RecipeMaterial.material_id==row.id,Item.active.is_(True)).limit(1))
        _archive_allowed(row,balance(row.id)!=0 or referenced)
    unit = row.unit if row else ("piece" if kind=="manufactured" else data.get("unit"))
    if unit not in UNITS:
        raise ValueError("Choose a valid stock unit.")
    ext=clean(data.get("supplier_url"),"Supplier URL",500)
    try:
        endpoint=urlsplit(ext)
        if ext and (endpoint.scheme not in {"http","https"} or not endpoint.hostname or endpoint.username or endpoint.password
                    or any(c.isspace() or ord(c)<32 for c in ext) or "\\" in ext):
            raise ValueError()
    except ValueError:
        raise ValueError("Enter an http:// or https:// supplier URL without credentials.") from None
    values={k:clean(data.get(k),label,size,required=k=="name") for k,label,size in (
        ("name","Name",160),("category","Category",100),("description","Description",4000),
        ("specification","Brand or specification",250),("supplier","Supplier",160),("supplier_sku","Supplier SKU",100),
        ("filament_type","Filament type",100),("filament_colour","Filament colour",100))}
    # General classification fields belong to Other. Preserve previous values
    # when an existing record is edited with these controls hidden.
    if kind == 'purchased' and data.get('profile_type', (row.profile or {}).get('type') if row else None) != 'other_part':
        for key in ('category', 'specification'):
            values[key] = getattr(row, key) if row else ''
    values.update(unit=unit,active=active,supplier_url=ext,minimum=converted(number(data.get("minimum") or "0","Minimum stock"),unit,unit),
                  pack_qty=None,pack_unit=None,pack_price=None,yield_qty=None)
    values['default_location_id'] = location_for(data['default_location_id']).id if data.get('default_location_id') else None
    for key,label in (("spool_grams","Spool weight (g)"),("sheet_length","Sheet length"),
                      ("sheet_width","Sheet width"),("sheet_thickness","Sheet thickness"),
                      ("reorder","Reorder target")):
        values[key]=number(data.get(key),label,optional=True,positive=key!="reorder")
    if kind == 'material':
        # Switching the visible type must not submit hidden draft values or
        # erase stored specifications when editing an older record.
        code = data.get('profile_type', (row.profile or {}).get('type') if row else None)
        for key in ('filament_type', 'filament_colour', 'spool_grams'):
            if code != 'filament' or key not in data:
                values[key] = getattr(row, key) if row else (None if key == 'spool_grams' else '')
        for key in ('sheet_length', 'sheet_width', 'sheet_thickness'):
            if key not in data and row:
                values[key] = getattr(row, key)
    if values["reorder"] is not None:
        values["reorder"]=converted(values["reorder"],unit,unit)
        if values["reorder"]<values["minimum"]:
            raise ValueError("Reorder target cannot be less than minimum stock.")
    dimensions=[values[k] for k in ("sheet_length","sheet_width","sheet_thickness")]
    if any(dimensions) and (unit!="sheet" or not all(dimensions)):
        raise ValueError("Sheet dimensions require the sheet stock unit and all three dimensions.")
    recipe={}
    if kind=="manufactured":
        value=converted(number(data.get("yield_qty"),"Expected good components per batch",positive=True),"piece","piece")
        values["yield_qty"]=value//SCALE
        if not 1<=len(requirements)<=30:
            raise ValueError("Configure between 1 and 30 distinct source materials.")
        basis = data.get('recipe_quantity_basis', 'batch')
        if basis not in {'batch', 'piece'}:
            raise ValueError('Choose a valid recipe quantity basis.')
        previous = {r.material_id: r for r in row.materials} if row else {}
        for mid,raw,usage_unit in requirements:
            material=item_for(mid,active=active)
            if material.kind!="material" or material.id in recipe:
                raise ValueError("Each recipe line must be a distinct raw material.")
            old = previous.get(material.id)
            if (basis == 'piece' and old and row.yield_qty == values['yield_qty']
                    and usage_unit == old.unit and str(raw).strip() == recipe_piece_text(old.qty, row.yield_qty)):
                used = old.qty  # Preserve indivisible legacy totals, e.g. 1 g / 3 pieces.
            else:
                used=number(raw,"Expected material consumption",positive=True)
                if basis == 'piece':
                    used *= values['yield_qty']
            converted(used,usage_unit,material.unit)
            recipe[material.id]=(used,usage_unit)
    else:
        pack=number(data.get("pack_qty"),"Purchase pack quantity",optional=True,positive=True)
        price=cost_number(data.get("pack_price"),"Purchase pack price")
        if pack is None and price is not None:
            raise ValueError("Enter a purchase pack quantity before setting its price.")
        if pack is not None:
            pack_unit=data.get("pack_unit") or unit
            converted(pack,pack_unit,unit)
            values.update(pack_qty=pack,pack_unit=pack_unit,pack_price=price)
    if 'profile_type' in data:
        from .library import profile_from
        values['profile'] = profile_from(kind, data, row.profile if row else None)
    if row is None:
        row=Item(identity=_new_identity(data.get("code"),"item"),kind=kind)
        db.session.add(row)
    else:
        if kind != 'manufactured':
            from .workshop_history import price_change
            price_change(row, values)
        row.version+=1
    for k,v in values.items():
        setattr(row,k,v)
    if corrected_code is not None:
        row.identity.code = corrected_code
    if image is not None or remove_image:
        row.image=image
    current={r.material_id:r for r in row.materials}
    row.materials[:]=[current[mid] if mid in current else RecipeMaterial(material_id=mid) for mid in recipe]
    for requirement in row.materials:
        requirement.qty,requirement.unit=recipe[requirement.material_id]
    if kind == 'manufactured':
        from .manufacturing import save
        if (row.manufacturing or {}).get('runs') and 'manufacturing_form' not in data:
            raise ValueError('Reload the component to review manufacturing settings.')
        save(row, data)
    db.session.flush()
    return row


def save_location(data, *, row=None):
    _check_version(row,data)
    active=data.get("active")=="yes"
    parent=location_for(data["parent_id"],active=active) if data.get("parent_id") else None
    ancestor=parent
    while ancestor:
        if row and ancestor.id==row.id:
            raise ValueError("A location cannot be inside itself or one of its descendants.")
        ancestor=ancestor.parent
    if row and not active:
        child=db.session.scalar(select(Location.id).where(Location.parent_id==row.id,Location.active.is_(True)).limit(1))
        _archive_allowed(row,location_balances(row.id) or child)
    if row is None:
        row=Location(identity=_new_identity(data.get("code"),"location"))
        db.session.add(row)
    else:
        row.version+=1
    row.name=clean(data.get("name"),"Location name",160,required=True)
    row.description=clean(data.get("description"),"Description",4000)
    row.parent=parent
    row.active=active
    db.session.flush()
    return row


def _movement(item, loc, qty, kind, cost=None, **extra):
    return dict(item_id=item.id,location_id=loc.id,item=item.name,location=loc.name,
                qty=qty,unit=item.unit,kind=kind,cost=cost,**extra)


def _checked(moves):
    by_location=defaultdict(int)
    totals=defaultdict(int)
    for move in moves:
        key=(move["item_id"],move["location_id"])
        if move["qty"] < 0:
            if move.get("batch_id"):
                batch_balance = db.session.scalar(select(func.coalesce(func.sum(Movement.qty), 0)).where(
                    Movement.batch_id == move["batch_id"], Movement.location_id == move["location_id"]))
                if batch_balance + move["qty"] < 0:
                    raise ValueError("This operation would make the selected batch stock negative.")
            else:
                batched = db.session.scalar(select(func.coalesce(func.sum(Movement.qty), 0)).where(
                    Movement.item_id == move["item_id"], Movement.location_id == move["location_id"],
                    Movement.batch_id.is_not(None)))
                if batched > 0 and balance(*key) - batched + by_location[key] + move["qty"] < 0:
                    raise ValueError("This quantity includes batch stock. Scan the specific batch to remove it.")
        allowed=balance(*key)+by_location[key]
        move["before"]=allowed
        move["after"]=allowed+move["qty"]
        if move["after"]<0:
            raise ValueError(f"Not enough {move['item']} in {move['location']}: {quantity_text(allowed)} {move['unit']} available.")
        if move["after"]>MAX_QTY:
            raise ValueError("This movement exceeds the supported stock limit.")
        by_location[key]+=move["qty"]
        totals[move["item_id"]]+=move["qty"]
    if any(balance(item_id)+qty>MAX_QTY for item_id,qty in totals.items()):
        raise ValueError("This movement exceeds the supported total stock limit.")
    # Reservations are claims, never physical counters. Every existing stock
    # withdrawal uses the same fence; a picking transaction releases its own
    # claim in the same database transaction before appending ledger movements.
    from app.order_work_models import WorkRequirement
    for item_id,change in totals.items():
        if change < 0:
            reserved=db.session.scalar(select(func.coalesce(func.sum(WorkRequirement.reserved),0)).where(WorkRequirement.item_id==item_id))
            if balance(item_id)+change < reserved:
                raise ValueError('This stock is reserved for order picking. Release/reconcile the reservation before other use.')


def plan(kind, data, *, order_pick_return=False):
    """Read-only preview. Recomputed under the SQLite write lock on confirmation."""
    if kind not in STEPS:
        raise ValueError("Unknown stock operation.")
    why=clean(data.get("reason"),"Reason or reference",400,required=kind in {"reversal","opening","use"})
    moves,details,total,original=[],{},None,None
    if kind=="reversal":
        key=data.get("original","")
        original=db.session.get(Transaction,key) if re.fullmatch(r"[a-f0-9]{32}",key) else None
        from app.order_work_models import WorkPick
        if original and not order_pick_return and WorkPick.query.filter_by(transaction_id=original.id).first():
            raise ValueError('Return order picks through Order Fulfilment so picked quantities and the ledger remain reconciled.')
        if not original or original.kind=="reversal" or not original.moves or db.session.scalar(
                select(Transaction.id).where(Transaction.reverses_id==original.id)):
            raise ValueError("That transaction cannot be reversed or already has a reversal.")
        item=original.item
        for old in original.moves:
            # A reversal that would restore stock into a retired record needs
            # the operator to reactivate that exact identity first.
            if not old.item.active or not old.location.active:
                raise ValueError("Reactivate all affected items and locations before reversing.")
            moves.append(_movement(old.item,old.location,-old.qty,"reversal",old.cost, batch_id=old.batch_id))
        total=original.cost
    else:
        item=item_for(data.get("item_id"))
        if kind in {"receive","opening"}:
            if kind=="receive" and item.kind=="manufactured":
                raise ValueError("Use Complete Production for a manufactured component.")
            if kind == "receive":
                if data.get("unassigned") == "yes":
                    if data.get("destination") or data.get("verified_destination"):
                        raise ValueError("Clear the physical destination when keeping stock Unassigned.")
                    loc = unassigned_location()
                else:
                    loc = scan_verified_location(data)
            else:
                loc = location_for(data.get("destination"))
            qty=number(data.get("qty"),"Quantity",positive=True)
            if kind=="opening" and db.session.scalar(select(Movement.id).where(
                    Movement.item_id==item.id,Movement.location_id==loc.id).limit(1)):
                raise ValueError("Stock was already recorded here. Use Receive Stock for deliveries or Stock Check to correct it.")
            if data.get("entry_unit")=="packs" and kind=="receive":
                if not item.pack_qty:
                    raise ValueError("Configure the purchase pack quantity first, or receive in stock units.")
                amount,remainder=divmod(qty*converted(item.pack_qty,item.pack_unit,item.unit),SCALE)
                if remainder:
                    raise ValueError("That number of packs is below stock precision.")
                details={"packs":qty,"pack_qty":item.pack_qty,"pack_unit":item.pack_unit}
                qty=amount
            qty=converted(qty,item.unit,item.unit)
            total=cost_number(data.get("cost"))
            if total is None and item.pack_price is not None and item.pack_qty:
                total=value_at(qty,Decimal(item.pack_price)/converted(item.pack_qty,item.pack_unit,item.unit))
                details["cost_basis"]="Configured purchase pack estimate"
            elif total is not None:
                details["cost_basis"]="Recorded total cost"
            if kind == "receive":
                if data.get('purchase_plan'):
                    from app.order_work import delivery_review
                    details.update(delivery_review(item.id, data['purchase_plan'], qty))
                details["placement"] = "explicit_unassigned" if loc.id == UNASSIGNED_ID else "barcode_verified"
            moves.append(_movement(item,loc,qty,"receipt" if kind=="receive" else "opening",total))
        elif kind=="move":
            if data.get("source") == UNASSIGNED:
                source, destination = unassigned_location(), scan_verified_location(data)
                details["placement"] = "barcode_verified"
            else:
                source = location_for(data.get("source"))
                if data.get("destination") == UNASSIGNED:
                    destination = unassigned_location()
                    details["placement"] = "explicit_unassigned"
                else:
                    destination = location_for(data.get("destination"))
            if source.id==destination.id:
                raise ValueError("Choose two different locations.")
            qty=converted(number(data.get("qty"),"Quantity",positive=True),item.unit,item.unit)
            moves=[_movement(item,source,-qty,"transfer"),_movement(item,destination,qty,"transfer")]
        elif kind == "use":
            source = location_for(data.get("source"))
            amount = converted(number(data.get("qty"), "Quantity to remove", positive=True), item.unit, item.unit)
            moves = [_movement(item, source, -amount, "use")]
        elif kind=="count":
            loc=location_for(data.get("destination"))
            physical=converted(number(data.get("qty"),"Physical count"),item.unit,item.unit)
            expected=balance(item.id,loc.id)
            difference=physical-expected
            details={"expected":expected,"physical":physical,"difference":difference,"location_id":loc.id,"location":loc.name}
            if difference:
                why=clean(why,"Reason for the difference",400,required=True)
                moves.append(_movement(item,loc,difference,"adjustment"))
        else:
            if item.kind!="manufactured" or not item.yield_qty or not item.materials:
                raise ValueError("Configure a manufactured component with an expected yield and raw-material recipe first.")
            destination=location_for(data.get("destination"))
            good=converted(number(data.get("qty"),"Good components produced",positive=True),"piece","piece")
            with localcontext() as ctx:
                ctx.prec=40
                total=0
                for r in item.materials:
                    material=r.material
                    if not material.active or material.kind!="material":
                        raise ValueError(f"Recipe material {material.name} is not an active raw material.")
                    source=location_for(data.get(f"source_{material.id}"))
                    actual=converted(number(data.get(f"actual_{material.id}"),f"Actual {material.name} used",positive=True),r.unit,material.unit)
                    basis=rate(material)
                    if basis is None:
                        raise ValueError(f"Set the purchase pack quantity and price for {material.name} before production.")
                    cost=value_at(actual,basis)
                    total+=cost
                    estimated=Decimal(r.qty)*good/(item.yield_qty*SCALE)
                    moves.append(_movement(material,source,-actual,"production_consumption",cost,
                        est_qty=str((estimated/SCALE).quantize(Decimal(".000001"),rounding=ROUND_HALF_UP)),est_unit=r.unit,
                        actual=str(data.get(f"actual_{material.id}")).strip(), actual_unit=r.unit))
                if total>MAX_COST:
                    raise ValueError("Actual production cost exceeds the supported range.")
                moves.append(_movement(item,destination,good,"production_output",total))
                details={"good_pieces":good//SCALE,"unit_cost":str(Decimal(total)/(good//SCALE)),
                         "expected_yield":item.yield_qty}
    _checked(moves)
    return dict(kind=kind,item_id=item.id,item=item.name,unit=item.unit,moves=moves,details=details,reason=why,
                cost=total,reverses_id=original.id if original else None)


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def post(kind, data, request_id, expected, *, actor, actor_label=None, order_pick_return=False):
    """Atomically validate and append. An identical retry returns the original receipt."""
    if not re.fullmatch(r"[a-f0-9]{32}",request_id):
        raise ValueError("Missing stock operation reference. Start a new preview.")
    writer_lock()
    existing=db.session.get(Transaction,request_id)
    if existing:
        if existing.request_hash!=expected or existing.actor!=actor:
            raise ValueError("This request ID has already been used by another stock transaction.")
        return existing
    change=plan(kind,data,order_pick_return=order_pick_return)
    if digest(change)!=expected:
        raise ValueError("Stock, recipe or costs changed after preview. Build a fresh preview before confirming.")
    tx=Transaction(id=request_id,kind=kind,item_id=change["item_id"],actor=actor,actor_label=(actor_label or actor)[:160],
        created_at=datetime.now(UTC).replace(tzinfo=None),reason=change["reason"],cost=change["cost"],
        details=json.dumps(change["details"]),request_hash=expected,reverses_id=change["reverses_id"])
    tx.moves=[Movement(**{k:m.get(k) for k in ("item_id","location_id","qty","kind","unit","cost","batch_id")}) for m in change["moves"]]
    db.session.add(tx)
    db.session.flush()
    if change['details'].get('purchase_plan'):
        from app.order_work import reconcile_purchase
        reconcile_purchase(change['details']['purchase_plan'], tx.id, request_id, actor=actor,
                           reason=tx.reason or 'Delivery confirmed through Receive Stock')
    return tx


def batch_available(batch_id):
    """The batch balance is a projection of the same immutable stock movements."""
    return db.session.scalar(select(func.coalesce(func.sum(Movement.qty), 0)).where(
        Movement.batch_id == batch_id))


def at_or_below_minimum(item, available):
    return item.tracks_minimum and available <= item.minimum


def production_recommendation(component):
    available = balance(component.id)
    planned = db.session.scalar(select(func.coalesce(func.sum(ProductionBatch.planned_good), 0)).where(
        ProductionBatch.component_id == component.id, ProductionBatch.status == 'planned'))
    low = at_or_below_minimum(component, available)
    target = component.reorder if component.reorder is not None else component.minimum
    gap = max(0, target - available - planned * SCALE) if low else 0
    from .manufacturing import recommend
    suggestion = recommend(component, gap)
    return dict(available=available, planned=planned, below_minimum=low,
                gap=gap, suggestion=suggestion, recommended=suggestion['count'] if suggestion else None)


def complete_batch(batch_id, good, failed, usage, destination_id, request_id, *, actor, actor_label=None, runtime=None):
    """Atomically consume actual materials and receive accepted batch output once."""
    if not re.fullmatch(r"[a-f0-9]{32}", request_id):
        raise ValueError("A stable completion request ID is required.")
    if type(good) is not int or type(failed) is not int or good < 0 or failed < 0:
        raise ValueError("Record non-negative accepted and failed whole-piece quantities.")
    writer_lock()
    batch = db.session.get(ProductionBatch, batch_id)
    if not batch:
        raise ValueError("Unknown production batch.")
    db.session.refresh(batch)
    if batch.status != "planned":
        if batch.receipt_id == request_id:
            previous = db.session.get(Transaction, request_id)
            detail = json.loads(previous.details)
            if (previous.actor != actor or detail.get("good_pieces") != good
                    or detail.get("failed_pieces") != failed
                    or detail.get("runtime") != runtime or detail.get("destination_id") != destination_id
                    or {int(k): tuple(v) for k, v in detail.get("actual_materials", {}).items()} != usage):
                raise ValueError("This completion request ID was already used with different details.")
            return previous
        raise ValueError("This batch was already completed; inspect its receipt instead of receiving it again.")
    item = item_for(batch.component_id)
    recipe = json.loads(batch.planned_recipe)
    if item.kind != "manufactured" or not recipe:
        raise ValueError("The batch component has no active material recipe.")
    if good > MAX_QTY // SCALE or failed > MAX_QTY // SCALE:
        raise ValueError("Accepted or failed output exceeds the supported quantity range.")
    if set(usage) != {r['material_id'] for r in recipe}:
        raise ValueError("Provide actual consumption and source for every recipe material.")
    destination = location_for(destination_id) if good else None
    moves, total = [], 0
    for requirement in recipe:
        material = item_for(requirement['material_id'])
        if material.kind != "material" or not material.active:
            raise ValueError("A recipe material is no longer active.")
        raw, source_id = usage[material.id]
        amount = converted(number(raw, f"Actual {material.name} used"), requirement['unit'], material.unit)
        if not amount:
            continue
        source = location_for(source_id)
        basis = rate(material)
        if basis is None:
            raise ValueError(f"Set the purchase pack quantity and price for {material.name} before completing production.")
        cost = value_at(amount, basis)
        total += cost
        moves.append(_movement(material, source, -amount, "production_consumption", cost))
    if good:
        moves.append(_movement(item, destination, good * SCALE, "production_output", total))
        moves[-1]["batch_id"] = batch.id
    _checked(moves)
    if total > MAX_COST:
        raise ValueError("Actual batch cost exceeds the supported range.")
    details = dict(batch_id=batch.id, batch_code=batch.code, planned_good=batch.planned_good,
                   good_pieces=good, failed_pieces=failed, actual_materials=usage, destination_id=destination_id)
    if runtime is not None:
        details['runtime'] = runtime
    tx = Transaction(id=request_id, kind="production", item_id=item.id, actor=actor,
                     actor_label=(actor_label or actor)[:160], created_at=datetime.now(UTC).replace(tzinfo=None),
                     reason=f"Complete batch {batch.code}", details=json.dumps(details),
                     request_hash=digest(details), cost=total)
    tx.moves = [Movement(**{k: move.get(k) for k in ("item_id", "location_id", "qty", "kind", "unit", "cost", "batch_id")})
                for move in moves]
    db.session.add(tx)
    db.session.flush()
    batch.status, batch.accepted_good, batch.failed_qty, batch.receipt_id = "completed", good, failed, tx.id
    db.session.flush()
    return tx


def remove_from_batch(batch_id, qty, location_id, reason, request_id, *, actor, actor_label=None):
    """Remove specific accepted pieces, changing the batch and overall ledger together."""
    if not re.fullmatch(r"[a-f0-9]{32}", request_id):
        raise ValueError("A stable removal request ID is required.")
    reason = clean(reason, "Removal reason", 400, required=True)
    writer_lock()
    existing = db.session.get(Transaction, request_id)
    if existing:
        detail = json.loads(existing.details)
        if (existing.kind != "use" or existing.actor != actor or detail.get("batch_id") != batch_id
                or detail.get("removed") != number(qty, "Pieces to remove", positive=True)
                or detail.get("location_id") != location_id or existing.reason != reason):
            raise ValueError("This removal request ID belongs to another transaction.")
        return existing
    batch = db.session.get(ProductionBatch, batch_id)
    if not batch or batch.status != "completed":
        raise ValueError("Choose a completed production batch.")
    amount = converted(number(qty, "Pieces to remove", positive=True), "piece", "piece")
    if batch_available(batch_id) < amount:
        raise ValueError("Not enough accepted pieces remain in this batch.")
    item, location = item_for(batch.component_id), location_for(location_id)
    at_location = db.session.scalar(select(func.coalesce(func.sum(Movement.qty), 0)).where(
        Movement.batch_id == batch_id, Movement.location_id == location.id))
    if at_location < amount:
        raise ValueError("Not enough pieces from this batch remain at the selected location.")
    why = clean(reason, "Removal reason", 400, required=True)
    move = _movement(item, location, -amount, "use")
    move["batch_id"] = batch.id
    _checked([move])
    details = dict(batch_id=batch.id, batch_code=batch.code, removed=amount, location_id=location.id)
    tx = Transaction(id=request_id, kind="use", item_id=item.id, actor=actor,
                     actor_label=(actor_label or actor)[:160], created_at=datetime.now(UTC).replace(tzinfo=None),
                     reason=why, details=json.dumps(details), request_hash=digest(details),
                     moves=[Movement(item_id=item.id, location_id=location.id, qty=-amount,
                                     unit=item.unit, kind="use", batch_id=batch.id)])
    db.session.add(tx)
    db.session.flush()
    return tx
