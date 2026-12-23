"""Authenticated, local Production & Operations screens and stock confirmations."""
from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO
import json
import re
from uuid import uuid4

from flask import (Blueprint, Response, abort, current_app, flash, jsonify, redirect, send_file,
                   render_template, request, url_for)
from flask_login import current_user, login_required
from itsdangerous import BadData, URLSafeTimedSerializer
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError, OperationalError
from werkzeug.exceptions import RequestEntityTooLarge

from app import db
from . import attachments, service as stock, manufacturing, production_files, adaptive, library, presets, machine_profiles
from .models import MachineLog, MaterialPreset, BomScenario, CostingSettings, Equipment, Identity, Item, Location, ProductCostingProfile, ProductionBatch, Transaction

inventory = Blueprint("inventory", __name__, url_prefix="/production")
MOVE_NAMES = {"opening":"Opening stock", "receipt":"Purchase receipt", "production_consumption":"Material used",
              "production_output":"Good components made", "transfer":"Location transfer",
              "adjustment":"Count adjustment", "reversal":"Reversal", "use":"Used / removed stock"}
ITEM_TEXT = ("name", "category", "description", "specification", "supplier", "supplier_sku", "supplier_url",
             "filament_type", "filament_colour", "unit", "pack_unit", "yield_qty", "default_location_id")
ITEM_NUMBERS = ("pack_qty", "pack_price", "minimum", "reorder", "sheet_length", "sheet_width", "sheet_thickness",
                "spool_grams")


@inventory.before_request
@login_required
def administrator():
    if not current_user.is_admin:
        abort(403)


@inventory.after_request
def private(response):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


@inventory.errorhandler(RequestEntityTooLarge)
def upload_too_large(error):
    if request.endpoint in ('inventory.edit_item','inventory.preset_editor'):
        return render_template('inventory/upload_error.html'), 413
    return error


@inventory.context_processor
def view_helpers():
    return dict(library=library, mac_link=production_files.mac_link, windows_path=production_files.windows_path, kinds=stock.KINDS, steps=stock.STEPS, units=stock.UNITS, move_names=MOVE_NAMES,
                qty=stock.quantity_text, pounds=stock.money_text, breadcrumbs=location_path,
                unassigned_id=stock.UNASSIGNED_ID)


def location_path(row):
    names = []
    while row is not None:
        # Disambiguate a familiar legacy label without using it as identity.
        name = row.name
        if row.id != stock.UNASSIGNED_ID and name.strip().casefold() == "unassigned":
            name += f" (location · {row.identity.code})"
        names.append(name)
        row = row.parent
    return " / ".join(reversed(names))


def _record(model, record_id):
    return db.get_or_404(model, record_id)


def _page(statement):
    return db.paginate(statement, per_page=40, max_per_page=40, error_out=False)


def _image(upload):
    from .images import optimise
    return optimise(upload)


@inventory.get("/")
def home():
    return render_template("inventory/home.html")


@inventory.route("/costing/settings", methods=["GET", "POST"])
def costing_settings():
    from .profitability import DEFAULTS, decimal
    row = db.session.get(CostingSettings, 1)
    values = {**DEFAULTS, **(json.loads(row.document) if row else {})}
    error = ""
    if request.method == "POST":
        try:
            stock.writer_lock()
            if request.form.get('action') == 'planning':
                if row:
                    db.session.refresh(row)
                if int(request.form.get('version','0')) != (row.version if row else 0):
                    raise ValueError('Settings changed. Reload before saving.')
                saved = json.loads(row.document) if row else {}
                saved['planning'] = adaptive.validate(request.form)
                if row:
                    row.document, row.version = json.dumps(saved), row.version+1
                else:
                    db.session.add(CostingSettings(id=1, document=json.dumps(saved), version=1))
            elif request.form.get('action') == 'channel_pricing':
                from .channels import DEFAULTS as CHANNEL_DEFAULTS, validate
                row = db.session.get(CostingSettings, 1)
                if row: db.session.refresh(row)
                if int(request.form.get('version','0')) != (row.version if row else 0):
                    raise ValueError('Settings changed in another session. Reload before saving.')
                config = json.loads(row.document) if row else {}
                entered = {key:request.form.get('channel_'+key, str(value)) for key,value in CHANNEL_DEFAULTS.items()}
                for key in CHANNEL_DEFAULTS:
                    if key.startswith('vat_') and key != 'vat_percent': entered[key] = request.form.get('channel_'+key) == 'yes'
                config['channel_pricing'] = validate(entered)
                if row: row.document, row.version = json.dumps(config), row.version+1
                else: db.session.add(CostingSettings(id=1,document=json.dumps(config),version=1))
            elif request.form.get("action") == "fee_profile":
                row = db.session.get(CostingSettings, 1)
                if row:
                    db.session.refresh(row)
                config = json.loads(row.document) if row else {}
                profiles = config.get('fee_profiles', [])
                profile_id = request.form.get('profile_id')
                if request.form.get('settings_version') and int(request.form['settings_version']) != (row.version if row else 0):
                    raise ValueError('Fee profiles changed in another session. Reload before saving.')
                existing_profile = next((p for p in profiles if p['id'] == profile_id), None) if profile_id else None
                if profile_id and not existing_profile:
                    raise ValueError('The selected fee profile no longer exists.')
                if not profile_id and len(profiles) >= 30:
                    raise ValueError('At most 30 payment fee profiles are supported.')
                replacement = dict(id=profile_id or uuid4().hex, name=stock.clean(request.form.get('name'), 'Fee profile name', 160, required=True),
                                     percent=str(decimal(request.form.get('percent'), 'Total percentage fees', maximum='99.99')),
                                     fixed=str(decimal(request.form.get('fixed'), 'Fixed transaction charge')),
                                     notes=stock.clean(request.form.get('notes'), 'Notes', 4000))
                if existing_profile is not None:
                    existing_profile.update(replacement)
                else:
                    profiles.append(replacement)
                config['fee_profiles'] = profiles
                if row:
                    row.document, row.version = json.dumps(config), row.version + 1
                else:
                    db.session.add(CostingSettings(id=1, document=json.dumps(config), version=1))
            elif request.form.get("action") == "machine_log":
                machine_profiles.log_service(request.form)
            elif request.form.get("action") == "equipment":
                watts = request.form.get("watts", "").strip()
                source = request.form.get("source", "estimated")
                if source not in {"estimated", "specification", "measured"}:
                    raise ValueError("Choose a supported measurement status.")
                selected = _record(Equipment, int(request.form['equipment_id'])) if request.form.get('equipment_id') else Equipment(version=0)
                if request.form.get('equipment_id'):
                    db.session.refresh(selected)
                    if selected.version != int(request.form.get('equipment_version', '0')):
                        raise ValueError('Equipment changed in another session. Reload before saving.')
                selected.name = stock.clean(request.form.get("name"), "Equipment name", 160, required=True)
                selected.category = stock.clean(request.form.get('category'), 'Equipment type / category', 100)
                selected.make_model = stock.clean(request.form.get('make_model'), 'Make / model', 160)
                selected.profile = stock.clean(request.form.get("profile"), "Operating profile", 160)
                selected.watts = str(decimal(watts, "Average watts")) if watts else None
                selected.source, selected.notes = source, stock.clean(request.form.get("notes"), "Notes", 4000)
                selected.active = request.form.get('archived') != 'yes'
                machine_profiles.configure(selected, request.form)
                selected.version += 1
                db.session.add(selected)
            else:
                row = db.session.get(CostingSettings, 1)
                if row:
                    db.session.refresh(row)
                version = int(request.form.get("version", "0"))
                if version != (row.version if row else 0):
                    raise ValueError("Settings changed in another session. Reload before saving.")
                saved = json.loads(row.document) if row else {}
                for key in DEFAULTS:
                    if key == 'print_waste_rate' and key not in request.form:
                        continue  # Older clients must not overwrite the new optional default.
                    value = request.form.get(key, "").strip()
                    saved[key] = None if not value and key in {"tariff", "labour_rate"} else str(decimal(value, key,
                        maximum="99.99" if key == "fee_percent" else "100" if key == "print_waste_rate" else "1000000000"))
                if row:
                    row.document, row.version = json.dumps(saved), row.version + 1
                else:
                    db.session.add(CostingSettings(id=1, document=json.dumps(saved), version=1))
            db.session.commit()
            flash("Production & Costing settings saved. Stock and historical costs are unchanged.", "success")
            return redirect(url_for("inventory.costing_settings"), code=303)
        except (ValueError, IntegrityError, OperationalError) as exc:
            db.session.rollback()
            error = str(exc) if isinstance(exc, ValueError) else "Settings could not be saved; reload and retry."
    from .channels import settings as channel_settings
    return render_template("inventory/costing_settings.html", values=values, planning=adaptive.DEFAULTS | values.get("planning", {}), channels=channel_settings(values), version=row.version if row else 0,
                           equipment=Equipment.query.order_by(Equipment.name).all(), error=error,
                           machine_logs=MachineLog.query.order_by(MachineLog.id.desc()).all(),
                           selected_equipment=db.session.get(Equipment, request.args.get('equipment', type=int)) if request.args.get('equipment') else None), 400 if error else 200


