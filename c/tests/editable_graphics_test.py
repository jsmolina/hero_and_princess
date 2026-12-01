#!/usr/bin/env python3
"""Check PNG editing, mask semantics, conversion, and Makefile dependencies."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

PORT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORT / 'tools'))
from editable_graphics import EDITABLE, read_monochrome, read_loading, read_sprite
from convert_statics import encode_mask2, append_mask2
from spectrum import decode_screen, encode_colour


class EditableGraphicsTest(unittest.TestCase):
    def test_mask_pool_preserves_sprite_guards(self):
        manifest = json.loads((EDITABLE / 'sprites.json').read_text())
        pool = bytearray()
        for identifier in manifest['poses']:
            ink, opaque, _, _ = read_sprite({'id': identifier})
            raw = bytes(encode_mask2(ink, opaque))
            pointer = append_mask2(pool, raw)
            self.assertEqual(bytes(pool[pointer-16:pointer-16+len(raw)]), raw, identifier)

    def test_black_white_and_transparency(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sprite.png'
            pixels = np.array([[[0, 0, 0, 255], [255, 255, 255, 255], [0, 0, 0, 0]]], np.uint8)
            Image.fromarray(pixels).save(path)
            ink, opaque = read_monochrome(path, (3, 1), transparent=True)
            np.testing.assert_array_equal(ink, [[True, False, False]])
            np.testing.assert_array_equal(opaque, [[True, True, False]])
            with self.assertRaisesRegex(ValueError, 'opaque'):
                read_monochrome(path, (3, 1))
            with self.assertRaisesRegex(ValueError, 'canvas size'):
                read_monochrome(path, (4, 1), transparent=True)
            pixels[0, 0] = [128, 128, 128, 255]
            Image.fromarray(pixels).save(path)
            with self.assertRaisesRegex(ValueError, 'pure black'):
                read_monochrome(path, (3, 1), transparent=True)
            pixels[0, 0] = [0, 0, 0, 128]
            Image.fromarray(pixels).save(path)
            with self.assertRaisesRegex(ValueError, 'antialiasing'):
                read_monochrome(path, (3, 1), transparent=True)

    def test_loading_pixels_survive_conversion(self):
        expected = np.asarray(Image.open(EDITABLE / 'loading.png').convert('RGB'))
        np.testing.assert_array_equal(np.asarray(decode_screen(read_loading())), expected)

    def test_loading_edit_selects_a_new_colour_pair(self):
        original = read_loading()
        pixels = np.array(decode_screen(original))
        pixels[:4, :8] = (255, 0, 255)
        pixels[4:8, :8] = (0, 255, 255)
        screen = encode_colour(Image.fromarray(pixels), preferred_attributes=list(original[6144:]))
        np.testing.assert_array_equal(np.asarray(decode_screen(screen)), pixels)
        self.assertEqual(screen[6145:], original[6145:])

    def test_make_tracks_png_edits(self):
        result = subprocess.run(['make', '-n', 'graphics', '-W', 'assets/editable/sprites/hero/pos1.png'],
                                cwd=PORT, capture_output=True, text=True, check=True)
        self.assertIn('tools/convert_graphics.py', result.stdout)

    def test_edit_reaches_native_bytes_without_overwriting_sources(self):
        # Run the real converter in an isolated checkout, then change one ink
        # pixel and run it again. No artwork in the working tree is modified.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            port = root / 'c'
            for source, target in ((PORT / 'tools', port / 'tools'),
                                   (PORT / 'assets/source', port / 'assets/source'),
                                   (EDITABLE, port / 'assets/editable'),
                                   (PORT.parent / 'src/scenes', root / 'src/scenes')):
                shutil.copytree(source, target, ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
            (root / 'public/assets').mkdir(parents=True)
            for filename in ('spritesheet.png', 'spritesheet_others.png'):
                shutil.copy2(PORT.parent / 'public/assets' / filename, root / 'public/assets' / filename)

            def convert():
                subprocess.run([sys.executable, str(port / 'tools/convert_graphics.py')],
                               check=True, capture_output=True, text=True, timeout=60)

            convert()
            original = (port / 'build/player_art_0.raw').read_bytes()
            background = (port / 'build/background_cells.raw').read_bytes()
            loading = (port / 'assets/screens/loading.scr').read_bytes()
            manifest = json.loads((port / 'assets/editable/sprites.json').read_text())
            path = port / 'assets/editable' / manifest['poses']['hero.positions.pos1']['file']
            pixels = np.array(Image.open(path).convert('RGBA'))
            y, x = np.argwhere((pixels[:, :, 0] == 0) & (pixels[:, :, 3] == 255))[0]
            pixels[y, x, :3] = 255
            Image.fromarray(pixels).save(path)
            sources = {p: p.read_bytes() for p in (port / 'assets/editable').rglob('*') if p.is_file()}
            convert()
            actual = (port / 'build/player_art_0.raw').read_bytes()
            self.assertEqual(len(actual), len(original))
            self.assertEqual(sum((a ^ b).bit_count() for a, b in zip(original, actual)), 1)
            self.assertEqual((port / 'build/background_cells.raw').read_bytes(), background)
            self.assertEqual((port / 'assets/screens/loading.scr').read_bytes(), loading)
            for source, contents in sources.items():
                self.assertEqual(source.read_bytes(), contents, str(source))


if __name__ == '__main__':
    unittest.main(verbosity=2)
