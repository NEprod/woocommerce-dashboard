"""Local occasion recommendations. Never writes campaigns or contacts Shopify.

Rules are deterministic; only two allowlisted organiser pages are fetched. Dates
not published there remain unconfirmed, rather than being guessed by a scraper.
"""
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
import fcntl
import hashlib
import html
import json
import os
import re
import stat
import time

from flask import current_app
from app import hero_campaigns as heroes
from app.utils.atomic_files import atomic_write_text


def preset(key, label, rule, lead, finish=0, source='', **extra):
    return dict(id=key, label=label, rule=rule, lead=lead, finish=finish, source=source, **extra)


GOV = 'https://www.gov.uk/school-term-holiday-dates'
UK = 'https://www.timeanddate.com/holidays/uk/'
BOOK = 'https://www.worldbookday.com/about-us/frequently-asked-questions/'
TEACHER = 'https://thankateacher.co.uk/thankateacherday/'
PRESETS = [
    preset('new-year', "New Year's Day", '01-01', 17),
    preset('burns', 'Burns Night', '01-25', 21),
    preset('lunar-new-year', 'Lunar New Year', 'manual', 28, source=UK, seed={2027:'2027-02-06'}),
    preset('valentine', "Valentine's Day", '02-14', 35),
    preset('st-david', "St David's Day", '03-01', 28),
    preset('world-book', 'World Book Day · UK', 'organiser', 31, source=BOOK, seed={2027:'2027-03-04'}),
    preset('mother', "Mother's Day · UK", 'mother', 42),
    preset('st-patrick', "St Patrick's Day", '03-17', 30),
    preset('easter', 'Easter', 'easter', 42, 1),
    preset('st-george', "St George's Day", '04-23', 28),
    preset('wedding', 'Wedding season', '03-01', 0, 213, season=True),
    preset('summer', 'Summer & travel', '05-01', 0, 122, season=True),
    preset('thank-teacher', 'National Thank a Teacher Day', 'organiser', 42, source=TEACHER, seed={2027:'2027-06-16'}),
    preset('father', "Father's Day · UK", 'father', 35),
    preset('teacher-summer', 'End-of-year teacher gifts', 'school-summer', 42, source=GOV),
    preset('leavers', 'School leavers & nursery graduation', 'school-summer', 56, source=GOV),
    preset('graduation', 'College / university graduation', 'manual', 42),
    preset('back-school', 'Back to school & first day', 'school-autumn', 42, source=GOV),
    preset('autumn', 'Autumn season', '09-01', 0, 90, season=True),
    preset('grandparents', "Grandparents' Day · UK", 'grandparents', 28),
    preset('diwali', 'Diwali', 'manual', 42, source=UK, seed={2027:'2027-10-29'}),
    preset('halloween', 'Halloween', '10-31', 46),
    preset('bonfire', 'Bonfire Night', '11-05', 28),
    preset('christmas-decor', 'Christmas decorations', '12-25', 85),
    preset('advent', 'Advent calendars · 1 December', '12-01', 47),
    preset('christmas-gifts', 'Christmas gifts', '12-25', 71),
    preset('teacher-christmas', 'Christmas teacher gifts', 'school-christmas', 42, source=GOV),
    preset('christmas-eve', 'Christmas Eve boxes', '12-24', 53),
    preset('black-friday', 'Black Friday & Cyber Monday', 'black-friday', 7, 3),
    preset('st-andrew', "St Andrew's Day", '11-30', 29),
    preset('small-business', 'Small Business Saturday · UK', 'small-business', 14,
           source='https://smallbusinesssaturdayuk.com/media-information'),
    preset('boxing', 'Boxing Day / year-end sale', '12-26', 0, 5),
    preset('new-year-eve', "New Year's Eve", '12-31', 30),
]
LIBRARY = {p['id']: p for p in PRESETS}
REMINDERS = (120, 90, 60, 30, 14)
SCHOOL_LABELS = {'school-summer':'Summer term ends', 'school-autumn':'Autumn term begins',
                 'school-christmas':'Christmas term ends'}


def moving(p):
    return not re.fullmatch(r'\d{2}-\d{2}', p['rule'])


def defaults():
    return dict(version=1, enabled=True, configured=False, local_hours=24, source_days=7,
                school_name='', school_source='', rules={}, dates={}, verified={},
                last_local=None, last_source=None, history=[])


