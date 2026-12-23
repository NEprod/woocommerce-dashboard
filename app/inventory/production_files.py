"""Read-only production file selection. Never serve files or execute a supplied path."""
import os
from pathlib import Path, PurePosixPath
from urllib.parse import urlencode, quote

from flask import current_app, g
from .catalogue_bom import settings

EXTENSIONS = ('.psd', '.psb', '.ai', '.3mf', '.lbrn', '.lbrn2', '.svg', '.dxf', '.pdf', '.gcode', '.stl')


def root():
    return Path(current_app.config.get('PRODUCTION_FILES_ROOT') or '/production-files')


def relative(value):
    if not isinstance(value, str) or len(value) > 512 or '\\' in value or any(ord(c)<32 for c in value):
        raise ValueError('Invalid production path.')
    if value.startswith('/production-files/'):
        value = value[len('/production-files/'):]
    if not value or any(not s or s.startswith('.') for s in value.split('/')):
        raise ValueError('Choose a file inside Production Files.')
    return value


def checked(value='', folder=False):
    path = root()
    if not path.is_absolute() or path == Path('/') or path.is_symlink() or not path.is_dir():
        raise ValueError('Mount your production folder at /production-files in read-only mode.')
    if value or not folder:
        for part in relative(value).split('/'):
            path = path / part
            if path.is_symlink():
                raise ValueError('Linked paths are unavailable.')
    if folder:
        if not path.is_dir():
            raise ValueError('Production folder unavailable.')
    elif not path.is_file() or not path.name.lower().endswith(EXTENSIONS):
        raise ValueError('Production file unavailable.')
    return path


def listing(value):
    folder = checked(value, folder=True)
    rows = []
    with os.scandir(folder) as entries:
        for entry in entries:
            if entry.name.startswith('.') or entry.is_symlink():
                continue
            path = Path(entry.path).relative_to(root()).as_posix()
            if len(path)>512 or '\\' in path or any(ord(c)<32 for c in path):
                continue
            directory = entry.is_dir(follow_symlinks=False)
            if directory or (entry.is_file(follow_symlinks=False) and entry.name.lower().endswith(EXTENSIONS)):
                rows.append(dict(name=entry.name, path=path, folder=directory))
    return sorted(rows, key=lambda r:(not r['folder'],r['name'].casefold()))


def mac_link(value):
    if not value:
        return None
    if not hasattr(g, 'production_mac'):
        g.production_mac = settings().get('planning', {}).get('mac_root', '')
    try:
        file = checked(value)
    except (ValueError, OSError):
        return None
    if not g.production_mac:
        return None
    local = str(PurePosixPath(g.production_mac) / file.relative_to(root()))
    query = urlencode(dict(name='TLC Open Production File', input='text', text=local), quote_via=quote)
    return dict(path=local, url='shortcuts://run-shortcut?' + query)


def slice_revision(value):
    """Cheap change indicator for large files. Batch verification uses full SHA-256."""
    import hashlib
    path = checked(value)
    if path.suffix.lower() != '.3mf':
        raise ValueError('Choose a sliced 3MF file.')
    info = path.stat()
    return hashlib.sha256(str((value, info.st_ino, info.st_size, info.st_mtime_ns)).encode()).hexdigest()