@inventory.route("/bom", methods=["GET", "POST"], defaults={"scenario_id": None})
@inventory.route("/bom/<int:scenario_id>", methods=["GET", "POST"])
@inventory.route("/product/<int:product_id>/bom", methods=["GET", "POST"], defaults={"scenario_id": None})
def bom_planner(scenario_id, product_id=None):
    from .profitability import estimate
    from .product_bom import product_costs
    from app.models import Product
    scenario = _record(BomScenario, scenario_id) if scenario_id else None
    product_id = scenario.product_id if scenario and scenario.product_id else product_id
    product = _record(Product, product_id) if product_id else None
    try:
        costs = product_costs(product) if product else {}
    except (ValueError, OSError):
        costs = {}
    sku = scenario.variant_sku if scenario and scenario.variant_sku else request.args.get('sku', product.sku if product else '')
    projection = costs.get(sku) if product else None
    product_lines = [dict(item_id=line['item_id'], quantity=line['quantity'], unit=line['unit'])
                     for line in (projection or {}).get('rows', []) if not line['excluded']]
    document = json.loads(scenario.document) if scenario else dict(lines=[], equipment=[])
    if document.get('kind') == 'bundle':
        if request.method == 'POST':
            abort(410, 'The duplicate bundle editor is retired. Saved data is retained unchanged.')
        return render_template('inventory/retired_bundle.html', scenario=scenario, document=document)
    if product and not scenario:
        profile = db.session.get(ProductCostingProfile, (product.id, sku))
        if profile:
            document = json.loads(profile.document)
        else:
            from app.sale_pricing import catalogue as local_prices
            prices = local_prices(product)
            selected_price = next((v['price'] for v in prices['variants'] if v['sku'] == sku), None)
            document['selling_price'] = str(selected_price or product.regular_price or '0')
    name, error, result = scenario.name if scenario else "", "", None
    if product:
        document['lines'] = product_lines
        name = name or f'{product.title} · {sku}'
    if request.method == "POST":
        try:
            name = stock.clean(request.form.get("name"), "Scenario name", 160, required=True)
            columns = [request.form.getlist(key) for key in ("item_id", "quantity", "unit")]
            if len({len(c) for c in columns}) != 1:
                raise ValueError("Send complete BOM lines.")
            equipment_columns = [request.form.getlist(key) for key in ("equipment_id", "minutes")]
            if len({len(c) for c in equipment_columns}) != 1:
                raise ValueError("Send complete equipment usage lines.")
            document = dict(lines=[dict(item_id=int(i), quantity=q, unit=u) for i, q, u in zip(*columns) if i],
                            equipment=[dict(equipment_id=int(i), minutes=m) for i, m in zip(*equipment_columns) if i],
                            **{key: request.form.get(key) or "0" for key in ("labour_minutes", "other")},
                            selling_price=request.form.get('selling_price',''),
                            price_rounding=request.form.get('price_rounding',''))
            if request.form.get('etsy_price','').strip(): document['etsy_price'] = request.form['etsy_price'].strip()
            print_flags = request.form.getlist('print_material')
            if print_flags:
                if len(print_flags) != len(columns[0]):
                    raise ValueError('Send one print-material selection per inventory line.')
                for line, flag in zip(document['lines'], [flag for identity,flag in zip(columns[0],print_flags) if identity]):
                    line['print_material'] = flag
            manual = [request.form.getlist(k) for k in ('manual_name','manual_quantity','manual_unit','manual_cost')]
            if len({len(c) for c in manual}) != 1:
                raise ValueError('Send complete hypothetical material rows.')
            extras = {key: request.form.getlist('manual_' + key) for key in
                      ('cost_mode','purchase_cost','purchase_quantity','purchase_unit','conversion_factor','print_material')}
            if any(column and len(column) != len(manual[0]) for column in extras.values()):
                raise ValueError('Send complete hypothetical purchase details for each material row.')
            for index, (n,q,u,c) in enumerate(zip(*manual)):
                if n.strip():
                    line = dict(source='manual',name=n,quantity=q,unit=u,unit_cost=c)
                    line.update({key: column[index] for key,column in extras.items() if column})
                    document['lines'].append(line)
            pack_fields = ('name','quantity','unit','cost','cost_mode','purchase_cost','purchase_quantity','purchase_unit','conversion_factor','item_id')
            packs = {key: request.form.getlist('pack_' + key) for key in pack_fields}
            if any(packs.values()) and len({len(column) for column in packs.values()}) != 1:
                raise ValueError('Send complete packaging rows.')
            for index in range(len(packs['name'])):
                entry = {key: values[index] for key,values in packs.items()}
                if entry['item_id']:
                    selected = db.session.get(Item, int(entry['item_id']))
                    if not selected or selected.kind != 'purchased':
                        raise ValueError('Select a purchased packaging component.')
                    document['lines'].append(dict(item_id=selected.id, quantity=entry['quantity'], unit=entry['unit'], purpose='packaging'))
                elif entry['name'].strip():
                    entry['unit_cost'] = entry.pop('cost')
                    entry.pop('item_id')
                    document['lines'].append(dict(entry, source='manual', purpose='packaging'))
            if request.form.get('component_timing'):
                document['component_timing'] = request.form['component_timing']
            for index, usage in enumerate(document['equipment']):
                for field in ('ink_rate','timing_mode','usable_units','allocation','share_percent'):
                    entered = request.form.getlist(field)
                    if entered:
                        if len(entered) != len(equipment_columns[0]):
                            raise ValueError('Send one allocation configuration per selected equipment line.')
                        selected_index = [i for i,value in enumerate(equipment_columns[0]) if value][index]
                        usage[field] = entered[selected_index]
            for key in ("buffer", "markup", "labour_rate", "fee_profile", "print_waste_rate"):
                if request.form.get(key, "").strip():
                    document[key] = request.form[key].strip()
            if product:
                document['lines'] = product_lines
            settings = db.session.get(CostingSettings, 1)
            config = json.loads(settings.document) if settings else {}
            result = estimate(document, config, direct_materials=not bool(product))
            if product and (not projection or projection.get('state') != 'complete'):
                raise ValueError('The existing product BOM must be configured and complete before saving finished-product profitability.')
            if request.form.get("action") in {"save", "duplicate"}:
                if not product:
                    document['_snapshot'] = dict(result=result, settings=config,
                        equipment=[dict(id=e.id,name=e.name,profile=e.profile,watts=e.watts,source=e.source)
                                   for e in Equipment.query.filter(Equipment.id.in_([u['equipment_id'] for u in document['equipment']])).all()])
                stock.writer_lock()
                if scenario and request.form.get("action") != "duplicate":
                    db.session.refresh(scenario)
                    if int(request.form.get("version", "0")) != scenario.version:
                        raise ValueError("This scenario changed in another session. Reload before saving.")
                    scenario.name, scenario.document, scenario.version = name, json.dumps(document), scenario.version + 1
                else:
                    scenario = BomScenario(name=name, document=json.dumps(document), version=1,
                                           product_id=product_id, variant_sku=sku if product else None)
                    db.session.add(scenario)
                if product and request.form.get('action') == 'save':
                    profile = db.session.get(ProductCostingProfile, (product.id, sku))
                    assumptions = {k: v for k, v in document.items() if k != 'lines'}
                    if profile:
                        profile.document = json.dumps(assumptions)
                    else:
                        db.session.add(ProductCostingProfile(product_id=product.id, sku=sku, document=json.dumps(assumptions)))
                db.session.commit()
                flash("Local BOM scenario saved. No stock, catalogue product or Shopify price changed.", "success")
                return redirect(url_for("inventory.bom_planner", scenario_id=scenario.id), code=303)
        except (ValueError, KeyError, IntegrityError, OperationalError) as exc:
            db.session.rollback()
            error = str(exc) if isinstance(exc, ValueError) else "Could not calculate or save this scenario. Check all inputs."
    elif scenario:
        settings = db.session.get(CostingSettings, 1)
        config = json.loads(settings.document) if settings else {}
        if not product and document.get('_snapshot'):
            result = document['_snapshot']['result']
        else:
            result = estimate(document, config, direct_materials=not bool(product))
            if not product:
                result['historical_context_missing'] = True
    loader_products, loader_variants, loader_selected, source_note = [], {}, None, ''
    loader_search = request.args.get('product_search','').strip()[:120]
    if not product and not scenario and request.method == 'GET':
        if loader_search:
            loader_products = Product.query.filter(Product.catalogue_status=='active',or_(Product.title.icontains(loader_search,autoescape=True),Product.sku.icontains(loader_search,autoescape=True))).order_by(Product.title).limit(20).all()
        selected_id = request.args.get('select_product',type=int) or request.args.get('load_product',type=int)
        if selected_id:
            loader_selected = _record(Product, selected_id)
            try:
                if loader_selected.catalogue_status != 'active': raise ValueError('Choose an active catalogue product.')
                loader_variants = product_costs(loader_selected)
                if not loader_variants: raise ValueError('This product has no configured BOM to copy.')
                if request.args.get('load_product'):
                    from .what_if import load
                    document = load(loader_selected, request.args.get('load_sku',''))
                    name = f'What-if · {loader_selected.title} · {request.args.get("load_sku", "")}'[:160]
                    source_note = f'Independent copy of {loader_selected.title} · {request.args.get("load_sku", "")}. Changes here do not update the source product or its collection.'
                    settings = db.session.get(CostingSettings, 1)
                    result = estimate(document, json.loads(settings.document) if settings else {}, direct_materials=True)
            except (ValueError, OSError) as exc: error = str(exc)
    from .profitability import DEFAULTS
    settings = db.session.get(CostingSettings, 1)
    defaults = {**DEFAULTS, **(json.loads(settings.document) if settings else {})}
    return render_template("inventory/bom_planner.html", scenario=scenario, name=name, document=document, defaults=defaults,
                           result=result, error=error, items=_item_choices(include_archived=True), equipment=Equipment.query.order_by(Equipment.name).all(),
                           product=product, sku=sku, costs=costs, loader_search=loader_search,
                           loader_products=loader_products,loader_variants=loader_variants,loader_selected=loader_selected,source_note=source_note,
                           fee_profiles=json.loads(db.session.get(CostingSettings, 1).document).get('fee_profiles', []) if db.session.get(CostingSettings, 1) else [],
                           scenarios=[s for s in BomScenario.query.order_by(BomScenario.name).limit(100).all()
                                      if json.loads(s.document).get('kind') != 'bundle' and not json.loads(s.document).get('_archived')]), 400 if error else 200


