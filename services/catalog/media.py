"""Bounded raster admission. Metadata never causes a server-side URL fetch."""
from io import BytesIO
import warnings
from PIL import Image

MAX_BYTES = 8 * 1024 * 1024
MAX_SIDE = 4096
MAX_PIXELS = 16 * 1024 * 1024
KINDS = {'cover', 'screenshot'}


def inspect_image(raw):
    if not raw or len(raw) > MAX_BYTES: raise ValueError('Image exceeds the 8 MiB budget')
    with warnings.catch_warnings():
        warnings.simplefilter('error', Image.DecompressionBombWarning)
        with Image.open(BytesIO(raw)) as image:
            if image.format not in {'PNG', 'JPEG', 'WEBP'} or getattr(image, 'n_frames', 1) != 1:
                raise ValueError('Use a single-frame PNG, JPEG or WebP image')
            width, height = image.size
            if not 1 <= width <= MAX_SIDE or not 1 <= height <= MAX_SIDE or width * height > MAX_PIXELS:
                raise ValueError('Image dimensions exceed the declared budget')
            image.verify()
            image_format = image.format
        with Image.open(BytesIO(raw)) as decoded: decoded.load()
        return {'format': image_format, 'width': width, 'height': height, 'schema': 1}


def mime(data):
    return {'PNG': 'image/png', 'JPEG': 'image/jpeg', 'WEBP': 'image/webp'}.get(data.get('image_admission', {}).get('format'), 'application/octet-stream')