def validate(data):
    if (data['version'] != 1 or type(data['enabled']) is not bool or type(data['configured']) is not bool
            or data['local_hours'] not in (12,24,48) or data['source_days'] not in (7,14,30)
            or len(data['school_name']) > 120 or len(data['school_source']) > 500
            or len(data['dates']) > 150 or len(data['history']) > 20):
        raise ValueError('Invalid occasion settings.')
    if data['school_source'] and not re.fullmatch(r'https://[^\s<>"\\]+', data['school_source']):
        raise ValueError('Use an HTTPS council/school source link.')
    for key, rule in data['rules'].items():
        if key not in LIBRARY or not (0 <= rule['lead'] <= 180 and -60 <= rule['finish'] <= 365):
            raise ValueError('Invalid recommendation timing.')
    for key, value in {**data['dates'], **data['verified']}.items():
        name, year = key.rsplit(':',1)
        if name not in LIBRARY and name not in SCHOOL_LABELS:
            raise ValueError('Unknown occasion.')
        parsed = date.fromisoformat(value)
        if str(parsed.year) != year or not 2000 <= parsed.year <= 2100:
            raise ValueError('Date must belong to the selected year.')
    for key in ('last_local','last_source'):
        if data[key] is not None and not isinstance(data[key], (int,float)):
            raise ValueError('Invalid check time.')


