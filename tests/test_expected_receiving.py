from uuid import uuid4
import pytest

from app import db, order_work as work
from app.inventory import service as stock
from app.inventory.models import Transaction
from test_setup_flow import setup_app
from test_inventory import workshop, client_for, item, review, approve, transact, location


def planned(client, kind='material'):
    iid = item(client, kind, 'ORDER-1', 'Delivery example', unit='g' if kind=='material' else 'piece',
               pack_qty='10', pack_price='2', minimum='5', reorder='20')
    with client.application.app_context():
        plan = work.plan_replenishment(iid, uuid4().hex, actor='operator')
        db.session.commit()
        return iid, plan.id


@pytest.mark.parametrize('kind', ['material','purchased'])
def test_receiving_partial_full_reversal_and_replay(workshop, kind):
    c=client_for(workshop)
    iid,pid=planned(c,kind)
    assert 'Receive delivery' in c.get('/production/orders/replenishment').text
    for url in (f'/production/item/{iid}', f'/production/stock/receive?item_id={iid}'):
        assert pid in c.get(url).text
    page=c.get(f'/production/stock/receive?item_id={iid}&purchase_plan={pid}')
    assert 'name="qty" value="20"' in page.text
    assert not review(c,'receive',iid,qty='10',purchase_plan=pid)[1]
    assert not review(c,'receive',iid,qty='3',entry_unit='packs',unassigned='yes',purchase_plan=pid)[1]
    target=location(c, 'BIN-1','Bin')
    preview,token=review(c,'receive',iid,qty='1',entry_unit='packs',destination=target,purchase_plan=pid)
    assert 'Expected incoming 20 → 10' in preview.text
    for _ in range(2):
        response=approve(c,'receive',token)
        assert response.status_code==303
    with workshop.app_context():
        assert stock.balance(iid)==10*stock.SCALE
        assert work.stock_health()['rows'][0]['incoming']==10*stock.SCALE
        assert Transaction.query.filter_by(kind='receive').count()==1
    receipt=transact(c,'receive',iid,qty='10',unassigned='yes',purchase_plan=pid)
    assert '0 outstanding' in c.get('/production/orders/replenishment').text
    with workshop.app_context():
        assert stock.balance(iid)==20*stock.SCALE
        assert not work.expected_deliveries(iid)
    transact(c,'reversal',original=receipt.split('/')[-1],reason='Duplicate')
    with workshop.app_context():
        assert stock.balance(iid)==10*stock.SCALE
        assert work.expected_deliveries(iid)[0][1]==10*stock.SCALE


def test_link_existing_and_stale_receiving(workshop):
    c=client_for(workshop)
    iid,pid=planned(c)
    wrong=item(c,'material','WRONG','Wrong item',unit='g')
    assert not review(c,'receive',wrong,qty='1',unassigned='yes',purchase_plan=pid)[1]
    receipt=transact(c,'receive',iid,qty='5',unassigned='yes')
    assert 'Link existing receipt' in c.get(receipt).text
    _,token=review(c,'receive',iid,qty='3',unassigned='yes',purchase_plan=pid)
    link=dict(receipt=receipt.split('/')[-1],confirmed='yes',reason='Matched',request_id=uuid4().hex)
    assert c.post('/production/orders/replenishment/plan/'+pid,data=link).status_code==303
    assert 'Link existing receipt' not in c.get(receipt).text
    assert approve(c,'receive',token).status_code==409
    _,token=review(c,'receive',iid,qty='3',unassigned='yes',purchase_plan=pid)
    with workshop.app_context():
        assert work.expected_deliveries(iid)[0][1]==15*stock.SCALE
        work.reconcile_purchase(pid,'',uuid4().hex,actor='operator',reason='Cancelled',cancel=True)
        db.session.commit()
    assert approve(c,'receive',token).status_code==409
    with workshop.app_context():
        assert stock.balance(iid)==5*stock.SCALE and not work.expected_deliveries(iid)
