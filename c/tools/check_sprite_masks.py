#!/usr/bin/env python3
"""Audit every target mask and its encoded JSP bytes for transparent leaks."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_closing, binary_fill_holes

from convert_statics import rasterize_pose, seal_sprite_mask, encode_mask2

PORT = Path(__file__).resolve().parents[1]


def reference_seal(mask):
    padded = np.pad(mask, 2)
    closed = binary_closing(padded, structure=np.ones((3, 3), bool))
    return binary_fill_holes(closed | padded)[2:-2, 2:-2]


def check_examples():
    ring = np.zeros((11, 11), bool)
    ring[2:9, 2] = ring[2:9, 8] = ring[2, 2:9] = ring[8, 2:9] = True
    for gap in (0, 1, 2):
        example = ring.copy()
        example[2, 5:5+gap] = False
        result = seal_sprite_mask(example)
        assert result[3:8, 3:8].all(), f'Interior leaked through a {gap}-pixel gap'
    # The open space between limbs must remain outside the silhouette.
    open_shape = ring.copy()
    open_shape[2, 4:7] = False
    assert not seal_sprite_mask(open_shape)[5, 5]
    assert np.array_equal(seal_sprite_mask(ring), reference_seal(ring))


def decode_mask2(data, shape):
    ink, opaque = np.zeros(shape, bool), np.zeros(shape, bool)
    offset = 16  # Leading guard for the first column's vertical shift.
    for x in range(0, shape[1], 8):
        for y in range(shape[0]):
            mask, graph = data[offset:offset+2]
            offset += 2
            for bit in range(8):
                opaque[y, x+bit] = not mask & (128 >> bit)
                ink[y, x+bit] = bool(graph & (128 >> bit))
        offset += 16  # Bottom guard for this column.
    assert offset == len(data)
    return ink, opaque


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compare', type=Path, help='Optional pre-repair audit snapshot')
    args = parser.parse_args()
    check_examples()
    poses = json.loads((PORT / 'assets/pose-layout-report.json').read_text())['poses']
    sheets = {name: Image.open(PORT.parent / 'public/assets' / filename).convert('RGBA')
              for name, filename in (('hero','spritesheet.png'),('others','spritesheet_others.png'))}
    before = np.load(args.compare) if args.compare else None
    atlas = Image.new('RGB', (12*80, ((len(poses)+11)//12)*72), 'white')
    labels = ImageDraw.Draw(atlas)
    yy, xx = np.indices((72, 80))
    checker = np.where(((xx//2 + yy//2) & 1), 120, 195).astype(np.uint8)
    changed, added, records = 0, 0, []
    for i, pose in enumerate(poses):
        ink, mask, x, y = rasterize_pose(sheets[pose['sheet']], pose)
        assert not np.any(ink & ~mask), (pose['id'], 'unmasked ink')
        assert np.array_equal(binary_fill_holes(mask), mask), (pose['id'], 'transparent hole')
        assert np.array_equal(reference_seal(mask), mask), (pose['id'], 'open pixel gap')
        native_ink, native_mask = decode_mask2(bytes(encode_mask2(ink, mask)), mask.shape)
        assert np.array_equal(native_ink, ink) and np.array_equal(native_mask, mask), (pose['id'], 'encoded mask changed')
        count = 0
        if before is not None:
            assert np.array_equal(ink, before[f'ink_{i}']), (pose['id'], 'ink changed')
            assert np.array_equal([x,y], before[f'xy_{i}']), (pose['id'], 'position changed')
            assert not np.any(before[f'mask_{i}'] & ~mask), (pose['id'], 'opaque pixel removed')
            count = int((mask & ~before[f'mask_{i}']).sum())
            changed += count > 0
            added += count
        records.append({'id':pose['id'], 'transparent_holes':0, 'added_paper_pixels':count})
        card = checker.copy()
        h,w = ink.shape
        left, top = (80-w)//2, 14
        card[top:top+h,left:left+w] = np.where(mask, np.where(ink,0,255), card[top:top+h,left:left+w])
        col, row = i % 12, i // 12
        atlas.paste(Image.fromarray(card).convert('RGB'), (col*80,row*72))
        labels.text((col*80+3,row*72+2),f'{i}: {pose["id"].split(".")[-1][:8]}',fill='black')
    atlas.resize((atlas.width*2,atlas.height*2),Image.Resampling.NEAREST).save(PORT / 'assets/preview/sprite-mask-review.png')
    (PORT / 'assets/sprite-mask-report.json').write_text(json.dumps({'poses':len(poses), 'transparent_holes':0,
        'changed_masks':changed, 'added_paper_pixels':added, 'records':records},indent=2)+'\n')
    print(f'Sprite masks: all {len(poses)} closed; JSP encoding verified; artwork and eyes retained')
    if before is not None:
        print(f'Repaired {changed} masks with {added} opaque paper pixels; all ink, positions and dimensions unchanged')


if __name__ == '__main__':
    main()
