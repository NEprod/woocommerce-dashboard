"""Opt-in workshop runs. Existing recipes remain the inventory authority."""
import json
import re
from decimal import Decimal, ROUND_HALF_UP

from app import db
from . import service as stock
from .models import Equipment

FLAGS = ('adaptive', 'maintain', 'seasonal')


def equipment_choices():
    return [dict(id=e.id, label=e.label, methods=e.methods, version=e.version,
                 model=e.make_model or e.name, nozzle=e.nozzle_mm)
            for e in Equipment.query.filter_by(active=True).order_by(Equipment.name)]


def save(item, form):
    if 'manufacturing_form' not in form:
        return
    prior = item.manufacturing or {}
    settings = {k: form.get(k) == 'yes' for k in FLAGS}
    method = stock.clean(form.get('method'), 'Production method', 100)
    if not method:
        if form.get('alternatives') not in (None,'','[]') or form.get('duration') or form.get('machine') or form.get('plate') or form.get('sliced') or form.get('reference') or form.get('allowance'):
            raise ValueError('Choose a production method before saving a machine, file or duration.')
        if prior.get('runs'):
            raise ValueError('Keep the production method or choose a replacement.')
        item.manufacturing = settings
        return
    materials = {str(r.material_id): r for r in item.materials}
    allowance = form.get('allowance', '')
    if allowance:
        stock.number(allowance, 'Additional waste %', bound=100 * stock.SCALE)
    raw = form.get('alternatives') or '[]'
    if len(raw) > 64000:
        raise ValueError('Too many production configurations.')
    alternatives = json.loads(raw)
    if not isinstance(alternatives, list) or len(alternatives) > 30:
        raise ValueError('Use up to 30 additional runs.')
    runs = []
    for index, data in enumerate([form, *alternatives]):
        if not isinstance(data, dict):
            raise ValueError('Invalid configuration.')
        machine = str(data.get('machine', ''))
        device = db.session.get(Equipment, int(machine)) if machine.isdecimal() and len(machine)<12 else None
        unchanged = any(r['machine'] == getattr(device, 'id', None) for r in prior.get('runs', []))
        retained = unchanged and prior.get('method') == method
        compatible = device and (method in device.methods or (retained and device.supports_saved_method(method)))
        if not (compatible and device.active) and not (retained and not item.active):
            raise ValueError('Choose an active compatible machine for each run.')
        draft = bool(index and data.get('draft') is True)
        pieces = str(data.get('pieces', '')) if index else str(item.yield_qty)
        if not pieces.isdecimal() or len(pieces)>7 or not 1 <= int(pieces) <= 1000000:
            raise ValueError('Enter a whole number of pieces per run.')
        duration = stock.number(data.get('duration') or '0', 'Run minutes', positive=not draft)
        amounts = data.get('amounts', {}) if index else {}
        if index and (not isinstance(data.get('units'), dict) or not isinstance(amounts, dict) or set(amounts) != set(materials)):
            raise ValueError('Review batch totals after changing the materials.')
        totals = {}
        for key, line in materials.items():
            if index and data.get('units', {}).get(key) != line.unit:
                raise ValueError('Review batch totals after changing recipe units.')
            value = stock.number(amounts[key], 'Whole run usage', optional=draft, positive=True) if index else line.qty
            if value:
                stock.converted(value, line.unit, stock.item_for(key, active=item.active).unit)
            totals[key] = stock.quantity_text(value) if value else ''
        if any(r['pieces']==int(pieces) and r['machine']==device.id for r in runs):
            raise ValueError('Use one configuration per machine and quantity.')
        plate = str(data.get('plate') or '').strip()
        if plate and (not plate.isascii() or not plate.isdecimal() or len(plate)>6 or int(plate)<1):
            raise ValueError('Plate number must be a positive whole number.')
        runs.append(dict(plate=plate, sliced=stock.clean(data.get('sliced'), 'Sliced file path', 512),
                         machine=device.id, pieces=int(pieces), draft=draft,
                         duration=stock.quantity_text(duration), amounts=totals,
                         units={k:r.unit for k,r in materials.items()},
                         reference=stock.clean(data.get('reference'), 'File reference', 512)))
        revision = data.get('slice_revision')
        if revision and runs[-1]['sliced'] and re.fullmatch('[0-9a-f]{64}', str(revision)):
            runs[-1]['slice_revision'] = str(revision)
    item.manufacturing = dict(settings, method=method, allowance=allowance, runs=runs)


def validate_machine(item, run):
    machine = db.session.get(Equipment, run['machine'])
    if not machine or not machine.active or not machine.supports_saved_method(item.manufacturing['method']):
        raise ValueError(f'{item.name} needs an active compatible machine.')
    return machine


def _run_electricity(item, run, config):
    from .profitability import process_cost
    machine = validate_machine(item, run)
    process = process_cost(dict(equipment_id=machine.id, minutes=run['duration']), config)
    if process['missing']:
        raise ValueError(' '.join(process['missing']))
    return process['electricity']


