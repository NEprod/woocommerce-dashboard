"""Metadata-free full-resolution hero upload masters, separate from previews."""
from io import BytesIO
import hashlib
import os
import re
import stat
import warnings
from threading import Lock
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.datastructures import FileStorage
from app import hero_campaigns as heroes
from app.inventory.images import ImageUploadError

MAX_BYTES = 19_000_000
MAX_PIXELS = 20_000_000
_processing = Lock()


def read(digest):
    if not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest):
        raise heroes.CampaignError('Invalid hero source reference.')
    fd=os.open(heroes.root()/('source-'+digest+'.webp'),os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise heroes.CampaignError('Hero source must be a regular file.')
        raw=handle.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES or hashlib.sha256(raw).hexdigest()!=digest:
        raise heroes.CampaignError('Hero source changed or is unavailable. Select the original artwork again.')
    return raw


def save(upload):
    if not upload or not upload.filename: return None
    raw=upload.stream.read(25*1024*1024+1)
    if len(raw)>25*1024*1024:
        raise ImageUploadError('Choose hero artwork up to 25 MB.')
    try:
        with _processing, warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw)) as source:
                if (source.format not in {'JPEG','PNG','WEBP'} or source.width*source.height>MAX_PIXELS
                        or getattr(source,'n_frames',1)!=1):
                    raise ImageUploadError('Use one JPEG, PNG or WebP hero image, up to 20 megapixels.')
                with ImageOps.exif_transpose(source) as oriented:
                    mode='RGBA' if 'A' in oriented.getbands() or 'transparency' in oriented.info else 'RGB'
                    with oriented.convert(mode) as pixels:
                        with Image.frombytes(mode,pixels.size,pixels.tobytes()) as clean, BytesIO() as output:
                            clean.save(output,'WEBP',quality=92,method=2)
                            master=output.getvalue()
    except ImageUploadError: raise
    except (UnidentifiedImageError,OSError,ValueError,SyntaxError,Image.DecompressionBombError,Image.DecompressionBombWarning):
        raise ImageUploadError('Hero image could not be decoded safely. Choose another image.') from None
    if len(master)>MAX_BYTES:
        raise ImageUploadError('Full-resolution hero artwork exceeds the 19 MB upload limit; export a smaller image.')
    digest=hashlib.sha256(master).hexdigest()
    try:
        fd=os.open(heroes.root()/('source-'+digest+'.webp'),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o640)
    except FileExistsError:
        read(digest)
    else:
        with os.fdopen(fd,'wb') as handle:
            handle.write(master); handle.flush(); os.fsync(handle.fileno())
    preview=heroes.image(FileStorage(stream=BytesIO(raw),filename='hero-image'))
    return preview,digest
