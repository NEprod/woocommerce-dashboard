"""Local hero schedules, files and permissions; no Shopify transport allowed."""
from datetime import datetime
from io import BytesIO
import pytest
from PIL import Image
from app import hero_campaigns as service, db
from app.models import User, Product, ShopifyPublishJob
from test_taxonomy_workspace import registry_app, field


@pytest.fixture
def hero_app(registry_app):
    app, *_ = registry_app
    with app.app_context():
        User.query.one().is_admin = True
        db.session.commit()
    return registry_app


def campaign(**values):
    return {**service.defaults(), 'name': 'Christmas', 'heading': 'A little magic',
            'alt': 'Festive characters', 'enabled': True, 'desktop': 'a'*64, **values}


def at(value):
    return datetime.fromisoformat(value).replace(tzinfo=service.LONDON)


def test_annual_dates_repeat_include_end_and_cross_year():
    row = campaign(start_md='12-20', end_md='01-05')
    for year in (2026, 2027):
        assert service.timing(row, at(f'{year}-01-05T23:59'))['label'] == 'Eligible locally'
        assert service.timing(row, at(f'{year}-01-06T00:00'))['label'] == 'Upcoming'
        assert service.timing(row, at(f'{year}-12-20T00:00'))['label'] == 'Eligible locally'


@pytest.mark.parametrize('weeks', [2,4])
def test_launch_expires_once_and_duration_crosses_dst(weeks):
    row = campaign(kind='release', starts='2026-03-22', weeks=weeks)
    start, end = service.window(row, 2026)
    assert (end.date()-start.date()).days == weeks*7
    assert start.utcoffset() != end.utcoffset()
    assert service.timing(row, start)['label'] == 'Eligible locally'
    assert service.timing(row, end)['label'] == 'Expired'
    assert service.timing(row, at('2027-03-22T12:00'))['label'] == 'Expired'


def test_rotation_equal_slots_fallback_and_pause():
    a, b, fallback = campaign(), campaign(name='Launch'), campaign(kind='fallback', name='Evergreen')
    data = {'interval':30, 'campaigns':[a,b,fallback]}
    first = service.schedule(data, at('2026-12-06T12:00'))
    second = service.schedule(data, at('2026-12-06T12:30'))
    assert first['selected']['id'] != second['selected']['id']
    assert len(first['eligible']) == 2
    assert first['next_change'] == at('2026-12-06T12:30')
    a['enabled'] = b['enabled'] = False
    assert service.schedule(data)['selected']['id'] == fallback['id']
    fallback['enabled'] = False
    assert service.schedule(data)['selected'] is None


@pytest.mark.parametrize('values', [dict(start_md='02-29'), dict(end_md='02-30'),
    dict(cta_label='Shop',cta_url='javascript:alert(1)'), dict(cta_label='Shop',cta_url='//evil.test'),
    dict(cta_label='Shop',cta_url='https://['), dict(cta_label='Shop'),
    dict(kind='release',starts='2026-12-06',weeks=3), dict(desktop=None)])
def test_invalid_schedules_and_links_are_rejected(values):
    with pytest.raises(service.CampaignError):
        service.validate(campaign(**values))


def picture(color='green'):
    buffer = BytesIO(); Image.new('RGB',(50,70),color).save(buffer,'PNG'); buffer.seek(0)
    return buffer, 'image.png'


def values(page, **extra):
    return dict(revision=field(page,'revision'), csrf_token=field(page,'csrf_token'),
                name='Winter', heading='Seasonal favourites', kind='occasion', start_md='11-01', end_md='12-26',
                weeks='2', alt='Winter artwork', enabled='yes', cta_label='Shop now', cta_url='/collections/winter', **extra)


def test_local_create_mobile_edit_preview_pause_and_stale_save(hero_app, monkeypatch):
    import requests
    monkeypatch.setattr(requests.sessions.Session, 'request', lambda *a,**k: pytest.fail('No external requests'))
    app, client, _, _ = hero_app
    page = client.get('/hero-campaigns/new')
    response = client.post('/hero-campaigns/new', data={**values(page), 'desktop':picture(), 'mobile':picture('gold')})
    assert response.status_code == 302
    with app.app_context():
        data, rev = service.load(); row = data['campaigns'][0]
        assert row['desktop'] != row['mobile']
        assert Product.query.count() == ShopifyPublishJob.query.count() == 0
    assert client.get('/hero-campaigns/images/'+row['mobile']+'.webp').mimetype == 'image/webp'
    preview = client.get('/hero-campaigns?when=2026-12-06T12:00')
    assert preview.status_code == 200 and b'Winter' in preview.data and b'Not live on Shopify' in preview.data
    url = '/hero-campaigns/'+row['id']+'/edit'
    page = client.get(url)
    assert client.post(url, data={**values(page), 'enabled':'', 'heading':'<script>not HTML</script>'}).status_code == 302
    assert client.post(url, data=values(page)).status_code == 422
    fresh = client.get(url)
    assert b'&lt;script&gt;' in fresh.data and b'<script>not HTML</script>' not in fresh.data
    with app.app_context():
        data, _ = service.load()
        assert data['campaigns'][0]['enabled'] is False
        before_failed_upload = (service.root()/'campaigns.json').read_bytes()
    assert client.post(url, data={**values(fresh), 'desktop':(BytesIO(b'not an image'),'bad.png')}).status_code == 422
    with app.app_context():
        assert (service.root()/'campaigns.json').read_bytes() == before_failed_upload
    assert client.get('/hero-campaigns/images/not-a-digest.webp').status_code == 404


