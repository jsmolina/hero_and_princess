"""Small, unscaled UI lettering for the native monochrome playfield."""
import numpy as np

GLYPHS = {
    'G': ('111', '100', '101', '101', '111'),
    'A': ('010', '101', '111', '101', '101'),
    'M': ('101', '111', '111', '101', '101'),
    'E': ('111', '100', '110', '100', '111'),
    ' ': ('000', '000', '000', '000', '000'),
}


def rasterize_label(label):
    text = label['text']
    width, height = len(text) * 4 + 1, 7
    ink = np.zeros(((height + 7) // 8 * 8, (width + 7) // 8 * 8), dtype=bool)
    opaque = np.zeros_like(ink)
    # White letters on an opaque black plaque, with one pixel of padding.
    ink[:height, :width] = opaque[:height, :width] = True
    for i, character in enumerate(text):
        for y, row in enumerate(GLYPHS[character]):
            for x, bit in enumerate(row):
                if bit == '1':
                    ink[1+y, 1+i*4+x] = False
    return ink, opaque, label['x'], label['y']


def rasterize_icon(icon):
    heart = ('01010', '11111', '11111', '01110', '00100')
    ink = np.zeros((8, 8), dtype=bool)
    opaque = np.zeros_like(ink)
    opaque[:7, :7] = True
    for y, row in enumerate(heart):
        for x, bit in enumerate(row):
            ink[1+y, 1+x] = bit == '1'
    return ink, opaque, icon['x'], icon['y']
