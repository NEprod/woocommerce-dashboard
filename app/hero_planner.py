"""Local planning only. No Shopify transport or background tasks."""
import calendar
from datetime import date, datetime, time, timedelta
from io import BytesIO
from uuid import uuid4

from PIL import Image

from app import hero_artwork, hero_campaigns as heroes, hero_occasions, hero_shopify


def london_time(raw):
    try:
        at = datetime.strptime(raw, '%Y-%m-%dT%H:%M').replace(tzinfo=heroes.LONDON)
        if 2000 <= at.year <= 2100 and at.utcoffset() == at.replace(fold=1).utcoffset():
            return at
    except (TypeError, ValueError):
        pass
    raise heroes.CampaignError('Choose an unambiguous Europe/London time between 2000 and 2100, outside the clock-change gap/repeated hour.')


def month_view(data, raw):
    try:
        first = date.fromisoformat(raw+'-01')
        if not 2000 <= first.year <= 2100:
            raise ValueError()
    except ValueError:
        raise heroes.CampaignError('Choose a calendar month from 2000 to 2100.') from None
    days = []
    for day in calendar.Calendar().itermonthdates(first.year,first.month):
        if day.month != first.month:
            days.append(None)
            continue
        view = heroes.schedule(data, datetime.combine(day,time(12),heroes.LONDON))
        rows = view['eligible']
        waiting = [e['row'] for e in view['entries'] if e['label']=='Waiting for priority campaign']
        days.append(dict(date=day, rows=rows, waiting=waiting, selected=view['selected']))
    last = first.replace(day=calendar.monthrange(first.year,first.month)[1])
    return dict(first=first, days=days, before=first-timedelta(days=1), after=last+timedelta(days=1),
                gaps=sum(bool(d and not d['selected']) for d in days))


def find(data, identity):
    for row in data['campaigns']:
        if row['id']==identity:
            return row
    raise heroes.CampaignError('Campaign unavailable. Reload the planner.')


def move(row, raw):
    if row['kind'] not in ('release','promotion'):
        raise heroes.CampaignError('Review recurring and approved occasion dates in the campaign editor.')
    try:
        new = date.fromisoformat(raw)
        if row['kind']=='promotion':
            start, end = heroes.promotion_dates(row)
            row['ends'] = (new+(end-start)).isoformat()
        row['starts'] = new.isoformat()
    except (ValueError, TypeError, OverflowError):
        raise heroes.CampaignError('Choose a valid new start date.') from None
    heroes.validate(row)


def duplicate(row, year):
    """Share local image bytes only. No remote receipts or date approvals are copied."""
    if not 2000 <= year <= 2100:
        raise heroes.CampaignError('Choose a year between 2000 and 2100.')
    copy = dict(row, id=uuid4().hex, enabled=False, name=row['name'][:88]+' · '+str(year))
    key = copy.pop('occasion_id',None)
    copy.pop('occasion_windows',None)
    if key and hero_occasions.moving(hero_occasions.LIBRARY[key]):
        copy.update(occasion_id=key,occasion_windows={})
    elif row['kind']=='occasion':
        start,end = heroes.window(row,year)
        copy.update(kind='promotion',starts=start.date().isoformat(), ends=(end.date()-timedelta(days=1)).isoformat())
    elif row['kind'] in ('release','promotion'):
        start = date.fromisoformat(row['starts'])
        # Keep the duration across leap years and never roll a date into March.
        new = start.replace(year=year,day=min(start.day,calendar.monthrange(year,start.month)[1]))
        move(copy,new.isoformat())
    heroes.validate(copy)
    return copy


def missing_artwork(row):
    """Quick library check. Rehearsal verifies bytes and dimensions on demand."""
    problems = []
    if not row.get('desktop'):
        problems.append('Missing desktop artwork')
    if not row['alt'].strip():
        problems.append('Missing image description')
    for role in ('desktop', 'mobile'):
        for key, prefix in ((role, ''), (role+'_source', 'source-')):
            if row.get(key):
                path = heroes.root() / (prefix + row[key] + '.webp')
                if path.is_symlink() or not path.is_file():
                    problems.append('Missing ' + key.replace('_', ' '))
    return problems


def artwork(row):
    facts, problems = [], []
    for role in ('desktop','mobile'):
        if not row.get(role):
            if role=='desktop':
                problems.append('Desktop artwork is missing.')
            continue
        try:
            raw = heroes.read_image(row[role])
            master = row.get(role+'_source')
            if master:
                raw = hero_artwork.read(master)
            with Image.open(BytesIO(raw)) as image:
                width,height = image.size
                image.verify()
            facts.append(dict(role=role, width=width,height=height,master=bool(master)))
        except (OSError,ValueError,SyntaxError):
            problems.append(role.title()+' artwork is missing or changed. Reselect the original.')
    if not row.get('alt','').strip():
        problems.append('Add an image description.')
    return facts, problems


def rehearse(data, form):
    if form.get('action')=='restore':
        target=data.get('previous')
        if not target:
            raise heroes.CampaignError('There is no earlier local preview to restore.')
    elif form.get('action')=='stage':
        at=london_time(form.get('when'))
        target=heroes.schedule(data,at)['selected']
        if not target or target['id']!=form.get('campaign'):
            raise heroes.CampaignError('The selection changed. Preview the schedule again.')
    else:
        raise heroes.CampaignError('Choose a local preview action.')
    _, errors=artwork(target)
    if errors:
        raise heroes.CampaignError(' '.join(errors))
    if data.get('staged')==target:
        raise heroes.CampaignError('This version is already staged.')
    if data.get('staged'):
        data['previous']=data['staged']
    data['staged']=target.copy()


def handoff(row, state, configured):
    facts, errors=artwork(row)
    store=state.get('store') or {}
    matched=bool(store.get('id') and store['id']==configured.get('shop_id') and
                 store.get('domain')==configured.get('domain'))
    if not matched:
        errors.append('Confirm the storefront and saved shop identity together before using file IDs.')
    fields=[]
    for key,label,kind in hero_shopify.FIELDS:
        if kind=='file_reference':
            role=key.split('_')[0]
            asset=hero_shopify.current_asset(row,role,state)
            value=None
            if row.get(role):
                if matched and asset and asset.get('status')=='ready' and asset.get('id') and asset.get('url'):
                    value=asset['id']
                else:
                    errors.append(role.title()+' file needs verified Shopify readback.')
                    value='Awaiting verified file'
            else:
                value='Review desktop fallback'
        else:
            value=row['alt' if key=='image_alt' else key]
        fields.append(dict(key=key,label=label,value=value,defined=bool(matched and state['definitions'].get(key))))
    if not all(f['defined'] for f in fields):
        errors.append('Verify all eight definitions before proceeding.')
    if row.get('cta_url','').startswith('/'):
        errors.append('Confirm the public storefront domain before converting the relative button link to a full URL.')
    if row.get('announcement') or row.get('countdown') or any(row.get(role+'_focus','centre')!='centre' for role in ('desktop','mobile')):
        errors.append('Announcement, countdown or crop position needs a separate theme decision beyond the eight fields.')
    return dict(fields=fields, facts=facts, errors=errors)