@inventory.post('/bom/<int:scenario_id>/archive')
def archive_bom_scenario(scenario_id):
    stock.writer_lock()
    scenario = _record(BomScenario, scenario_id)
    document = json.loads(scenario.document)
    if scenario.product_id or document.get('kind') == 'bundle' or request.form.get('confirmed') != 'yes':
        abort(400)
    if request.form.get('version') != str(scenario.version):
        abort(409, 'Scenario changed; reload before deleting from the list.')
    document['_archived'] = True
    scenario.document, scenario.version = json.dumps(document), scenario.version + 1
    db.session.commit()
    flash('Scenario removed from saved list; historical data retained.', 'success')
    return redirect(url_for('inventory.bom_planner'), code=303)


@inventory.post('/bom/process-preview')
def process_preview():
    from .profitability import process_cost, decimal, material_money
    request.max_content_length = 16384
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error='Send production process fields as an object.'), 400
    try:
        hours = decimal(body.get('runtime_hours'), 'Hours')
        minutes = decimal(body.get('runtime_minutes'), 'Minutes')
        if hours != hours.to_integral_value() or minutes >= 60:
            raise ValueError('Enter whole non-negative hours and minutes from 0 to less than 60.')
        line = {**body, 'minutes': str(hours * 60 + minutes)}
        settings = db.session.get(CostingSettings, 1)
        result = process_cost(line, json.loads(settings.document) if settings else {})
        return jsonify(ink=material_money(result["ink"]), minutes=line['minutes'], total_minutes=str(result['total_minutes']),
                       attributable_minutes=str(result['attributable_minutes']),
                       electricity=material_money(result['electricity']),
                       missing=result['missing'], provisional=result['provisional'])
    except (ValueError, KeyError) as exc:
        return jsonify(error=str(exc)), 400


@inventory.post('/bom/hypothetical-preview')
def hypothetical_preview():
    from .profitability import hypothetical_cost, material_money
    request.max_content_length = 16384
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error='Send hypothetical material fields as an object.'), 400
    try:
        if body.get('item_id'):
            from .profitability import estimate
            selected = db.session.get(Item, int(body['item_id']))
            if not selected or (body.get('purpose') != 'material' and selected.kind != 'purchased'):
                raise ValueError('Select a purchased packaging component.')
            result = estimate(dict(lines=[dict(item_id=selected.id, run_key=body.get('run_key'), quantity=body.get('quantity'), unit=body.get('unit'), purpose='packaging' if body.get('purpose') != 'material' else 'material')]),
                              direct_materials=True, selling_fees=False)
            amount = result['lines'][0]['cost'] if result['lines'] else None
            return jsonify(normalized_unit=body.get('unit'), normalized_unit_cost=None, amount=amount, display_amount=amount, inventory=True)
        result = hypothetical_cost(body)
        return jsonify(normalized_unit=result['normalized_unit'],
                       normalized_unit_cost=None if result['normalized_cost'] is None else format(result['normalized_cost'], 'f'),
                       amount=None if result['amount'] is None else format(result['amount'], 'f'),
                       display_amount=material_money(result['amount']))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400


@inventory.route('/bundles', methods=['GET', 'POST'])
def bundle_planner():
    if request.method == 'POST':
        abort(410, 'The duplicate bundle editor is retired. No data was changed.')
    return redirect(url_for('promotions.index'), code=302)


@inventory.post('/files/run-preview')
def sliced_run_preview():
    request.max_content_length = 16384
    try:
        return jsonify(machine_profiles.preview(request.get_json(silent=True)))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400


@inventory.get('/files')
def production_browser():
    try:
        if 'items' in request.args:
            ids = request.args['items'].split(',')
            if len(ids)>500 or not all(i.isdecimal() and len(i)<=13 for i in ids):
                raise ValueError('Invalid component list.')
            files = []
            for item in Item.query.filter(Item.id.in_(list(map(int,ids)))).order_by(Item.name):
                for run in manufacturing.run_labels(item):
                    for path in (run.get('reference'),run.get('sliced')):
                        if path:
                            label = f"{item.name} · {run['pieces']} × {run['label']}"
                            if run.get('plate'):
                                label += ' · Plate ' + str(run['plate'])
                            files.append(dict(label=label,path=path,link=production_files.mac_link(path)))
            return jsonify(files=files)
        if 'project' in request.args:
            return jsonify(production_files.project_details(request.args['project']))
        if 'file' in request.args:
            from .filament_matching import suggestions
            path = request.args['file']
            revision = production_files.slice_revision(path)
            if 'verify' in request.args:
                return jsonify(unchanged=revision == request.args['verify'])
            plates = production_files.plates(path)
            if revision != production_files.slice_revision(path):
                raise ValueError('File changed during review. Read it again.')
            inventory = suggestions(plates)
            return jsonify(plates=plates, filaments=inventory, revision=revision,
                           choices=[dict(id=str(i.id), name=i.name, unit=i.unit)
                                    for i in Item.query.with_entities(Item.id, Item.name, Item.unit)
                                    .filter_by(kind='material', active=True).order_by(Item.name, Item.id)
                                    if str(i.id) in inventory])
        return jsonify(entries=production_files.listing(request.args.get('folder','')))
    except ValueError as exc:
        return jsonify(error=str(exc)[:240]), 400
    except OSError:
        return jsonify(error='Production folder unavailable. Check the read-only mount and permissions.'), 400


@inventory.route('/adaptive', methods=['GET','POST'])
def adaptive_stock():
    from flask import session
    from flask_wtf import FlaskForm
    dismissed = session.get('dismissed_production', [])
    if request.method == 'POST':
        if not FlaskForm().validate_on_submit():
            abort(400)
        try:
            if request.form.get('action') == 'restore':
                session.pop('dismissed_production', None)
                return redirect(url_for('inventory.adaptive_stock'), code=303)
            stock.writer_lock()
            signature = request.form.get('signature')
            row = next((r for r in adaptive.report()['rows'] if r['signature']==signature and r['plan']), None)
            if not row or signature in dismissed:
                raise ValueError('Demand, stock or production details changed. Review the updated recommendation.')
            if request.form.get('action') == 'dismiss':
                session['dismissed_production'] = (dismissed + [signature])[-20:]
                db.session.rollback()
            else:
                if request.form.get('confirmed') != 'yes':
                    raise ValueError('Review and confirm the production run.')
                plan = row['plan']
                batches = stock.reserve_batches(row['item'].id, plan['count'], request.form.get('request_id',''),
                                                configuration=plan['run']['key'])
                db.session.commit()
                flash('Batch labels created. Stock is unchanged.', 'success')
                return redirect(url_for('inventory.batch_detail',batch_id=batches[0].id),code=303)
        except (ValueError, IntegrityError, OperationalError) as exc:
            db.session.rollback()
            flash(str(exc) if isinstance(exc, ValueError) else 'Planning conflict. Reload and review.', 'warning')
        return redirect(url_for('inventory.adaptive_stock'),code=303)
    return render_template('inventory/adaptive.html', **adaptive.report(), dismissed=dismissed, nonce=lambda:uuid4().hex)


@inventory.get("/batches/preview")
def batch_preview():
    try:
        item = stock.item_for(request.args.get('item_id'))
        plan = manufacturing.preview(item, request.args.get('configuration'), int(request.args.get('count', '')))
        return render_template('inventory/_run_preview.html', **plan)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400


