"""Workshop vocabulary and optional descriptive profiles, independent of the stock ledger."""
from decimal import Decimal
import re
import unicodedata

from sqlalchemy import select

from app import db
from .models import WorkshopChoice
from .service import clean

MATERIALS = {
    'filament': '3D printing · Filament', 'wood': 'Laser · Wood',
    'acrylic': 'Laser · Acrylic', 'sheet': 'Other sheet material',
    'paper': 'Paper & card', 'resin': 'Resin', 'consumable': 'Consumable',
    'other': 'Other material',
}
COMPONENTS = {
    'switch': 'Switch', 'magnet': 'Magnet', 'fastener': 'Fastener',
    'electronic': 'Electronic part', 'fitting': 'Fitting', 'packaging': 'Packaging',
    'printed': '3D printed part', 'cut': 'Laser cut part', 'assembly': 'Subassembly',
    'other_part': 'Other component',
}
PURCHASED_FIELDS = {
    'adhesive': ('brand', 'adhesive_type', 'container_size'),
    'switch': ('brand', 'part', 'switch_type', 'rating', 'colour'),
    'magnet': ('shape', 'grade', 'diameter', 'width', 'length', 'depth'),
    'fastener': ('thread', 'diameter', 'length', 'finish'),
    'electronic': ('brand', 'part', 'rating'),
    'fitting': ('part', 'diameter', 'size', 'finish'),
    'packaging': ('size', 'colour', 'weight', 'part_material'),
    'printed': ('part', 'size', 'colour', 'hex', 'finish', 'part_material'),
    'cut': ('part', 'width', 'length', 'depth', 'finish', 'colour', 'part_material'),
    'assembly': ('brand', 'part'),
    'other_part': ('brand', 'part', 'size'),
}
PURCHASED = COMPONENTS | {'adhesive': 'Glue / adhesive'}
TYPES = MATERIALS | PURCHASED


def profile_types(kind):
    if kind == 'material':
        return MATERIALS
    return PURCHASED if kind == 'purchased' else COMPONENTS


LABELS = {
    'brand': 'Brand', 'range': 'Product range', 'finish': 'Finish',
    'hex': 'Colour HEX', 'aliases': 'Alternative HEX codes (comma separated)', 'colour': 'Colour name', 'diameter': 'Diameter (mm)',
    'tare': 'Empty spool (g)', 'nozzle': 'Nozzle (°C)', 'bed': 'Bed (°C)',
    'dry_temp': 'Drying (°C)', 'dry_hours': 'Drying time (hours)',
    'species': 'Wood species', 'board': 'Board construction', 'acrylic': 'Acrylic type',
    'grade': 'Grade', 'gsm': 'Paper weight (g/m²)', 'part': 'Part reference',
    'size': 'Size / dimensions', 'rating': 'Electrical rating', 'thread': 'Thread',
    'shape': 'Shape', 'width': 'Width (mm)', 'length': 'Length (mm)',
    'depth': 'Thickness (mm)', 'weight': 'Unit weight (g)',
    'adhesive_type': 'Adhesive type', 'container_size': 'Container size (e.g. 15 ml)',
    'switch_type': 'Switch type', 'part_material': 'Part material',
}
CHOICES = {k: LABELS[k] for k in ('brand', 'range', 'finish', 'species', 'board', 'acrylic', 'colour')}
CHOICES.update(filament_type='Filament type', supplier='Supplier', category='Category')
STARTERS = {
    'filament_type': ['PLA', 'PETG', 'ABS', 'ASA', 'TPU', 'PA', 'PC', 'PVA'],
    'species': ['Birch', 'Poplar', 'Bamboo', 'Oak', 'Mixed', 'Unspecified'],
    'board': ['Plywood', 'Solid wood', 'MDF', 'Veneer', 'Mixed board'],
    'acrylic': ['Cast', 'Extruded', 'Mirror'],
    'finish': ['Matte', 'Gloss', 'Silk', 'Satin', 'Translucent', 'Natural'],
}
NUMBERS = {'diameter', 'tare', 'nozzle', 'bed', 'dry_temp', 'dry_hours', 'gsm',
           'width', 'length', 'depth', 'weight'}
EXTRA = {
    'filament': ('aliases', 'diameter', 'tare', 'nozzle', 'bed', 'dry_temp', 'dry_hours'),
    'wood': ('species', 'board', 'grade'), 'acrylic': ('acrylic',),
    'paper': ('gsm', 'size'), 'sheet': ('grade',), 'resin': ('grade',),
    'consumable': ('size',), 'other': ('size',),
    'switch': ('rating',), 'electronic': ('rating',), 'magnet': ('shape', 'diameter', 'grade'),
    'fastener': ('thread', 'diameter'), 'fitting': ('diameter',),
}


