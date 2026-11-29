"""Production presentation fixture: fictional data, loopback, outbound denied."""
from stock_cards_fixture import app, client, db
from test_inventory import transact, review
from app.inventory.models import Location

with app.app_context():
    destination = Location.query.filter_by(name='Fictional tub').one()
    destination_id = destination.id

receipt = transact(client, 'opening', 1, destination=str(destination_id), qty='1000', cost='20', reason='Fictional layout fixture')
preview, _ = review(client, 'count', 1, destination=str(destination_id), qty='1000', reason='Fictional preview only')
assert preview.status_code == 200

# Fixture creation uses the test client before the loopback server starts.
# Allow registering these two test-only inspection routes, never in app code.
app._got_first_request = False


@app.get('/__production-preview')
def fixture_preview():
    return preview.text


@app.get('/__production-pages')
def fixture_pages():
    base = '/production'
    pages = [base+'/', base+'/items/materials', base+'/items/components', base+'/items/catalogue',
             base+'/item/1', base+'/item/2', base+'/item/1/edit', base+'/item/2/edit',
             base+'/item/new/material', base+'/item/new/purchased', base+'/item/new/manufactured',
             base+'/components/new-group', base+'/locations', base+f'/location/{destination_id}',
             base+'/location/new', base+f'/location/{destination_id}/edit', base+'/lookup',
             base+'/history', receipt, '/__production-preview', base+'/batches/create',
             base+'/batch/1', base+'/batch/1/complete', base+'/costing/settings', base+'/bom',
             base+'/orders/', base+'/orders/replenishment']
    pages += [base+'/stock/'+kind for kind in ['receive','production','move','count','opening','use']]
    pages += [base+'/stock/'+kind+'?item_id='+('2' if kind=='production' else '1') for kind in ['receive','production','move','count','opening','use']]
    return {'pages':pages}


if __name__ == '__main__':
    app.run(host='127.0.0.1',port=7514,use_reloader=False)
