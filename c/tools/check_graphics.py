#!/usr/bin/env python3
"""Check native screen packing, JSP reconstruction, and reserved-memory safety."""

import argparse
import re
import json
from pathlib import Path

import numpy as np

from spectrum import MONO_ATTRIBUTE, bitmap_offset, decode_screen, encode_mono

PORT = Path(__file__).resolve().parents[1]


def read_symbols(path):
    return {name: int(value, 16) for name, value in
            re.findall(r"^(\S+)\s*=\s*\$([0-9a-fA-F]+)", path.read_text(), re.MULTILINE)}


def check_memory(path):
    symbols = read_symbols(path)
    ends = [value for name, value in symbols.items()
            if name in ("__BSS_END_tail", "__bss_compiler_tail", "__DATA_END_tail", "__CODE_END_tail")]
    if not ends:
        raise AssertionError("Cannot identify the linked program end")
    end = max(ends)
    assert end <= 0xE000, f"Program end {end:#06x} leaves less than 2K stack before 0xe800"
    assert symbols["_jsp_bat"] == 0xE840
    assert symbols["_jsp_rottbl"] == 0xF200
    assert symbols["_background_cells"] == 0x6000
    if "_hero_pixels" in symbols:
        assert symbols["_hero_pixels"] == 0x7800
        header = (PORT / "build/player_graphics.h").read_text()
        hero_bytes = int(re.search(r"#define HERO_PIXEL_BYTES (\d+)", header)[1])
        assert symbols["_item_pixels"] == 0x7800 + hero_bytes
        item_bytes = int(re.search(r"#define ITEM_PIXEL_BYTES (\d+)", header)[1])
        assert symbols["CRT_ORG_CODE"] >= symbols["_item_pixels"] + item_bytes
    print(f"Memory: program ends at {end:#06x}; stack at 0xe800; JSP starts at 0xe840")


def check_assets():
    # Each physical screen byte must be addressed once, including all 3 thirds.
    offsets = {bitmap_offset(y, x) for y in range(192) for x in range(32)}
    assert offsets == set(range(6144))
    assert [bitmap_offset(y, 0) for y in (0, 1, 7, 8, 63, 64, 128, 191)] == [
        0, 256, 1792, 32, 2016, 2048, 4096, 6112]
    source = (PORT / "build/graphics.c").read_text()
    arrays = {name: [int(value, 16) for value in re.findall(r"0x[0-9a-f]+", body)]
              for name, body in re.findall(r"const uint(?:8|16)_t (\w+)\[\d+\] = \{(.*?)\};", source, re.DOTALL)}
    cells = (PORT / "build/background_cells.raw").read_bytes()
    assert len(cells) == 6144
    assert bytes(arrays["background_cells_zx7"]) == (PORT / "build/background_cells.zx7").read_bytes()
    assert bytes(arrays["loading_screen_zx7"]) == (PORT / "build/loading.zx7").read_bytes()
    assert bytes(arrays["all_segments_zx7"]) == (PORT / "build/all_segments.zx7").read_bytes()
    report = json.loads((PORT / "assets/pose-layout-report.json").read_text())
    inventory = json.loads((PORT / "assets/pose-inventory.json").read_text())
    assert report["clipped"] == []
    assert report['sealed_masks'] == report['pose_count'], 'Every final-resolution mask must be sealed'
    assert {p["id"] for p in inventory} == {p["id"] for p in report["poses"]}
    for pose in report["poses"]:
        x0, y0, x1, y1 = pose["ink_bounds"]
        assert 0 <= x0 < x1 <= 256 and 0 <= y0 < y1 <= 192, pose["id"]
    for name in ("loading", "background", "statics", "all-segments"):
        data = (PORT / "assets/screens" / f"{name}.scr").read_bytes()
        assert len(data) == 6912
        assert all(attribute < 128 for attribute in data[6144:]), "Unexpected FLASH"
        image = decode_screen(data)
        if name == "loading":
            pixels = np.asarray(image)
            neutral = (pixels[:, :, 0] == pixels[:, :, 1]) & (pixels[:, :, 1] == pixels[:, :, 2])
            assert set(pixels[:, :, 0][neutral]) <= {0, 255}, "Loading highlights must be pure white, without grey patches"
            continue
        assert set(data[6144:]) == {MONO_ATTRIBUTE}
        assert encode_mono(image) == data
        if name != "background":
            continue
        pixels = np.zeros((192, 256), dtype=bool)
        for index in range(768):
            row, col = divmod(index, 32)
            for y, value in enumerate(cells[index * 8:index * 8 + 8]):
                for x in range(8):
                    pixels[row * 8 + y, col * 8 + x] = bool(value & (128 >> x))
        assert np.array_equal(pixels, np.asarray(image.convert("L")) < 128), name
    print(f"Graphics: 4 legal screens; all {report['pose_count']} named poses fit the viewport")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--map", type=Path)
    args = parser.parse_args()
    check_assets()
    if args.map:
        check_memory(args.map)


if __name__ == "__main__":
    main()