def fields(code, kind=None):
    if kind == 'purchased' or code == 'adhesive':
        return PURCHASED_FIELDS.get(code, ())
    if not code:
        return ()
    common = ('brand', 'range', 'finish', 'hex')
    if code != 'filament':
        common += ('colour',)
    if code in COMPONENTS:
        common += ('part', 'width', 'length', 'depth', 'weight')
    return common + EXTRA.get(code, ())


def recipe_description(material):
    """Display the selected raw stock without copying it onto the finished part."""
    profile = material.profile or {}
    polymer, series = material.filament_type, profile.get('range')
    if polymer and series and (series.casefold() + ' ').startswith(polymer.casefold() + ' '):
        polymer = None
    parts = [profile.get('brand'), polymer, series,
             profile.get('species'), profile.get('board'), profile.get('acrylic'),
             profile.get('finish'), profile.get('colour') or material.filament_colour,
             profile.get('hex')]
    return ' · '.join(dict.fromkeys(part for part in parts if part))


def normalize(value):
    return ' '.join(unicodedata.normalize('NFKC', value).split()).casefold()


def choices():
    options = {key: {normalize(s): s for s in STARTERS.get(key, ())} for key in CHOICES}
    for field, label in db.session.execute(select(WorkshopChoice.field, WorkshopChoice.label)
                                          .where(WorkshopChoice.active.is_(True))):
        options[field][normalize(label)] = label
    return {key: sorted(rows.values(), key=str.casefold) for key, rows in options.items()}


def profile_from(kind, data, old):
    code = data.get('profile_type', '')
    if code and code not in profile_types(kind):
        raise ValueError('Choose a valid type for this item.')
    if old and old['type'] != code and data.get('confirm_profile') != 'yes':
        raise ValueError('Confirm the change of type. Only fields shared with the new type will be retained.')
    if not code:
        return None
    result = {'type': code}
    allowed = fields(code, kind)
    if kind == 'purchased' and old and old['type'] == code:
        # Historical descriptions stay intact on ordinary edits. Only accept
        # changes to fields offered by the selected component type.
        result.update({k: v for k, v in old.items() if k not in allowed})
    for key in allowed:
        label = LABELS[key]
        value = clean(data.get('profile_' + key, (old or {}).get(key)), label, 180 if key == 'aliases' else 100)
        if not value:
            continue
        if key == 'hex':
            if not re.fullmatch('#?[0-9a-fA-F]{6}', value):
                raise ValueError('Enter six hexadecimal digits for the colour, for example #315542.')
            value = '#' + value.lstrip('#').upper()
        if key == 'aliases':
            codes = list(dict.fromkeys(re.split(r'[,;\s]+', value.upper())))
            if len(codes) > 16 or any(not re.fullmatch('#?[0-9A-F]{6}', c) for c in codes):
                raise ValueError('Use up to 16 alternative six-digit HEX colours separated by commas.')
            codes = list(dict.fromkeys('#' + c.lstrip('#') for c in codes))
            if result.get('hex') in codes:
                raise ValueError('Remove the primary colour from alternative HEX codes.')
            value = ', '.join(codes)
        if key in NUMBERS:
            if not re.fullmatch(r'[0-9]{1,6}(?:\.[0-9]{1,4})?', value):
                raise ValueError(f'{label} requires a non-negative number with up to four decimal places.')
            if not Decimal(value) and key not in {'bed', 'tare', 'dry_temp'}:
                raise ValueError(f'{label} must be greater than zero.')
        result[key] = value
    return result


def comparable_price(item):
    """Current pack basis only. Do not infer mass from spools or area from pieces."""
    from decimal import ROUND_HALF_UP, localcontext
    from .service import SCALE, rate
    if item.kind != 'material' or not item.profile:
        return ''
    try:
        price = rate(item)
    except ValueError:
        return ''
    if price is None:
        return ''
    if item.unit in ('g', 'kg'):
        cost = price * (1000 if item.unit == 'g' else 1)
        unit = 'kg'
    elif item.unit == 'sheet' and item.sheet_length and item.sheet_width:
        cost = price * (1000 * SCALE) ** 2 / (item.sheet_length * item.sheet_width)
        unit = 'm²'
    else:
        return ''
    if 0 < cost < Decimal('0.01'):
        return f'Under £0.01 per {unit}'
    with localcontext() as context:
        context.prec = 40
        return f'£{cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)} per {unit}'
