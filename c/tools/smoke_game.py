#!/usr/bin/env python3
"""Compare native menu/game draws with editable artwork and optional Phaser geometry."""

import argparse
import json
from functools import lru_cache
from pathlib import Path
import re
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from check_graphics import read_symbols, check_memory
from spectrum import encode_mono, decode_screen
from editable_graphics import paint_upper_platform, read_sprite, sprite_record

PORT = Path(__file__).resolve().parents[1]
BUILD = PORT / "build"


@lru_cache(maxsize=8)
def scene_base(picked, support=False, phase=0, lives=3, locks=4):
    assets = PORT / "assets"
    scene = Image.open(assets / "preview/background.png").convert("RGBA")
    paint_upper_platform(scene)
    poses = json.loads((assets / "pose-layout-report.json").read_text())["poses"]
    statics = json.loads((assets / "source/statics.json").read_text())
    selected = [dict(p, sheet="others") for p in statics if p.get("initially_visible", True) and p['name'] not in picked]
    if phase:
        selected = [p for p in selected if p["name"] != "platform_phase_1"]
        selected += [dict(p, sheet="others") for p in statics if p["name"] == "platform_phase_2"]
    if support:
        selected = [p for p in selected if p['name'] != 'friend_platform_rest']
        selected += [dict(p, sheet="others") for p in statics if p["name"] == "friend_platform_extended"]
    princess = 'princess.positions.pos1' if locks else 'princess.positions.pos2'
    remaining = tuple('princess.locks.' + name for name in ('lock4', 'lock2', 'lock3', 'lock1')[:locks])
    selected += [p for p in poses if p['id'] in ('hero.faces.gameA', princess) + remaining]
    selected += [p for p in poses if p['id'] in tuple(f'hero.faces.face{i}' for i in range(1,lives+1))]
    for pose in selected:
        black, opaque, x, y = read_sprite(pose)
        pixels = np.zeros((*black.shape, 4), np.uint8)
        pixels[:, :, :3] = np.where(black[:, :, None], 0, 255)
        pixels[:, :, 3] = opaque.astype(np.uint8) * 255
        scene.alpha_composite(Image.fromarray(pixels), (x, y))
    return scene


@lru_cache(maxsize=None)
def pose_art(identifier):
    poses = json.loads((PORT / "assets/pose-layout-report.json").read_text())["poses"]
    pose = next(p for p in poses if p["id"] == identifier)
    black, opaque, x, y = read_sprite(pose)
    pixels = np.zeros((*black.shape, 4), np.uint8)
    pixels[:, :, :3] = np.where(black[:, :, None], 0, 255)
    pixels[:, :, 3] = opaque.astype(np.uint8) * 255
    return Image.fromarray(pixels), x, y


INITIAL_ENEMIES = ('enemies.bird.pos1', 'enemies.monkey.left', 'enemies.monkeyArm.leftDrop')


def source_scene(state=None, item=None, picked=(), phase=0, enemies=INITIAL_ENEMIES, lives=3, locks=4):
    poses = json.loads((PORT / "assets/pose-layout-report.json").read_text())["poses"]
    body = [p for p in poses if p["group"] == "hero"]
    support = state is not None and body[state]["id"].split(".")[-1] in ("pos14", "pos14_1")
    scene = scene_base(picked, support, phase, lives, locks).copy()
    selected = [p for p in poses if p['id'] in enemies]
    if state is not None: selected.append([p for p in poses if p["group"] == "hero"][state])
    if item is not None and item != 255: selected.append([p for p in poses if p["group"] == "sword"][item])
    for pose in selected:
        image, x, y = pose_art(pose["id"])
        scene.alpha_composite(image, (x, y))
    return encode_mono(scene)


def check_eyes(screen, pose):
    width = round(315 * pose['scale'] * 256 / 600)
    height = round(406 * pose['scale'] * 192 / 680)
    points = sorted((int(x * width / 315), int(y * height / 406)) for x,y in pose['eyes'])
    if points[1][0] - points[0][0] < 2:
        points[0] = (points[1][0] - 2, points[0][1])
    pixels = np.asarray(decode_screen(screen).convert('L'))
    for x,y in points:
        x += round(pose['x'] * 256 / 600 - width / 2)
        y += round(pose['y'] * 192 / 680 - height / 2)
        assert pixels[y,x] == 0 and pixels[y,x-1] == 255 and pixels[y,x+1] == 255, (pose['id'], 'eye', x,y)


