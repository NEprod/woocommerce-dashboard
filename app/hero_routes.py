"""Administrator-only local hero library and deterministic schedule previews."""
from datetime import datetime
from flask import Blueprint, abort, flash, redirect, render_template, request, Response, url_for, jsonify
from flask_login import current_user, login_required
from app import hero_campaigns as heroes
from app.inventory.images import ImageUploadError
from app import hero_occasions as occasions
from app import hero_artwork, hero_shopify, hero_planner as planner
from app.shopify_connection import ShopifyError
from app.commerce_config import CommerceConfigError

hero = Blueprint('hero', __name__, url_prefix='/hero-campaigns')


@hero.app_context_processor
def dashboard_summary():
    if request.endpoint != 'main.dashboard' or not current_user.is_authenticated or not current_user.is_admin:
        return {}
    try:
        data, _ = heroes.load()
        config,_=occasions.load()
        return {'hero_overview': heroes.schedule(data), 'hero_notices':occasions.notices(data['campaigns'],config)}
    except (heroes.CampaignError, OSError):
        return {'hero_overview_error': 'Local hero schedule could not be read. Open Hero Campaigns to inspect it.'}


@hero.before_request
@login_required
def administrator():
    if not current_user.is_admin:
        abort(403)


@hero.errorhandler(heroes.CampaignError)
@hero.errorhandler(OSError)
def unavailable(error):
    return render_template('hero/error.html', error=str(error) if isinstance(error, heroes.CampaignError)
                           else 'Local hero storage is unavailable. Check persistent instance storage permissions.'), 409


