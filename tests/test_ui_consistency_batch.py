"""First consistency batch: existing data/links, presentation only."""
from html.parser import HTMLParser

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
