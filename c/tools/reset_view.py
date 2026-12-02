"""Build the LCD reset diagnostic from every original named sprite position."""

from collections import Counter
import json
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from convert_statics import seal_sprite_mask
from editable_graphics import paint_upper_platform, sprite_record, read_sprite


def pose_group(identifier):
    actor, field, *_ = identifier.split(".")
    if actor == "hero":
        return {"positions": "hero", "swordPositions": "sword", "faces": "status"}[field]
    if actor == "enemies":
        return {"bird": "bird", "monkey": "monkey", "monkeyArm": "monkey_arms", "ball": "balls"}[field]
    return "locks" if actor == "princess" and field == "locks" else actor


def build_reset_view(root, background):
    assets = root / "c/assets"
    result = subprocess.run(["node", str(root / "c/tools/collect_poses.mjs"), str(root)],
                            check=True, capture_output=True, text=True)
    inventory = json.loads(result.stdout)
    assert inventory and len({pose["id"] for pose in inventory}) == len(inventory)
    (assets / "pose-inventory.json").write_text(json.dumps(inventory, indent=2) + "\n")
    layout = json.loads((assets / "source/pose-layout.json").read_text())
    eyes = json.loads((assets / "source/hero-eyes.json").read_text())
    statics = json.loads((assets / "source/statics.json").read_text())
    sheets = {name: Image.open(root / "public/assets" / filename).convert("RGBA")
              for name, filename in (("hero", "spritesheet.png"), ("others", "spritesheet_others.png"))}
    monkey_anchors = {}
    for body in (p for p in inventory if pose_group(p['id']) == 'monkey'):
        frame = body['frame']
        alpha = sheets['others'].crop((frame % 9 * 315, frame // 9 * 406, frame % 9 * 315 + 315, frame // 9 * 406 + 406)).getchannel('A')
        bottom = alpha.point(lambda value: 255 if value >= 128 else 0).getbbox()[3]
        monkey_anchors[body['id'].split('.')[-1]] = [body['x'], body['y'] + (bottom - 203) * body['scale']]
    groups, records, clipped, coincident, hero_cards = {}, [], [], {}, []
    for source in inventory:
        pose = dict(source)
        group = pose_group(pose["id"])
        if pose['id'] in layout.get('labels', {}):
            pose['pixel_label'] = layout['labels'][pose['id']]
        if pose['id'] in layout.get('icons', {}):
            pose['pixel_icon'] = layout['icons'][pose['id']]
        if group in layout.get('group_render_scales', {}):
            pose['render_scale'] = layout['group_render_scales'][group]
            if group in ('monkey', 'monkey_arms'):
                name = pose['id'].split('.')[-1]
                zone = next(zone for zone in monkey_anchors if name.startswith(zone))
                pose['render_anchor'] = monkey_anchors[zone]
        anchor = layout.get('frame_anchors', {}).get(group, {}).get(str(pose['frame']))
        if anchor:
            pose['render_anchor'] = [pose['x'] + (anchor[0] - 315 / 2) * pose['scale'],
                                     pose['y'] + (anchor[1] - 406 / 2) * pose['scale']]
        pose.update(layout.get('features', {}).get(pose['id'], {}))
        if group == 'hero':
            pose['eyes'] = eyes[str(pose['frame'])]
        if group in layout.get("group_ink_thresholds", {}):
            pose["ink_threshold"] = layout["group_ink_thresholds"][group]
        offset = layout["group_offsets"].get(group, [0, 0])
        if group == "statics":
            match = next((item for item in statics if all(item[key] == pose[key] for key in ("frame", "x", "y", "scale"))), None)
            if match:
                pose.update(match)
                offset = match.get("screen_offset", [0, 0])
        extra = layout["pose_offsets"].get(pose["id"], [0, 0])
        pose["screen_offset"] = [offset[0] + extra[0], offset[1] + extra[1]]
        assert not pose.get("rotate", 0), "Rotation needs an explicit anchor conversion"
        pose['native_art'] = sprite_record(pose)
        black, opaque, x, y = read_sprite(pose)
        if not np.array_equal(seal_sprite_mask(opaque), opaque):
            raise ValueError(f"assets/editable/{pose['native_art']['file']}: close silhouette gaps and paint enclosed areas opaque white")
        ys, xs = np.where(black)
        bounds = [int(x + xs.min()), int(y + ys.min()), int(x + xs.max() + 1), int(y + ys.max() + 1)]
        if not (0 <= bounds[0] < bounds[2] <= 256 and 0 <= bounds[1] < bounds[3] <= 192):
            clipped.append({"id": pose["id"], "ink_bounds": bounds})
        group_ink, group_mask = groups.setdefault(group, (np.zeros((192, 256), bool), np.zeros((192, 256), bool)))
        h, w = black.shape
        left, top, right, bottom = max(x, 0), max(y, 0), min(x + w, 256), min(y + h, 192)
        group_ink[top:bottom, left:right] |= black[top-y:bottom-y, left-x:right-x]
        group_mask[top:bottom, left:right] |= opaque[top-y:bottom-y, left-x:right-x]
        signature = (pose["sheet"], pose["frame"], pose["scale"], x, y)
        coincident.setdefault(signature, []).append(pose["id"])
        records.append({**pose, "group": group, "ink_bounds": bounds})
        if group == "hero":
            hero_cards.append((pose["id"].split(".")[-1], black.copy()))
    report = {"pose_count": len(records), "sealed_masks": len(records), "groups": dict(Counter(item["group"] for item in records)),
              "clipped": clipped, "coincident_poses": [ids for ids in coincident.values() if len(ids) > 1], "poses": records}
    (assets / "pose-layout-report.json").write_text(json.dumps(report, indent=2) + "\n")
    if clipped:
        raise ValueError(f"Pose layout clips visible ink: {clipped}; adjust coordinates in assets/editable/sprites.json")

    backdrop = background.convert('L')
    paint_upper_platform(backdrop)
    background_ink = np.asarray(backdrop) < 128
    all_ink, all_mask = np.zeros((192, 256), bool), np.zeros((192, 256), bool)
    atlas = Image.new("RGB", (768, ((len(groups) + 2) // 3) * 222), "white")
    draw = ImageDraw.Draw(atlas)
    for i, (group, (ink, mask)) in enumerate(groups.items()):
        all_ink |= ink
        all_mask |= mask
        image = Image.fromarray(np.where(ink | (background_ink & ~mask), 0, 255).astype(np.uint8))
        image.save(assets / "preview" / f"positions-{group}.png")
        col, row = i % 3, i // 3
        atlas.paste(image, (col * 256, row * 222 + 22))
        draw.text((col * 256 + 4, row * 222 + 4), f"{group}: {report['groups'][group]} poses", fill="black")
    atlas.save(assets / "preview/position-groups.png")
    heroes = Image.new("RGB", (9 * 44, ((len(hero_cards) + 8) // 9) * 60), "white")
    labels = ImageDraw.Draw(heroes)
    for i, (name, ink) in enumerate(hero_cards):
        x, y = (i % 9) * 44, (i // 9) * 60
        labels.text((x + 2, y + 2), name, fill="black")
        image = Image.fromarray(np.where(ink, 0, 255).astype(np.uint8))
        heroes.paste(image, (x + (44 - image.width) // 2, y + 14))
    heroes.resize((heroes.width * 2, heroes.height * 2), Image.Resampling.NEAREST).save(assets / "preview/hero-poses.png")
    # Union all ink first: later poses must not mask out earlier LCD segments.
    return Image.fromarray(np.where(all_ink | (background_ink & ~all_mask), 0, 255).astype(np.uint8)).convert("1")
