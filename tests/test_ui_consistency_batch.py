"""First consistency batch: existing data/links, presentation only."""
from html.parser import HTMLParser
from flask import url_for

from test_inventory import workshop, client_for, item
from test_setup_flow import setup_app


class Elements(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.elements = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


def test_inventory_filters_and_accessible_edit_links(workshop):
    client = client_for(workshop)
    material = item(client, 'material', 'BLUE', 'Blue PLA', unit='g')
    component = item(client, 'purchased', 'KEY', 'Keyring hardware')
    for group, record, name in [('materials', material, 'Blue PLA'),
                                ('components', component, 'Keyring hardware')]:
        response = client.get(f'/production/items/{group}')
        assert response.status_code == 200
        html = response.text
        elements = Elements(html).elements
        form = next(attrs for tag, attrs in elements if tag == 'form' and
                    attrs.get('aria-label') == f'Filter {group}')
        assert form['method'] == 'get' and 'products-toolbar' in form['class']
        edit = next(attrs for tag, attrs in elements if tag == 'a' and
                    attrs.get('aria-label') == f'Edit {name}')
        assert edit['href'] == f'/production/item/{record}/edit'
        assert 'icon-action' in edit['class'] and '#icon-edit' in html
        assert f'href="/production/item/{record}"' in html
        assert 'Stock Card' in html and 'collection-card-media' in html
        assert client.get(f'/production/items/{group}?q=not-here').text.count('collection-card-media') == 0


def test_dashboard_heading_precedes_stock_and_retains_all_destinations(workshop):
    client = client_for(workshop)
    item(client, 'material', 'PLA', 'Test PLA', unit='g')
    response = client.get('/')
    assert response.status_code == 200
    html = response.text
    assert html.index('class="page-title"') < html.index('id="stock-summary-title"')
    elements = Elements(html).elements
    stock_links = [attrs['href'] for tag, attrs in elements if tag == 'a' and
                   'dashboard-stat-card' in attrs.get('class', '') and 'filter=' in attrs.get('href', '')]
    assert len(stock_links) == 6
    for key in ['total', 'healthy', 'low', 'out', 'manufacture', 'order']:
        assert any(f'filter={key}' in link for link in stock_links)
    assert 'class="app-card dashboard-stock"' not in html
    assert 'class="app-card orders-overview"' not in html
    assert html.count('#icon-orders') >= 3


def test_operations_groups_retain_all_fifteen_destinations(workshop):
    client = client_for(workshop)
    with workshop.test_request_context():
        destination = url_for('inventory.home')
        expected = [url_for('fulfilment.index'), url_for('fulfilment.replenishment'),
                    url_for('inventory.lookup'), url_for('inventory.create_batches'),
                    url_for('inventory.bom_planner'), url_for('inventory.costing_settings'),
                    url_for('inventory.locations')]
        expected += [url_for('inventory.workflow', kind=kind) for kind in
                     ['use', 'receive', 'production', 'move', 'count', 'opening']]
        expected += [url_for('inventory.items', group=group) for group in ['materials', 'components']]
    response = client.get(destination)
    assert response.status_code == 200
    html = response.text
    home = html.split('class="workshop-home"', 1)[1]
    links = [attrs['href'] for tag, attrs in Elements(home).elements if tag == 'a']
    assert sorted(links) == sorted(expected)
    assert home.count('<section aria-labelledby=') == 3
    assert 'class="app-card"' not in home
    tiles = [attrs for tag, attrs in Elements(home).elements if tag == 'a' and 'workshop-tile' in attrs.get('class', '').split()]
    assert len(tiles) == 13
    assert sum('is-primary-action' in attrs['class'] for attrs in tiles) == 3
    assert 'No stock changes yet.' in home
    for symbol in ['printer', 'receive', 'move', 'clipboard-check', 'flag', 'layers', 'location', 'minus-circle']:
        assert f'#icon-{symbol}' in home
    assert home.count('#icon-arrow-right') == 13
    assert not any(tag in {'form', 'button'} for tag, _ in Elements(home).elements)
