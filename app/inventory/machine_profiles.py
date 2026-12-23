"""Physical equipment and read-only sliced run estimates."""
from datetime import UTC, datetime
from decimal import Decimal
import re

from app import db
from . import service as stock
from .catalogue_bom import settings
from .models import Equipment, Item, MachineLog, WorkshopHistory
from .profitability import DEFAULTS, money, process_cost


def configure(device, form):
    code = form.get('asset_code', device.asset_code or '').strip()
    if device.asset_code and code.upper() != device.asset_code:
        raise ValueError('Keep the original machine code to preserve its service history.')
    device.asset_code = stock.identifier(code) if code else None
    nozzle = stock.number(form.get('nozzle_mm', device.nozzle_mm), 'Nozzle diameter',
                          positive=True, optional=True, bound=5 * stock.SCALE)
    if nozzle and '3D Printing' not in device.methods:
        raise ValueError('Choose 3D Printing before setting a nozzle diameter.')
    device.nozzle_mm = stock.quantity_text(nozzle) if nozzle else None
    hourly = stock.cost_number(form.get('hourly_rate', device.hourly_rate), 'Hourly machine cost')
    device.hourly_rate = stock.quantity_text(hourly) if hourly is not None else None
    if device.asset_code:
        with db.session.no_autoflush:
            for other in Equipment.query.filter_by(asset_code=device.asset_code):
                if other.id == device.id:
                    continue
                if other.make_model.casefold() != device.make_model.casefold():
                    raise ValueError('Use the same make and model for profiles sharing a machine code.')
                if (other.active and device.active and other.nozzle_mm == device.nozzle_mm
                        and other.profile.casefold() == device.profile.casefold()):
                    raise ValueError('Choose a distinct operating profile or nozzle for this machine.')


def log_service(form):
    code = stock.identifier(form.get('asset_code'))
    if not Equipment.query.filter_by(asset_code=code).first():
        raise ValueError('Choose a registered machine code.')
    hours = stock.number(form.get('hours'), 'Operating hours', optional=True)
    note = stock.clean(form.get('note'), 'Maintenance notes', 1000)
    if hours is None and not note:
        raise ValueError('Enter a meter reading or maintenance notes.')
    db.session.add(MachineLog(asset_code=code, recorded=datetime.now(UTC).replace(tzinfo=None),
                              hours=stock.quantity_text(hours) if hours is not None else None, note=note))


def preview(data):
    if not isinstance(data, dict) or not isinstance(data.get('amounts'), dict) or not 1 <= len(data['amounts']) <= 30:
        raise ValueError('Match every filament before estimating.')
    if not re.fullmatch(r'[1-9][0-9]{0,5}|1000000', str(data.get('pieces'))):
        raise ValueError('Enter 1 to 1,000,000 finished pieces.')
    minutes = stock.number(data.get('minutes'), 'Duration', positive=True)
    config = settings()
    percent = data.get('allowance')
    if percent in (None, ''):
        percent = config.get('buffer', DEFAULTS['buffer'])
    allowance = stock.number(percent,
                             'Allowance', bound=100 * stock.SCALE)
    machine = str(data.get('machine') or '')
    device = db.session.get(Equipment, int(machine)) if re.fullmatch('[0-9]{1,12}', machine) else None
    if machine and (not device or not device.active or '3D Printing' not in device.methods):
        raise ValueError('Choose an active 3D printing profile.')
    amounts = data['amounts']
    if any(not re.fullmatch('[1-9][0-9]{0,11}', key) for key in amounts):
        raise ValueError('Check the selected materials.')
    items = Item.query.filter(Item.id.in_(list(map(int, amounts)))).all()
    if len(items) != len(amounts):
        raise ValueError('A material is missing. Refresh the matches.')
    warnings = []
    base = Decimal(0)
    for item in items:
        if (not item.active or item.kind != 'material' or item.unit not in ('g','kg')
                or (item.profile and item.profile.get('type') != 'filament')):
            raise ValueError('Choose an active filament in grams or kilograms.')
        grams = stock.number(amounts[str(item.id)], 'Usage', positive=True)
        rate = stock.rate(item)
        if rate is None:
            warnings.append(f'{item.name} has no pack price.')
        else:
            base += rate * stock.converted(grams, 'g', item.unit) / stock.SCALE
    waste = base * allowance / stock.SCALE / 100
    result = {} if warnings else dict(material=money(base), allowance=money(waste))
    result['percent'] = stock.quantity_text(allowance)
    if device:
        power = process_cost(dict(equipment_id=device.id, minutes=stock.quantity_text(minutes)), config)
        warnings.extend(power['missing'] + power['provisional'])
        if power['electricity'] is not None:
            result['electricity'] = money(power['electricity'])
            if 'material' in result:
                total = base + waste + power['electricity']
                result.update(total=money(total), piece=money(total / int(data['pieces'])))
                if device.hourly_rate is not None:
                    extra = Decimal(device.hourly_rate) * minutes / stock.SCALE / 60
                    result.update(extra=money(extra), adjusted=money((total + extra) / int(data['pieces'])))
        pending = {i.id:i for i in items}
        latest = db.select(db.func.max(WorkshopHistory.id)).where(
            WorkshopHistory.kind == 'trial', WorkshopHistory.item_id.in_(pending),
            WorkshopHistory.details['machine_id'].as_integer() == device.id
        ).group_by(WorkshopHistory.item_id)
        for trial in WorkshopHistory.query.filter(WorkshopHistory.id.in_(latest)):
            item = pending.pop(trial.item_id)
            stale = trial.details['machine_version'] != device.version or trial.details['item_version'] != item.version
            warnings.append(f"{item.name} · last trial {trial.details['outcome']}" +
                            (' · settings changed, retest' if stale else ''))
        warnings.extend(f'{item.name} · no trial recorded for this profile' for item in pending.values())
    else:
        warnings.append('Choose a printer to estimate electricity and cost per piece.')
    return dict(result, warnings=warnings)