def load():
    try:
        fd = os.open(heroes.root()/'occasions.json', os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return defaults(), 'new'
    with os.fdopen(fd,'rb') as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise heroes.CampaignError('Occasion settings must be a regular file.')
        raw = handle.read(heroes.LIMIT+1)
    try:
        if len(raw) > heroes.LIMIT:
            raise ValueError()
        data = json.loads(raw); validate(data)
    except (KeyError, TypeError, ValueError, AttributeError):
        raise heroes.CampaignError('Occasion settings are invalid. Restore a verified backup before editing.') from None
    return data, hashlib.sha256(raw).hexdigest()


@contextmanager
def edit(expected=None):
    fd = os.open(heroes.root()/'.occasion-lock', os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd,'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data, revision = load()
        if expected is not None and expected != revision:
            raise heroes.CampaignError('Occasion settings changed. Reload before saving; campaigns were not changed.')
        original=json.dumps(data,sort_keys=True)
        yield data
        try:
            validate(data)
        except (KeyError, TypeError, ValueError) as exc:
            raise heroes.CampaignError(str(exc)) from None
        if json.dumps(data,sort_keys=True)==original and revision!='new': return
        raw = json.dumps(data, ensure_ascii=False, indent=2)+'\n'
        if len(raw.encode()) > heroes.LIMIT:
            raise heroes.CampaignError('Occasion settings storage is full.')
        atomic_write_text(heroes.root()/'occasions.json',raw)


def easter(year):
    # Gregorian computus; only the civil date is used, never bank-holiday substitutes.
    a=year%19; b=year//100; c=year%100; d=b//4; e=b%4; f=(b+8)//25
    g=(b-f+1)//3; h=(19*a+b-d-g+15)%30; i=c//4; k=c%4
    l=(32+2*e+2*i-h-k)%7; m=(a+11*h+22*l)//451
    n=h+l-7*m+114
    return date(year,n//31,n%31+1)


def weekday(year, month, day, nth):
    first=date(year,month,1)
    return first+timedelta(days=(day-first.weekday())%7+7*(nth-1))


def recommendation(key, year, config):
    p=LIBRARY[key]; rule=p['rule']; anchor=None; status='Calculated locally'
    manual_key=(rule if rule in SCHOOL_LABELS else key)+':'+str(year)
    if rule in ('manual','organiser') or rule in SCHOOL_LABELS:
        saved=config['dates'].get(manual_key)
        verified=config['verified'].get(key+':'+str(year)) if rule=='organiser' else None
        seeded=p.get('seed',{}).get(year)
        value=saved or verified or seeded
        anchor=date.fromisoformat(value) if value else None
        status=('Manually confirmed' if saved else 'Organiser date' if verified or (seeded and rule=='organiser')
                else 'Provisional · confirm date' if seeded else 'Date not confirmed')
    elif rule=='easter': anchor=easter(year)
    elif rule=='mother': anchor=easter(year)-timedelta(days=21)
    elif rule=='father': anchor=weekday(year,6,6,3)
    elif rule=='grandparents': anchor=weekday(year,10,6,1)
    elif rule=='black-friday': anchor=weekday(year,11,3,4)+timedelta(days=1)
    elif rule=='small-business': anchor=weekday(year,12,5,1)
    else: anchor=date.fromisoformat(f'{year}-{rule}'); status='Fixed annual date / season'
    timing=config['rules'].get(key,p)
    start=anchor-timedelta(days=timing['lead']) if anchor else None
    end=anchor+timedelta(days=timing['finish']) if anchor else None
    # Seasonal finish is an explicit month/day, independent of leap years.
    if timing['finish']==p['finish']:
        if key=='wedding' and end: end=date(year,9,30)
        if key=='summer' and end: end=date(year,8,31)
        if key=='autumn' and end: end=date(year,11,30)
    result=dict(id=key,label=p['label'],year=year,anchor=anchor.isoformat() if anchor else '',
                start=start.isoformat() if start else '',end=end.isoformat() if end else '',
                status=status,moving=moving(p),source=p['source'],lead=timing['lead'],finish=timing['finish'])
    result['digest']=hashlib.sha256(json.dumps({k:result[k] for k in
        ('id','year','anchor','start','end','lead','finish')},sort_keys=True).encode()).hexdigest()
    return result


def approve(row, form, old, config):
    """Explicit year approval only; refreshing the library cannot call this."""
    key=form.get('occasion_id','') if row['kind']=='occasion' else ''
    if not key:
        row.pop('occasion_id',None); row.pop('occasion_windows',None)
        return
    if key not in LIBRARY:
        raise heroes.CampaignError('Choose a known occasion or Custom annual dates.')
    row['occasion_id']=key
    # Hidden legacy month/day fields must not bypass explicit preset approval.
    row['start_md']=old['start_md']; row['end_md']=old['end_md']
    # Keep existing approved years unless the user deliberately changes preset.
    row['occasion_windows']=dict(old.get('occasion_windows',{})) if old.get('occasion_id')==key else {}
    if form.get('date_review') != 'yes':
        if old.get('occasion_id') != key:
            raise heroes.CampaignError('Review and approve the occasion dates before saving this preset.')
        return
    try:
        year=int(form.get('occasion_year',''))
        if not 2000 <= year <= 2100: raise ValueError()
        start=date.fromisoformat(form.get('occasion_start',''))
        end=date.fromisoformat(form.get('occasion_end',''))
        if not year-1 <= start.year <= year or not year <= end.year <= year+1 or not 0 <= (end-start).days <= 365:
            raise ValueError()
    except (ValueError,TypeError):
        raise heroes.CampaignError('Enter valid start/end dates around the occasion year, at most one year apart.') from None
    rec=recommendation(key,year,config)
    if form.get('recommendation_digest') != rec['digest']:
        raise heroes.CampaignError('The recommendation changed. Load the latest recommendation and review again.')
    if rec['status'] in ('Date not confirmed','Provisional · confirm date') and form.get('confirm_unverified')!='yes':
        raise heroes.CampaignError('Confirm the unverified event date with your school or organiser before approval.')
    row['occasion_windows'][str(year)]=dict(start=start.isoformat(),end=end.isoformat(),digest=rec['digest'])
    if len(row['occasion_windows'])>12:
        raise heroes.CampaignError('At most twelve approved years per campaign are supported.')
    if not moving(LIBRARY[key]):
        row['start_md']=start.strftime('%m-%d'); row['end_md']=end.strftime('%m-%d')


def validate_campaign(row):
    if not row.get('occasion_id'): return
    if row['occasion_id'] not in LIBRARY or not isinstance(row.get('occasion_windows'),dict) or len(row['occasion_windows'])>12:
        raise heroes.CampaignError('Invalid saved occasion approval.')
    for year, window in row['occasion_windows'].items():
        start=date.fromisoformat(window['start']); end=date.fromisoformat(window['end'])
        if (not year.isdigit() or not 2000 <= int(year) <= 2100 or not int(year)-1 <= start.year <= int(year)
                or not int(year) <= end.year <= int(year)+1 or not 0 <= (end-start).days <= 365
                or not re.fullmatch('[0-9a-f]{64}',window['digest'])):
            raise heroes.CampaignError('Invalid saved occasion dates.')


def notices(campaigns, config, today=None):
    today=today or datetime.now(heroes.LONDON).date(); result=[]
    for row in campaigns:
        if row['kind']!='occasion' or not row.get('occasion_id') or not row['enabled']: continue
        for year in range(today.year,today.year+3):
            rec=recommendation(row['occasion_id'],year,config)
            if not rec['anchor'] and year==today.year:
                season={'school-summer':7,'school-autumn':9,'school-christmas':12,
                        'world-book':3,'thank-teacher':6,'lunar-new-year':2,'diwali':10,'graduation':7}
                rule=LIBRARY[row['occasion_id']]['rule']
                if today.month>season.get(rule,season.get(row['occasion_id'],12)): continue
            approved=row.get('occasion_windows',{}).get(str(year))
            end=(approved or rec).get('end')
            if end and date.fromisoformat(end)<today: continue
            start=(approved or rec).get('start')
            days=(date.fromisoformat(start)-today).days if start else None
            changed=approved and approved['digest']!=rec['digest']
            if changed or (not approved and (days is None or days<=120)):
                threshold=next((n for n in reversed(REMINDERS) if days is not None and days<=n),120)
                message=('Recommendation changed — saved dates unchanged' if changed else
                         'Event date needs confirmation' if not rec['anchor'] else
                         f'{threshold}-day advance review' if days is not None and days>0 else 'Date review due now')
                result.append(dict(id=row['id'],name=row['name'],year=year,message=message,start=start,
                                   moving=rec['moving']))
                break
    return result


def fetch_dates(url):
    """Fail closed on redirects, oversized content or ambiguous years. No arbitrary URLs."""
    if url not in (BOOK,TEACHER): raise ValueError('Source is not allowlisted.')
    import requests
    with requests.get(url,timeout=(4,8),allow_redirects=False,stream=True,
                      headers={'User-Agent':'TLCDashboard-OccasionCalendar/1.0'}) as response:
        response.raise_for_status()
        if response.status_code!=200 or 'text/html' not in response.headers.get('Content-Type',''):
            raise ValueError('Source did not return an HTML calendar page.')
        raw=b''
        for chunk in response.iter_content(32768):
            raw+=chunk
            if len(raw)>1024*1024: raise ValueError('Source page is too large.')
    plain=html.unescape(re.sub('<[^>]+>',' ',raw.decode('utf-8','replace')))
    plain=' '.join(plain.split())
    months={name:i for i,name in enumerate(('January','February','March','April','May','June','July','August','September','October','November','December'),1)}
    matches={}
    cue=(r'(?:celebrating\s+World Book Day|World Book Day\s+will be held)' if url==BOOK
         else r'National Thank a Teacher Day\s+will be celebrated')
    pattern=cue+r'\s+(?:on\s+)?(?:\w+\s+)?(\d{1,2})(?:st|nd|rd|th)?\s+('+'|'.join(months)+r')\s*,?\s*(20\d{2})\b'
    for day, month, year in re.findall(pattern,plain,flags=re.IGNORECASE):
        month=month.title()
        value=date(int(year),months[month],int(day)).isoformat()
        matches.setdefault(year,set()).add(value)
    # Pages with multiple distinct dates for a year require manual confirmation.
    return {year:next(iter(values)) for year,values in matches.items() if len(values)==1}


def check(force=False, timestamp=None):
    """Dedicated worker / explicit Check now. Only occasion settings may change."""
    now=timestamp if timestamp is not None else time.time()
    if not force and not (heroes.root()/'occasions.json').exists(): return False
    # Claim under the file lock. A second worker cannot duplicate due checks.
    with edit() as config:
        if not force and (not config['enabled'] or not config['configured']): return False
        local_due=force or not config['last_local'] or now-config['last_local']>=config['local_hours']*3600
        source_due=force or not config['last_source'] or now-config['last_source']>=config['source_days']*86400
        if not local_due and not source_due: return False
        if config.get('checking_until',0)>now: return False
        config['checking_until']=now+120
    updates={}; notes=[]
    year=datetime.fromtimestamp(now,heroes.LONDON).year
    if source_due:
        for key,url in (('world-book',BOOK),('thank-teacher',TEACHER)):
            try:
                dates=fetch_dates(url)
                relevant={key+':'+y:v for y,v in dates.items() if year<=int(y)<=year+2}
                updates.update(relevant)
                notes.append(LIBRARY[key]['label']+(': confirmed '+', '.join(sorted(relevant.values())) if relevant else ': no unambiguous lookahead date found'))
            except Exception:
                notes.append(LIBRARY[key]['label']+': source unavailable / needs manual verification')
    with edit() as config:
        # Merge into fresh settings, preserving concurrent user edits.
        config['verified'].update(updates)
        checked=[recommendation(p['id'],y,config) for y in range(year,year+3) for p in PRESETS]
        unconfirmed=sum(not rec['anchor'] or rec['status'].startswith('Provisional') for rec in checked)
        if local_due: config['last_local']=now
        if source_due: config['last_source']=now
        config['checking_until']=0
        config['history']=([dict(at=now,message='Local rules checked for '+str(year)+'–'+str(year+2)+
            f'. {unconfirmed} year-specific dates still need confirmation. '+'; '.join(notes))]+config['history'])[:20]
    return True


_next_poll=0
def worker_tick():
    global _next_poll
    now=time.time()
    if now<_next_poll or now<float(os.environ.get('TLC_SCHEDULER_READY_AT','0')): return
    _next_poll=now+60
    # Deployment-proof/isolated environments must not gain outbound activity.
    deployment=current_app.config.get('TLC_DEPLOYMENT_PROOF')
    if deployment and not deployment[0].automation: return
    check(timestamp=now)