@inventory.route("/batches/create", methods=["GET", "POST"])
def create_batches():
    """Reserve batch barcodes only; no receipt or material consumption."""
    error = ""
    if request.method == "POST":
        try:
            count = int(request.form.get("count", ""))
            expected = request.form.get("planned_good", "").strip()
            planned_good = int(expected) if expected else None
            if not request.form.get('configuration'):
                stock.writer_lock()
                if (stock.item_for(request.form.get("item_id")).manufacturing or {}).get('runs'):
                    raise ValueError('Choose a saved production configuration.')
            rows = stock.reserve_batches(request.form.get("item_id"), count,
                                         request.form.get("request_id", ""), planned_good=planned_good, configuration=request.form.get("configuration") or None)
            db.session.commit()
            flash(f"{len(rows)} batch labels reserved. No stock has changed.", "success")
            return redirect(url_for("inventory.batch_detail", batch_id=rows[0].id), code=303)
        except (ValueError, TypeError, IntegrityError, OperationalError) as exc:
            db.session.rollback()
            error = str(exc) if isinstance(exc, (ValueError, TypeError)) else "Batch identities could not be reserved. Inspect existing batches before retrying."
    choices = _item_choices("manufactured")
    return render_template("inventory/create_batches.html", choices=choices, error=error, run_rows={i.id:list(manufacturing.available_runs(i)) for i in choices},
                           recommendations={item.id: stock.production_recommendation(item) for item in choices},
                           values=request.form if request.method=="POST" else request.args, nonce=request.form.get("request_id") or uuid4().hex), 400 if error else 200


@inventory.get("/batch/<int:batch_id>")
def batch_detail(batch_id):
    row = _record(ProductionBatch, batch_id)
    siblings = db.session.scalars(select(ProductionBatch).where(
        ProductionBatch.allocation_id == row.allocation_id).order_by(ProductionBatch.allocation_ordinal)).all()
    return render_template("inventory/batch.html", row=row, siblings=siblings, review=manufacturing.batch_review(row),
                           available=stock.batch_available(row.id), total=stock.balance(row.component_id))


@inventory.route("/batch/<int:batch_id>/<action>", methods=["GET", "POST"])
def batch_operation(batch_id, action):
    from types import SimpleNamespace
    if action not in {"complete", "remove"}:
        abort(404)
    row = _record(ProductionBatch, batch_id)
    recipe = [SimpleNamespace(material_id=r['material_id'], material=db.session.get(Item, r['material_id']),
                              qty=stock.number(r['quantity'], 'Planned material'), unit=r['unit'])
              for r in json.loads(row.planned_recipe)]
    error, approval = "", None
    values = request.form.to_dict() if request.method == "POST" else {
        "good": str(row.planned_good), "failed": "0",
        "runtime": (row.run_snapshot or {}).get("duration", ""),
        "location": str(row.component.default_location_id or ''),
        **{f"actual_{r.material_id}": stock.quantity_text(r.qty) for r in recipe}}
    nonce = values.get("request_id") or uuid4().hex
    if request.method == "POST":
        try:
            if values.get("approval"):
                signed = _signer().loads(values["approval"], max_age=1200)
                if (signed.get("owner"), signed.get("batch_id"), signed.get("action")) != (current_user.get_id(), batch_id, action):
                    raise BadData("Wrong batch or operator")
                data = signed["data"]
                if action == "complete":
                    usage = {int(k): tuple(v) for k, v in data["usage"].items()}
                    tx = stock.complete_batch(batch_id, data["good"], data["failed"], usage,
                                              data["location"], signed["request_id"], actor=current_user.get_id(),
                                              actor_label=current_user.username, runtime=data.get("runtime"))
                else:
                    tx = stock.remove_from_batch(batch_id, data["quantity"], data["location"], data["reason"],
                                                 signed["request_id"], actor=current_user.get_id(), actor_label=current_user.username)
                db.session.commit()
                flash("Batch stock transaction recorded. Inspect the retained receipt below.", "success")
                return redirect(url_for("inventory.transaction", transaction_id=tx.id), code=303)
            if not re.fullmatch(r"[a-f0-9]{32}", nonce):
                raise ValueError("Open a fresh batch form before reviewing.")
            data = {"location": int(values["location"]) if values.get("location") else None}
            if action == "complete":
                if values.get('runtime'):
                    data['runtime'] = stock.quantity_text(stock.number(values['runtime'], 'Actual minutes'))
                data.update(good=int(values.get("good", "")), failed=int(values.get("failed", "")),
                            usage={r.material_id: (values.get(f"actual_{r.material_id}", ""),
                                                  int(values[f"source_{r.material_id}"])) for r in recipe})
            else:
                data.update(quantity=values.get("quantity", ""), reason=values.get("reason", ""))
            approval = _signer().dumps(dict(owner=current_user.get_id(), batch_id=batch_id, action=action,
                                            data=data, request_id=nonce))
        except (ValueError, KeyError, BadData, IntegrityError, OperationalError) as exc:
            db.session.rollback()
            error = str(exc) if isinstance(exc, ValueError) else "Could not record the batch operation. Inspect its receipt before retrying."
    return render_template("inventory/batch_operation.html", row=row, action=action, values=values,
                           nonce=nonce, approval=approval, error=error, locations=_location_choices(),
                           recipe=recipe, available=stock.batch_available(row.id)), 400 if error else 200


@inventory.get("/batch/<int:batch_id>/label")
def batch_label(batch_id):
    return render_template("inventory/batch_label.html", row=_record(ProductionBatch, batch_id))


@inventory.get("/batch/<int:batch_id>/barcode.svg")
def batch_barcode(batch_id):
    from barcode import Code128
    from barcode.writer import SVGWriter
    output = BytesIO()
    Code128(_record(ProductionBatch, batch_id).code, writer=SVGWriter()).write(output, {"write_text": False})
    return Response(output.getvalue(), mimetype="image/svg+xml")


@inventory.get("/items/<group>")
def items(group):
    if group not in {"materials", "components", "catalogue"}:
        abort(404)
    statement = select(Item).join(Identity, Identity.id == Item.id)
    if group != 'catalogue':
        statement = statement.where(Item.kind == "material" if group == "materials" else Item.kind.in_(("purchased", "manufactured")))
    search = request.args.get("q", "").strip()[:120]
    state = request.args.get("state", "active")
    kind = request.args.get("kind", "")
    if search:
        statement = _search_inventory(statement, search)
    if state in {"active", "archived"}:
        statement = statement.where(Item.active.is_(state == "active"))
    if group in {"components", "catalogue"} and kind in {"purchased", "manufactured", "material"}:
        statement = statement.where(Item.kind == kind)
    if group == 'components' and request.args.get('runs') in ('yes', 'no'):
        from .models import Manufacturing
        configured = Item.configuration.has(Manufacturing.manufacturing['method'].as_string().isnot(None))
        statement = statement.where(Item.kind=='manufactured', configured if request.args['runs']=='yes' else ~configured)
    page = _page(statement.order_by(Item.name, Item.id))
    totals = stock.page_balances(row.id for row in page.items)
    if totals and group != 'catalogue':
        # Cards need only a presence indicator. The image route serves the bytes.
        from types import SimpleNamespace
        pictured = set(db.session.scalars(select(Item.id).where(
            Item.id.in_(list(totals)), Item.image.is_not(None))))
        page.items = [SimpleNamespace(
            id=row.id, name=row.name, identity=row.identity, kind=row.kind,
            category=row.category, active=row.active, minimum=row.minimum,
            tracks_minimum=row.tracks_minimum, manufacturing=row.manufacturing,
            needs_recreating=row.needs_recreating, unit=row.unit,
            image=True if row.id in pictured else None,
        ) for row in page.items]
    return render_template("inventory/items.html", group=group, page=page, search=search, state=state, kind=kind,
                           balances=totals)


@inventory.get('/catalogue')
def catalogue():
    return items('catalogue')


def _deliveries(row, receipt=None):
    from app.order_work import expected_deliveries
    return expected_deliveries(row.id, receipt) if row and row.active and row.kind in ('material', 'purchased') else []


@inventory.get("/item/<int:record_id>")
def item(record_id):
    row = _record(Item, record_id)
    estimate = stock.recipe_estimate(row) if row.kind == "manufactured" else stock.rate(row)
    recipe_breakdown = None
    if row.kind == 'manufactured':
        from .profitability import component_breakdown
        from .catalogue_bom import settings
        recipe_breakdown = component_breakdown(row, settings())
    return render_template("inventory/item.html", row=row, deliveries=_deliveries(row), balances=stock.item_balances(row.id), certificates=attachments.entries(row),
                           total=stock.balance(row.id), has_image=row.image is not None, recipe_breakdown=recipe_breakdown, runs=list(manufacturing.comparisons(row)),
                           estimate=None if estimate is None else int((estimate * stock.SCALE).to_integral_value(rounding=ROUND_HALF_UP)))


