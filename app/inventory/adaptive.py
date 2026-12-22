"""Local demand forecasts. Nothing here posts stock or schedules a machine."""
from collections import defaultdict
from datetime import UTC, date, timedelta
from decimal import Decimal
from pathlib import PurePosixPath
from zoneinfo import ZoneInfo

from sqlalchemy.orm import joinedload
from app import order_work as work
from app.models import ShopifyOrder, ShopifyOrderLine
from app.order_work_models import OrderWorkLine
from . import manufacturing, service as stock
from .catalogue_bom import settings
from .models import Item
from .profitability import money

DEFAULTS = dict(days=14, minimum_orders=3, cap=20, start='', end='', mac_root='', windows_root='')
WINDOWS = (7, 14, 30, 90)


def validate(form):
    result = {}
    for key, upper in [('days',30), ('minimum_orders',30), ('cap',1000)]:
        n = int(form.get(key) or 0)
        if not 1 <= n <= upper:
            raise ValueError(f'Enter {key.replace("_"," ")} between 1 and {upper}.')
        result[key] = n
    start, end = (form.get(k,'').strip() for k in ('start','end'))
    if start and end:
        start, end = date.fromisoformat(start).isoformat(), date.fromisoformat(end).isoformat()
    if (start or end) and (not start or not end or start>end):
        raise ValueError('Choose both season dates in chronological order.')
    mac = form.get('mac_root','').strip().rstrip('/')
    if form.get('mac_root','').strip() and (not mac.startswith('/') or '..' in PurePosixPath(mac).parts
            or len(mac)>512 or any(ord(c)<32 for c in mac)):
        raise ValueError('Enter the full Mac folder path, for example /Volumes/TLC/03_Print_Designs.')
    from .production_files import windows_root
    return dict(result, start=start, end=end, mac_root=mac,
                windows_root=windows_root(form.get('windows_root', '').strip()))


