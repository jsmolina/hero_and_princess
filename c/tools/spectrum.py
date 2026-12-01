"""Encode and decode the standard Spectrum bitmap and its 8x8 attributes."""

from itertools import combinations

import numpy as np
from PIL import Image

WIDTH, HEIGHT = 256, 192
BITMAP_BYTES, SCREEN_BYTES = 6144, 6912
MONO_ATTRIBUTE = 0x78  # BRIGHT, white PAPER, black INK; FLASH disabled.


def palette(bright):
    level = 255 if bright else 205
    return np.array([
        (level if colour & 2 else 0,
         level if colour & 4 else 0,
         level if colour & 1 else 0)
        for colour in range(8)
    ], dtype=np.int32)


def bitmap_offset(y, byte_x):
    return ((y & 0xC0) << 5) | ((y & 7) << 8) | ((y & 0x38) << 2) | byte_x


def pack_bitmap(ink_pixels):
    if ink_pixels.shape != (HEIGHT, WIDTH):
        raise ValueError("Expected a 256x192 bitmap")
    rows = np.packbits(ink_pixels, axis=1)
    data = bytearray(BITMAP_BYTES)
    for y in range(HEIGHT):
        offset = bitmap_offset(y, 0)
        data[offset:offset + 32] = rows[y].tobytes()
    return bytes(data)


def encode_mono(image):
    pixels = np.asarray(image.convert("L")) < 128
    return pack_bitmap(pixels) + bytes([MONO_ATTRIBUTE]) * 768


def encode_colour(image, *, bright=None, white_cells=(), preferred_attributes=None):
    """Minimize RGB error using a legal INK/PAPER pair and shared BRIGHT per cell."""
    if image.size != (WIDTH, HEIGHT):
        raise ValueError("Expected a 256x192 source")
    source = np.asarray(image.convert("RGB"), dtype=np.int32)
    ink_pixels = np.zeros((HEIGHT, WIDTH), dtype=bool)
    attributes = bytearray()
    pairs = list(combinations(range(8), 2))
    brightness_levels = (0, 1) if bright is None else (bright,)
    white_cells = set(map(tuple, white_cells))
    if preferred_attributes is not None:
        if len(preferred_attributes) != 768 or any(not 0 <= a < 128 for a in preferred_attributes):
            raise ValueError('Expected 768 Spectrum attributes without FLASH')
    for cell_y in range(24):
        for cell_x in range(32):
            y, x = cell_y * 8, cell_x * 8
            cell = source[y:y + 8, x:x + 8]
            best_error = float("inf")
            cell_pairs = [(0, 7)] if (cell_x, cell_y) in white_cells else pairs
            if preferred_attributes is not None:
                attribute = preferred_attributes[cell_y * 32 + cell_x]
                brightness, paper, ink = (attribute >> 6) & 1, (attribute >> 3) & 7, attribute & 7
                if brightness in brightness_levels and ((cell_x, cell_y) not in white_cells or (paper, ink) == (0, 7)):
                    colours = palette(brightness)
                    errors = ((cell[:, :, None, :] - colours) ** 2).sum(axis=3)
                    best_pixels = errors[:, :, ink] < errors[:, :, paper]
                    best_error = np.minimum(errors[:, :, ink], errors[:, :, paper]).sum()
                    best_attribute = attribute
                if best_error == 0:
                    ink_pixels[y:y + 8, x:x + 8] = best_pixels
                    attributes.append(best_attribute)
                    continue
            for brightness in brightness_levels:
                colours = palette(brightness)
                errors = ((cell[:, :, None, :] - colours) ** 2).sum(axis=3)
                for paper, ink in cell_pairs:
                    selected = errors[:, :, ink] < errors[:, :, paper]
                    error = np.minimum(errors[:, :, ink], errors[:, :, paper]).sum()
                    if error < best_error:
                        best_error = error
                        best_pixels = selected
                        best_attribute = (brightness << 6) | (paper << 3) | ink
            ink_pixels[y:y + 8, x:x + 8] = best_pixels
            attributes.append(best_attribute)
    return pack_bitmap(ink_pixels) + bytes(attributes)


def decode_screen(data):
    if len(data) != SCREEN_BYTES:
        raise ValueError("A standard .scr must contain exactly 6912 bytes")
    pixels = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
    for y in range(HEIGHT):
        for byte_x in range(32):
            attribute = data[BITMAP_BYTES + (y // 8) * 32 + byte_x]
            colours = palette(bool(attribute & 0x40))
            ink, paper = colours[attribute & 7], colours[(attribute >> 3) & 7]
            value = data[bitmap_offset(y, byte_x)]
            for bit in range(8):
                pixels[y, byte_x * 8 + bit] = ink if value & (128 >> bit) else paper
    return Image.fromarray(pixels)


def tile_bytes(image):
    pixels = np.asarray(image.convert("L")) < 128
    for row in range(24):
        for col in range(32):
            yield np.packbits(pixels[row * 8:row * 8 + 8, col * 8:col * 8 + 8], axis=1).tobytes()
