"""Explicit, store-bound Shopify Preview handoff. Never creates files or changes themes."""
from contextlib import contextmanager
from datetime import datetime
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import time

from flask import current_app

from app import hero_campaigns as heroes, hero_planner, hero_shopify as prep
from app import hero_preview_queries as queries
from app.utils.atomic_files import atomic_write_json

Error = heroes.CampaignError
TYPES = dict(campaign_name='single_line_text_field', **{k: t for k, _, t in prep.FIELDS})
BOUND = set(TYPES) - {'campaign_name', 'image_alt'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def signature(state):
    secret = current_app.secret_key
    key = secret.encode() if isinstance(secret, str) else secret
    return hmac.new(key, ('hero-preview:' + digest(state)).encode(), 'sha256').hexdigest()


def load():
    try:
        fd = os.open(heroes.root() / 'preview.json', os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return {'enabled': False, 'history': []}
    with os.fdopen(fd, 'rb') as file:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise Error('Preview receipt must be a regular file.')
        try:
            raw = file.read(heroes.LIMIT + 1)
            record = json.loads(raw)
            if len(raw) <= heroes.LIMIT and hmac.compare_digest(record['signature'], signature(record['state'])):
                return record['state']
        except (ValueError, KeyError, TypeError):
            pass
    raise Error('Invalid Preview receipt. Check instance storage and the signing key before continuing.')


def save(state):
    record = {'signature': signature(state), 'state': state}
    if len(json.dumps(record, indent=2)) > heroes.LIMIT:
        raise Error('Preview receipt too large. Review stored content.')
    atomic_write_json(heroes.root() / 'preview.json', record)


@contextmanager
def locked():
    fd = os.open(heroes.root() / '.preview-lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'a') as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Error('Preview is busy. Refresh and try again.') from None
        yield load()


def connected(section):
    """Only count enabled blocks in render order, not orphaned settings."""
    def binding(value, key):
        return isinstance(value, str) and re.search(
            r'\{\{\s*metaobjects\.tlc_hero\.preview\.' + key + r'(?:\.value|\s*\|\s*metafield_tag)\s*\}\}', value)

    def blocks(parent):
        for name in parent.get('block_order', []):
            block = parent['blocks'][name]
            if not block.get('disabled'):
                yield block
                yield from blocks(block)

    settings = section['settings']
    if (section.get('disabled') or not settings.get('custom_mobile_media')
            or settings.get('media_type_1') != 'image' or settings.get('media_type_1_mobile') != 'image'
            or not binding(settings.get('image_1'), 'desktop_image')
            or not binding(settings.get('image_1_mobile'), 'mobile_image')):
        return False
    found = set()
    for block in blocks(section):
        fields = block['settings']
        if block['type'] == 'text':
            found.update(key for key in ('eyebrow', 'heading', 'body') if binding(fields.get('text'), key))
        if (block['type'] == 'button' and binding(fields.get('label'), 'cta_label')
                and binding(fields.get('link'), 'cta_url')):
            found.update(('cta_label', 'cta_url'))
    return found == BOUND - {'desktop_image', 'mobile_image'}


def inspect(adapter, config, shop):
    result = adapter._read(config, queries.CHECK, {})
    entry = result.get('metaobjectByHandle')
    if not entry or entry['type'] != 'tlc_hero' or entry['handle'] != 'preview':
        raise Error('Cannot verify the TLC Hero Preview entry.')
    definition = entry['definition']
    if (result['shop']['id'] != shop['shop_id'] or not entry['updatedAt']
            or not re.fullmatch(r'gid://shopify/Metaobject/\d+', entry['id'])
            or definition['access']['storefront'] != 'PUBLIC_READ'
            or {f['key']: f['type']['name'] for f in definition['fieldDefinitions']} != TYPES):
        raise Error('Shop or Preview definition differs. Check all nine fields and storefront access.')
    themes = result['themes']
    main, drafts = [], []
    for theme in themes['nodes']:
        files = theme['files']['nodes']
        if len(files) != 1 or files[0]['filename'] != 'templates/index.json':
            raise Error('Could not verify the homepage templates.')
        content = files[0]['body']['content']
        if theme['role'] == 'MAIN':
            main.append(theme['id'])
            if 'tlc_hero' in content:
                raise Error('Published homepage references TLC Hero. Preview writes are blocked.')
        elif theme['role'] == 'UNPUBLISHED' and 'tlc_hero' in content:
            page = json.loads(re.sub(r'^\s*/\*.*?\*/', '', content, flags=re.S))
            sections = [page['sections'][key] for key in page['order']]
            if any(section['type'] == 'hero' and connected(section) for section in sections):
                drafts.append(theme)
    if themes['pageInfo']['hasNextPage'] or len(main) != 1 or len(drafts) != 1:
        raise Error('Expected one published homepage and one unpublished Hero with seven Preview connections.')
    draft = drafts[0]
    target = dict(shop=shop['shop_id'], domain=config.domain, host=result['shop']['primaryDomain']['host'],
                  main=main[0], draft=draft['id'], name=draft['name'], entry=entry['id'], definition=definition['id'])
    if not re.fullmatch(r'[a-z0-9.-]+', target['host']) or not re.fullmatch(r'gid://shopify/OnlineStoreTheme/\d+', target['draft']):
        raise Error('Cannot verify preview domain or theme.')
    values = {field['key']: field['value'] for field in entry['fields'] if field['value']}
    if not values.get('campaign_name') or set(values) - TYPES.keys():
        raise Error('Unexpected Preview content. Review the entry in Shopify.')
    return dict(target=target, values=values, updated=entry['updatedAt'])


def proposal(row, receipts, host):
    if not row:
        raise Error('Stage a Hero in Storefront rehearsal first.')
    values = {k: row['alt' if k == 'image_alt' else k] for k in TYPES if k != 'campaign_name'
              and not k.endswith('_image')}
    # The internal campaign name stays private and the picker label stays stable.
    values['campaign_name'] = 'TLC Hero · Preview'
    for role in ('desktop', 'mobile'):
        if role == 'mobile' and not row.get(role):
            values['mobile_image'] = values['desktop_image']
            continue
        asset = prep.current_asset(row, role, receipts)
        if not asset or asset['status'] != 'ready' or not asset.get('id'):
            raise Error(f"{row['name']} needs verified {role} artwork in Shopify preparation.")
        values[role + '_image'] = asset['id']
    if values['cta_url'].startswith('/'):
        values['cta_url'] = 'https://' + host + values['cta_url']
    return {k: v for k, v in values.items() if v}


def plan(data, receipts, host):
    rows = [row for row in data['campaigns'] if row['enabled']]
    if not any(row['kind'] == 'fallback' for row in rows):
        raise Error('An enabled fallback is required for scheduled Preview.')
    return digest([data['interval'], rows, [proposal(row, receipts, host) for row in rows]])


def verify_files(adapter, config, values, receipts):
    for file_id in {values.get('desktop_image'), values.get('mobile_image')} - {None}:
        node = adapter._read(config, prep.q.READ_FILE, {'id': file_id}).get('node')
        if not node or node['id'] != file_id or node['fileStatus'] != 'READY' or not node.get('image'):
            raise Error('Preview image is unavailable. Review Shopify Files.')
        for filename, asset in receipts['assets'].items():
            if asset.get('id') == file_id:
                prep.file_result(dict(asset), node, filename)


def log(state, message):
    state['history'] = [{'at': datetime.now(heroes.LONDON).strftime('%d %b %Y %H:%M %Z'),
                         'message': message}, *state['history'][:19]]


def accepted(state, remote):
    pending = state.pop('pending')
    state.update(previous=state['remote']['values'], remote=remote, verified=True)
    log(state, 'Verified · ' + pending['label'])


def run(action, revision=None, token=None):
    with locked() as state:
        if action == 'pause':
            state['enabled'] = False
            log(state, 'Schedule paused')
            save(state)
            return
        if action == 'tick':
            if not state['enabled']:
                return
        elif token != digest(state):
            raise Error('Preview changed. Reload before continuing.')
        before = digest(state)
        try:
            execute(state, action, revision)
        except Exception as exc:
            state['enabled'] = False
            state['error'] = str(exc) if isinstance(exc, Error) else (
                'Preview check failed. Verify Shopify access, theme reads and metaobject permissions.')
            log(state, state['error'])
            save(state)
            raise Error(state['error']) from None
        state.pop('error', None)
        if digest(state) != before:
            save(state)


def execute(state, action, revision):
    data, current = heroes.load()
    if action != 'tick' and revision != current:
        raise Error('Campaigns changed. Reload before continuing.')
    receipts = prep.load()
    prior = state.get('remote')
    if action == 'tick':
        host = prior['target']['host']
        if state['plan'] != plan(data, receipts, host):
            raise Error('Approved campaigns, rotation or artwork changed. Review and enable again.')
        row = heroes.schedule(data)['selected']
        if proposal(row, receipts, host) == prior['values']:
            return
    adapter, config, shop = prep.connection()
    if config.api_version != '2026-10':
        raise Error('Preview requires Shopify API 2026-10.')
    scopes = set(shop['scopes'])
    for resource in ('metaobjects', 'metaobject_definitions', 'themes'):
        if not {f'read_{resource}', f'write_{resource}'} & scopes:
            raise Error('Dashboard Shopify access is missing read_' + resource + '.')
    remote = inspect(adapter, config, shop)
    target = remote['target']
    if prior and prior['target'] != target:
        raise Error('The store, Preview entry or themes changed. Check the saved target.')
    if action == 'check':
        state['can_write'] = 'write_metaobjects' in scopes
        state.pop('external', None)
        if state.get('pending') and remote['values'] == state['pending']['values']:
            accepted(state, remote)
        elif prior and prior != remote:
            state['external'] = remote
            raise Error('Shopify Preview changed externally. Compare the new values before accepting them.')
        else:
            state.pop('pending', None)
            state['remote'] = remote
        log(state, 'Checked Shopify Preview')
        return
    if action == 'accept':
        if not prior or remote != state.get('external'):
            raise Error('Check the external changes again before accepting them.')
        state.pop('external')
        state.pop('pending', None)
        state.update(remote=remote, previous=prior['values'], verified=False, enabled=False)
        log(state, 'Accepted external Preview values locally')
        return
    if not prior or prior != remote or state.get('pending') or state.get('external'):
        raise Error('Check Shopify Preview again. The entry is unverified or changed.')
    if 'write_metaobjects' not in shop['scopes']:
        raise Error('The dashboard connection needs write_metaobjects access.')
    if action != 'restore' and receipts.get('store') != dict(id=shop['shop_id'], domain=config.domain):
        raise Error('Verify preparation receipts for this shop first.')
    if action == 'enable':
        if not state.get('verified'):
            raise Error('Send and verify one staged version before scheduling.')
        state.update(plan=plan(data, receipts, target['host']), enabled=True)
        log(state, 'Schedule enabled')
        return
    if action == 'restore':
        values, label = state['previous'], 'Restored previous Preview'
    elif action in ('send', 'tick'):
        if action == 'send':
            row = data.get('staged')
            if row not in data['campaigns']:
                raise Error('Stage the current saved campaign before sending.')
        values, label = proposal(row, receipts, target['host']), row['name']
        errors = hero_planner.artwork(row)[1]
        if errors:
            raise Error(errors[0])
    else:
        raise Error('Unknown Preview action.')
    if action != 'tick':
        state['enabled'] = False
    verify_files(adapter, config, values, receipts)
    if values == remote['values']:
        if action == 'send':
            state['verified'] = True
        log(state, 'Already matches · ' + label)
        return
    if inspect(adapter, config, shop) != remote or heroes.load()[1] != current:
        raise Error('Preview or campaigns changed during verification. Review again.')
    if action == 'tick' and heroes.schedule(data)['selected'] != row:
        return
    state['pending'] = dict(values=values, label=label)
    resume = state['enabled']
    state['enabled'] = False
    save(state)
    result = adapter._write(config, queries.UPDATE, {
        'id': target['entry'], 'input': {'values': values}}).get('metaobjectUpdate') or {}
    if result.get('userErrors') != [] or (result.get('metaobject') or {}).get('id') != target['entry']:
        raise Error('Shopify did not confirm the Preview update. Check Preview before another attempt.')
    after = inspect(adapter, config, shop)
    if after['target'] != target or after['values'] != values:
        raise Error('Preview readback differs. Check Shopify before continuing.')
    accepted(state, after)
    state['enabled'] = resume


_next_poll = 0


def worker_tick():
    global _next_poll
    now = time.time()
    proof = current_app.config.get('TLC_DEPLOYMENT_PROOF')
    if (now < _next_poll or now < float(os.environ.get('TLC_SCHEDULER_READY_AT', '0'))
            or proof and not proof[0].automation):
        return
    _next_poll = now + 30
    path = Path(current_app.instance_path) / 'hero-campaigns' / 'preview.json'
    if path.exists() and load()['enabled']:
        run('tick')
