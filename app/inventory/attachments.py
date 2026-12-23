"""Private workshop files. Changes share the owning record's save transaction."""
from werkzeug.utils import secure_filename
from app import db
from .models import Item, MaterialPreset, WorkshopAttachment

LIMIT = 10 * 1024 * 1024


def owner_key(owner):
    if isinstance(owner, Item) and owner.kind == 'purchased':
        return {'item_id': owner.id}
    if isinstance(owner, MaterialPreset) and owner.defaults.get('profile_type') == 'filament':
        return {'preset_id': owner.id}
    return None


def entries(owner):
    key = owner_key(owner)
    if not key:
        return {}
    return {a.slot: a for a in WorkshopAttachment.query.filter_by(**key)}


def save(owner, files, form):
    uploads = {k: files.getlist(k) for k in files if k.startswith('certificate_')}
    removals = {k for k in form if k.startswith('remove_certificate_')}
    if not uploads and not removals:
        return
    key = owner_key(owner)
    if (not key or uploads.keys() - {'certificate_1', 'certificate_2'}
            or removals - {'remove_certificate_1', 'remove_certificate_2'}):
        raise ValueError('Attach up to two PDFs to a purchased component or filament preset.')
    existing = entries(owner)
    for slot in (1, 2):
        name = f'certificate_{slot}'
        selected = [f for f in uploads.get(name, ()) if f.filename]
        remove = form.get('remove_' + name) == 'yes'
        if len(selected) > 1 or (selected and remove):
            raise ValueError(f'Choose one replacement or remove certificate {slot}.')
        attachment = existing.get(slot)
        if remove and attachment:
            db.session.delete(attachment)
        if not selected:
            continue
        upload = selected[0]
        raw = upload.stream.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError(f'Certificate {slot} exceeds 10 MB.')
        if (not upload.filename.lower().endswith('.pdf') or not raw.startswith(b'%PDF-')
                or not raw.rstrip().endswith(b'%%EOF')):
            raise ValueError(f'Choose a PDF file for certificate {slot}.')
        if not attachment:
            attachment = WorkshopAttachment(**key, slot=slot)
            db.session.add(attachment)
        stem = secure_filename(upload.filename.replace(chr(92), '/').split('/')[-1][:-4])
        attachment.filename = (stem[:156] or f'certificate-{slot}') + '.pdf'
        attachment.content = raw