@inventory.route('/components/new-group', methods=['GET', 'POST'])
def component_group():
    from .component_group import save_group
    from .images import HEIF_SUPPORTED
    values, parts, error = dict(active='yes', yield_qty='1'), [], ''
    if request.method == 'POST':
        values = request.form.to_dict()
        try:
            raw = request.form.get('components', '[]')
            if len(raw.encode()) > 262144:
                raise ValueError('Component group is too large; use at most 30 components.')
            parts = json.loads(raw)
            if not isinstance(parts, list):
                parts = []
                raise ValueError('Send a list of component details.')
            image = _image(request.files.get('image'))
            stock.writer_lock()
            created = save_group(values, parts, image=image)
            db.session.commit()
            flash(f'{len(created)} separate manufactured components created. No stock was added.', 'success')
            return redirect(url_for('inventory.items', group='components', q=values['group_name']), code=303)
        except (ValueError, IntegrityError, OperationalError, OSError) as exc:
            db.session.rollback()
            error = str(exc) if isinstance(exc, ValueError) else 'The group could not be saved. No components were created. Check the barcodes and storage, then retry.'
    return render_template('inventory/component_group.html', values=values, parts=parts, machines=manufacturing.equipment_choices(),
        error=error, materials=_item_choices('material'), locations=_location_choices(),
        heif_supported=HEIF_SUPPORTED), 400 if error else 200


@inventory.route("/item/new/<kind>", methods=["GET", "POST"], defaults={"record_id": None})
@inventory.route("/item/<int:record_id>/edit", methods=["GET", "POST"], defaults={"kind": None})
def edit_item(record_id, kind):
    row = _record(Item, record_id) if record_id is not None else None
    kind = row.kind if row else kind
    if kind not in stock.KINDS:
        abort(404)
    if row and row.needs_recreating:
        if request.method == 'POST':
            abort(400, 'This legacy recipe is read-only. Create a replacement from Components.')
        return redirect(url_for('inventory.edit_item', kind='manufactured', replace=row.id))
    source = None
    if kind == 'manufactured' and not row and 'replace' in request.args:
        source = _record(Item, request.args.get('replace', type=int) or 0)
        if not source.needs_recreating:
            abort(400, 'Choose an original recipe to replace.')
    error, error_status = "", 400
    if request.method == "POST":
        values = request.form.to_dict()
        columns = [request.form.getlist(key) for key in ("material_id", "material_qty", "material_unit")]
        if len({len(column) for column in columns}) != 1 or len(columns[0]) > 30:
            abort(400, "Send complete recipe lines with at most 30 source materials.")
        packed = list(zip(*columns))
        if values.get("action") == "add-line" and kind == "manufactured":
            if len(packed) < 30:
                packed.append(("", "", ""))
        else:
            try:
                image = _image(request.files.get("image"))
                stock.writer_lock()
                if row:
                    db.session.refresh(row)
                if source:
                    db.session.refresh(source)
                    if str(source.version) != values.get('source_version'):
                        raise ValueError('The original recipe changed. Reload the replacement before saving.')
                    if not image and values.get('copy_image') == 'yes':
                        image = source.image
                if kind == 'manufactured' and 'manufacturing_form' in values and not values.get('method', '').strip():
                    raise ValueError('Select a production method for the pricing run.')
                if source and not values.get('manufacturing_form'):
                    raise ValueError('Use the production configuration form to create a replacement.')
                old_code = row.identity.code if row else None
                if old_code and 'code' in values and stock.identifier(values['code']) != old_code:
                    from .item_maintenance import audit
                    audit('barcode_correction', row, current_user, before=old_code, after=stock.identifier(values['code']))
                    db.session.flush()  # The database correction fence requires this audit in the same transaction.
                saved = stock.save_item(kind, values, row=row, requirements=[line for line in packed if line[0] or line[1]],
                                        image=image, remove_image=values.get("remove_image") == "yes")
                attachments.save(saved, request.files, request.form)
                db.session.commit()
                if source:
                    flash(f'Replacement saved with barcode {saved.identity.code}. Update the affected BOMs before retiring {source.identity.code}. Stock and history remain on the original.', 'success')
                else:
                    flash("Inventory item saved. Stock is unchanged.", "success")
                return redirect(url_for("inventory.item", record_id=saved.id), code=303)
            except ValueError as exc:
                db.session.rollback()
                error = str(exc)
            except (IntegrityError, OperationalError, OSError):
                db.session.rollback()
                error = 'The item or image could not be stored. The previous saved record and image are unchanged. Check persistent appdata space and permissions, then retry.'
                error_status = 503
    elif row:
        values = {key: getattr(row, key) if getattr(row, key) is not None else "" for key in ITEM_TEXT}
        values.update({key: stock.quantity_text(getattr(row, key)) for key in ITEM_NUMBERS})
        values.update({'profile_' + key: val for key, val in (row.profile or {}).items()})
        values.update(version=row.version, active="yes" if row.active else "", code=row.identity.code)
        packed = [(str(r.material_id), stock.quantity_text(r.qty), r.unit) for r in row.materials]
    else:
        values, packed = {"active":"yes", "unit":"piece" if kind != "material" else "g"}, []
        if source:
            values.update({k:getattr(source,k) or '' for k in ('category','specification','description','default_location_id')})
            values.update(name=source.name, source_version=source.version, copy_image='yes')
            packed = [(str(r.material_id), '', r.unit) for r in source.materials]
    raw_materials = _item_choices("material", include_archived=bool(row and not row.active)) if kind == "manufactured" else ()
    recipe_originals = {str(r.material_id): {'material': str(r.material_id), 'piece': stock.recipe_piece_text(r.qty, row.yield_qty),
        'total': stock.quantity_text(r.qty), 'unit': r.unit, 'good': row.yield_qty}
        for r in row.materials} if row and kind == 'manufactured' else {}
    duplicate = None
    if kind == 'material' and not row and 'duplicate' in request.args:
        duplicate = _record(Item, request.args.get('duplicate', type=int) or 0)
        if duplicate.kind != 'material' or not duplicate.active:
            abort(404)
        if request.method == 'GET':
            if duplicate.profile:
                values.update(presets.extract(duplicate, duplicate.profile['type']))
            else:
                for key in ('unit','category','supplier','filament_type','pack_unit'):
                    values[key] = getattr(duplicate, key) or ''
                for key in presets.NUMBERS:
                    values[key] = stock.quantity_text(getattr(duplicate, key))
    from .images import HEIF_SUPPORTED
    return render_template("inventory/edit_item.html", duplicate=duplicate, certificates=attachments.entries(row),
                           material_presets=presets.available() if kind == 'material' else (), row=row, options=library.choices(),
                           types=library.profile_types(kind), source=source, kind=kind, values=values, error=error, heif_supported=HEIF_SUPPORTED,
                           recipe_descriptions={str(i.id): library.recipe_description(i) for i in raw_materials},
                           machines=manufacturing.equipment_choices() if kind=='manufactured' else [], materials=raw_materials, requirements=packed or [("", "", "")], recipe_originals=recipe_originals,
                           locations=_location_choices(),
                           has_image=row is not None and row.image is not None), error_status if error else 200


@inventory.post('/item/<int:record_id>/legacy-status')
def legacy_status(record_id):
    from app.order_work_models import WorkRequirement, OrderWorkLine
    from .item_maintenance import audit
    stock.writer_lock()
    row = _record(Item, record_id)
    if not row.needs_recreating:
        abort(400)
    try:
        stock._check_version(row, request.form)
        if request.form.get('confirmed') != 'yes':
            raise ValueError('Review the affected BOMs and confirm the change.')
        if row.active and (stock.balance(row.id) or ProductionBatch.query.filter_by(
                component_id=row.id, status='planned').first()):
            raise ValueError('Clear stock and planned batches before archiving this component.')
        if row.active and WorkRequirement.query.join(OrderWorkLine).filter(
                WorkRequirement.item_id == row.id, WorkRequirement.active.is_(True),
                OrderWorkLine.state.notin_(['cancelled', 'dispatched'])).first():
            raise ValueError('Review active order requirements before archiving this component.')
        row.active = not row.active
        row.version += 1
        audit('restore' if row.active else 'archive', row, current_user)
        db.session.commit()
    except (ValueError, IntegrityError, OperationalError) as exc:
        db.session.rollback()
        flash(str(exc) if isinstance(exc, ValueError) else 'Could not change archive status.', 'error')
    return redirect(url_for('inventory.item', record_id=record_id), code=303)


@inventory.post('/item/<int:record_id>/delete')
def delete_item(record_id):
    from .item_maintenance import delete_unused, audit
    row = _record(Item, record_id)
    group = 'materials' if row.kind == 'material' else 'components'
    try:
        stock.writer_lock()
        db.session.refresh(row)
        audit('delete_unused', row, current_user, before=row.identity.code)
        delete_unused(row, request.form)
        db.session.commit()
    except (ValueError, IntegrityError, OperationalError) as exc:
        db.session.rollback()
        flash(str(exc) if isinstance(exc, ValueError) else 'Deletion could not be completed safely. No record was removed.', 'error')
        return redirect(url_for('inventory.item' if row.needs_recreating else 'inventory.edit_item', record_id=record_id), code=303)
    flash('Unused item deleted. Its internal ID and barcode remain reserved. No stock or historical records were removed.', 'success')
    return redirect(url_for('inventory.items', group=group), code=303)


@inventory.get('/<any(item,preset):scope>/<int:record_id>/certificate/<int:slot>')
def download_certificate(scope, record_id, slot):
    owner = _record(Item if scope == 'item' else MaterialPreset, record_id)
    attachment = attachments.entries(owner).get(slot)
    if not attachment:
        abort(404)
    response = send_file(BytesIO(attachment.content), mimetype='application/pdf',
                         download_name=attachment.filename, as_attachment=True)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


