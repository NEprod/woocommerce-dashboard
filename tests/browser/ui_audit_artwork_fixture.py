"""Existing collection-artwork route exercised with fictional local artwork."""
from io import BytesIO

from organisation_fixture import app, document, taxonomy
from PIL import Image
from werkzeug.datastructures import FileStorage
from app import taxonomy_images
from app.taxonomy_workspace import validate

original = BytesIO()
Image.new('RGB', (320, 180), '#1F3D2E').save(original, format='PNG')
original.seek(0)
with app.app_context():
    image = taxonomy_images.store(FileStorage(stream=original, filename='fictional-artwork.png', content_type='image/png'))
document['storefront_collections'][0]['image_sha256'] = image
(taxonomy / 'registry.json').write_bytes(validate(document))

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=7531, use_reloader=False)
