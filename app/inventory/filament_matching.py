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


def brand_key(value):
    value = re.sub(r'[\s_-]+', '', value.casefold())
    if value in ('bambu', 'bambulab', 'bbl'):
        return 'bambulab'
    return '' if value in ('generic', 'unknown', 'default', 'n/a') else value


def profile_brand(profile):
    head = profile.split('@', 1)[0]
    polymer = POLYMER.search(head.upper())
    return brand_key(head[:polymer.start()]) if polymer else ''


def range_key(profile):
    """Compare full attributes for user-defined ranges without exposing notes."""
    text = profile.upper().split('@', 1)[0].strip()
    polymer = POLYMER.search(text)
    if polymer:
        text = text[polymer.end():]
    return re.sub(r'[\s_-]+', ' ', text).strip().removesuffix(' COPY').replace('HIGH FLOW', 'HF')


def suggestions(plates):
    """Expose matching facts only. Never send notes, supplier data or stock to the browser."""
    inventory, brands, ranges = {}, {}, {}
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
        aliases = set(ALTERNATIVE.findall(notes.upper()))
        if profile:
            ranges[iid] = range_key(profile.get('range', ''))
            brands[iid] = brand_key(profile.get('brand', ''))
            aliases.update(HEX.findall(profile.get('aliases', '').upper()))
        info['aliases'] = sorted(aliases)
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
            vendor = brand_key(slot.get('vendor', ''))
            inferred = profile_brand(slot['profile'])
            brand = vendor or inferred
            source_range = range_key(slot['profile'])
            if vendor and inferred and vendor != inferred:
                source['conflict'] = True
            candidates = list(dict.fromkeys(primary + alternatives))
            blocked = []
            ranked = {}
            for iid in candidates:
                series = inventory[iid]['series']
                name = brands.get(iid, '')
                saved_range = ranges.get(iid, '')
                same_range = bool(saved_range and source_range == saved_range)
                range_conflict = bool(source['series'] and series and series != source['series'])
                if (source['conflict'] or (brand and name and name != brand)
                        or (iid in ranges and range_conflict)):
                    blocked.append(iid)
                    continue
                rank = (iid in primary, bool(brand and name == brand), same_range,
                        bool(source['series'] and series == source['series']))
                ranked.setdefault(rank, []).append(iid)
            rank = max(ranked, default=None)
            best = ranked.get(rank, [])
            if len(best) == 1:
                status = ('alternative' if not rank[0] else 'exact' if rank[2] or rank[3] else 'suggested')
            else:
                status = 'ambiguous' if best else 'missing'
            slot['match'] = dict(id=best[0] if len(best)==1 else '', status=status,
                                 candidates=candidates, blocked=blocked,
                                 brand_match=bool(rank and rank[1] and len(best)==1))
    return inventory
