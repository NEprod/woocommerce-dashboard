"""An unsaved worksheet. Never substitute current rates for historical costs."""
from decimal import Decimal, ROUND_HALF_UP
import re

from sqlalchemy import select, func

from app import db
from app.order_work_models import WorkPick, WorkRequirement, OrderWorkLine
from .models import Item

FIELDS = {
    'revenue': 'Revenue after discounts, refunds and tax, including delivery',
    'materials': 'Materials and components, including waste',
    'labour': 'Labour',
    'energy': 'Machine and energy costs',
    'packing': 'Packaging',
    'delivery': 'Postage and delivery',
    'fees': 'Channel and payment fees',
    'other': 'Other costs and allocated overheads',
}


def net_picks(order_id):
    quantity = func.sum(WorkPick.quantity)
    statement = (select(Item.id, Item.name, Item.unit, quantity.label('amount'))
                 .select_from(WorkPick)
                 .join(WorkRequirement, WorkRequirement.id == WorkPick.requirement_id)
                 .join(Item, Item.id == WorkRequirement.item_id)
                 .join(OrderWorkLine, OrderWorkLine.line_id == WorkRequirement.line_id)
                 .where(OrderWorkLine.order_id == order_id)
                 .group_by(Item.id, Item.name, Item.unit).having(quantity != 0).order_by(Item.name, Item.id))
    return db.session.execute(statement).all()


def calculate(data):
    amounts = {}
    for key, label in FIELDS.items():
        value = data.get(key, '').strip()
        if not re.fullmatch(r'[0-9]{1,10}(?:\.[0-9]{1,2})?', value):
            raise ValueError(f'{label} needs a non-negative amount in pounds with up to two decimal places.')
        amounts[key] = Decimal(value)
    revenue = amounts.pop('revenue')
    cost = sum(amounts.values())
    profit = revenue - cost
    margin = (profit * 100 / revenue).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) if revenue else None
    return dict(cost=f'{cost:.2f}', profit=f'{profit:.2f}', margin=margin)
