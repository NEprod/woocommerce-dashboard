"""Disposable hero planning UI. No real store or catalogue data."""
import os
from pathlib import Path
import sys
import tempfile
from io import BytesIO

os.environ['SECRET_KEY'] = 'hero-local-browser-fictional-secret-000000000000'
os.environ['DISCORD_ENABLED'] = 'false'
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
import pytest
import requests
from PIL import Image
from flask import abort, request, session
from werkzeug.datastructures import FileStorage
from test_taxonomy_workspace import registry_app
from app import db, hero_campaigns as heroes
from app.models import User

patch = pytest.MonkeyPatch()
temporary = Path(tempfile.mkdtemp(prefix='tlc-hero-browser-'))
fixture = registry_app.__wrapped__(temporary, patch)
app, _, _, _ = next(fixture)
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.jinja_env.auto_reload = True
requests.sessions.Session.request = lambda *a,**k: (_ for _ in ()).throw(AssertionError('Outbound requests forbidden'))
with app.app_context():
    User.query.one().is_admin = True
    db.session.commit()
    def image(color, dimensions):
        buffer = BytesIO(); Image.new('RGB', dimensions, color).save(buffer, 'PNG'); buffer.seek(0)
        return heroes.image(FileStorage(stream=buffer, filename='fictional.png'))
    desktop, mobile = image('darkgreen',(1100,500)), image('goldenrod',(400,600))
    seasonal = {**heroes.defaults(), 'name':'Christmas at TLC', 'heading':'A little Christmas magic',
        'eyebrow':'Seasonal favourites', 'body':'Thoughtful creations, made with love.',
        'cta_label':'Shop Christmas', 'cta_url':'/collections/christmas', 'enabled':True,
        'desktop':desktop, 'mobile':mobile, 'alt':'Fictional preview artwork'}
    launch = {**seasonal, 'id':heroes.defaults()['id'], 'kind':'release', 'name':'New winter collection',
        'heading':'Meet our latest creations', 'starts':'2026-12-01', 'weeks':2}
    with heroes.edit('new') as data:
        data['campaigns'] = [seasonal, launch]

@app.before_request
def fixture_login():
    if request.remote_addr not in {'127.0.0.1','::1'}:
        abort(403)
    session['_user_id'] = '1'; session['_fresh'] = True

if __name__ == '__main__':
    app.run(host='127.0.0.1',port=7550,use_reloader=False)
