"""Shared, editable material defaults. A preset has no stock identity."""
from flask import current_app
from flask_login import current_user
from itsdangerous import URLSafeTimedSerializer
from sqlalchemy import select

from app import db
from . import library, service as stock, workshop_history
from .models import Item, MaterialPreset

PACK = {'pack_qty': 'Pack quantity', 'pack_unit': 'Pack unit', 'pack_price': 'Pack price (GBP)'}
SHEET = {'sheet_length': 'Sheet length (mm)', 'sheet_width': 'Sheet width (mm)',
         'sheet_thickness': 'Sheet thickness (mm)'}
NUMBERS = {*SHEET, 'pack_qty', 'pack_price', 'spool_grams'}


def labels(code):
    if code not in library.MATERIALS:
        raise ValueError('Choose a material type.')
    result = {'profile_' + k: library.LABELS[k] for k in library.fields(code)
              if k not in ('colour', 'hex', 'aliases')}
    if code == 'filament':
        result.update(filament_type='Filament type', spool_grams='Spool weight (g)')
    if code in ('sheet', 'wood', 'acrylic', 'paper', 'other'):
        result.update(SHEET)
    return dict(result, category='Category', supplier='Supplier', **PACK)


def extract(item, code):
    if item.kind != 'material':
        raise ValueError('Choose a raw material.')
    result = dict(profile_type=code, unit=item.unit)
    for key in labels(code):
        if key.startswith('profile_'):
            value = (item.profile or {}).get(key[8:])
        else:
            value = getattr(item, key)
            if key in NUMBERS:
                value = stock.quantity_text(value)
        if value:
            result[key] = value
    return result


def validate(data, code):
    unit = data.get('unit')
    if unit not in stock.UNITS:
        raise ValueError('Choose the stock unit.')
    fields = labels(code)
    values = dict(profile_type=code, unit=unit)
    profile = library.profile_from('material', {k: data[k] for k in fields if k in data} |
                                   {'profile_type': code}, None)
    for key, label in fields.items():
        if key.startswith('profile_'):
            value = profile.get(key[8:])
        elif key in NUMBERS:
            raw = data.get(key)
            number = (stock.cost_number(raw, label) if key == 'pack_price' else
                      stock.number(raw, label, optional=True, positive=True))
            value = stock.quantity_text(number)
        else:
            value = stock.clean(data.get(key), label, 160 if key == 'supplier' else 100)
        if value:
            values[key] = value
    if any(k in values for k in SHEET) and (unit != 'sheet' or not SHEET.keys() <= values.keys()):
        raise ValueError('Enter all three dimensions and use sheet stock.')
    if 'pack_qty' in values:
        values.setdefault('pack_unit', unit)
        stock.converted(stock.number(values['pack_qty'], 'Pack quantity'), values['pack_unit'], unit)
    elif 'pack_price' in values or 'pack_unit' in values:
        raise ValueError('Enter a pack quantity before setting its price or unit.')
    if len(values) == 2:
        raise ValueError('Enter at least one shared setting.')
    return values


def available():
    return db.session.scalars(select(MaterialPreset).where(MaterialPreset.active.is_(True))
                              .order_by(MaterialPreset.normalized)).all()


def candidates(preset):
    return db.session.scalars(select(Item).where(
        Item.kind == 'material', Item.active.is_(True), Item.unit == preset.defaults['unit'],
        Item.profile['type'].as_string() == preset.defaults['profile_type']).order_by(Item.name, Item.id)).all()


def changes(preset, selected, pricing):
    if not 1 <= len(selected) <= 100 or len(set(selected)) != len(selected):
        raise ValueError('Select between 1 and 100 distinct materials.')
    items = [i for i in candidates(preset) if str(i.id) in selected]
    if len(items) != len(selected) or not preset.active:
        raise ValueError('Selection changed or unavailable. Start a fresh review.')
    code = preset.defaults['profile_type']
    result = []
    for item in items:
        before = extract(item, code)
        delta = {}
        for key, label in labels(code).items():
            if key in PACK and not pricing:
                continue
            value = preset.defaults.get(key)
            if value is None:
                continue
            if value != before.get(key):
                delta[key] = dict(label=label, old=before.get(key, ''), new=value)
        if pricing and any(k in delta for k in ('pack_qty', 'pack_unit')) and 'pack_price' not in preset.defaults:
            raise ValueError('Set a preset price before changing pack sizes or exclude purchasing changes.')
        result.append(dict(id=item.id, version=item.version, name=item.name, barcode=item.identity.code, delta=delta))
    if not any(row['delta'] for row in result):
        raise ValueError('No changes for these materials.')
    return items, result


def review_token():
    return URLSafeTimedSerializer(current_app.secret_key, salt='review-material-preset-v1')


def signature(preset, rows, pricing):
    return stock.digest([current_user.get_id(), preset.id, preset.version, preset.defaults, rows, pricing])


def apply(preset, items, rows):
    for item, row in zip(items, rows, strict=True):
        if not row['delta']:
            continue
        profile = dict(item.profile)
        updates = {}
        for key, change in row['delta'].items():
            value = change['new']
            if key.startswith('profile_'):
                profile[key[8:]] = value
            else:
                updates[key] = (stock.cost_number(value) if key == 'pack_price' else
                                stock.number(value, key) if key in NUMBERS else value)
        if set(updates).intersection(workshop_history.PACK):
            workshop_history.price_change(item, {k: updates.get(k, getattr(item, k)) for k in workshop_history.PACK})
        workshop_history.record(item, 'preset', dict(name=preset.name, revision=preset.version,
            actor=current_user.get_id(), changes=row['delta'], item_version=item.version))
        item.profile = profile
        for key, value in updates.items():
            setattr(item, key, value)
        item.version += 1