def plates(value):
    """Read bounded metadata only. No archive extraction or G-code execution."""
    import json
    import re
    import zipfile
    import xml.etree.ElementTree as ET
    from decimal import Decimal
    from . import service as stock

    path = checked(value)
    if path.suffix.lower() != '.3mf':
        raise ValueError('Choose a sliced 3MF file.')
    try:
        with zipfile.ZipFile(path) as archive:
            def read(name):
                if archive.getinfo(name).file_size > 4_000_000:
                    raise ValueError('Slice metadata is too large.')
                with archive.open(name) as src:
                    data = src.read(4_000_001)
                return data.decode('utf-8-sig')
            xml = read('Metadata/slice_info.config')
            if '<!' in xml or '\x00' in xml:
                raise ValueError('Unsupported slice metadata.')
            project = json.loads(read('Metadata/project_settings.config')) if 'Metadata/project_settings.config' in archive.namelist() else {}
            printer = project.get('printer_model', '')
            if not isinstance(printer, str):
                printer = ''
            diameters = project.get('nozzle_diameter', [])
            if not isinstance(diameters, list):
                diameters = [diameters]
            nozzles = {str(n) for n in diameters if re.fullmatch(r'[0-5](?:[.][0-9]{1,6})?', str(n)) and 0 < float(n) <= 5}
            nozzle = next(iter(nozzles)) if len(nozzles) == 1 and len(diameters) == 1 else ''
            result = {}
            for plate in ET.fromstring(xml).findall('plate'):
                meta = {m.get('key'):m.get('value') for m in plate.findall('metadata')}
                index = meta['index']
                if not re.fullmatch('[1-9][0-9]{0,5}',index) or index in result:
                    raise ValueError('Invalid or repeated plate number.')
                seconds = int(meta['prediction'])
                if not 0 < seconds < 60_000_000 or f'Metadata/plate_{index}.gcode' not in archive.namelist():
                    continue
                materials = []
                profiles = project.get('filament_settings_id', [])
                vendors = project.get('filament_vendor', [])
                if not isinstance(profiles, list) or not isinstance(vendors, list):
                    raise ValueError('Invalid filament profile or brand list.')
                for f in plate.findall('filament'):
                    slot = int(f.get('id'))
                    grams = stock.number(f.get('used_g'),'Filament weight')
                    if not grams:
                        continue
                    profile = profiles[slot-1] if 0 < slot <= len(profiles) else f.get('type','')
                    vendor = vendors[slot-1] if 0 < slot <= len(vendors) else ''
                    if not isinstance(vendor, str) or not isinstance(profile, str):
                        raise ValueError('Invalid filament profile or brand.')
                    materials.append(dict(slot=slot, vendor=vendor[:100], type=f.get('type','')[:60], profile=str(profile)[:150], color=f.get('color','')[:10],
                                          grams=stock.quantity_text(grams)))
                if not 1<=len(materials)<=30:
                    raise ValueError('Check the filament quantities in Bambu Studio.')
                result[index] = dict(index=index, materials=materials, printer=printer[:120], nozzle=nozzle,
                    object_count=sum(o.get('skipped') not in ('true','1') for o in plate.findall('object')),
                    objects=[o.get('name','')[:80] for o in plate.findall('object') if o.get('skipped') not in ('true','1')][:10],
                    seconds=seconds, minutes=str((Decimal(seconds)/60).quantize(Decimal('0.000001'))),
                    weight=meta.get('weight',''))
    except (zipfile.BadZipFile, ET.ParseError, KeyError, TypeError, AttributeError, RuntimeError,
            UnicodeError, IndexError, RecursionError, OverflowError) as exc:
        raise ValueError('Could not read the sliced file. Export a sliced G-code 3MF from Bambu Studio.') from exc
    if not result:
        raise ValueError('No sliced plates found. Export a sliced G-code 3MF from Bambu Studio.')
    return list(result.values())