def check_pose_pixels(screen, pose):
    ink, opaque, x, y = read_sprite(pose)
    height, width = ink.shape
    left, top, right, bottom = max(0, x), max(0, y), min(256, x + width), min(192, y + height)
    mask = opaque[top-y:bottom-y, left-x:right-x]
    expected = ink[top-y:bottom-y, left-x:right-x]
    actual = np.asarray(decode_screen(screen).convert('L'))[top:bottom, left:right] == 0
    assert np.array_equal(actual[mask], expected[mask]), (pose['id'], 'editable sprite pixels differ')


def text_scene(lines, screen=None):
    rom = Path(shutil.which('zcc')).resolve().parents[1] / 'src/z80asm/t/data/zx48.rom'
    font = rom.read_bytes()
    scene = decode_screen(screen).convert('L') if screen else Image.new('L',(256,192),255)
    for row,col,message in lines:
        for ch in message:
            glyph = font[0x3c00+ord(ch)*8:0x3c00+ord(ch)*8+8]
            bitmap = np.array([[0 if value & (128>>x) else 255 for x in range(8)] for value in glyph],np.uint8)
            scene.paste(Image.fromarray(bitmap),(col*8,row*8))
            col += 1
    return encode_mono(scene)


def menu_scene():
    return text_scene([(4,7,'HERO AND PRINCESS'),(6,14,'v0.3'),(8,8,'1. Keyboard'),
                       (10,8,'2. Kempston'),(12,8,'3. Sinclair'),(22,5,'R RESET        M MENU')])


