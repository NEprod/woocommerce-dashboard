"""Append-only workshop observations. No machine control or inventory movement."""
from datetime import UTC, datetime
from decimal import Decimal
import re
from uuid import uuid4

from app import db
from . import service as stock
from .models import Equipment, WorkshopHistory

PACK = ('pack_price', 'pack_qty', 'pack_unit', 'supplier', 'supplier_sku')
PRINT = {'nozzle_size': 'Nozzle diameter (mm)', 'nozzle': 'Nozzle (°C)', 'bed': 'Bed (°C)',
         'layer': 'Layer height (mm)', 'speed': 'Speed (mm/s)'}
LASER = {'power': 'Power (%)', 'passes': 'Passes', 'speed': 'Speed', 'focus': 'Focus offset (mm)'}


def record(item, kind, details, key=None):
    db.session.add(WorkshopHistory(item_id=item.id, recorded=datetime.now(UTC).replace(tzinfo=None),
        kind=kind, details=details, request_key=key or uuid4().hex))


def price_change(item, values):
    before = {key: getattr(item, key) for key in PACK}
    after = {key: values[key] for key in PACK}
    if before != after and (before['pack_qty'] or after['pack_qty']):
        record(item, 'purchase', dict(before=before, after=after, item_version=item.version))


def methods(item):
    code = (item.profile or {}).get('type')
    if code == 'filament':
        return {'3D Printing': PRINT}
    if code in ('wood', 'acrylic', 'sheet'):
        return {'Laser Cutting': LASER, 'Laser Engraving': LASER}
    return {}


def trial(item, data):
    stock._check_version(item, data)
    method = data.get('method')
    if not item.active or method not in methods(item):
        raise ValueError('Select an active compatible material and process.')
    machine = db.session.get(Equipment, data.get('machine', type=int) or 0)
    if not machine or not machine.active or method not in machine.methods:
        raise ValueError('Select an active machine supporting that process.')
    if str(machine.version) != data.get(f'machine_version_{machine.id}'):
        raise ValueError('The machine changed. Reload and review it before recording a trial.')
    key = data.get('request_key', '')
    if not re.fullmatch('[0-9a-f]{32}', key):
        raise ValueError('Reload the trial form.')
    if data.get('outcome') not in ('passed', 'failed', 'retest'):
        raise ValueError('Record the outcome of the trial.')
    measurements = {}
    for field, label in methods(item)[method].items():
        value = data.get(field, '').strip()
        if not re.fullmatch(r'-?[0-9]{1,6}(?:\.[0-9]{1,4})?', value):
            raise ValueError(f'Enter a number for {label}.')
        number = Decimal(value)
        if (field != 'focus' and (number < 0 or (number == 0 and field != 'bed'))
                or field == 'power' and number > 100 or field == 'passes' and number % 1):
            raise ValueError(f'Check {label}.')
        measurements[label] = value
    if method != '3D Printing':
        if data.get('speed_unit') not in ('mm/s', 'mm/min') or data.get('air') not in ('On', 'Off'):
            raise ValueError('Record the speed unit and air assist setting.')
        measurements['Speed'] += ' ' + data['speed_unit']
        measurements['Air assist'] = data['air']
    details = dict(machine_id=machine.id, machine=machine.label, machine_version=machine.version,
        method=method, measurements=measurements, outcome=data['outcome'],
        preset=stock.clean(data.get('preset'), 'Profile name', 100, required=True),
        notes=stock.clean(data.get('notes'), 'Trial notes', 1000),
        item_version=item.version, material=item.name, profile=item.profile,
        filament=item.filament_type, colour=item.filament_colour,
        thickness=stock.quantity_text(item.sheet_thickness))
    if WorkshopHistory.query.filter_by(request_key=key).first():
        raise ValueError('This trial has already been recorded. Check its history before adding another.')
    record(item, 'trial', details, key)