@inventory.get("/item/<int:record_id>/image.jpg")
def item_image(record_id):
    content = _record(Item, record_id).image
    if content is None:
        abort(404)
    from .images import stored_mime
    return Response(content, mimetype=stored_mime(content), headers={"X-Content-Type-Options":"nosniff"})


@inventory.post('/item/purchase-cost-preview')
def purchase_cost_preview():
    request.max_content_length = 16384
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error='Send purchase fields as an object.'), 400
    try:
        quantity = stock.number(data.get('pack_qty'), 'Purchase pack quantity', positive=True)
        price = stock.cost_number(data.get('pack_price'), 'Purchase pack price')
        unit = data.get('unit')
        rate = stock.purchase_unit_rate(quantity, data.get('pack_unit') or unit, price, unit)
        from .profitability import material_money
        return jsonify(unit=unit, unit_cost=None if rate is None else format(rate,'f'), display_cost=material_money(rate))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400


@inventory.get("/item/barcode-check")
def item_barcode_check():
    """Check an editor scan without saving or changing an identity."""
    try:
        batch = db.session.scalar(select(ProductionBatch).where(
            ProductionBatch.code == str(request.args.get('code', '')).strip().upper()))
        if batch:
            return jsonify(error=f'Barcode {batch.code} is reserved for a production batch.'), 409
        assigned = stock.lookup(request.args.get("code"))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    if assigned is not None and not (assigned.kind == 'item' and str(assigned.id) == request.args.get('item_id')):
        return jsonify(error=stock.item_barcode_conflict(assigned)), 409
    return jsonify(available=True)


@inventory.get("/locations")
def locations():
    search = request.args.get("q", "").strip()[:120]
    state = request.args.get("state", "active")
    statement = select(Location).join(Identity, Identity.id == Location.id).where(Location.id != stock.UNASSIGNED_ID)
    if search:
        statement = statement.where(or_(Location.name.icontains(search, autoescape=True), Identity.code.icontains(search, autoescape=True)))
    if state in {"active", "archived"}:
        statement = statement.where(Location.active.is_(state == "active"))
    return render_template("inventory/locations.html", page=_page(statement.order_by(Location.name, Location.id)),
                           search=search, state=state)


@inventory.get("/location/<int:record_id>")
def location(record_id):
    if record_id == stock.UNASSIGNED_ID:
        abort(404)
    row = _record(Location, record_id)
    children = db.session.scalars(select(Location).where(Location.parent_id == row.id).order_by(Location.name)).all()
    return render_template("inventory/location.html", row=row, balances=stock.location_balances(row.id), children=children)


@inventory.route("/location/new", methods=["GET", "POST"], defaults={"record_id": None})
@inventory.route("/location/<int:record_id>/edit", methods=["GET", "POST"])
def edit_location(record_id):
    if record_id == stock.UNASSIGNED_ID:
        abort(404)
    row = _record(Location, record_id) if record_id is not None else None
    error = ""
    if request.method == "POST":
        values = request.form.to_dict()
        try:
            stock.writer_lock()
            if row:
                db.session.refresh(row)
            saved = stock.save_location(values, row=row)
            db.session.commit()
            flash("Location saved. Stock is unchanged.", "success")
            return redirect(url_for("inventory.location", record_id=saved.id), code=303)
        except ValueError as exc:
            db.session.rollback()
            error = str(exc)
    elif row:
        values = dict(name=row.name, description=row.description, code=row.identity.code, version=row.version,
                      parent_id=str(row.parent_id or ""), active="yes" if row.active else "")
    else:
        values = dict(active="yes")
    choices = _location_choices(include_archived=bool(row and not row.active))
    return render_template("inventory/edit_location.html", row=row, values=values, choices=choices, error=error), 400 if error else 200


@inventory.get("/lookup")
def lookup():
    code = request.args.get("code", "")[:80]
    error = ""
    if "code" in request.args:
        try:
            batch = db.session.scalar(select(ProductionBatch).where(ProductionBatch.code == code.strip().upper()))
            if batch:
                return redirect(url_for("inventory.batch_detail", batch_id=batch.id))
            identity = stock.lookup(code)
            if identity and identity.kind == 'item' and db.session.get(Item, identity.id) is None:
                raise ValueError('This barcode belongs to a deleted unused item and remains reserved. Choose another item.')
            if identity:
                return redirect(url_for(f"inventory.{identity.kind}", record_id=identity.id))
            error = "No item or location has that barcode. Check the label, or search Materials, Components or Locations."
        except ValueError as exc:
            error = str(exc)
    return render_template("inventory/lookup.html", code=code, error=error), 400 if error else 200


def _item_choices(kind=None, *, include_archived=False):
    statement = select(Item)
    if kind:
        statement = statement.where(Item.kind.in_(kind if isinstance(kind, tuple) else (kind,)))
    if not include_archived:
        statement = statement.where(Item.active.is_(True))
    return db.session.scalars(statement.order_by(Item.name, Item.id)).all()


def _location_choices(*, include_archived=False):
    statement = select(Location).where(Location.id != stock.UNASSIGNED_ID)
    if not include_archived:
        statement = statement.where(Location.active.is_(True))
    return sorted(db.session.scalars(statement).all(), key=lambda loc: location_path(loc).casefold())


def _signer():
    return URLSafeTimedSerializer(current_app.secret_key, salt="tlc-workshop-confirmation-v1")


def _location_scan_signer():
    return URLSafeTimedSerializer(current_app.secret_key, salt="tlc-workshop-location-scan-v1")


def _scan_binding(kind, item_id, nonce):
    return dict(owner=current_user.get_id(), kind=kind, item_id=item_id, request_id=nonce)


@inventory.post("/stock/<kind>/scan-location")
def scan_location(kind):
    if kind not in {"receive", "move"}:
        abort(404)
    try:
        nonce = request.form.get("request_id", "")
        if not re.fullmatch(r"[a-f0-9]{32}", nonce):
            raise ValueError("Open a new stock form before scanning.")
        item = stock.item_for(request.form.get("item_id"))
        if kind == "receive" and item.kind == "manufactured":
            raise ValueError("Use Complete Production for a manufactured component.")
        identity = stock.lookup(request.form.get("code"))
        if identity is None:
            raise ValueError("Unknown location barcode. Check the label; no location was created.")
        if identity.kind != "location":
            raise ValueError("This is an item barcode. Scan a storage location barcode instead.")
        location = stock.location_for(identity.id)
        token = _location_scan_signer().dumps(dict(_scan_binding(kind, str(item.id), nonce), destination=str(location.id)))
        return jsonify(destination=str(location.id), label=location_path(location), proof=token)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400


def _attach_scan_evidence(kind, fields, nonce, token):
    if not (kind == "receive" and fields.get("unassigned") != "yes"
            or kind == "move" and fields.get("source") == stock.UNASSIGNED):
        return
    try:
        scanned = _location_scan_signer().loads(token, max_age=1200)
    except BadData:
        scanned = None
    expected = dict(_scan_binding(kind, fields.get("item_id"), nonce), destination=fields.get("destination"))
    if scanned != expected:
        raise ValueError("Scan the selected physical destination before reviewing this transaction.")
    fields["verified_destination"] = scanned["destination"]