def check_source_geometry():
    """Cross-check the exporter against Phaser's original centered-frame geometry.

    This reference projects each original sheet frame straight onto the screen;
    it does not reuse the exporter's rounded resize, crop, or anchor arithmetic.
    Allow two pixels for resampling thin lines. Tiny status glyphs lose more
    isolated pixels than the larger actors when reduced to this resolution.
    """
    assets = PORT / "assets"
    inventory = json.loads((assets / "pose-inventory.json").read_text())
    layout = {p["id"]: p for p in json.loads((assets / "pose-layout-report.json").read_text())["poses"]}
    sheets = {name: Image.open(PORT.parent / "public/assets" / filename).getchannel("A")
              for name, filename in (("hero", "spritesheet.png"), ("others", "spritesheet_others.png"))}
    for source in inventory:
        pose = layout[source["id"]]
        if 'pixel_label' in pose or 'pixel_icon' in pose:
            continue  # UI lettering uses the native font instead of source art.
        frame, scale = source["frame"], source["scale"]
        left, top = frame % 9 * 315, frame // 9 * 406
        alpha = sheets[source["sheet"]].crop((left, top, left + 315, top + 406))
        rx, ry = pose.get('render_scale', (1,1))
        ax, ay = pose.get('render_anchor', (source['x'],source['y']))
        if pose.get('anchor') == 'feet':
            bottom = alpha.point(lambda value:255 if value >=128 else 0).getbbox()[3]
            ay = source['y'] + (bottom - 203) * scale
        cx, cy = ax + (source['x']-ax)*rx, ay + (source['y']-ay)*ry
        inverse = (600 / 256 / scale / rx, 0, 315 / 2 - cx / scale / rx,
                   0, 680 / 192 / scale / ry, 406 / 2 - cy / scale / ry)
        threshold = pose.get("ink_threshold", 100)
        reference = alpha.transform((256, 192), Image.Transform.AFFINE, inverse, Image.Resampling.BICUBIC)
        reference = reference.point(lambda value: 255 if value >= threshold else 0)
        sprite, x, y = pose_art(source["id"])
        pixels = np.asarray(sprite)
        ink = (pixels[:, :, 0] == 0) & (pixels[:, :, 3] > 0)
        actual = Image.new("L", (256, 192))
        actual.paste(Image.fromarray(ink.astype(np.uint8) * 255), (x, y))
        a, b = np.asarray(actual) > 0, np.asarray(reference) > 0
        near_a = np.asarray(actual.filter(ImageFilter.MaxFilter(5))) > 0
        near_b = np.asarray(reference.filter(ImageFilter.MaxFilter(5))) > 0
        coverage = min((a & near_b).sum() / a.sum(), (b & near_a).sum() / b.sum())
        assert coverage >= (.85 if pose["group"] == "status" else .94), (source["id"], coverage)
        if pose['group'] == 'monkey' or pose.get('anchor') == 'feet':
            assert abs(pose['ink_bounds'][3] - ay * 192/680) <= 2, (source['id'], 'foot anchor moved')
    labels = sum('pixel_label' in pose or 'pixel_icon' in pose for pose in layout.values())
    print(f"Source geometry: {len(inventory) - labels} sprite poses match their anchors; {labels} native UI elements")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-phaser-art', action='store_true',
                        help='Also compare artwork/eye landmarks with the original Phaser sheets')
    args = parser.parse_args()
    if args.check_phaser_art:
        check_source_geometry()
    poses = json.loads((PORT / 'assets/pose-layout-report.json').read_text())['poses']
    for pose in poses:
        assert pose['native_art'] == sprite_record(pose), (pose['id'], 'stale layout; run make graphics')
    print(f'Editable sources: {len(poses)} pose records match their PNG sources')
    symbols = read_symbols(BUILD / "game-smoke.map")
    check_memory(BUILD / "game-smoke.map")
    rom = Path(shutil.which("zcc")).resolve().parents[1] / "src/z80asm/t/data/zx48.rom"
    binary = (BUILD / "game-smoke.bin").read_bytes()
    origin = symbols.get("CRT_ORG_CODE", 32768)
    cases = [(0, "menu", menu_scene()), (1, "playing", source_scene(0)),
             (200, "platform_phase_2", source_scene(0, phase=1))]
    fsm = json.loads((PORT / "assets/player-fsm.json").read_text())
    swords = [p for p in json.loads((PORT / "assets/pose-inventory.json").read_text()) if p["id"].startswith("hero.swordPositions.")]
    body_to_item = {p["id"].split(".")[-1]: i for i, p in enumerate(swords)}
    state_ids = {p["name"]: i for i, p in enumerate(fsm)}
    layout = json.loads((PORT / 'assets/pose-layout-report.json').read_text())['poses']
    enemy_poses = [p for group in ('bird','monkey','monkey_arms','balls') for p in layout if p['group'] == group]
    for i, state in enumerate(fsm):
        cases.append((i + 2, "hero_" + state["name"], source_scene(i, body_to_item.get(state["name"]), ('key', 'sword'))))
    for i in range(len(swords)):
        body = swords[i]["id"].split(".")[-1].split("_")[0]
        cases.append((100 + i, f"item_{i}", source_scene(state_ids[body], i, ('key', 'sword'))))
    for i, pose in enumerate(enemy_poses):
        cases.append((201+i, 'enemy_' + pose['id'].split('.')[-1], source_scene(0, enemies=(pose['id'],))))
    cases += [
        (236, 'two_balls', source_scene(0, enemies=INITIAL_ENEMIES + ('enemies.ball.hBtopScreenFallsLeftFloor','enemies.ball.hBtopScreenFallsMiddle2'))),
        (237, 'support_restored', source_scene(state_ids['pos15'])),
        (240, 'nine_hits', source_scene(state_ids['pos25'], body_to_item['pos25'], ('key', 'sword'),
              enemies=('enemies.bird.pos1','enemies.monkey.middle','enemies.monkeyArm.middleDrop')))
    ]
    for lives in range(3):
        cases.append((243-lives, f'lives_{lives}', source_scene(0,lives=lives)))
    cases += [
        (244,'lcd_reset',(PORT / 'assets/screens/all-segments.scr').read_bytes()),
        (245,'after_reset',source_scene(0)),
        (246,'game_over',text_scene([(10,11,'GAME OVER')],source_scene(0,lives=0))),
        (247,'after_game_over',menu_scene()),
        (248,'princess_free',source_scene(0,locks=0)),
        (249,'ball_kills_on_entry',source_scene(state_ids['pos19'],body_to_item['pos19'],('key','sword'), lives=2,
             enemies=INITIAL_ENEMIES + ('enemies.ball.hTtopScreenRight1',))),
        (250,'ball_allows_jump',source_scene(state_ids['pos18'],body_to_item['pos18'],('key','sword'),
             enemies=INITIAL_ENEMIES + ('enemies.ball.hTtopScreenRight1',))),
        (251,'ball_allows_retreat',source_scene(state_ids['pos16_1'],picked=('key',),
             enemies=INITIAL_ENEMIES + ('enemies.ball.hTtopScreenRight1',))),
        (252,'ball_kills_repeated_left',source_scene(picked=('key','sword'),lives=2,
             enemies=INITIAL_ENEMIES + ('enemies.ball.hTtopScreenRight0',))),
        (253,'ball_passes_under_jump',source_scene(state_ids['pos19'],body_to_item['pos19'],('key','sword'),
             enemies=INITIAL_ENEMIES + ('enemies.ball.hTtopScreenRight2',))),
        (254,'ball_kills_on_landing',source_scene(state_ids['pos17'],body_to_item['pos17'],('key','sword'),lives=2,
             enemies=INITIAL_ENEMIES + ('enemies.ball.hTtopScreenRight2',))),
        (255,'ball_kills_moving_right',source_scene(state_ids['pos19'],body_to_item['pos19'],('key','sword'),lives=2,
             enemies=INITIAL_ENEMIES + ('enemies.ball.hTtopScreenRight1',)))
    ]
    captures = BUILD / "game-captures"
    captures.mkdir(exist_ok=True)
    for request, name, expected in cases:
        memory = bytearray(65536)
        memory[:16384] = rom.read_bytes()
        memory[0x6000:0x7800] = (BUILD / 'background_cells.raw').read_bytes()
        memory[origin:origin + len(binary)] = binary
        memory[0x5b00] = request
        image, dump = BUILD / "game-memory.bin", BUILD / "game-result.bin"
        image.write_bytes(memory)
        result = subprocess.run(["z88dk-ticks", "-mz80", "-pc", f"{origin:x}", "-end", f"{symbols['_game_capture']:x}",
                                 "-counter", "50000000", "-output", str(dump), str(image)], check=True, capture_output=True, timeout=30)
        actual = dump.read_bytes()[0x4000:0x5b00]
        decode_screen(actual).resize((768, 576), Image.Resampling.NEAREST).save(captures / f"{name}.png")
        if expected is not None and actual != expected:
            differences = sum(a != b for a, b in zip(actual, expected))
            (captures / f"{name}-expected.scr").write_bytes(expected)
            decode_screen(expected).resize((768, 576), Image.Resampling.NEAREST).save(captures / f"{name}-expected.png")
            raise AssertionError(f"{name}: {differences} video bytes differ")
        if args.check_phaser_art and 2 <= request < 2 + len(fsm):
            check_eyes(actual, [p for p in layout if p['group'] == 'hero'][request - 2])
        if name in ("menu", "playing"):
            (PORT / "assets/screens" / f"{name}.scr").write_bytes(actual)
            decode_screen(actual).resize((768, 576), Image.Resampling.NEAREST).save(PORT / "assets/preview" / f"{name}-3x.png")
    print(f"Z80 rendering: menu v0.3, immediate ball deaths/jump/retreat, timed reset with 104 poses, game-over return, remaining lives 0-3, platform swaps, {len(fsm)} hero poses, {len(swords)} items, {len(enemy_poses)} enemy poses, two balls and nine-hit combat passed")
    review = Image.new("RGB", (768, 416), "white")
    labels = ImageDraw.Draw(review)
    for i, name in enumerate(("pos6", "pos9", "pos14", "pos16", "pos17", "pos27")):
        x, y = i % 3 * 256, i // 3 * 208
        labels.text((x + 4, y + 2), name, fill="black")
        image = Image.open(captures / f"hero_{name}.png").resize((256, 192), Image.Resampling.NEAREST)
        review.paste(image, (x, y + 16))
    review.resize((1536, 832), Image.Resampling.NEAREST).save(PORT / "assets/preview/player-route.png")
    platforms = Image.new("RGB", (768, 176), "white")
    labels = ImageDraw.Draw(platforms)
    for i, name in enumerate(("playing", "platform_phase_2")):
        labels.text((i * 384 + 6, 4), f"Platform phase {i + 1}", fill="black")
        screen = Image.open(captures / f"{name}.png").resize((256, 192), Image.Resampling.NEAREST)
        platforms.paste(screen.crop((110, 130, 190, 160)).resize((320, 120), Image.Resampling.NEAREST), (i * 384 + 6, 24))
    platforms.save(PORT / "assets/preview/platform-poses.png")


if __name__ == "__main__":
    main()
