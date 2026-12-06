"""Occasion recommendations, approval isolation and bounded background reads."""
from datetime import date
from types import SimpleNamespace
import pytest
from app import hero_occasions as occasions, hero_campaigns as heroes
from test_hero_campaigns import hero_app, campaign, at, values, picture
from test_taxonomy_workspace import field, registry_app


@pytest.mark.parametrize('key,year,expected',[
    ('easter',2027,'2027-03-28'),('easter',2028,'2028-04-16'),
    ('mother',2027,'2027-03-07'),('mother',2028,'2028-03-26'),
    ('father',2027,'2027-06-20'),('grandparents',2027,'2027-10-03'),
    ('black-friday',2027,'2027-11-26'),('small-business',2027,'2027-12-04')])
def test_moving_dates(key,year,expected):
    assert occasions.recommendation(key,year,occasions.defaults())['anchor']==expected


def test_cross_year_seasons_and_unknown_school_dates():
    config=occasions.defaults()
    assert occasions.recommendation('new-year',2027,config)['start']=='2026-12-15'
    assert occasions.recommendation('black-friday',2027,config)['end']=='2027-11-29'
    assert occasions.recommendation('wedding',2028,config)['end']=='2028-09-30'
    assert occasions.recommendation('world-book',2028,config)['anchor']==''
    assert occasions.recommendation('teacher-summer',2027,config)['anchor']==''
    config['dates']['school-summer:2027']='2027-07-22'
    assert occasions.recommendation('teacher-summer',2027,config)['start']=='2027-06-10'
    assert occasions.recommendation('leavers',2027,config)['anchor']=='2027-07-22'


def approve(row,year,config=None,**extra):
    config=config or occasions.defaults(); key=extra.pop('occasion_id','easter')
    rec=occasions.recommendation(key,year,config)
    form=dict(occasion_id=key,occasion_year=str(year),date_review='yes',
              recommendation_digest=rec['digest'],occasion_start=rec['start'],occasion_end=rec['end'],**extra)
    occasions.approve(row,form,dict(row),config)
    heroes.validate(row)
    return rec


def test_annual_approval_is_additive_and_moving_dates_never_reuse_old_year():
    row=campaign(); approve(row,2027)
    assert heroes.timing(row,at('2027-03-01T10:00'))['label']=='Eligible locally'
    assert heroes.timing(row,at('2028-03-01T10:00'))['label']=='Year approval needed'
    before=dict(row['occasion_windows']['2027']); approve(row,2028)
    assert row['occasion_windows']['2027']==before
    assert heroes.timing(row,at('2028-04-16T23:59'))['label']=='Eligible locally'
    assert heroes.timing(row,at('2028-04-18T00:00'))['label']=='Year approval needed'
    assert row['heading']=='A little magic'


def test_fixed_presets_still_repeat_and_legacy_dates_are_unchanged():
    row=campaign(); approve(row,2027,occasion_id='valentine')
    assert heroes.timing(row,at('2028-02-14T23:59'))['label']=='Eligible locally'
    legacy=campaign(start_md='12-20',end_md='01-05')
    assert heroes.timing(legacy,at('2028-01-05T23:59'))['label']=='Eligible locally'
    edited={**row,'start_md':'01-01','end_md':'12-31'}
    occasions.approve(edited,{'occasion_id':'valentine'},row,occasions.defaults())
    assert (edited['start_md'],edited['end_md'])==(row['start_md'],row['end_md'])


def test_approval_requires_current_digest_and_explicit_confirmation():
    config=occasions.defaults(); row=campaign()
    with pytest.raises(heroes.CampaignError,match='Review and approve'):
        occasions.approve(row,{'occasion_id':'easter'},campaign(),config)
    with pytest.raises(heroes.CampaignError,match='recommendation changed'):
        occasions.approve(row,dict(occasion_id='easter',occasion_year='2027',date_review='yes',
            occasion_start='2027-02-14',occasion_end='2027-03-29',recommendation_digest='a'*64),campaign(),config)
    with pytest.raises(heroes.CampaignError,match='unverified'):
        approve(campaign(),2027,occasion_id='diwali')
    row=campaign(); approve(row,2027,occasion_id='diwali',confirm_unverified='yes')
    assert row['occasion_windows']['2027']['end']=='2027-10-29'


def test_review_notices_are_deduplicated_and_never_change_saved_campaigns():
    config=occasions.defaults(); row=campaign(); approve(row,2027,config)
    original=repr(row)
    assert occasions.notices([row],config,date(2026,12,6))==[]
    config['rules']['easter']={'lead':35,'finish':1}
    notices=occasions.notices([row],config,date(2026,12,6))
    assert len(notices)==1 and notices[0]['year']==2027 and 'unchanged' in notices[0]['message']
    assert repr(row)==original
    approve(row,2027,config)
    assert occasions.notices([row],config,date(2027,1,1))==[]
    future=occasions.notices([row],config,date(2028,1,1))
    assert len(future)==1 and future[0]['year']==2028


