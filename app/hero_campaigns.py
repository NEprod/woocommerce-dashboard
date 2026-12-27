"""Local-only hero planning. No Shopify calls or scheduler side effects."""
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from urllib.parse import urlsplit
from uuid import uuid4
from zoneinfo import ZoneInfo

from flask import current_app
from app.inventory.images import optimise
from app.utils.atomic_files import atomic_write_text

LONDON = ZoneInfo('Europe/London')
INTERVALS = (15, 30, 60)
LIMIT = 512 * 1024


class CampaignError(ValueError):
    pass


def root():
    path = Path(current_app.instance_path) / 'hero-campaigns'
    if path.is_symlink():
        raise CampaignError('Hero storage must not be a symbolic link.')
    path.mkdir(mode=0o750, parents=True, exist_ok=True)
    return path


def _read():
    path = root() / 'campaigns.json'
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return {'version': 1, 'interval': 30, 'campaigns': []}, 'new'
    with os.fdopen(fd, 'rb') as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise CampaignError('Hero data must be a regular file.')
        raw = handle.read(LIMIT + 1)
    try:
        data = json.loads(raw)
        if (len(raw) > LIMIT or data['version'] != 1 or data['interval'] not in INTERVALS
                or not isinstance(data['campaigns'], list) or len(data['campaigns']) > 200):
            raise ValueError()
        for row in data['campaigns']:
            validate(row)
        if len({r['id'] for r in data['campaigns']}) != len(data['campaigns']) or sum(
                r['enabled'] and r['kind']=='fallback' for r in data['campaigns']) > 1:
            raise ValueError()
        for key in ('staged', 'previous'):
            if key in data:
                validate(data[key])
    except (ValueError, KeyError, TypeError, AttributeError):
        raise CampaignError('Local hero data is invalid. Restore a verified backup before editing.') from None
    return data, hashlib.sha256(raw).hexdigest()


def load():
    return _read()


@contextmanager
def edit(expected):
    fd = os.open(root() / '.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data, revision = _read()
        if revision != expected:
            raise CampaignError('Another save changed the schedule. Reload before saving; no changes were made.')
        yield data
        if len(data['campaigns']) > 200 or len({r['id'] for r in data['campaigns']}) != len(data['campaigns']):
            raise CampaignError('Campaign identities must be unique; at most 200 campaigns are supported.')
        for row in data['campaigns']:
            validate(row)
        if sum(r['enabled'] and r['kind'] == 'fallback' for r in data['campaigns']) > 1:
            raise CampaignError('Only one enabled fallback is allowed.')
        raw = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode()
        if len(raw) > LIMIT:
            raise CampaignError('The local campaign library is full.')
        atomic_write_text(root() / 'campaigns.json', raw.decode('utf-8'))


def image(upload):
    raw = optimise(upload)
    if raw is None:
        return None
    digest = hashlib.sha256(raw).hexdigest()
    path = root() / (digest + '.webp')
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o640)
    except FileExistsError:
        read_image(digest)
    else:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(raw); handle.flush(); os.fsync(handle.fileno())
    return digest