@inventory.route("/stock/<kind>", methods=["GET", "POST"])
def workflow(kind):
    if kind not in stock.STEPS:
        abort(404)
    error = ""
    values = dict(request.args) if request.method == "GET" else request.form.to_dict()
    if request.method == "POST" and "approval" in values:
        start = {"kind":kind}
        try:
            signed = _signer().loads(values["approval"], max_age=1200)
            if signed["owner"] != current_user.get_id() or signed["kind"] != kind:
                raise BadData("Wrong operator or operation")
            start.update({key:signed["data"][key] for key in ("item_id", "original") if key in signed["data"]})
            actor = current_user.get_id()
            tx = stock.post(kind, signed["data"], signed["request_id"], signed["digest"], actor=actor,
                            actor_label=current_user.username)
            db.session.commit()
            flash("Stock transaction recorded.", "success")
            return redirect(url_for("inventory.transaction", transaction_id=tx.id), code=303)
        except (BadData, ValueError, IntegrityError, OperationalError) as exc:
            db.session.rollback()
            message = str(exc) if isinstance(exc, ValueError) else (
                "This approval expired or belongs to a different operator. Build a fresh preview." if isinstance(exc, BadData)
                else "Stock could not be recorded. Check Stock History before starting a new preview.")
            return render_template("inventory/blocked.html", message=message, start=start), 409
    if request.method == "POST":
        try:
            nonce = values.get("request_id", "")
            if not re.fullmatch(r"[a-f0-9]{32}", nonce):
                raise ValueError("Open a new stock form before reviewing.")
            fields = {k:v for k,v in values.items() if k in {"item_id", "original", "qty", "source", "destination", "reason", "entry_unit", "cost", "unassigned"}
                      or re.fullmatch(r"(actual|source)_[1-9][0-9]{0,12}", k)}
            if kind == 'receive' and values.get('purchase_plan'):
                fields['purchase_plan'] = values['purchase_plan']
            _attach_scan_evidence(kind, fields, nonce, values.get("location_proof", ""))
            change = stock.plan(kind, fields)
            signed = _signer().dumps(dict(owner=current_user.get_id(), kind=kind, data=fields,
                                          request_id=nonce, digest=stock.digest(change)))
            return render_template("inventory/preview.html", change=change, approval=signed)
        except ValueError as exc:
            error = str(exc)
    available_kinds = ("manufactured",) if kind == "production" else (("material", "purchased") if kind == "receive" else None)
    row, original = None, None
    if kind == "reversal":
        original_id = values.get("original", "")
        if not re.fullmatch(r"[a-f0-9]{32}", original_id):
            abort(404)
        original = _record(Transaction, original_id)
    elif values.get("item_id"):
        try:
            row = stock.item_for(values["item_id"])
            if available_kinds and row.kind not in available_kinds:
                raise ValueError("Choose an item suitable for this stock operation.")
        except ValueError as exc:
            row, error = None, str(exc)
    counts = {loc.id: stock.quantity_text(n) for loc,n in stock.item_balances(row.id)} if row else {}
    suggestions = sorted(stock.receipt_locations(row.id), key=lambda pair: (pair[1] <= 0, location_path(pair[0]).casefold())) if row and kind == "receive" else ()
    material_counts = {req.material_id: {loc.id:stock.quantity_text(n) for loc,n in stock.item_balances(req.material_id)}
                       for req in row.materials} if row and kind == "production" else {}
    deliveries = _deliveries(row) if kind == 'receive' else []
    selected = next(((p, left) for p, left in deliveries if p.id == values.get('purchase_plan')), None)
    if kind == 'receive' and values.get('purchase_plan') and not selected:
        return render_template('inventory/blocked.html', message=error or 'This delivery is no longer outstanding for this item.',
                               start=dict(kind=kind, item_id=row.id if row else None)), 409
    if selected and request.method == 'GET':
        values.update(entry_unit='units', qty=stock.quantity_text(selected[1]))
    return render_template("inventory/workflow.html", kind=kind, deliveries=deliveries, selected_delivery=selected, row=row, error=error, original=original,
                           values=values, nonce=uuid4().hex, choices=_item_choices(available_kinds) if not row and not original else (),
                           locations=_location_choices() if row else (), counts=counts, material_counts=material_counts,
                           suggestions=suggestions, total=stock.balance(row.id) if row else None), 400 if error else 200


@inventory.get("/history")
def history():
    kind = request.args.get("kind", "")
    item_id = request.args.get("item_id", type=int)
    statement = select(Transaction)
    if kind in stock.STEPS:
        statement = statement.where(Transaction.kind == kind)
    if item_id:
        statement = statement.where(or_(Transaction.item_id == item_id, Transaction.moves.any(item_id=item_id)))
    return render_template("inventory/history.html", page=_page(statement.order_by(Transaction.created_at.desc(), Transaction.id)),
                           kind=kind, selected_item=db.session.get(Item, item_id) if item_id else None)


@inventory.get("/history/<transaction_id>")
def transaction(transaction_id):
    tx = _record(Transaction, transaction_id)
    details = json.loads(tx.details)
    reversed_by = db.session.scalar(select(Transaction.id).where(Transaction.reverses_id == tx.id))
    deliveries = _deliveries(tx.item, tx.id) if tx.kind == 'receive' and not reversed_by else []
    return render_template("inventory/transaction.html", tx=tx, deliveries=deliveries, link_id=uuid4().hex, details=details, reversed_by=reversed_by,
                           unit_cost=int(Decimal(details["unit_cost"]).to_integral_value(rounding=ROUND_HALF_UP)) if "unit_cost" in details else None)


@inventory.get("/label/<int:record_id>")
def label(record_id):
    if record_id == stock.UNASSIGNED_ID:
        abort(404)
    identity = _record(Identity, record_id)
    row = _record(Item if identity.kind == "item" else Location, identity.id)
    size = request.args.get("size", "100")
    return render_template("inventory/label.html", row=row, size=size if size in {"75", "100", "125"} else "100")


@inventory.get('/item/<int:record_id>/stock-card')
def stock_card(record_id):
    """Ephemeral print view of the saved item, never an identity or stock action."""
    row = _record(Item, record_id)
    from .stock_cards import barcode_geometry
    return render_template('inventory/stock_card.html', row=row,
                           barcode=barcode_geometry(row.identity.code if row.identity else None),
                           location=db.session.get(Location, row.default_location_id) if row.default_location_id else None,
                           has_image=row.image is not None)


@inventory.get("/label/<int:record_id>/<style>.svg")
def label_art(record_id, style):
    if record_id == stock.UNASSIGNED_ID:
        abort(404)
    code = _record(Identity, record_id).code
    output = BytesIO()
    if style == "code128":
        from barcode import Code128
        from barcode.writer import SVGWriter
        options = {"write_text":False, "module_width":0.29, "quiet_zone":4}
        if request.args.get('layout') == 'stock-card':
            from .stock_cards import barcode_geometry
            geometry = barcode_geometry(code)
            if not geometry['fits']:
                abort(422, geometry['warning'])
            options = {key: value for key,value in geometry.items() if key not in {'fits','warning'}}
        Code128(code, writer=SVGWriter()).write(output, options)
    elif style == "qr":
        import qrcode
        from qrcode.image.svg import SvgPathFillImage
        qrcode.make(code, image_factory=SvgPathFillImage).save(output)
    else:
        abort(404)
    return Response(output.getvalue(), mimetype="image/svg+xml", headers={"X-Content-Type-Options":"nosniff"})


def _search_inventory(statement, search):
    # Search display values only. Never match JSON keys or a partial stock identity for writes.
    columns = [Item.name, Item.category, Item.specification, Identity.code, Item.supplier_sku,
               Item.supplier, Item.filament_type, Item.filament_colour]
    columns.extend(Item.profile[key].as_string() for key in (
        'brand', 'range', 'hex', 'species', 'board', 'colour', 'finish', 'part', 'acrylic', 'type'))
    return statement.where(or_(*(col.icontains(search, autoescape=True) for col in columns)))


@inventory.route('/library/settings', methods=['GET', 'POST'])
def library_settings():
    from .models import WorkshopChoice
    error = ''
    if request.method == 'POST':
        try:
            stock.writer_lock()
            action = request.form.get('action')
            if action == 'add':
                field = request.form.get('field')
                if field not in library.CHOICES:
                    raise ValueError('Select a list to update.')
                label = stock.clean(' '.join(request.form.get('label', '').split()), 'Name', 100, required=True)
                key = library.normalize(label)
                if WorkshopChoice.query.filter_by(field=field, normalized=key).first():
                    raise ValueError('Already saved. Check the archived entries to restore an existing name.')
                db.session.add(WorkshopChoice(field=field, label=label, normalized=key))
            elif action in ('archive', 'restore'):
                choice_id = request.form.get('choice', type=int)
                if not choice_id:
                    raise ValueError('Choose a saved workshop entry.')
                choice = _record(WorkshopChoice, choice_id)
                choice.active = action == 'restore'
            else:
                raise ValueError('Choose an action.')
            db.session.commit()
            flash('Workshop choices updated. Existing item details are unchanged.', 'success')
            return redirect(url_for('inventory.library_settings'), code=303)
        except (ValueError, IntegrityError, OperationalError) as exc:
            db.session.rollback()
            error = str(exc) if isinstance(exc, ValueError) else 'Could not save. Refresh the list and retry.'
    entries = WorkshopChoice.query.order_by(WorkshopChoice.field, WorkshopChoice.normalized).all()
    return render_template('inventory/library_settings.html', entries=entries, error=error), 400 if error else 200


@inventory.get('/library')
def workshop_library():
    statement = select(Item).join(Identity, Identity.id == Item.id).where(Item.active.is_(True))
    query = request.args.get('q', '').strip()[:120]
    code = request.args.get('type', '')
    if code == 'unclassified':
        statement = statement.where(Item.profile.is_(None))
    elif code:
        if code not in library.TYPES:
            abort(400)
        statement = statement.where(Item.profile['type'].as_string() == code)
    if query:
        statement = _search_inventory(statement, query)
    for key in ('brand', 'range', 'hex'):
        value = request.args.get(key, '').strip()[:100]
        if value:
            if key == 'hex':
                value = '#' + value.lstrip('#')
            statement = statement.where(Item.profile[key].as_string().collate('NOCASE') == value)
    page = _page(statement.order_by(Item.name, Item.id))
    return render_template('inventory/library.html', page=page, selected=code, query=query,
                           options=library.choices(), balances=stock.page_balances(i.id for i in page.items))


