#!/usr/bin/env python3
"""Import the current Phaser conversion into a NEW editable source directory.

This is a one-time migration tool, never invoked by a normal build. It refuses
to overwrite an existing directory so hand-edited pixels cannot be lost.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from convert_statics import rasterize_source_pose
from spectrum import decode_screen

PORT = Path(__file__).resolve().parents[1]


def make_walls():
    bayer = (np.array([[0, 8, 2, 10], [12, 4, 14, 6],
                       [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16
    walls = Image.new('L', (256, 192), 255)
    for filename, height, y in (('top-halftone.png', 90, 0), ('bottom-halftone.png', 102, 90)):
        master = Image.open(PORT / 'assets/source' / filename).convert('L')
        grey = np.asarray(master.resize((256, height), Image.Resampling.BOX), dtype=float)
        density = np.clip((1 - grey / 255) * 1.5, 0, 1)
        threshold = np.tile(bayer, ((height + 3) // 4, 64))[:height]
        walls.paste(Image.fromarray(np.where(density > threshold, 0, 255).astype(np.uint8)), (0, y))
    return walls


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='New directory; must not already exist')
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f'Refusing to overwrite editable artwork: {args.output}')
    poses = json.loads((PORT / 'assets/pose-layout-report.json').read_text())['poses']
    sheets = {name: Image.open(PORT.parent / 'public/assets' / filename).convert('RGBA')
              for name, filename in (('hero', 'spritesheet.png'), ('others', 'spritesheet_others.png'))}
    args.output.mkdir(parents=True)
    manifest, cache = {'format': 1, 'poses': {}, 'statics': {}}, {}
    for pose in poses:
        ink, opaque, x, y = rasterize_source_pose(sheets[pose['sheet']], pose)
        height, width = ink.shape
        key = (pose['group'], ink.shape, ink.tobytes(), opaque.tobytes())
        if key not in cache:
            name = pose.get('name', pose['id'].split('.')[-1])
            filename = f"sprites/{pose['group']}/{name}.png"
            pixels = np.zeros((height, width, 4), dtype=np.uint8)
            pixels[:, :, :3] = np.where(ink[:, :, None], 0, 255)
            pixels[:, :, 3] = opaque.astype(np.uint8) * 255
            target = args.output / filename
            target.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(pixels).save(target)
            cache[key] = filename
        manifest['poses'][pose['id']] = {'file': cache[key], 'x': x, 'y': y, 'size': [width, height]}
        if pose['group'] == 'statics':
            manifest['statics'][pose['name']] = pose['id']
    (args.output / 'sprites.json').write_text(json.dumps(manifest, indent=2) + '\n')
    make_walls().save(args.output / 'background.png')
    loading = (PORT / 'assets/screens/loading.scr').read_bytes()
    decode_screen(loading).save(args.output / 'loading.png')
    (args.output / 'loading-attributes.json').write_text(json.dumps(list(loading[6144:])) + '\n')
    upper = json.loads((PORT / 'assets/source/upper-platform.json').read_text())
    Image.new('L', (8, upper['height']), 0).save(args.output / 'upper-platform.png')
    print(f'Created {len(cache)} editable sprite PNGs for {len(poses)} poses, background, loading and upper platform')


if __name__ == '__main__':
    main()
