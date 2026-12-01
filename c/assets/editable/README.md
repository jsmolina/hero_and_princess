# Editable Spectrum artwork

These PNGs are the source files used by the C build. Open them directly in
Aseprite and save back to PNG. You can keep a layered `.aseprite` working copy
alongside a PNG, but export the PNG before building.

| File or directory | What to edit |
| --- | --- |
| `background.png` | Bare brickwork and dithering, 256×192. Keep game objects separate. |
| `loading.png` | The colour loading screen at 256×192. |
| `upper-platform.png` | An 8×2 tile repeated across the upper ledge. Black adds ink; white leaves the wall visible. |
| `sprites/hero/` | Player body frames. |
| `sprites/sword/` | Carried sword and fighting frames. |
| `sprites/statics/` | Snake, dog, platforms, friend, key, sword pickup, and skull. |
| `sprites/bird/`, `monkey/`, `monkey_arms/`, `balls/` | Enemy frames. |
| `sprites/princess/`, `locks/`, `status/` | Princess, locks, life heart, and GAME A plaque. |

For sprites, use three pixel types: **black `#000000`** for ink, **white
`#ffffff`** for opaque paper, and **full transparency** outside the shape.
White hides the dotted wall behind a face or body; transparent pixels show it.
Fill enclosed areas with opaque white so the background cannot leak through.
Use the pencil without antialiasing and keep each PNG's existing canvas size.
The background must be opaque black and white. Builds reject grey pixels,
partial transparency, changed canvas sizes, and open sprite masks.

There are 70 unique sprite PNGs shared by 104 positions. `sprites.json` maps
every named pose to its PNG and screen coordinates. Editing a shared frame
updates all positions that use it, including the R reset display. Normal pixel
edits need no JSON changes. Keep the existing coordinates to preserve feet,
platform alignment, carried objects, and the fixed-state collisions.

From the repository root, regenerate graphics and previews without compiling:

```sh
make -C c graphics PYTHON=/usr/local/bin/python3
```

Build the playable tape after editing:

```sh
make -C c PYTHON=/usr/local/bin/python3
```

Make automatically detects changes to these PNGs and JSON files. The converter
packs masks, compresses frames, updates generated C, and exports Spectrum `.scr`
screens. It never writes into this directory. Previews go to `c/assets/preview/`;
the tape goes to `c/build/hero-and-princess.tap`. Build checks enforce 48K RAM limits.

The loading PNG is converted to the Spectrum palette with two colours per 8×8
cell. `loading-attributes.json` preserves the original INK/PAPER choices when
colours still fit; edited cells choose a new legal pair as needed. Check the
generated `c/assets/preview/loading.png` for attribute clash.

The larger images in `c/assets/source/` and Phaser sheets in `public/assets/`
are retained as references. Normal builds use the PNGs here for the artwork.
The one-time import script `c/tools/export_editable_graphics.py --output NEW_DIR`
can recreate the initial conversion in a new directory; it refuses to overwrite
existing artwork and is never run by Make.