def read_image(digest):
    if not re.fullmatch('[0-9a-f]{64}', digest):
        raise CampaignError('Invalid image reference.')
    fd = os.open(root() / (digest + '.webp'), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise CampaignError('Hero artwork must be a regular file.')
        raw = handle.read(16 * 1024 * 1024 + 1)
    if len(raw) > 16 * 1024 * 1024 or hashlib.sha256(raw).hexdigest() != digest:
        raise CampaignError('The saved image is unavailable or changed. Upload it again.')
    return raw


def defaults():
    return dict(id=uuid4().hex, name='', kind='occasion', heading='', eyebrow='', body='',
                cta_label='', cta_url='', alt='', desktop=None, mobile=None, enabled=False,
                start_md='11-01', end_md='12-26', starts='', weeks=2)


def month_day(value):
    if not re.fullmatch(r'\d{2}-\d{2}', value or ''):
        raise CampaignError('Enter occasion dates as MM-DD, for example 11-01.')
    try:
        parsed = date.fromisoformat('2001-' + value)
    except ValueError:
        raise CampaignError('Choose a valid annual date. February 29 is not supported every year.') from None
    return parsed.month, parsed.day


def promotion_dates(row):
    try:
        start, end = date.fromisoformat(row['starts']), date.fromisoformat(row['ends'])
        if 2000 <= start.year <= end.year <= 2100 and 0 <= (end-start).days <= 365:
            return start, end
    except (KeyError, TypeError, ValueError):
        pass
    raise CampaignError('Choose an inclusive promotion window of 1 to 366 days between 2000 and 2100.')


def validate(row):
    if not re.fullmatch('[0-9a-f]{32}', row['id']):
        raise CampaignError('Invalid campaign identity.')
    for key, limit in [('name', 100), ('heading', 180), ('eyebrow', 100), ('body', 1500),
                       ('cta_label', 80), ('cta_url', 1000), ('alt', 250)]:
        if not isinstance(row[key], str) or len(row[key]) > limit:
            raise CampaignError(f'{key.replace("_", " ").title()} is too long.')
    if not row['name'].strip() or not row['heading'].strip():
        raise CampaignError('Enter a campaign name and heading.')
    if not isinstance(row.get('announcement',''), str) or len(row.get('announcement','')) > 160:
        raise CampaignError('Keep the announcement within 160 characters.')
    if any(type(row.get(k, False)) is not bool for k in ('featured','countdown')):
        raise CampaignError('Choose a valid display option.')
    if any(row.get(k,'centre') not in ('left','centre','right','top','bottom') for k in ('desktop_focus','mobile_focus')):
        raise CampaignError('Choose a supported artwork position.')
    if row['kind'] == 'promotion':
        window(row, None)
    if type(row['enabled']) is not bool or row['kind'] not in {'occasion', 'release', 'fallback','promotion'}:
        raise CampaignError('Choose a valid campaign type and schedule state.')
    if row['kind'] == 'occasion':
        month_day(row['start_md']); month_day(row['end_md'])
        from app.hero_occasions import validate_campaign
        validate_campaign(row)
    if row['kind'] == 'release':
        try:
            start = date.fromisoformat(row['starts'])
            if not 2000 <= start.year <= 2100:
                raise ValueError()
            if row['weeks'] not in (2, 4):
                raise ValueError()
        except (ValueError, TypeError):
            raise CampaignError('Choose a release start date and a 2 or 4 week run.') from None
    if bool(row['cta_label']) != bool(row['cta_url']):
        raise CampaignError('Enter both button text and destination, or leave both blank.')
    url = row['cta_url']
    if url:
        try:
            parsed = urlsplit(url)
        except ValueError:
            raise CampaignError('Enter a valid CTA destination.') from None
        if (any(c.isspace() or ord(c) < 32 for c in url) or '\\' in url
                or not (url.startswith('/') and not url.startswith('//')
                        or parsed.scheme == 'https' and parsed.hostname and not parsed.username and not parsed.password)):
            raise CampaignError('Use a /products/... or /collections/... path, or a full HTTPS link.')
    for key in ('desktop', 'mobile'):
        if row[key] is not None and not re.fullmatch('[0-9a-f]{64}', row[key]):
            raise CampaignError('Invalid image reference.')
        source=row.get(key+'_source')
        if source is not None and (not isinstance(source,str) or not re.fullmatch('[0-9a-f]{64}',source) or not row[key]):
            raise CampaignError('Invalid full-resolution hero source reference.')
    if row['enabled'] and (not row['desktop'] or not row['alt'].strip()):
        raise CampaignError('Add a desktop image and image description before including this campaign in the schedule.')


def from_form(form, old):
    row = dict(old)
    for key in ('name', 'kind', 'heading', 'eyebrow', 'body', 'cta_label', 'cta_url', 'alt', 'start_md', 'end_md', 'starts'):
        row[key] = form.get(key, '').strip()
    if row['kind']=='promotion':
        row['starts'] = form.get('promotion_start','')
        row['ends'] = form.get('promotion_end','')
        for key in ('start_time', 'stop_time'):
            row[key] = form.get(key, '').strip()
    else:
        row.pop('start_time', None)
        row.pop('stop_time', None)
    if 'announcement' in form:
        row['announcement'] = form.get('announcement','').strip()
        row['featured'] = form.get('featured')=='yes' and row['kind']!='fallback'
        row['countdown'] = form.get('countdown')=='yes' and row['kind']!='fallback'
        for role in ('desktop','mobile'):
            row[role+'_focus'] = form.get(role+'_focus','centre')
    row['enabled'] = form.get('enabled') == 'yes'
    try:
        row['weeks'] = int(form.get('weeks', 2))
    except ValueError:
        raise CampaignError('Choose a 2 or 4 week release run.') from None
    return row


def promotion_boundary(day, clock):
    if clock and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', clock):
        raise CampaignError('Choose a valid London time.')
    at = datetime.combine(day, time.fromisoformat(clock or '00:00'), LONDON)
    if at.utcoffset() != at.replace(fold=1).utcoffset():
        raise CampaignError('Choose a London time outside the skipped or repeated hour.')
    return at


def window(row, year):
    if row['kind']=='promotion':
        start, end = promotion_dates(row)
        first = promotion_boundary(start, row.get('start_time'))
        stop = row.get('stop_time')
        last = promotion_boundary(end if stop else end + timedelta(days=1), stop)
        if last <= first:
            raise CampaignError('Promotion must stop after it starts.')
        return first, last
    elif row['kind'] == 'release':
        start = date.fromisoformat(row['starts'])
        end = start + timedelta(weeks=row['weeks'])
    else:
        start = date(year, *month_day(row['start_md']))
        end = date(year + (row['end_md'] < row['start_md']), *month_day(row['end_md'])) + timedelta(days=1)
    return datetime.combine(start, time(), LONDON), datetime.combine(end, time(), LONDON)


def timing(row, at):
    if not row['enabled']:
        return {'label': 'Paused / draft', 'start': None, 'end': None}
    if row['kind'] == 'fallback':
        return {'label': 'Fallback', 'start': None, 'end': None}
    from app.hero_occasions import LIBRARY, moving
    if row['kind']=='occasion' and row.get('occasion_id') and moving(LIBRARY[row['occasion_id']]):
        windows=[(datetime.combine(date.fromisoformat(w['start']),time(),LONDON),
                  datetime.combine(date.fromisoformat(w['end'])+timedelta(days=1),time(),LONDON))
                 for w in row.get('occasion_windows',{}).values()]
        if not windows:
            return {'label':'Year approval needed','start':None,'end':None}
    else:
        windows = [window(row, at.year)] if row['kind'] in ('release','promotion') else [window(row, y) for y in (at.year-1, at.year, at.year+1)]
    for start, end in windows:
        if start <= at < end:
            return {'label': 'Eligible locally', 'start': start, 'end': end}
    future = [(start, end) for start, end in windows if start > at]
    if future:
        start, end = min(future)
        return {'label': 'Upcoming', 'start': start, 'end': end}
    start,end=max(windows)
    return {'label': 'Year approval needed' if row.get('occasion_id') and row['kind']=='occasion' else 'Expired', 'start': start, 'end': end}


def schedule(data, at=None):
    at = (at or datetime.now(timezone.utc)).astimezone(LONDON)
    entries = [{'row': row, **timing(row, at)} for row in data['campaigns']]
    eligible = [item['row'] for item in entries if item['label'] == 'Eligible locally']
    featured = [r for r in eligible if r.get('featured')]
    if featured:
        for entry in entries:
            if entry['label']=='Eligible locally' and not entry['row'].get('featured'):
                entry['label']='Waiting for priority campaign'
        eligible = featured
    fallback = next((r for r in data['campaigns'] if r['enabled'] and r['kind'] == 'fallback'), None)
    seconds = data['interval'] * 60
    slot = int(at.timestamp()) // seconds
    selected = eligible[slot % len(eligible)] if eligible else fallback
    boundaries = [item[key] for item in entries for key in ('start', 'end') if item[key] and item[key] > at]
    if len(eligible) > 1:
        boundaries.append(datetime.fromtimestamp((slot + 1) * seconds, LONDON))
    return dict(at=at, entries=entries, eligible=eligible, selected=selected,
                next_change=min(boundaries,key=lambda d:d.timestamp()) if boundaries else None,
                ends=next((e['end'] for e in entries if e['row'] is selected),None), interval=data['interval'])


def rotation_preview(data, at):
    """Walk actual eligibility boundaries and UTC rotation slots for the next 24 hours."""
    until = at.astimezone(timezone.utc) + timedelta(days=1)
    cursor = at.astimezone(timezone.utc)
    rows = []
    while cursor < until:
        view = schedule(data, cursor)
        selected = view['selected']
        change = view['next_change']
        end = min(change.astimezone(timezone.utc), until) if change else until
        if end <= cursor:
            raise CampaignError('The next rotation time could not be resolved.')
        reason = ('Gap' if not selected else 'Fallback' if selected['kind'] == 'fallback'
                  else 'Rotation' if len(view['eligible']) > 1 else 'Scheduled')
        if rows and rows[-1]['selected'] == selected and rows[-1]['reason'] == reason:
            rows[-1]['end'] = end.astimezone(LONDON)
        else:
            rows.append(dict(start=cursor.astimezone(LONDON), end=end.astimezone(LONDON),
                             selected=selected, reason=reason))
        cursor = end
    return rows
