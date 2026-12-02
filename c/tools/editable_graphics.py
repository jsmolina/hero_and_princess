"""Read native PNG sources without resizing, dithering, or changing their masks."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from spectrum import encode_colour

PORT = Path(__file__).resolve().parents[1]
EDITABLE = PORT / 'assets/editable'


def sprite_record(pose, directory=EDITABLE):
    manifest = json.loads((directory / 'sprites.json').read_text())
    if manifest['format'] != 1:
        raise ValueError('Unsupported editable sprites.json format')
    identifier = pose.get('id') or manifest['statics'][pose['name']]
    try:
        return manifest['poses'][identifier]
    except KeyError:
        raise ValueError(f'No editable PNG registered for {identifier} in {directory}/sprites.json') from None


def read_monochrome(path, size, *, transparent=False):
    image = Image.open(path).convert('RGBA')
    if image.size != tuple(size):
        raise ValueError(f'{path}: expected {size[0]}x{size[1]}, got {image.width}x{image.height}; keep the canvas size')
    pixels = np.asarray(image)
    alpha = pixels[:, :, 3]
    if not np.isin(alpha, (0, 255)).all():
        raise ValueError(f'{path}: use solid pixels or full transparency, without antialiasing')
    opaque = alpha == 255
    rgb = pixels[:, :, :3][opaque]
    if not (np.isin(rgb, (0, 255)).all() and (rgb == rgb[:, :1]).all()):
        raise ValueError(f'{path}: use pure black #000000 and white #ffffff')
    if not transparent and not opaque.all():
        raise ValueError(f'{path}: the background must be opaque')
    return (pixels[:, :, 0] == 0) & opaque, opaque


def read_sprite(pose, directory=EDITABLE):
    record = sprite_record(pose, directory)
    black, opaque = read_monochrome(directory / record['file'], record['size'], transparent=True)
    if not black.any():
        raise ValueError(f"{record['file']}: sprite must contain black ink")
    return black, opaque, record['x'], record['y']


def read_background():
    black, _ = read_monochrome(EDITABLE / 'background.png', (256, 192))
    return Image.fromarray(np.where(black, 0, 255).astype(np.uint8))


def read_loading():
    image = Image.open(EDITABLE / 'loading.png').convert('RGBA')
    if image.size != (256, 192) or not np.all(np.asarray(image)[:, :, 3] == 255):
        raise ValueError('loading.png must be an opaque 256x192 image')
    # Keep existing INK/PAPER choices on ties, preserving untouched cells exactly.
    # Edited colours are fitted to the Spectrum's two-colours-per-cell format.
    attributes = json.loads((EDITABLE / 'loading-attributes.json').read_text())
    return encode_colour(image, preferred_attributes=attributes)


def upper_platform():
    position = json.loads((PORT / 'assets/source/upper-platform.json').read_text())
    y, height = position['y'], position['height']
    if not (height > 0 and 0 <= y < y + height <= 192 and y // 8 == (y + height - 1) // 8):
        raise ValueError('The upper platform must fit within one screen cell row')
    black, _ = read_monochrome(EDITABLE / 'upper-platform.png', (8, height))
    return black, y


def upper_platform_ink():
    black, y = upper_platform()
    tile = np.zeros((8, 8), bool)
    tile[y % 8:y % 8 + len(black)] = black
    return np.packbits(tile, axis=1).flatten().tolist()


def paint_upper_platform(scene):
    black, y = upper_platform()
    mask = Image.fromarray(black.astype(np.uint8) * 255)
    for x in range(0, 256, 8):
        # Runtime overlays black ink with OR; white tile pixels keep the wall.
        scene.paste('black', (x, y, x + 8, y + len(black)), mask)
