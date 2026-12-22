"""Conservative, read-only matching for Bambu plate imports."""
import re
from collections import defaultdict

from .models import Item

# Require whole polymer names. PETG, PET and PLA are distinct even if the colour is identical.
POLYMER = re.compile(r'(?<![A-Z0-9])(?:PET[ -]?G|PLA|PET|ABS|ASA|TPU|PVA|PC|PA6|PA12|PA|PPS|PEI)(?![A-Z0-9])')
RANGE = re.compile(r'^[\s_-]*(BASIC|MATTE|SILK\+?|HF|HIGH FLOW|CF|GF|TRANSLUCENT|METAL|MARBLE|WOOD|GLOW|SPARKLE|TOUGH\+?|AERO|RAPID|95A|90A|85A)(?![A-Z0-9+])')
HEX = re.compile(r'(?:#|\bHEX\s*[:=]\s*#?)([0-9A-F]{6})(?![0-9A-Z])')


ALTERNATIVE = re.compile(r'\b(?:MATCH|ALTERNATIVE)\s+HEX\s*[:=]\s*#?([0-9A-F]{6})(?![0-9A-Z])', re.I)


def identity(fields, colours):
    types, ranges, codes = set(), set(), set()
    for field in fields:
        text = field.upper().split('@', 1)[0]
        for token in POLYMER.finditer(text):
            types.add(re.sub('[ -]', '', token.group()))
            series = RANGE.match(text[token.end():])
            if series:
                ranges.add(series[1].replace('HIGH FLOW', 'HF'))
    for value in colours:
        value = value.strip().upper()
        codes.update(HEX.findall(value))
        if re.fullmatch('[0-9A-F]{6}', value):
            codes.add(value)
    return dict(polymer=next(iter(types), '') if len(types)==1 else '',
                series=next(iter(ranges), '') if len(ranges)==1 else '',
                hex=next(iter(codes), '') if len(codes)==1 else '',
                conflict=len(types)>1 or len(codes)>1 or len(ranges)>1)


def suggestions(plates):
    """Expose matching facts only. Never send notes, supplier data or stock to the browser."""
    inventory = {}
    groups = defaultdict(list)
    substitutes = defaultdict(list)
    materials = Item.query.with_entities(Item.id, Item.description, Item.profile, Item.filament_type).filter(
        Item.kind=='material', Item.active.is_(True), Item.unit.in_(['g','kg']))
    for item_id, notes, profile, polymer in materials:
        if profile and profile['type'] != 'filament':
            continue
        primary_notes = ALTERNATIVE.sub('', notes)
        if profile:
            # Conflicting notes or structured data must never pick a spool.
            material = f"{polymer} {profile.get('range', '')}"
            info = identity((primary_notes, material), (primary_notes, profile.get('hex', '')))
        else:
            info = identity((primary_notes,), (primary_notes,))
        iid = str(item_id)
        inventory[iid] = info
        info['aliases'] = sorted(set(ALTERNATIVE.findall(notes.upper())))
        if info['polymer'] and not info['conflict']:
            if info['hex']:
                groups[info['polymer'],info['hex']].append(iid)
            for code in info['aliases']:
                if code!=info['hex']:
                    substitutes[info['polymer'],code].append(iid)
    for plate in plates:
        for slot in plate['materials']:
            source = identity((slot['type'],slot['profile']), (slot['color'],))
            slot['identity'] = source
            key = source['polymer'], source['hex']
            primary = [] if source['conflict'] else groups[key]
            alternatives = [] if source['conflict'] else substitutes[key]
            exact = [i for i in primary if source['series'] and inventory[i]['series']==source['series']]
            best = exact or primary or alternatives
            if len(best)==1:
                status = 'exact' if exact else 'suggested' if primary else 'alternative'
            else:
                status = 'ambiguous' if best else 'missing'
            slot['match'] = dict(id=best[0] if len(best)==1 else '', status=status,
                                 candidates=primary + alternatives)
    return inventory
