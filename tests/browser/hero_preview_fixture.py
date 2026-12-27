"""Loopback-only Preview controls with a disposable shop."""
from hero_campaigns_fixture import app, patch
from app import hero_campaigns as heroes, hero_shopify as prep
from test_hero_shopify import Adapter
from test_hero_preview import install

adapter = Adapter()
prep.ShopifyAdapter = lambda: adapter
prep.active_platform = lambda: 'shopify'
prep.shopify_settings = lambda: dict(domain='fixture.myshopify.com', token='fictional-token-0000000000')
with app.app_context():
    _, revision = heroes.load()
    with heroes.edit(revision) as data:
        row = data['campaigns'][0]
        row.update(kind='fallback')
        data.update(campaigns=[row], staged=row.copy())
    prep.setup()
    for role in ('desktop', 'mobile'):
        prep.upload(row['id'], role, heroes.load()[1], use_preview=True)
    install(adapter, patch)

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=7550, use_reloader=False)
