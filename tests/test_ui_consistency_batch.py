"""First consistency batch: existing data/links, presentation only."""
from html.parser import HTMLParser
from flask import url_for
import pytest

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


def test_operations_groups_retain_all_sixteen_destinations(workshop):
    client = client_for(workshop)
    with workshop.test_request_context():
        destination = url_for('inventory.home')
        expected = [url_for('inventory.adaptive_stock'), url_for('fulfilment.index'), url_for('fulfilment.replenishment'),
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
    assert len(tiles) == 14
    assert sum('is-primary-action' in attrs['class'] for attrs in tiles) == 3
    assert 'No stock changes yet.' in home
    for symbol in ['printer', 'receive', 'move', 'clipboard-check', 'flag', 'layers', 'location', 'minus-circle']:
        assert f'#icon-{symbol}' in home
    assert home.count('#icon-arrow-right') == 14
    assert not any(tag in {'form', 'button'} for tag, _ in Elements(home).elements)


def test_full_ui_summary_links_and_visible_operational_context(workshop):
    client = client_for(workshop)
    item(client, 'material', 'PLA', 'Test PLA', unit='g')
    response = client.get('/production/orders/replenishment')
    assert response.status_code == 200
    assert 'Stock filters' in response.text
    elements = Elements(response.text).elements
    summaries = [attrs for tag, attrs in elements if tag == 'a' and
                 'dashboard-stat-card' in attrs.get('class', '')]
    assert len(summaries) == 6
    assert sum('ui-summary-primary' in row['class'] for row in summaries) == 1
    for key in ['total', 'healthy', 'low', 'out', 'manufacture', 'order']:
        assert any(row['href'].endswith('filter=' + key) for row in summaries)
    assert 'plans are not stock' in response.text
    assert 'planned, not received' in response.text

    packages = client.get('/packaging/').text
    help_start = packages.index('<details class="ui-guidance">')
    help_end = packages.index('</details>', help_start)
    assert 'Non-standardised Manufacturer ID' in packages[help_start:help_end]
    assert 'source-stale' not in packages[help_start:help_end]
    assert 'not remotely verified' not in packages[help_start:help_end]
    assert 'source-stale' in packages and 'not remotely verified' in packages


def test_dashboard_empty_orders_still_has_truthful_table(workshop):
    html = client_for(workshop).get('/').text
    assert 'aria-label="Recent saved orders"' in html
    assert '<th scope="col">Received (UK)</th>' in html
    assert '<td colspan="3">No saved ' in html


def test_presentation_scope_does_not_include_approved_reference_or_image_lists(workshop):
    client = client_for(workshop)
    for path in ['/production/', '/production/items/materials', '/production/items/components']:
        html = client.get(path).text
        wrapper = next(attrs for tag, attrs in Elements(html).elements
                       if tag == 'div' and 'app-content' in attrs.get('class', '').split())
        assert 'ui-consistent' not in wrapper['class']
    html = client.get('/settings').text
    assert 'app-content ui-consistent' in html
    assert html.index('aria-label="Configuration overview"') < html.index('id="settings-group-1"')


def test_all_tracked_page_and_partial_templates_compile(workshop):
    from pathlib import Path
    templates = Path(workshop.root_path) / 'templates'
    for source in templates.rglob('*.html'):
        workshop.jinja_env.get_template(source.relative_to(templates).as_posix())


@pytest.mark.parametrize('complete,profit,expected', [
    (True, '2.00', 'ui-summary-primary'),
    (True, '0.00', 'ui-summary-primary'),
    (True, '-1.00', 'ui-profit-loss'),
    (False, None, None),
])
def test_profit_emphasis_keeps_unknown_and_loss_distinct(workshop, complete, profit, expected):
    from flask import render_template
    result = dict(complete=complete, profit=profit, selling_price='5.00', cost='2.50',
                  fees='0.50', margin='40.00', lines=[], missing=['Fictional missing input'] if not complete else [],
                  assumption='Fictional rendering fixture only.')
    with workshop.test_request_context('/production/bom'):
        html = render_template('inventory/_profitability.html', result=result)
    summary = next(attrs for tag, attrs in Elements(html).elements
                   if tag == 'div' and 'ui-profit-summary' in attrs.get('class', ''))
    if expected:
        assert expected in summary['class']
    else:
        assert 'ui-summary-primary' not in summary['class']
        assert 'ui-profit-loss' not in summary['class']
        assert 'Not calculated' in html
    assert 'This is not net business profit' in html