@inventory.route('/item/<int:record_id>/workshop', methods=['GET', 'POST'])
def workshop_history(record_id):
    from . import workshop_history as history
    from .models import WorkshopHistory
    row = _record(Item, record_id)
    error = ''
    if request.method == 'POST':
        try:
            stock.writer_lock()
            db.session.refresh(row)
            history.trial(row, request.form)
            db.session.commit()
            flash('Trial recorded. No machine or material settings changed.', 'success')
            return redirect(url_for('inventory.workshop_history', record_id=row.id), code=303)
        except (ValueError, IntegrityError, OperationalError) as exc:
            db.session.rollback()
            error = str(exc) if isinstance(exc, ValueError) else 'Trial could not be recorded. Review history before retrying.'
    entries = _page(select(WorkshopHistory).where(WorkshopHistory.item_id == record_id)
                    .order_by(WorkshopHistory.id.desc()))
    methods = history.methods(row) if row.active else {}
    machines = [machine for machine in manufacturing.equipment_choices()
                if set(methods).intersection(machine['methods'])] if methods else []
    return render_template('inventory/workshop_history.html', row=row, page=entries, error=error,
                           methods=methods, machines=machines, request_key=uuid4().hex,
                           compatible_by_method={m: [e for e in machines if m in e['methods']] for m in methods}), 400 if error else 200


@inventory.get('/library/find')
def library_find():
    statement = select(Item).join(Identity, Identity.id == Item.id).where(Item.active.is_(True))
    if request.args.get('materials') == 'yes':
        statement = statement.where(Item.kind == 'material')
    query = request.args.get('q', '').strip()[:120]
    if query:
        statement = _search_inventory(statement, query)
    rows = db.session.scalars(statement.order_by(Item.name, Item.id).limit(31)).all()
    totals = stock.page_balances(i.id for i in rows[:30])
    return jsonify(more=len(rows) > 30, items=[
        dict(id=i.id, kind=i.kind, name=i.name, barcode=i.identity.code, unit=i.unit,
             balance=stock.quantity_text(totals[i.id]), brand=(i.profile or {}).get('brand', ''),
             colour=(i.profile or {}).get('hex', '')) for i in rows[:30]])


@inventory.get('/item/<int:record_id>/compare-runs')
def compare_runs(record_id):
    row = _record(Item, record_id)
    if row.kind != 'manufactured':
        abort(404)
    target = request.args.get('target', '').strip()
    if target and not re.fullmatch(r'[1-9][0-9]{0,5}', target):
        abort(400, 'Choose a whole target quantity from 1 to 999999.')
    quantities = sorted({1, 5, 10, int(target or '1')})
    return render_template('inventory/compare_runs.html', row=row, target=target,
                           options=manufacturing.quantity_options(row, quantities))


@inventory.route('/batch/<int:batch_id>/files', methods=['GET', 'POST'])
def batch_files(batch_id):
    from .models import WorkshopHistory
    from .workshop_history import record

    row = _record(ProductionBatch, batch_id)
    paths = production_files.batch_files(row)
    if not paths:
        abort(404)
    statement = select(WorkshopHistory).where(
        WorkshopHistory.item_id == row.component_id, WorkshopHistory.kind == 'files',
        WorkshopHistory.details['batch'].as_integer() == batch_id).order_by(WorkshopHistory.id.desc())
    previous = db.session.scalar(statement.limit(1))
    token = error = ''
    files = {}
    if request.method == 'POST':
        signer = URLSafeTimedSerializer(current_app.secret_key, salt='batch-file-review')
        try:
            files = {role: production_files.fingerprint(value) for role, value in paths.items()}
            review = dict(batch=batch_id, code=row.code, files=files, actor=current_user.get_id(),
                          previous=previous.id if previous else None)
            if request.form.get('action') == 'save':
                if signer.loads(request.form.get('review', ''), max_age=600) != review:
                    raise ValueError('The files or previous review changed. Check the files again.')
                stock.writer_lock()
                if db.session.scalar(statement.limit(1)) is not previous:
                    raise ValueError('A newer review exists. Check the files again.')
                if previous and previous.details['files'] == files:
                    raise ValueError('These versions are already recorded.')
                record(row.component, 'files', review)
                db.session.commit()
                flash('File versions recorded for this batch.', 'success')
                return redirect(url_for('inventory.batch_files', batch_id=batch_id), code=303)
            if not previous or previous.details['files'] != files:
                token = signer.dumps(review)
        except (OSError, ValueError, BadData, IntegrityError, OperationalError) as exc:
            db.session.rollback()
            error = str(exc) if isinstance(exc, ValueError) else 'Could not verify these files. Check the mount and run a fresh review.'
            files = {}
    return render_template('inventory/batch_files.html', row=row, paths=paths, files=files,
                           previous=previous, token=token, error=error), 400 if error else 200


@inventory.get('/library/presets')
def material_presets():
    return render_template('inventory/presets.html',
        entries=MaterialPreset.query.order_by(MaterialPreset.normalized).all(),
        materials=Item.query.filter_by(kind='material', active=True).order_by(Item.name).all())


@inventory.route('/library/presets/new', methods=['GET', 'POST'], defaults={'preset_id': None})
@inventory.route('/library/presets/<int:preset_id>', methods=['GET', 'POST'])
def preset_editor(preset_id):
    preset = _record(MaterialPreset, preset_id) if preset_id else None
    source = None
    if not preset and request.args.get('source'):
        source = _record(Item, request.args.get('source', type=int) or 0)
        if source.kind != 'material':
            abort(404)
    code = (preset.defaults['profile_type'] if preset else
            request.form.get('profile_type') or (source and (source.profile or {}).get('type'))
            or request.args.get('type', ''))
    if code and code not in library.MATERIALS:
        abort(400)
    error = ''
    values = {}
    if request.method == 'POST' and not preset and request.form.get('action') == 'draft':
        if not code:
            abort(400)
        values = {key: request.form.get(key, '') for key in presets.labels(code)}
        values['unit'] = request.form.get('unit', '')
        values['name'] = ' '.join(filter(None, (values.get('profile_brand'),
            values.get('profile_range') or values.get('filament_type'))))
    elif request.method == 'POST':
        values = request.form.to_dict()
        try:
            stock.writer_lock()
            if preset:
                db.session.refresh(preset)
                stock._check_version(preset, values)
            action = values.get('action', 'save')
            if action in ('archive', 'restore') and preset:
                preset.active = action == 'restore'
            elif action == 'save':
                name = stock.clean(values.get('name'), 'Preset name', 160, required=True)
                defaults = presets.validate(values, code)
                if not preset:
                    preset = MaterialPreset()
                    db.session.add(preset)
                preset.name, preset.normalized, preset.defaults = name, library.normalize(name), defaults
                db.session.flush()
                attachments.save(preset, request.files, request.form)
            else:
                raise ValueError('Choose a preset action.')
            if preset_id:
                preset.version += 1
            db.session.commit()
            flash('Material presets updated. Existing materials are unchanged.', 'success')
            return redirect(url_for('inventory.material_presets'), code=303)
        except (ValueError, IntegrityError, OperationalError) as exc:
            db.session.rollback()
            if not preset_id:
                preset = None
            error = (str(exc) if isinstance(exc, ValueError) else
                     'Check for a duplicate preset name, including archived presets, and retry.')
    elif preset:
        values = dict(preset.defaults, name=preset.name, version=preset.version)
    elif source and code:
        values = presets.extract(source, code)
        values['name'] = ' '.join(filter(None, (values.get('profile_brand'),
            values.get('profile_range') or values.get('filament_type')))) or source.name
    elif code:
        values['unit'] = 'sheet' if code in ('wood','acrylic','sheet') else 'g' if code=='filament' else 'piece'
    return render_template('inventory/preset_editor.html', preset=preset, source=source, values=values,
        code=code, fields=presets.labels(code) if code else {}, options=library.choices(), certificates=attachments.entries(preset),
        error=error), 400 if error else 200


@inventory.route('/library/presets/<int:preset_id>/review', methods=['GET', 'POST'])
def preset_review(preset_id):
    preset = _record(MaterialPreset, preset_id)
    if not preset.active:
        abort(404)
    rows, token, error = [], '', ''
    selected = request.form.getlist('material')
    pricing = request.form.get('pricing') == 'yes'
    if request.method == 'POST':
        try:
            applying = request.form.get('action') == 'apply'
            if applying:
                stock.writer_lock()
                db.session.refresh(preset)
            items, rows = presets.changes(preset, selected, pricing)
            signature = presets.signature(preset, rows, pricing)
            signer = presets.review_token()
            if applying:
                if signer.loads(request.form.get('review', ''), max_age=600) != signature:
                    raise ValueError('The preset or selection changed. Review the differences again.')
                presets.apply(preset, items, rows)
                db.session.commit()
                flash('Reviewed settings applied. Stock quantities and recipes are unchanged.', 'success')
                return redirect(url_for('inventory.material_presets'), code=303)
            token = signer.dumps(signature)
        except (ValueError, BadData, OperationalError, IntegrityError) as exc:
            db.session.rollback()
            rows = []
            error = str(exc) if isinstance(exc, ValueError) else 'Unable to apply this review. Start a fresh comparison.'
    return render_template('inventory/preset_review.html', preset=preset, selected=selected,
        materials=presets.candidates(preset) if not token else [], pricing=pricing, rows=rows,
        token=token, error=error), 400 if error else 200


@inventory.get('/library/presets/options')
def preset_options():
    return jsonify(presets=[dict(id=p.id, name=p.name, defaults=p.defaults) for p in presets.available()])