def run_materials(item, run):
    """Base cost of every material in one complete run, before waste."""
    material = Decimal(0)
    for line in item.materials:
        key = str(line.material_id)
        rate = stock.rate(line.material)
        if rate is None or not line.material.active:
            raise ValueError(f'{line.material.name} needs an active purchase price.')
        qty = stock.number(run['amounts'][key], 'Run usage', positive=True)
        material += rate * stock.converted(qty, run['units'][key], line.material.unit) / stock.SCALE
    return material


def _run_material_cost(item, run, config):
    from .profitability import decimal, DEFAULTS
    material = run_materials(item, run)
    rate = decimal(item.manufacturing['allowance'] or config.get('buffer', DEFAULTS['buffer']), 'Allowance')
    return material * (1 + rate / 100)


def run_cost(item, run, config):
    electricity = _run_electricity(item, run, config)
    return _run_material_cost(item, run, config) + electricity


def piece_price(amount, pieces):
    """Show sub-penny differences without rounding the batch before division."""
    from .profitability import material_money
    value = amount / pieces
    if 0 < value < Decimal('0.0001'):
        return '<£0.0001'
    return '£' + material_money(value.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP))


def run_labels(item):
    for run in (item.manufacturing or {}).get('runs', []):
        machine = db.session.get(Equipment, run['machine'])
        yield dict(run, label=machine.label if machine else 'Unavailable')


def comparisons(item):
    from .catalogue_bom import settings
    from .profitability import money
    config = settings()
    rows = list(run_labels(item))
    candidates = []
    for row in rows:
        if not row['draft']:
            # A missing tariff must not hide a known material cost, or vice versa.
            errors = []
            try:
                electricity = _run_electricity(item, row, config)
                row['electricity_each'] = piece_price(electricity, row['pieces'])
            except ValueError as exc:
                errors.append(str(exc))
            try:
                materials = _run_material_cost(item, row, config)
                row['materials_each'] = piece_price(materials, row['pieces'])
            except ValueError as exc:
                errors.append(str(exc))
            if errors:
                row['error'] = ' '.join(errors)
            else:
                total = materials + electricity
                row.update(total=money(total), unit=money(total / row['pieces']),
                           total_each=piece_price(total, row['pieces']))
                candidates.append((total, row))
    if candidates and len(rows) > 1:
        base_cost, base = min(candidates, key=lambda pair: (pair[0], -pair[1]['pieces']))
        # Compare once against the cheapest batch. Never compound the extra spend.
        upgrades = [
            (cost, run) for cost, run in candidates
            if run['pieces'] > base['pieces']
            and cost <= base_cost * Decimal('1.5')
            and 2 * cost * base['pieces'] <= base_cost * run['pieces']
        ]
        best = base
        # If the cheapest price already gets extra pieces, take that free upgrade.
        free_upgrade = any(cost == base_cost and run['pieces'] < base['pieces']
                           for cost, run in candidates)
        if upgrades and not free_upgrade:
            cost, best = min(upgrades, key=lambda pair: (pair[1]['pieces'], pair[0]))
            best['extra_cost'] = piece_price(cost - base_cost, 1)
            best['extra_pieces'] = best['pieces'] - base['pieces']
            best['base_each'] = base['total_each']
        best['recommended'] = True
    yield from rows


def bom_run_key(item, run):
    """Machine and yield are unique within a component, independent of list order."""
    return f"{item.id}:{run['machine']}:{run['pieces']}"


def selected_run(item, key):
    for run in (item.manufacturing or {}).get('runs', []):
        if not run['draft'] and bom_run_key(item, run) == key:
            validate_machine(item, run)
            return run
    raise ValueError(f'{item.name}: the selected production run is unavailable. Choose another batch.')


