"""Loopback-only expected deliveries for materials and purchased components."""
from production_bom_fixture import app, client, directory
from test_expected_receiving import planned
from test_inventory import item
from app import db, order_work

if __name__=='__main__':
    first,_=planned(client)
    other=item(client,'purchased','ORDER-2','Bought part',unit='piece',minimum='5',reorder='20')
    with app.app_context():
        order_work.plan_replenishment(other,'c'*32,actor='fixture')
        db.session.commit()
    print(directory,flush=True)
    app.run(host='127.0.0.1',port=7513,use_reloader=False)
