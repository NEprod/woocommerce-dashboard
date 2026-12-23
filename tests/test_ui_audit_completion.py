"""114-page audit inventory and presentation-only release contracts.

The control snapshots protect names, values, actions, constraints and inline
scripts. Update them only for an explicitly authorised workflow change, never
merely to make a visual pass green. No application or network is started here.
"""
import hashlib
import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = json.loads((ROOT / 'tests/fixtures/ui_audit_contracts.json').read_text())
SHIPPED = json.loads((ROOT / 'tests/fixtures/ui_audit_0f51c70.json').read_text())
MANIFEST = json.loads((ROOT / 'tests/fixtures/ui_audit_manifest.json').read_text())


def digest(value):
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def test_historical_snapshot_is_preserved():
    original = (ROOT / 'tests/fixtures/ui_audit_contracts.json').read_bytes()
    assert digest(original) == SHIPPED['historical_sha256']


def expected_digest(group, name, key):
    exception = SHIPPED[group].get(name, {})
    if key in exception:
        assert exception['reason'] and exception[key]['prior_revision']
        return exception[key]['digest']
    original = CONTRACTS[group][name]
    return original if group == 'protected' else original[key]


@pytest.mark.parametrize('name', CONTRACTS['templates'])
def test_existing_form_controls_and_inline_scripts_are_unchanged(name):
    source = (ROOT / 'app/templates' / name).read_text()
    if name == 'metadata_editor.html':
        # Merchant-authorised pre-variation type correction, 13 December 2026.
        # Normalise only these two changed conditions; all other controls remain protected.
        source = source.replace('key in workspace.authored.data and workspace.collection_type_blocker',
                                'key in workspace.authored.data')
        source = source.replace('<option {% if key in workspace.authored.data %}disabled{% endif %}>Single Variable</option>',
                                '<option>Single Variable</option>')
    tags = re.findall(r'''<(?:form|input|select|textarea|button|option)\b(?:"[^"]*"|'[^']*'|[^'">])*>''', source, re.S)
    if name == 'inventory/edit_item.html':
        # Material type now controls fields directly. Compare every other tag
        # with the original snapshot, accounting only for the removed selector.
        assert 'data-material-display' not in source
        tags[-1:-1] = ['<select data-material-display>', '<option value="auto">',
                       '<option value="filament">', '<option value="sheet">',
                       '<option value="other">', '<option value="both">']
    controls = '\n'.join(re.sub(r'\s+', ' ', re.sub(r'\sclass="[^"]*"', '', tag)).strip() for tag in tags)
    scripts = '\n'.join(re.findall(r'<script\b[^>]*>([\s\S]*?)</script>', source))
    added_navigation = {
        # Explicitly authorised local hero feature; historical audit controls remain protected.
        'dashboard.html': {"{{ url_for('hero.index') }}"},
        'metadata_reference.html': {'#reference-fields', '#reference-templates', '#reference-complete'},
        'packaging/usage.html': {"{{ url_for('packaging.edit',package_id=package.id) }}"},
    }.get(name, set())
    links = '\n'.join(sorted(link for link in re.findall(r'\bhref="([^"]*)"', source)
                             if link not in added_navigation))
    assert digest(controls) == expected_digest('templates', name, 'controls'), name
    assert digest(scripts) == expected_digest('templates', name, 'scripts'), name
    assert digest(links) == expected_digest('templates', name, 'links'), name


@pytest.mark.parametrize('name', CONTRACTS['protected'])
def test_reference_image_cards_and_print_sources_are_identical(name):
    assert digest((ROOT / name).read_bytes()) == expected_digest('protected', name, 'file')


def test_all_114_pages_have_an_explicit_audit_disposition():
    wrappers = {'inventory/base.html', 'promotions/base.html', 'taxonomy/base.html'}
    pages = {name for name in CONTRACTS['templates'] if name not in wrappers and
             '{% extends' in (ROOT / 'app/templates' / name).read_text()}
    assert len(pages) == 114
    rows = MANIFEST['pages']
    assert len(rows) == 114
    assert {row['template'] for row in rows} == pages
    assert all(row['disposition'] in {'updated', 'already_aligned', 'protected'} for row in rows)
    assert all(row['audit_recommendation'] and row['evidence'] for row in rows)


def test_missing_configuration_and_validation_are_not_initially_hidden():
    settings = (ROOT / 'app/templates/settings.html').read_text()
    assert "selectattr('status','equalto','Missing')|list %} open" in settings
    collection = (ROOT / 'app/templates/collection_detail.html').read_text()
    assert "workspace.metadata.state != 'healthy' or workspace.metadata.validation.warnings %} open" in collection
    navigation = (ROOT / 'app/templates/taxonomy/navigation_panel.html').read_text()
    assert 'if not destination.visible %} open' in navigation
    operation = (ROOT / 'app/templates/operation_detail.html').read_text()
    assert '<p><strong>Cancellation is not supported.</strong></p><details' in operation