def test_settings_routes_csrf_stale_and_manual_school_date(hero_app,monkeypatch):
    import requests
    monkeypatch.setattr(requests.sessions.Session,'request',lambda *a,**k:pytest.fail('GET/settings saves must not fetch sources'))
    app,client,*_=hero_app
    url='/hero-campaigns/settings?year=2027'; page=client.get(url)
    assert page.status_code==200 and b'North East England' in page.data
    assert client.post(url,data={'action':'timers'}).status_code==400
    fields=dict(csrf_token=field(page,'csrf_token'),revision=field(page,'revision'),action='timers',
                enabled='yes',local_hours='24',source_days='7',school_name='Test council',school_source='https://example.org/term-dates')
    assert client.post(url,data=fields).status_code==302
    assert client.post(url,data=fields).status_code==422
    page=client.get(url)
    fields=dict(csrf_token=field(page,'csrf_token'),revision=field(page,'revision'),action='preset',
                occasion_id='teacher-summer',year='2027',lead='42',finish='0',event_date='2027-07-22')
    assert client.post(url,data=fields).status_code==302
    rec=client.get('/hero-campaigns/occasion-recommendation?occasion=leavers&year=2027')
    assert rec.json['anchor']=='2027-07-22'
    assert client.get('/hero-campaigns/occasion-recommendation?occasion=evil&year=2027').status_code==400
    with app.app_context():
        config,_=occasions.load(); assert config['local_hours']==24
        assert not (heroes.root()/'campaigns.json').exists()


def test_linked_create_then_source_change_never_rewrites_campaign(hero_app,monkeypatch):
    app,client,*_=hero_app
    page=client.get('/hero-campaigns/new')
    rec=client.get('/hero-campaigns/occasion-recommendation?occasion=easter&year=2027').json
    response=client.post('/hero-campaigns/new',data={**values(page),'desktop':picture(),
        'occasion_id':'easter','occasion_year':'2027','date_review':'yes','recommendation_digest':rec['digest'],
        'occasion_start':rec['start'],'occasion_end':rec['end']})
    assert response.status_code==302
    with app.app_context():
        path=heroes.root()/'campaigns.json'; before=path.read_bytes()
        monkeypatch.setattr(occasions,'fetch_dates',lambda url:{'2028':'2028-03-02'} if url==occasions.BOOK else {})
        assert occasions.check(force=True,timestamp=at('2026-12-06T12:00').timestamp())
        assert path.read_bytes()==before
        config,_=occasions.load()
        assert config['verified']['world-book:2028']=='2028-03-02'
        assert config['configured'] is False  # Check now alone does not activate timers.
        revision=(heroes.root()/'occasions.json').read_bytes()
        assert not occasions.check(timestamp=at('2026-12-06T13:00').timestamp())
        assert (heroes.root()/'occasions.json').read_bytes()==revision


def test_failed_check_preserves_known_dates_and_records_result(hero_app,monkeypatch):
    app,*_=hero_app
    with app.app_context():
        with occasions.edit() as config: config['verified']['world-book:2028']='2028-03-02'
        def unavailable(url): raise OSError('fictional failure')
        monkeypatch.setattr(occasions,'fetch_dates',unavailable)
        assert occasions.check(force=True)
        config,_=occasions.load()
        assert config['verified']['world-book:2028']=='2028-03-02'
        assert 'unavailable' in config['history'][0]['message']


def test_official_parser_requires_event_context_and_refuses_ambiguous_dates(monkeypatch):
    import requests
    class Response:
        status_code=200; headers={'Content-Type':'text/html'}
        content=b'Updated 1 January 2028. We will be celebrating World Book Day on 2 March 2028.'
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def raise_for_status(self): pass
        def iter_content(self,size): yield self.content
    def get(url,**kwargs):
        assert kwargs['allow_redirects'] is False and kwargs['stream']
        return Response()
    monkeypatch.setattr(requests,'get',get)
    assert occasions.fetch_dates(occasions.BOOK)=={'2028':'2028-03-02'}
    Response.content+=b' We will be celebrating World Book Day on 3 March 2028.'
    assert occasions.fetch_dates(occasions.BOOK)=={}
    with pytest.raises(ValueError): occasions.fetch_dates('https://localhost/private')


def test_worker_honours_grace_and_deployment_isolation(hero_app,monkeypatch):
    app,*_=hero_app; called=[]
    monkeypatch.setattr(occasions,'check',lambda **kw:called.append(kw))
    monkeypatch.setattr(occasions,'_next_poll',0)
    monkeypatch.setenv('TLC_SCHEDULER_READY_AT','99999999999')
    with app.app_context():
        occasions.worker_tick(); assert not called
        monkeypatch.setenv('TLC_SCHEDULER_READY_AT','0')
        app.config['TLC_DEPLOYMENT_PROOF']=(SimpleNamespace(automation=False),)
        occasions.worker_tick(); assert not called
        app.config.pop('TLC_DEPLOYMENT_PROOF')
        monkeypatch.setattr(occasions,'_next_poll',0)
        occasions.worker_tick(); assert len(called)==1


def test_calendar_permissions_and_failed_settings_are_isolated(hero_app):
    from app import db
    from app.models import User
    app,client,*_=hero_app
    page=client.get('/hero-campaigns/settings')
    assert client.post('/hero-campaigns/settings/check').status_code==400
    result=client.post('/hero-campaigns/settings',data=dict(csrf_token=field(page,'csrf_token'),
        revision=field(page,'revision'),action='timers',enabled='yes',local_hours='1',source_days='7'))
    assert result.status_code==422
    with app.app_context():
        assert not (heroes.root()/'occasions.json').exists()
        User.query.one().is_admin=False; db.session.commit()
    assert client.get('/hero-campaigns/settings').status_code==403
    assert client.get('/hero-campaigns/occasion-recommendation?occasion=easter&year=2027').status_code==403


def test_calendar_symlink_and_corrupt_data_fail_closed(hero_app,tmp_path):
    app,client,*_=hero_app
    with app.app_context():
        target=tmp_path/'protected'; target.write_bytes(b'protected')
        path=heroes.root()/'occasions.json'; path.symlink_to(target)
    assert client.get('/hero-campaigns/settings').status_code==409
    assert target.read_bytes()==b'protected'
    path.unlink(); path.write_bytes(b'{broken')
    assert client.get('/hero-campaigns/settings').status_code==409
