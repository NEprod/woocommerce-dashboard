"""Disposable browser-only hero preparation. Shopify is a strict fake."""
from io import BytesIO
from PIL import Image
from werkzeug.datastructures import FileStorage
from hero_campaigns_fixture import app
from app import hero_campaigns as heroes, hero_artwork, hero_shopify
from test_hero_shopify import Adapter
from flask import Response

adapter=Adapter()
hero_shopify.ShopifyAdapter=lambda:adapter
hero_shopify.active_platform=lambda:'shopify'
hero_shopify.shopify_settings=lambda:{'domain':'fixture.myshopify.com','token':'fictional-test-token-00000000','api_version':'2026-10'}
with app.app_context():
    buffer=BytesIO(); Image.new('RGB',(2200,800),'darkgreen').save(buffer,'PNG'); buffer.seek(0)
    preview,source=hero_artwork.save(FileStorage(stream=buffer,filename='fictional-hero.png'))
    data,revision=heroes.load()
    with heroes.edit(revision) as current:
        current['campaigns'][0].update(desktop=preview,desktop_source=source)
        current['staged']=dict(current['campaigns'][0], mobile=None)

@app.get('/__fixture/artwork/<int:width>')
def test_artwork(width):
    output=BytesIO()
    Image.new('RGB',(2200,800),'gold' if width==1440 else 'navy').save(output,'PNG')
    return Response(output.getvalue(),mimetype='image/png')

if __name__=='__main__':
    app.run(host='127.0.0.1',port=7550,use_reloader=False)