@hero.route('', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        with heroes.edit(request.form.get('revision')) as data:
            try:
                interval = int(request.form.get('interval', ''))
            except ValueError:
                interval = None
            if interval not in heroes.INTERVALS:
                raise heroes.CampaignError('Choose a rotation interval of 15, 30 or 60 minutes.')
            data['interval'] = interval
        flash('Local rotation settings saved. Shopify has not been changed.', 'success')
        return redirect(url_for('hero.index'))
    data, revision = heroes.load()
    at, error = None, None
    if request.args.get('when'):
        try:
            at = planner.london_time(request.args['when'])
        except heroes.CampaignError as exc:
            error = str(exc)
    view = heroes.schedule(data, at)
    timeline = heroes.rotation_preview(data, view['at'])
    try:
        artwork_review, review_warnings = hero_shopify.local_review(
            data['campaigns'], hero_shopify.load(), hero_shopify.shopify_settings())
    except (heroes.CampaignError, CommerceConfigError, OSError):
        artwork_review, review_warnings = [], ['Preparation receipts could not be checked. Review Shopify preparation.']
    config,_=occasions.load()
    upcoming = sorted((e for e in view['entries'] if e['label']=='Upcoming' and
                       (e['start'].date()-view['at'].date()).days<=30),key=lambda e:e['start'])
    return render_template('hero/index.html', data=data, timeline=timeline, upcoming=upcoming,
                           missing_artwork=planner.missing_artwork,
                           gaps=any(not r['selected'] for r in timeline), artwork_review=artwork_review,
                           review_warnings=review_warnings, revision=revision, view=view, error=error,
                           notices=occasions.notices(data['campaigns'],config), presets=occasions.LIBRARY), 422 if error else 200


@hero.route('/new', methods=['GET', 'POST'])
@hero.route('/<campaign_id>/edit', methods=['GET', 'POST'])
def edit(campaign_id=None):
    data, revision = heroes.load()
    old = next((r for r in data['campaigns'] if r['id'] == campaign_id), None) if campaign_id else heroes.defaults()
    if old is None:
        abort(404)
    if not campaign_id and request.method=='GET' and request.args.get('start'):
        start = planner.london_time(request.args['start']+'T12:00').date().isoformat()
        old.update(kind='promotion',starts=start,ends=start)
    row, error = dict(old), None
    config,_=occasions.load()
    if request.method == 'POST':
        try:
            row = heroes.from_form(request.form, old)
            occasions.approve(row, request.form, old, config)
            # Failed uploads never replace saved references; the complete draft
            # is committed only after validation and a matching revision check.
            for key in ('desktop', 'mobile'):
                uploaded = hero_artwork.save(request.files.get(key))
                if uploaded:
                    row[key],row[key+'_source'] = uploaded
                elif key == 'mobile' and request.form.get('remove_mobile') == 'yes':
                    row[key] = None
                    row.pop(key+'_source',None)
            heroes.validate(row)
            with heroes.edit(request.form.get('revision')) as current:
                if row['kind'] == 'fallback' and row['enabled'] and any(
                        r['id'] != row['id'] and r['kind'] == 'fallback' and r['enabled'] for r in current['campaigns']):
                    raise heroes.CampaignError('Pause the existing fallback before enabling another.')
                if not campaign_id and len(current['campaigns']) >= 200:
                    raise heroes.CampaignError('The local library supports up to 200 campaigns.')
                current['campaigns'] = [row if r['id'] == row['id'] else r for r in current['campaigns']]
                if not campaign_id:
                    current['campaigns'].append(row)
            flash('Campaign saved locally. The live hero was not changed.', 'success')
            try:
                if request.form.get('local_only')=='yes':
                    return redirect(url_for('hero.index'))
                saved,saved_revision=heroes.load()
                if planner.find(saved,row['id']) != row:
                    raise heroes.CampaignError('Campaign changed again before upload. Check the saved version.')
                pending=hero_shopify.automatic_saved(row['id'],saved_revision)
                for message in pending: flash(message+' Open Shopify preparation to resolve it. The campaign is saved; the live hero is unchanged.','warning')
                if hero_shopify.load()['auto_upload']:
                    flash('Upload-on-save checked the saved image references. Unchanged artwork was reused; only new artwork is prepared in Files. No live hero values were changed.','info')
            except Exception:
                # Local persistence already succeeded. A preparation failure must
                # not disguise that success or prompt another campaign save.
                flash('Campaign saved, but Shopify artwork preparation needs review. Open Shopify preparation; do not re-upload blindly. The live hero is unchanged.','warning')
            return redirect(url_for('hero.index'))
        except (heroes.CampaignError, ImageUploadError) as invalid:
            error = str(invalid)
            revision = request.form.get('revision', revision)
    try:
        year=int(request.values.get('occasion_year',request.args.get('year',datetime.now(heroes.LONDON).year+1)))
        if not 2000<=year<=2100: raise ValueError()
    except ValueError:
        year=datetime.now(heroes.LONDON).year+1
    selected=request.form.get('occasion_id',row.get('occasion_id',''))
    rec=occasions.recommendation(selected,year,config) if selected in occasions.LIBRARY else None
    approved=row.get('occasion_windows',{}).get(str(year),{})
    try:
        prep_state=hero_shopify.load()
        artwork_links={role:hero_shopify.current_asset(row,role,prep_state) for role in ('desktop','mobile')}
    except (heroes.CampaignError,OSError):
        artwork_links={}
        prep_state={}
    return render_template('hero/edit.html', row=row, revision=revision, error=error, auto_upload=prep_state.get('auto_upload',False),
                           presets=occasions.PRESETS, selected_occasion=selected, occasion_year=year,
                           rec=rec, approved=approved, existing=bool(campaign_id),artwork_links=artwork_links), 422 if error else 200


@hero.route('/occasion-recommendation')
def occasion_recommendation():
    try:
        key=request.args['occasion']; year=int(request.args['year'])
        if key not in occasions.LIBRARY or not 2000<=year<=2100: raise ValueError()
    except (KeyError,ValueError):
        abort(400)
    config,_=occasions.load()
    return jsonify(occasions.recommendation(key,year,config))


@hero.route('/settings',methods=['GET','POST'])
def settings():
    config,revision=occasions.load(); error=None
    today=datetime.now(heroes.LONDON).date()
    try:
        year=int(request.values.get('year',today.year+1))
        if not 2000<=year<=2100: raise ValueError()
    except ValueError:
        year=today.year+1
    if request.method=='POST':
        try:
            with occasions.edit(request.form.get('revision')) as current:
                action=request.form.get('action')
                if action=='timers':
                    current['enabled']=request.form.get('enabled')=='yes'
                    current['local_hours']=int(request.form.get('local_hours',''))
                    current['source_days']=int(request.form.get('source_days',''))
                    current['school_name']=request.form.get('school_name','').strip()
                    current['school_source']=request.form.get('school_source','').strip()
                elif action=='preset':
                    key=request.form.get('occasion_id')
                    if key not in occasions.LIBRARY: raise ValueError('Choose a known occasion.')
                    lead=int(request.form.get('lead','')); finish=int(request.form.get('finish',''))
                    current['rules'][key]={'lead':lead,'finish':finish}
                    p=occasions.LIBRARY[key]
                    date_key=(p['rule'] if p['rule'] in occasions.SCHOOL_LABELS else key)+':'+str(year)
                    if p['rule'] in ('manual','organiser') or p['rule'] in occasions.SCHOOL_LABELS:
                        value=request.form.get('event_date','').strip()
                        if value: current['dates'][date_key]=value
                        else: current['dates'].pop(date_key,None)
                    recommendation=occasions.recommendation(key,year,current)
                    if recommendation['start'] and recommendation['end']<recommendation['start']:
                        raise ValueError('The recommended end must not precede its start.')
                else: raise ValueError('Choose a valid settings action.')
                current['configured']=True
            flash('Occasion recommendations saved. Existing campaign dates and content were not changed.','success')
            return redirect(url_for('hero.settings',year=year))
        except (ValueError,heroes.CampaignError) as exc:
            error=str(exc) or 'Choose valid settings values.'
    entries=[occasions.recommendation(p['id'],year,config) for p in occasions.PRESETS]
    stamp=lambda value: datetime.fromtimestamp(value,heroes.LONDON).strftime('%d %b %Y, %H:%M %Z') if value else 'Not checked yet'
    return render_template('hero/settings.html',config=config,revision=revision,error=error,year=year,
                           years=range(today.year,today.year+3),entries=entries,library=occasions.LIBRARY,
                           school_rules=occasions.SCHOOL_LABELS,stamp=stamp,
                           next_local=stamp(config['last_local']+config['local_hours']*3600) if config['last_local'] else 'Due on next worker check',
                           next_source=stamp(config['last_source']+config['source_days']*86400) if config['last_source'] else 'Due on next worker check'),422 if error else 200


@hero.route('/settings/check',methods=['POST'])
def check_occasions():
    checked=occasions.check(force=True)
    flash('Occasion check finished. See the check history for source results; saved campaigns are unchanged.' if checked
          else 'An occasion check is already running. Reload settings shortly to see its result.','success' if checked else 'info')
    return redirect(url_for('hero.settings'))


@hero.route('/shopify-preparation',methods=['GET','POST'])
def shopify_preparation():
    error=None
    if request.method=='POST':
        try:
            action=request.form.get('action')
            if action=='refresh':
                hero_shopify.refresh()
                message='Shopify preparation readback refreshed. No hero values or theme were changed.'
            elif action=='review_staged':
                hero_shopify.review_staged(request.form.get('revision'))
                message='Definitions and staged file IDs checked. Live values and theme bindings still need review.'
            elif action=='automatic' and request.form.get('confirm')=='yes':
                hero_shopify.set_automatic(request.form.get('enabled')=='yes')
                message='Upload-on-save setting saved. Existing campaigns are not bulk-uploaded; their next save checks only changed artwork. Live hero values remain untouched.'
            elif action=='setup' and request.form.get('confirm')=='yes':
                hero_shopify.setup()
                message='Eight hero definitions verified. Their values and the live hero were not changed.'
            elif action=='upload' and request.form.get('confirm')=='yes':
                asset=hero_shopify.upload(request.form.get('campaign'),request.form.get('role'),
                    request.form.get('revision'),use_preview=request.form.get('use_preview')=='yes')
                message=('Artwork verified in Shopify Files.' if asset['status']=='ready' else
                         'Shopify is processing the artwork.' if asset['status']=='processing' else
                         'Artwork needs review; inspect the retained receipt.')+' No hero values or theme were changed.'
            else:
                raise heroes.CampaignError('Confirm the specific preparation action before continuing.')
            flash(message,'success' if action!='upload' or asset['status'] in ('ready','processing') else 'warning')
            return redirect(url_for('hero.shopify_preparation'))
        except (heroes.CampaignError,ShopifyError,CommerceConfigError) as exc:
            error=str(exc)
    data,revision=heroes.load(); state=hero_shopify.load()
    names={row['id']:row['name'] for row in data['campaigns']}
    current_assets={row['id']:{role:hero_shopify.current_asset(row,role,state) for role in ('desktop','mobile')} for row in data['campaigns']}
    return render_template('hero/shopify_preparation.html',data=data,revision=revision,state=state,
        names=names,fields=hero_shopify.FIELDS,error=error,current_assets=current_assets),422 if error else 200


@hero.route('/images/<digest>.webp')
def image(digest):
    try:
        return Response(heroes.read_image(digest), mimetype='image/webp',
                        headers={'Cache-Control': 'private, max-age=3600', 'X-Content-Type-Options': 'nosniff'})
    except (heroes.CampaignError, OSError):
        abort(404)


@hero.route('/calendar', methods=['GET','POST'])
def calendar():
    today=datetime.now(heroes.LONDON).date()
    raw=request.values.get('month',today.strftime('%Y-%m'))
    if request.method=='POST':
        with heroes.edit(request.form.get('revision')) as current:
            row=planner.find(current,request.form.get('campaign'))
            if request.form.get('action')=='copy':
                year=request.form.get('year','')
                if not (year.isdecimal() and len(year)==4):
                    raise heroes.CampaignError('Enter a four-digit year.')
                clone=planner.duplicate(row,int(year))
                current['campaigns'].append(clone)
            elif request.form.get('action')=='move' and request.form.get('confirm')=='yes':
                planner.move(row,request.form.get('start'))
                raw=row['starts'][:7]
            else:
                raise heroes.CampaignError('Review the new date before moving a campaign.')
        if request.form.get('action')=='copy':
            flash('Paused copy created. Review the dates and artwork before enabling. No Shopify files were created.','success')
            return redirect(url_for('hero.edit',campaign_id=clone['id'],year=year))
        flash('Start date updated locally. The run length and artwork are unchanged.','success')
        return redirect(url_for('hero.calendar',month=raw))
    data,revision=heroes.load()
    month=planner.month_view(data,raw)
    return render_template('hero/calendar.html',month=month,data=data,revision=revision,today=today,
                           movable=[r for r in data['campaigns'] if r['kind'] in ('release','promotion')])


@hero.route('/rehearsal',methods=['GET','POST'])
def rehearsal():
    if request.method=='POST':
        with heroes.edit(request.form.get('revision')) as data:
            planner.rehearse(data,request.form)
        flash('Local rehearsal updated. The schedule and Shopify are unchanged.','success')
        return redirect(url_for('hero.rehearsal',when=request.form.get('when','')))
    data,revision=heroes.load()
    raw=request.args.get('when')
    at=planner.london_time(raw) if raw else datetime.now(heroes.LONDON)
    view=heroes.schedule(data,at)
    selected=view['selected']
    facts,problems=planner.artwork(selected) if selected else ([],['No banner covers this time.'])
    try:
        state=hero_shopify.load()
        configured=hero_shopify.shopify_settings() or {}
    except (heroes.CampaignError,CommerceConfigError,OSError):
        state,configured=dict(assets={},definitions={}),{}
        problems.append('Preparation receipts unavailable. Review the shop connection.')
    report=planner.handoff(data['staged'],state,configured) if data.get('staged') else None
    seconds=int(view['ends'].timestamp()-at.timestamp()) if view['ends'] else None
    return render_template('hero/rehearsal.html',data=data,revision=revision,view=view,report=report,
                           facts=facts,problems=problems,seconds=seconds)


@hero.route('/shopify-preview', methods=['GET', 'POST'])
def preview_control():
    from app import hero_preview as control
    if request.method == 'POST':
        action = request.form.get('action')
        if action not in ('check', 'send', 'enable', 'pause', 'restore', 'accept'):
            abort(400)
        if action in ('send', 'enable', 'restore', 'accept') and request.form.get('confirm') != 'yes':
            abort(400)
        try:
            control.run(action, request.form.get('revision'), request.form.get('token'))
        except heroes.CampaignError as exc:
            flash(str(exc), 'warning')
        return redirect(url_for('hero.preview_control'))
    data, revision = heroes.load()
    state = control.load()
    staged = data.get('staged')
    proposed, issue, schedule_issue = {}, None, None
    if state.get('remote'):
        try:
            receipts = hero_shopify.load()
            host = state['remote']['target']['host']
            control.plan(data, receipts, host)
        except (heroes.CampaignError, OSError) as exc:
            schedule_issue = str(exc)
        try:
            proposed = control.proposal(staged, hero_shopify.load(), host)
            if staged not in data['campaigns']:
                issue = 'Stage the current saved version again.'
        except (heroes.CampaignError, OSError) as exc:
            issue = str(exc)
    return render_template('hero/preview_control.html', state=state, data=data, revision=revision,
                           token=control.digest(state), view=heroes.schedule(data), proposed=proposed,
                           issue=issue, schedule_issue=schedule_issue, keys=control.TYPES)
