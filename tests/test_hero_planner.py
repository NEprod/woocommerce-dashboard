"""Local planner, frozen versions and mocked pre-publication checks."""
import pytest

from app import hero_campaigns as heroes, hero_planner as planner, hero_shopify as remote
from app import hero_shopify_queries as q, db
from app.models import User
from test_hero_campaigns import hero_app, campaign, at
from test_hero_shopify import preparation
from test_taxonomy_workspace import registry_app, field


def promo(**kwargs):
    return campaign(kind='promotion', starts='2028-02-29', ends='2028-03-01', **kwargs)


def test_calendar_priority_rotation_inclusive_and_gaps():
    standard, first, second = promo(), promo(featured=True), promo(featured=True)
    data = dict(interval=30, campaigns=[standard,first,second])
    month = planner.month_view(data,'2028-02')
    assert month['gaps'] == 28
    day = [day for day in month['days'] if day][-1]
    assert day['waiting'] == [standard] and day['rows'] == [first,second]
    assert heroes.schedule(data,at('2028-02-29T12:30'))['selected'] != day['selected']
    assert heroes.schedule(data,at('2028-03-01T23:59'))['selected']
    assert not heroes.schedule(data,at('2028-03-02T00:00'))['selected']
    first['enabled'] = second['enabled'] = False
    assert heroes.schedule(data,at('2028-02-29T12:00'))['selected'] == standard


@pytest.mark.parametrize('raw',['2026-03-29T01:30','2026-10-25T01:30','2027-02-29T00:00',''])
def test_ambiguous_or_missing_times(raw):
    with pytest.raises(heroes.CampaignError):
        planner.london_time(raw)


def test_copy_and_move_preserve_duration_without_approval():
    row = promo()
    clone = planner.duplicate(row,2029)
    assert clone['id'] != row['id'] and not clone['enabled']
    assert clone['starts']=='2029-02-28' and clone['ends']=='2029-03-01'
    planner.move(clone,'2029-12-31')
    assert clone['ends']=='2030-01-01' and row['starts']=='2028-02-29'
    annual = planner.duplicate(campaign(start_md='12-28',end_md='01-01'),2029)
    assert annual['kind']=='promotion' and annual['ends']=='2030-01-01'
    moving = campaign(occasion_id='easter',occasion_windows={
        '2026':dict(start='2026-04-01',end='2026-04-06',digest='a'*64)})
    fresh = planner.duplicate(moving,2027)
    assert fresh['occasion_windows']=={} and moving['occasion_windows']
    assert heroes.timing(dict(fresh,enabled=True),at('2027-04-01'))['label']=='Year approval needed'
    for protected in (moving,campaign(),campaign(kind='fallback')):
        with pytest.raises(heroes.CampaignError):
            planner.move(protected,'2026-06-01')
    for end in ['2028-02-28','2029-03-01','']:
        with pytest.raises(heroes.CampaignError):
            heroes.validate(dict(row,ends=end))


def test_frozen_versions_and_stale_forms(preparation):
    app,client,adapter,_,row,revision = preparation
    url = '/hero-campaigns/rehearsal'
    token = field(client.get(url+'?when=2026-12-06T12:00'),'csrf_token')
    form = dict(csrf_token=token,revision=revision,campaign=row['id'],when='2026-12-06T12:00',action='stage')
    assert client.post(url,data=dict(form,campaign='bad')).status_code == 409
    assert client.post(url,data=form).status_code == 302
    assert client.post(url,data=form).status_code == 409
    with app.app_context():
        with heroes.edit(heroes.load()[1]) as data:
            data['campaigns'][0]['heading']='New version'
        form['revision']=heroes.load()[1]
    assert client.post(url,data=form).status_code == 302
    with app.app_context():
        form.update(action='restore', revision=heroes.load()[1])
    assert client.post(url,data=form).status_code == 302
    with app.app_context():
        data,_ = heroes.load()
        assert data['staged']==row and data['previous']==data['campaigns'][0]
        assert data['previous']['heading']=='New version'
        (heroes.root()/('source-'+row['desktop_source']+'.webp')).unlink()
        assert planner.missing_artwork(row) and planner.artwork(row)[1]
        with pytest.raises(heroes.CampaignError):
            planner.rehearse(data,form)
    assert not adapter.calls


def test_access(hero_app):
    app,client,*_ = hero_app
    for path in ('calendar','rehearsal'):
        assert client.post('/hero-campaigns/'+path).status_code==400
    with app.app_context():
        User.query.one().is_admin=False
        db.session.commit()
    for path in ('calendar','rehearsal'):
        assert client.get('/hero-campaigns/'+path).status_code==403


def test_readback_rechecks_ready_ids_without_creating_replacements(preparation,monkeypatch):
    app,_,adapter,config,row,revision = preparation
    options = dict(adapter=adapter,config=config)
    with app.app_context():
        remote.setup(**options)
        asset = remote.upload(row['id'],'desktop',revision,**options)
        with heroes.edit(revision) as data:
            data['staged']=row
        adapter.calls.clear()
        with pytest.raises(heroes.CampaignError):
            remote.review_staged(revision,**options)
        assert not adapter.calls
        revision=heroes.load()[1]
        remote.review_staged(revision,**options)
        assert adapter.calls==['identity',q.DEFINITIONS,q.READ_FILE]
        settings = dict(shop_id=adapter.shop,domain=config.domain)
        report = planner.handoff(row,remote.load(),settings)
        assert len(report['fields'])==8 and report['fields'][0]['value']==asset['id']
        assert not report['errors']
        remote.set_automatic(True,**options)
        adapter.calls.clear()
        settings['shop_id']='gid://shopify/Shop/987'
        monkeypatch.setattr(remote,'shopify_settings',lambda:settings)
        assert remote.automatic_saved(row['id'],revision,**options)
        assert not adapter.calls
        assert asset['id'] not in str(planner.handoff(row,remote.load(),settings))
        settings['shop_id']=adapter.shop
        adapter.files.clear()
        with pytest.raises(heroes.CampaignError):
            remote.review_staged(revision,**options)
        receipt=remote.current_asset(row,'desktop',remote.load())
        assert receipt['status']=='uncertain' and receipt['id']==asset['id']
        assert adapter.calls==['identity',q.DEFINITIONS,q.READ_FILE]