def history(now, items):
    # Look up current verified catalogue links once per purchased SKU. A finished
    # stock mapping already replaces the BOM in preparation, so never expand both.
    sales = defaultdict(list)
    skipped = 0
    cache = {}
    query = ShopifyOrderLine.query.join(ShopifyOrder).outerjoin(
        OrderWorkLine, OrderWorkLine.line_id == ShopifyOrderLine.id).options(joinedload(ShopifyOrderLine.order)).filter(
        ShopifyOrder.created_at.between(now-timedelta(days=90), now),
        ShopifyOrder.test.is_(False), ShopifyOrder.cancelled_at.is_(None),
        ShopifyOrder.redacted_at.is_(None), ShopifyOrder.financial_status=='PAID',
        ShopifyOrderLine.is_current.is_(True), ShopifyOrderLine.current_quantity>0,
        (OrderWorkLine.state.is_(None) | (OrderWorkLine.state!='cancelled')),
        ((ShopifyOrder.fulfillment_status=='FULFILLED') | (OrderWorkLine.state=='dispatched')))
    for line in query:
        key = (line.order.store_id, line.product_id, line.variant_id, line.sku)
        try:
            if key not in cache:
                _, policy, amounts, _ = work.preparation(line, proof_override=False)
                cache[key] = policy, {k:v//line.current_quantity for k,v in amounts.items()}
            policy, amounts = cache[key]
        except (ValueError, OSError, LookupError, TypeError):
            skipped += 1
            continue
        personal = line.personalised or policy.get('personalised')
        finished = policy.get('source')=='finished_stock'
        for iid, each in amounts.items():
            item = items.get(iid)
            if not item:
                continue
            config = item.manufacturing or {}
            # Bespoke products can contribute only to explicitly reusable components.
            if personal and (finished or not config.get('adaptive')):
                continue
            if not (config.get('adaptive') or policy.get('adaptive')):
                continue
            sales[iid].append((line.order.id, line.order.created_at, line.sku,
                each * line.current_quantity // stock.SCALE, bool(policy.get('seasonal'))))
    return sales, skipped


def choose(item, need, limit, config):
    options = []
    for run in manufacturing.available_runs(item):
        count = (need + run['pieces'] - 1)//run['pieces']
        if count > 40 or count*run['pieces'] > limit:
            continue
        try:
            spend = manufacturing.run_cost(item, run, config)*count
        except ValueError:
            spend = None
        options.append((spend, count*run['pieces'], count, Decimal(run['duration'])*count, run))
    if not options:
        return None
    complete = all(o[0] is not None for o in options)
    spend, output, count, minutes, run = min(options, key=lambda o:o[:4] if complete else o[1:4])
    preview = manufacturing.preview(item, run['key'], count)
    baseline = next((o[0] for o in options if o[4]['pieces']==1 and o[0] is not None), None)
    upgrade = None
    # Only show larger prints backed by actual demand and a cheaper whole-run plan.
    smaller = [o for o in options if o[4]['pieces'] < run['pieces']]
    if complete and smaller and run['pieces'] <= max(5, need):
        previous = min(smaller, key=lambda o:o[:4])
        difference = previous[0] - spend
        if difference > 0 and money(difference) != '0.00':
            upgrade = dict(pieces=previous[4]['pieces'], count=previous[2],
                           cost=money(previous[0]), saving=money(difference))
    return dict(count=count, run=run, output=output, preview=preview, upgrade=upgrade,
                saving=money(baseline-spend) if spend is not None and baseline and spend<baseline else None)


def batch_upgrades(stock_health, dismissed):
    """Read-only dashboard suggestions, using the same demand and review as Adaptive Stock."""
    upgrades = []
    if not any(row['item'].kind == 'manufactured' for row in stock_health['rows']):
        return upgrades
    for row in report(stock_health)['rows']:
        plan = row['plan']
        if not plan or row['signature'] in dismissed or not plan['upgrade']:
            continue
        upgrades.append(row)
    return upgrades


def report(stock_health=None):
    config = settings()
    prefs = DEFAULTS | config.get('planning', {})
    now = work.now()
    uk = ZoneInfo('Europe/London')
    today = now.replace(tzinfo=UTC).astimezone(uk).date()
    season = prefs['start'] and prefs['start'] <= today.isoformat() <= prefs['end']
    items = {i.id:i for i in Item.query.filter_by(kind='manufactured',active=True).order_by(Item.name)}
    sales, skipped = history(now, items)
    health = {r['item'].id:r for r in (stock_health or work.stock_health())['rows']}
    rows = []
    for iid, item in items.items():
        m = item.manufacturing or {}
        if not m.get('adaptive') and not sales[iid]:
            continue
        recent = [s for s in sales[iid] if season or not s[4]]
        totals = {n:sum(s[3] for s in recent if s[1]>now-timedelta(days=n)) for n in WINDOWS}
        month = [s for s in recent if s[1]>now-timedelta(days=30)]
        orders = len({s[0] for s in month})
        state = health[iid]
        committed = max(state['demand'], state['reserved'])
        free = (state['on_hand']+state['incoming']-committed)//stock.SCALE
        days = prefs['days']
        if season and (m.get('seasonal') or any(s[4] for s in recent)):
            days = min(days, (date.fromisoformat(prefs['end'])-today).days+1)
        target = min(prefs['cap'], (totals[30]*days+29)//30, (totals[14]*days+13)//14)
        plan = None
        if not season and (m.get('seasonal') or (sales[iid] and not recent)):
            reason = 'Seasonal demand paused. Check the selling dates in settings.'
        elif orders < prefs['minimum_orders'] or len({s[1].replace(tzinfo=UTC).astimezone(uk).date() for s in month}) < 2 or not totals[14]:
            reason = 'Made to order until repeat sales span two days with demand in the last fortnight.'
        elif item.needs_recreating:
            reason = 'Recreate the component to add machine runs.'
        elif state['need'] or free < 0:
            reason = 'Resolve the existing order or minimum stock shortage in Replenishment first.'
        elif free >= target:
            reason = 'Stock and planned batches cover expected demand.'
        else:
            plan = choose(item, target-free, prefs['cap']-free, config)
            reason = ('Repeat sales support additional stock.' if plan else
                      'No available run fits the stock cap and 40-run limit.')
        signature = stock.digest(dict(id=iid, totals=totals, target=target, free=free, plan=plan))
        rows.append(dict(item=item, totals=totals, orders=orders, state=state, target=target,
                         days=days, reason=reason, skus=sorted({s[2] for s in month if s[2]}),
                         plan=plan, signature=signature))
    return dict(rows=sorted(rows,key=lambda r:r['plan'] is None), prefs=prefs, skipped=skipped)