def test_permissions_csrf_settings_and_dst_preview(hero_app):
    app, client, _, _ = hero_app
    assert client.post('/hero-campaigns',data={'interval':15}).status_code == 400
    page = client.get('/hero-campaigns')
    fields = dict(revision=field(page,'revision'),csrf_token=field(page,'csrf_token'),interval='15')
    assert client.post('/hero-campaigns',data=fields).status_code == 302
    assert client.post('/hero-campaigns',data=fields).status_code == 409
    assert client.get('/hero-campaigns?when=2026-03-29T01:30').status_code == 422
    assert client.get('/hero-campaigns?when=2026-10-25T01:30').status_code == 422
    with app.app_context():
        User.query.one().is_admin=False; db.session.commit()
    for url in ('/hero-campaigns','/hero-campaigns/new','/hero-campaigns/images/'+'a'*64+'.webp'):
        assert client.get(url).status_code == 403
    with client.session_transaction() as session:
        session.clear()
    assert client.get('/hero-campaigns').status_code == 401


def test_fallback_conflict_and_failed_settings_preserve_saved_library(hero_app):
    app, client, _, _ = hero_app
    for index in range(2):
        page = client.get('/hero-campaigns/new')
        result = client.post('/hero-campaigns/new', data={**values(page), 'kind':'fallback', 'desktop':picture()})
        assert result.status_code == (302 if index == 0 else 422)
    with app.app_context():
        data, revision = service.load()
        assert len(data['campaigns']) == 1
        before = (service.root()/'campaigns.json').read_bytes()
    page = client.get('/hero-campaigns')
    assert client.post('/hero-campaigns', data={'revision':revision, 'csrf_token':field(page,'csrf_token'), 'interval':'1'}).status_code == 409
    with app.app_context():
        assert (service.root()/'campaigns.json').read_bytes() == before


def test_corrupt_storage_and_image_symlinks_fail_closed(hero_app, tmp_path):
    app, client, _, _ = hero_app
    with app.app_context():
        path = service.root()/'campaigns.json'
        path.write_bytes(b'{broken json')
        digest = 'b'*64
        external = tmp_path/'do-not-read'; external.write_bytes(b'private')
        (service.root()/(digest+'.webp')).symlink_to(external)
    assert client.get('/hero-campaigns').status_code == 409
    assert client.get('/hero-campaigns/images/'+digest+'.webp').status_code == 404
    assert external.read_bytes() == b'private'


@pytest.mark.parametrize('when', ['2027-03-28T00:50', '2027-10-31T00:50'])
def test_next_day_preview_uses_elapsed_time_and_unchanged_source(when):
    from copy import deepcopy
    data = dict(interval=30, campaigns=[campaign(start_md='01-01', end_md='12-31'),
                                      campaign(name='Second', start_md='01-01', end_md='12-31')])
    original = deepcopy(data)
    periods = service.rotation_preview(data, at(when))
    assert periods[-1]['end'].timestamp() - periods[0]['start'].timestamp() == 86400
    assert all(first['end'].timestamp() == second['start'].timestamp()
               and first['selected'] != second['selected'] for first, second in zip(periods, periods[1:]))
    assert data == original


def test_preview_separates_gaps_and_fallback():
    data = dict(interval=30, campaigns=[campaign(start_md='05-01', end_md='05-02')])
    start = at('2027-05-02T18:00')
    assert [p['reason'] for p in service.rotation_preview(data, start)] == ['Scheduled','Gap']
    data['campaigns'].append(campaign(kind='fallback', name='Normal'))
    assert [p['reason'] for p in service.rotation_preview(data, start)] == ['Scheduled','Fallback']


def test_local_receipt_requires_matching_shop(monkeypatch):
    from app import hero_shopify
    monkeypatch.setattr(hero_shopify, 'current_asset', lambda *_: dict(status='ready', id='file'))
    state = dict(store=dict(id='one', domain='test.invalid'), definitions={})
    for shop, expected in [('one', 'Prepared'), ('two', 'Shop unverified'), (None, 'Shop unverified')]:
        rows, warnings = hero_shopify.local_review([campaign()], state, dict(domain='test.invalid', shop_id=shop))
        assert rows[0]['roles']['desktop'] == expected
        assert any('configured shop' in w for w in warnings) == (shop != 'one')