def project_details(value):
    """Read selected production facts only. Never return artwork, free text or customer names."""
    from collections import Counter
    import re
    import struct
    import xml.etree.ElementTree as ET

    path = checked(value)
    suffix = path.suffix.lower()
    if suffix in ('.psd', '.psb'):
        with path.open('rb') as source:
            header = source.read(26)
        if len(header)!=26 or not header.startswith(b'8BPS'):
            raise ValueError('Invalid Photoshop header.')
        version, channels, height, width, depth, mode = struct.unpack('>H6xHIIHH', header[4:])
        if version not in (1,2) or not width or not height:
            raise ValueError('Invalid Photoshop dimensions.')
        color = {0:'Bitmap',1:'Greyscale',2:'Indexed',3:'RGB',4:'CMYK',7:'Multichannel',8:'Duotone',9:'Lab'}.get(mode,'Unknown mode')
        return dict(title='Photoshop', lines=[f'{width} × {height} px · {color} · {depth} bits · {channels} channels'])
    if suffix not in ('.lbrn','.lbrn2'):
        raise ValueError('Choose a LightBurn or Photoshop project.')
    with path.open('rb') as source:
        data = source.read(16_000_001)
    if len(data)>16_000_000 or b'<!' in data or b'\x00' in data:
        raise ValueError('Unsupported LightBurn XML or project over 16 MB. You can still link the file.')
    try:
        project = ET.fromstring(data.decode('utf-8-sig'))
    except ET.ParseError as exc:
        raise ValueError('Could not read the LightBurn project.') from exc
    if project.tag!='LightBurnProject':
        raise ValueError('Expected a LightBurn project.')
    shapes = Counter(s.get('Type') for s in project.iter('Shape'))
    lines = [f"Paths {shapes['Path']} · Text objects {shapes['Text']} · Bitmaps {shapes['Bitmap']}"]
    for layer in project:
        if layer.tag not in ('CutSetting', 'CutSetting_Img'):
            continue
        index = layer.find('index')
        name = layer.find('name')
        if index is None:
            continue
        label = name.get('Value','')[:100] if name is not None else ''
        modes = [s.get('type','')[:32] for s in [layer, *layer.findall('SubLayer')]]
        lines.append(f"Layer {index.get('Value')} · {label} · {' + '.join(modes)}")
    notes = project.find('Notes')
    text = (notes.get('Notes') or notes.text or '') if notes is not None else ''
    values = {}
    for line in text.replace('\\n','\n').splitlines():
        match = re.fullmatch(r'TLC\s+(Minutes|Material|Thickness|Pieces)\s*=\s*(.{1,120})',line.strip(),re.I)
        if not match:
            continue
        key, raw = match[1].lower(), match[2].strip()
        if key in values:
            raise ValueError('Use one entry per TLC field in LightBurn Notes.')
        if key=='minutes' and (not re.fullmatch(r'[0-9]{1,6}(?:\.[0-9]{1,6})?',raw) or float(raw)<=0):
            raise ValueError('Use positive decimal minutes in LightBurn Notes.')
        if key=='pieces' and not re.fullmatch('[1-9][0-9]{0,5}',raw):
            raise ValueError('Use whole positive pieces in LightBurn Notes.')
        values[key]=raw
        lines.append(f'{key.title()} · {raw}')
    if 'minutes' not in values:
        lines.append('Time unavailable. Enter Preview minutes manually or save TLC Minutes=12.5 in File → Show Notes using your estimate.')
    return dict(title='LightBurn', lines=lines, minutes=values.get('minutes'), pieces=values.get('pieces'))


def windows_root(value):
    """Accept drive and UNC paths for display only. Never access the network."""
    from pathlib import PureWindowsPath
    import ntpath
    import re
    if not value:
        return ''
    path = PureWindowsPath(value)
    if (len(value) > 512 or not path.is_absolute()
            or not re.fullmatch(r'(?:[a-zA-Z]:|\\\\[a-zA-Z0-9][a-zA-Z0-9.-]*\\[^\\]+)', path.drive)
            or any(ntpath.isreserved(part) or part in ('.', '..')
                   for part in value.replace('/', '\\').split('\\') if part and part != path.drive)
            or ':' in value[2:]):
        raise ValueError('Enter a full Windows drive or shared folder path.')
    return str(path)


def windows_path(value):
    from pathlib import PureWindowsPath
    if not hasattr(g, 'production_windows'):
        g.production_windows = settings().get('planning', {}).get('windows_root', '')
    if not value or not g.production_windows:
        return None
    try:
        file = checked(value)
        return windows_root(str(PureWindowsPath(g.production_windows) / file.relative_to(root())))
    except (ValueError, OSError):
        return None


def batch_files(batch):
    run = batch.run_snapshot or {}
    return {role: run[key] for key, role in [('reference', 'Project'), ('sliced', 'Sliced')]
            if run.get(key)}


def fingerprint(value):
    """Bound work per explicit check. Refuse files that change while being read."""
    import hashlib
    import stat
    path = checked(value)
    limit = 256 * 1024 * 1024
    digest = hashlib.sha256()
    size = 0
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > limit:
            raise ValueError('Choose a regular file up to 256 MiB for a revision check.')
        while chunk := stream.read(1024 * 1024):
            size += len(chunk)
            if size > limit:
                raise ValueError('File grew during the check. Review it again.')
            digest.update(chunk)
        after = checked(value).stat()
        if (not size or size != before.st_size or not os.path.samestat(before, after)
                or before.st_mtime_ns != after.st_mtime_ns or size != after.st_size):
            raise ValueError('File empty or changed during the check. Review it again.')
    return dict(path=value, size=size, sha256=digest.hexdigest())
