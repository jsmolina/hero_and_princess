"""Export the player's real FSM and independently compressed pose artwork."""

import json
from pathlib import Path
import numpy as np

from PIL import Image

from convert_statics import encode_mask2, rasterize_pose


def identifier(prefix, name):
    return prefix + name.upper()


def export_player(root, build_dir, c_array, compress):
    assets = root / "c/assets"
    inventory = json.loads((assets / "pose-inventory.json").read_text())
    layout = json.loads((assets / "pose-layout-report.json").read_text())["poses"]
    body = [p for p in inventory if p["id"].startswith("hero.positions.")]
    swords = [p for p in inventory if p["id"].startswith("hero.swordPositions.")]
    body_ids = {p["id"].split(".")[-1]: i for i, p in enumerate(body)}
    sword_ids = {p["id"].split(".")[-1]: i for i, p in enumerate(swords)}
    header = ["#ifndef HP_HERO_IDS_H", "#define HP_HERO_IDS_H", "enum {"]
    header += [f"    {identifier('HERO_', name)} = {index}," for name, index in body_ids.items()]
    header += [f"    HERO_STATE_COUNT = {len(body)}, HERO_NO_STATE = 255", "};", "enum {"]
    header += [f"    {identifier('SWORD_', name)} = {index}," for name, index in sword_ids.items()]
    header += [f"    SWORD_POSE_COUNT = {len(swords)}, HERO_NO_POSE = 255", "};", "#endif\n"]
    (build_dir / "hero_ids.h").write_text("\n".join(header))
    special = {"take:key": "TRANSITION_KEY", "take:sword": "TRANSITION_SWORD",
               "fight:sword": "TRANSITION_FIGHT", "take:openKey": "TRANSITION_UNLOCK"}
    nodes, report = [], []
    for pose in body:
        actions = pose["actions"]
        transitions = []
        for action in ("right", "left", "up", "down", "jump"):
            value = actions.get(action)
            kind, target = "TRANSITION_NONE", "HERO_NO_STATE"
            if value in body_ids:
                kind, target = "TRANSITION_MOVE", identifier("HERO_", value)
            elif value in special:
                kind = special[value]
            elif isinstance(value, str) and value.startswith("cond:"):
                state = value.split(":", 1)[1]
                assert state in body_ids
                kind, target = "TRANSITION_GUARDED", identifier("HERO_", state)
            elif value is not None:
                raise ValueError(f"Unknown player transition {pose['id']}: {value}")
            transitions.append(f"{{ {kind}, {target} }}")
        auto = actions.get("noAction")
        assert auto is None or auto in body_ids
        nodes.append("    { { " + ", ".join(transitions) + " }, " +
                     (identifier("HERO_", auto) if auto else "HERO_NO_STATE") + f", {int(bool(actions.get('death')))} }}")
        report.append({"name": pose["id"].split(".")[-1], "state": body_ids[pose["id"].split(".")[-1]], "actions": actions})
    item_map = [str(sword_ids.get(p["id"].split(".")[-1], 255)) for p in body]
    swing_map = [str(sword_ids.get(p["actions"].get("jump"), 255)) for p in swords]
    (build_dir / "hero_nodes.c").write_text('#include "hero.h"\n\nconst HeroNode hero_nodes[HERO_STATE_COUNT] = {\n' +
        ",\n".join(nodes) + "\n};\nconst uint8_t hero_item_pose[HERO_STATE_COUNT] = { " + ", ".join(item_map) +
        " };\nconst uint8_t sword_swing_next[SWORD_POSE_COUNT] = { " + ", ".join(swing_map) + " };\n")
    (assets / "player-fsm.json").write_text(json.dumps(report, indent=2) + "\n")

    sheets = {"hero": Image.open(root / "public/assets/spritesheet.png").convert("RGBA"),
              "others": Image.open(root / "public/assets/spritesheet_others.png").convert("RGBA")}
    native = {p["id"]: p for p in layout}
    arrays, tables, cache, maxima = [], {}, {}, {}
    for group, poses in (("hero", body), ("item", swords)):
        definitions = []
        maximum = 0
        for source in poses:
            pose = native[source["id"]]
            black, opaque, x, y = rasterize_pose(sheets[pose["sheet"]], pose)
            height, width = black.shape
            raw = bytes(encode_mask2(black, opaque))
            maximum = max(maximum, len(raw))
            if raw not in cache:
                name = f"player_art_{len(cache)}"
                packed = compress(name, raw, build_dir)
                arrays.append(c_array(name, list(packed)))
                cache[raw] = name
            definitions.append(f"    {{ {cache[raw]}, {x}, {y}, {height // 8}, {width // 8} }}")
        tables[group] = definitions
        maxima[group] = maximum
    assert maxima["hero"] + maxima["item"] <= 768, "Player buffers must fit below program origin 0x7b00"
    declarations = ['#ifndef HP_PLAYER_GRAPHICS_H', '#define HP_PLAYER_GRAPHICS_H', '#include <stdint.h>',
                    '#include "hero_ids.h"',
                    'typedef struct { const uint8_t *packed; uint8_t x, y, rows, cols; } PackedPose;',
                    f'#define HERO_PIXEL_BYTES {maxima["hero"]}', f'#define ITEM_PIXEL_BYTES {maxima["item"]}',
                    'extern const PackedPose player_poses[HERO_STATE_COUNT];',
                    'extern const PackedPose item_poses[SWORD_POSE_COUNT];', '#endif\n']
    (build_dir / "player_graphics.h").write_text("\n".join(declarations))
    (build_dir / "player_graphics.c").write_text('#include "player_graphics.h"\n\n' + "\n".join(arrays) +
        '\nconst PackedPose player_poses[HERO_STATE_COUNT] = {\n' + ",\n".join(tables["hero"]) +
        '\n};\nconst PackedPose item_poses[SWORD_POSE_COUNT] = {\n' + ",\n".join(tables["item"]) + '\n};\n')

    world = [p for p in layout if p["group"] in ("princess", "locks", "status")]
    world_defs, world_arrays, world_cache = [], [], {}
    for pose in world:
        black, opaque, x, y = rasterize_pose(sheets["others"], pose)
        # A white halo may start above the screen even when all ink fits. JSP's
        # position fields are unsigned, so discard that off-screen padding.
        if y < 0:
            black = np.pad(black[-y:], ((0, -y), (0, 0)))
            opaque = np.pad(opaque[-y:], ((0, -y), (0, 0)))
            y = 0
        height, width = black.shape
        raw = bytes(encode_mask2(black, opaque))
        if raw not in world_cache:
            name = f"world_art_{len(world_cache)}"
            world_arrays.append(c_array(name, list(raw)))
            world_cache[raw] = name
        world_defs.append(f"    {{ {world_cache[raw]} + 16, {x}, {y}, {height // 8}, {width // 8} }}")
    # Named indices avoid relying on grouping/inventory enumeration order.
    names = []
    for i, p in enumerate(world):
        name = p["id"].replace(".", "_").upper()
        names.append(f"    WORLD_{name} = {i},")
    (build_dir / "world_graphics.h").write_text('#ifndef HP_WORLD_GRAPHICS_H\n#define HP_WORLD_GRAPHICS_H\n#include "statics_graphics.h"\nenum {\n' +
        "\n".join(names) + f'\n    WORLD_COUNT = {len(world)}\n}};\nextern const StaticPose world_poses[WORLD_COUNT];\n#endif\n')
    (build_dir / "world_graphics.c").write_text('#include "world_graphics.h"\n\n' + "\n".join(world_arrays) +
        '\nconst StaticPose world_poses[WORLD_COUNT] = {\n' + ",\n".join(world_defs) + '\n};\n')
    print(f"Player: {len(body)} FSM states, {len(swords)} item poses, {len(cache)} compressed artworks")
