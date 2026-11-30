#!/usr/bin/env python3
"""Export the first artwork pass as native Spectrum screens and JSP tiles."""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from spectrum import decode_screen, encode_colour, encode_mono, tile_bytes
from convert_statics import export_statics
from reset_view import build_reset_view
from export_player import export_player
from export_enemies import export_enemies

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "c"
ASSETS = PORT / "assets"
BACKGROUND_INK_GAIN = 1.5


def make_walls():
    # Re-rasterize the master dots at the real screen resolution. Thresholding
    # area-averaged dots would turn their grey averages into solid black patches.
    bayer = (np.array([[0, 8, 2, 10], [12, 4, 14, 6],
                       [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16
    walls = Image.new("L", (256, 192), 255)
    # Keep the two original LCD regions in their 320:360 height relationship.
    for filename, height, origin_y in (("top-halftone.png", 90, 0),
                                        ("bottom-halftone.png", 102, 90)):
        master = Image.open(ASSETS / "source" / filename).convert("L")
        grey = np.asarray(master.resize((256, height), Image.Resampling.BOX), dtype=float)
        # Boost dot coverage at native resolution; pure white stays white.
        density = np.clip((1 - grey / 255) * BACKGROUND_INK_GAIN, 0, 1)
        threshold = np.tile(bayer, ((height + 3) // 4, 64))[:height]
        panel = Image.fromarray(np.where(density > threshold, 0, 255).astype(np.uint8))
        walls.paste(panel, (0, origin_y))
    return walls.convert("1")


def c_array(name, values):
    rows = ["    " + ", ".join(f"0x{value:02x}" for value in values[start:start + 16])
            for start in range(0, len(values), 16)]
    return f"const uint8_t {name}[{len(values)}] = {{\n" + ",\n".join(rows) + "\n};\n"


def compress_screen(name, data, build_dir):
    source = build_dir / f"{name}.raw"
    packed = build_dir / f"{name}.zx7"
    source.write_bytes(data)
    subprocess.run(["z88dk-zx7", "-f", str(source), str(packed)], check=True, capture_output=True, text=True)
    return packed.read_bytes()


def write_jsp_assets(build_dir, loading, background, reset):
    build_dir.mkdir(parents=True, exist_ok=True)
    cells = list(tile_bytes(background))
    # At this dot density nearly every cell is unique. Storing all 768 cells
    # directly is smaller than a deduplicated atlas plus 16-bit map, and simpler.
    loading_packed = compress_screen("loading", loading, build_dir)
    reset_packed = compress_screen("all_segments", reset, build_dir)
    background_packed = compress_screen("background_cells", b"".join(cells), build_dir)
    arrays = [c_array("loading_screen_zx7", list(loading_packed)),
              c_array("all_segments_zx7", list(reset_packed)),
              c_array("background_cells_zx7", list(background_packed)),
              "__at(0x6000) uint8_t background_cells[6144];\n"]
    declarations = [f"extern const uint8_t loading_screen_zx7[{len(loading_packed)}];",
                    f"extern const uint8_t all_segments_zx7[{len(reset_packed)}];",
                    f"extern const uint8_t background_cells_zx7[{len(background_packed)}];",
                    "extern __at(0x6000) uint8_t background_cells[6144];"]
    (build_dir / "graphics.h").write_text(
        "#ifndef HP_GRAPHICS_H\n#define HP_GRAPHICS_H\n#include <stdint.h>\n\n"
        + "\n".join(declarations) + "\n#endif\n")
    (build_dir / "graphics.c").write_text('#include "graphics.h"\n\n' + "\n".join(arrays))
    (build_dir / "game_graphics.c").write_text('#include "graphics.h"\n\n__at(0x6000) uint8_t background_cells[6144];\n')
    return len(set(cells))


def save_screen(name, data):
    (ASSETS / "screens" / f"{name}.scr").write_bytes(data)
    preview = decode_screen(data)
    preview.save(ASSETS / "preview" / f"{name}.png")
    preview.resize((768, 576), Image.Resampling.NEAREST).save(ASSETS / "preview" / f"{name}-3x.png")
    return preview


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", type=Path, default=PORT / "build")
    args = parser.parse_args()
    for directory in ("screens", "preview"):
        (ASSETS / directory).mkdir(parents=True, exist_ok=True)
    loading_master = Image.open(ASSETS / "source/loading-master.png").convert("RGB")
    # Art-directed attributes keep skin highlights uniformly white and give the
    # blade white metal rather than the source illustration's yellow shading.
    loading_colours = json.loads((ASSETS / "source/loading-colours.json").read_text())
    loading = encode_colour(loading_master.resize((256, 192), Image.Resampling.BOX), **loading_colours)
    walls = make_walls()
    screens = {"loading": loading, "background": encode_mono(walls)}
    previews = {name: save_screen(name, data) for name, data in screens.items()}
    previews["background"].crop((0, 0, 256, 90)).save(ASSETS / "preview/top-background.png")
    previews["background"].crop((0, 90, 256, 192)).save(ASSETS / "preview/bottom-background.png")
    args.build_dir.mkdir(parents=True, exist_ok=True)
    statics = export_statics(ROOT, args.build_dir, walls, c_array)
    save_screen("statics", encode_mono(statics))
    reset = encode_mono(build_reset_view(ROOT, walls))
    save_screen("all-segments", reset)
    tile_count = write_jsp_assets(args.build_dir, loading, walls, reset)
    export_player(ROOT, args.build_dir, c_array, compress_screen)
    export_enemies(ROOT, args.build_dir, c_array, compress_screen)
    report = {
        "viewport": [256, 192], "screen_bytes": 6912,
        "background_attribute": "0x78: bright white paper, black ink",
        "unique_tiles": tile_count, "background_cell_bytes": 768 * 8,
        "background_ink_gain": BACKGROUND_INK_GAIN,
        "background_black_fraction": round(float((np.asarray(walls.convert("L")) < 128).mean()), 4),
    }
    (ASSETS / "graphics-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Exported loading, background, statics, and persistent all-segments reset view")


if __name__ == "__main__":
    main()