def compare_products(components, config, baseline, price):
    """Compare whole runs from zero stock. Never write alternatives into pricing."""
    from .profitability import money, pricing
    options, targets = [], {1, 5, 10, 15, 20}
    for item, count, included_cost in components:
        choices = []
        for run in item.manufacturing['runs']:
            if run['draft']:
                continue
            try:
                cost = run_cost(item, run, config)
            except ValueError:
                continue
            choices.append((cost, run, db.session.get(Equipment, run['machine'])))
            if run['pieces'] % count == 0:
                targets.add(int(run['pieces'] / count))
        if not choices:
            return []
        baseline -= included_cost
        options.append((item.name, count, choices))
    results = []
    for size in sorted(targets):
        spend = allocated = baseline * size
        plan = []
        for name, count, choices in options:
            need = size * count
            def whole_runs(option):
                cost, run, _ = option
                return cost * ((need + run['pieces'] - 1) // run['pieces']), -run['pieces']
            cost, run, device = min(choices, key=whole_runs)
            runs = int((need + run['pieces'] - 1) // run['pieces'])
            spend += cost * runs
            allocated += cost * need / run['pieces']
            plan.append(f"{name} · {device.label} · {runs} × {run['pieces']} · {runs * Decimal(run['duration'])} min · {runs * run['pieces'] - need} spare")
        result = pricing(allocated / size, price, config, Decimal(0), complete=True)
        results.append(dict(size=size, spend=money(spend), plan=plan, cost=result['cost'],
                            profit=result['profit'], margin=result['margin']))
    return results


def available_runs(item):
    """Keep original indexes when filtering drafts and unavailable equipment."""
    for index, run in enumerate((item.manufacturing or {}).get('runs', [])):
        if run['draft']:
            continue
        try:
            machine = validate_machine(item, run)
        except ValueError:
            continue
        yield dict(run, key=f'{item.id}-{item.version}-{index}', label=machine.label,
                   method=item.manufacturing['method'])


def recommend(item, needed):
    """Prefer least surplus, then fewer plates, then less machine time."""
    if not needed or not item.yield_qty:
        return None
    runs = list(available_runs(item)) if (item.manufacturing or {}).get('runs') else [
        dict(key=None, pieces=item.yield_qty, duration='0', label='Standard recipe')]
    choices = []
    for run in runs:
        output = run['pieces'] * stock.SCALE
        count = (needed + output - 1) // output
        choices.append(dict(run, count=count, surplus=stock.quantity_text(output * count - needed)))
    return min(choices, default=None, key=lambda r: (
        Decimal(r['surplus']), r['count'], Decimal(r['duration']) * r['count']))


def preview(item, key, count):
    """Read-only estimate. Material checks are advisory until a stock movement."""
    from app.order_work import available
    from .catalogue_bom import settings
    from .profitability import money
    if not 1 <= count <= 40:
        raise ValueError('Choose between 1 and 40 runs.')
    run = next((r for r in available_runs(item) if r['key'] == key), None)
    if not run:
        raise ValueError('This run is unavailable. Reload and check the component and machine.')
    materials = []
    for line in item.materials:
        material = line.material
        mid = str(line.material_id)
        amount = stock.number(run['amounts'][mid], 'Run usage', positive=True)
        required = stock.converted(amount, run['units'][mid], material.unit) * count
        have = available(material.id)
        materials.append(dict(name=material.name, unit=material.unit,
                              required=stock.quantity_text(required), available=stock.quantity_text(have),
                              shortage=stock.quantity_text(max(0, required-have)), active=material.active))
    try:
        run_total = run_cost(item, run, settings())
        cost = money(run_total * count)
        unit_cost = money(run_total / run["pieces"])
        warning = None
    except ValueError as error:
        cost, unit_cost, warning = None, None, str(error)
    return dict(run=run, materials=materials, cost=cost, unit_cost=unit_cost, warning=warning, count=count,
                pieces=run['pieces'] * count, minutes=format(Decimal(run['duration']) * count, 'f'))


def quantity_options(item, quantities=(1, 5, 10)):
    """Compare whole physical runs. Never quote fractional plates or schedule production."""
    from .catalogue_bom import settings
    from .profitability import money
    config = settings()
    rows = []
    for run in available_runs(item):
        try:
            total = run_cost(item, run, config)
            warning = ''
        except ValueError as exc:
            total = None
            warning = str(exc)
        for target in quantities:
            count = (target + run['pieces'] - 1) // run['pieces']
            produced = count * run['pieces']
            amounts = [(line.material.name, stock.quantity_text(count * stock.number(
                run['amounts'][str(line.material_id)], 'Run usage', positive=True)),
                run['units'][str(line.material_id)]) for line in item.materials]
            rows.append(dict(target=target, count=count, produced=produced, surplus=produced-target,
                machine=run['label'], plate=run.get('plate'), minutes=Decimal(run['duration']) * count,
                materials=amounts, warning=warning, cost=money(total * count) if total is not None else None,
                per_target=piece_price(total * count, target) if total is not None else None))
    return sorted(rows, key=lambda row: (row['target'], row['surplus'], row['count'], row['minutes']))


def batch_review(batch):
    """Use the frozen recipe and its original receipt even if the current recipe changed."""
    from .models import Item, Transaction
    if not batch.receipt_id:
        return None
    receipt = db.session.get(Transaction, batch.receipt_id)
    if not receipt or not receipt.details or not batch.planned_recipe:
        return None
    recorded = json.loads(receipt.details)
    actual = recorded.get('actual_materials')
    planned = json.loads(batch.planned_recipe)
    if not isinstance(actual, dict) or not {'good_pieces', 'failed_pieces'} <= recorded.keys():
        return None
    if any(str(line['material_id']) not in actual for line in planned):
        return None
    materials = {item.id: item for item in Item.query.filter(
        Item.id.in_([line['material_id'] for line in planned]))}
    costs = {move.item_id: move.cost for move in receipt.moves if move.kind == 'production_consumption'}
    lines = []
    for line in planned:
        mid = line['material_id']
        amount, location = actual[str(mid)]
        difference = Decimal(amount) - Decimal(line['quantity'])
        lines.append(dict(material=materials[mid], planned=line['quantity'], amount=amount,
                          unit=line['unit'], difference=format(difference, '+f'),
                          cost=costs.get(mid, 0 if not Decimal(amount) else None)))
    good = recorded['good_pieces']
    each = piece_price(Decimal(receipt.cost) / stock.SCALE, good) if good and receipt.cost is not None else None
    return dict(lines=lines, total=receipt.cost, each=each, runtime=recorded.get('runtime'),
                good=good, failed=recorded['failed_pieces'])
