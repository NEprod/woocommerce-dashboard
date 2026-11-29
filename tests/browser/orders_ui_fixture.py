"""Populated Orders presentation fixture: temporary data, loopback, no outbound traffic."""
from pathlib import Path
import tempfile

from orders_fixture import create_fixture
from flask import abort, request, session
import requests
from app import db
from app.models import Settings

requests.sessions.Session.request = lambda *a, **k: (_ for _ in ()).throw(AssertionError('Outbound request denied'))
app = create_fixture(Path(tempfile.mkdtemp(prefix='tlc-ui-orders-')))
with app.app_context():
    # The existing fictional purchase is a test order. Honour the saved policy,
    # rather than trying to bypass it with a request/overview argument.
    Settings.query.first().include_test_orders = True
    db.session.commit()


@app.before_request
def fixture_login():
    if request.remote_addr not in {'127.0.0.1', '::1'}:
        abort(403)
    session['_user_id'] = '1'
    session['_fresh'] = True


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=7518, use_reloader=False)
