"""Administrator-only local hero library and deterministic schedule previews."""
from datetime import datetime
from flask import Blueprint, abort, flash, redirect, render_template, request, Response, url_for
from flask_login import current_user, login_required
from app import hero_campaigns as heroes
from app.inventory.images import ImageUploadError

hero = Blueprint('hero', __name__, url_prefix='/hero-campaigns')


@hero.app_context_processor
def dashboard_summary():
    if request.endpoint != 'main.dashboard' or not current_user.is_authenticated or not current_user.is_admin:
        return {}
    try:
        data, _ = heroes.load()
        return {'hero_overview': heroes.schedule(data)}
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
            at = datetime.strptime(request.args['when'], '%Y-%m-%dT%H:%M').replace(tzinfo=heroes.LONDON)
            if not 2000 <= at.year <= 2100:
                raise ValueError()
            # Reject nonexistent/ambiguous London wall times rather than guessing.
            if (at.astimezone(heroes.timezone.utc).astimezone(heroes.LONDON).replace(tzinfo=None) != at.replace(tzinfo=None)
                    or at.utcoffset() != at.replace(fold=1).utcoffset()):
                raise ValueError()
        except ValueError:
            error = 'Choose an unambiguous Europe/London time between 2000 and 2100, outside the clock-change gap/repeated hour.'
            at = None
    view = heroes.schedule(data, at)
    return render_template('hero/index.html', data=data, revision=revision, view=view, error=error), 422 if error else 200


@hero.route('/new', methods=['GET', 'POST'])
@hero.route('/<campaign_id>/edit', methods=['GET', 'POST'])
def edit(campaign_id=None):
    data, revision = heroes.load()
    old = next((r for r in data['campaigns'] if r['id'] == campaign_id), None) if campaign_id else heroes.defaults()
    if old is None:
        abort(404)
    row, error = dict(old), None
    if request.method == 'POST':
        try:
            row = heroes.from_form(request.form, old)
            # Failed uploads never replace saved references; the complete draft
            # is committed only after validation and a matching revision check.
            for key in ('desktop', 'mobile'):
                uploaded = heroes.image(request.files.get(key))
                if uploaded:
                    row[key] = uploaded
                elif key == 'mobile' and request.form.get('remove_mobile') == 'yes':
                    row[key] = None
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
            flash('Campaign saved locally. No image or content has been sent to Shopify.', 'success')
            return redirect(url_for('hero.index'))
        except (heroes.CampaignError, ImageUploadError) as invalid:
            error = str(invalid)
            revision = request.form.get('revision', revision)
    return render_template('hero/edit.html', row=row, revision=revision, error=error), 422 if error else 200


@hero.route('/images/<digest>.webp')
def image(digest):
    try:
        return Response(heroes.read_image(digest), mimetype='image/webp',
                        headers={'Cache-Control': 'private, max-age=3600', 'X-Content-Type-Options': 'nosniff'})
    except (heroes.CampaignError, OSError):
        abort(404)
