"""Export the original Statics.js startup poses as separate JSP masked sprites."""

from collections import deque
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from tiny_font import rasterize_label, rasterize_icon
from editable_graphics import paint_upper_platform, upper_platform_ink, read_sprite

FRAME_WIDTH, FRAME_HEIGHT, SHEET_COLUMNS = 315, 406, 9
SOURCE_WIDTH, SOURCE_HEIGHT = 600, 680
SCREEN_WIDTH, SCREEN_HEIGHT = 256, 192
SCALE_X, SCALE_Y = SCREEN_WIDTH / SOURCE_WIDTH, SCREEN_HEIGHT / SOURCE_HEIGHT


def fill_silhouette(alpha):
    """Make enclosed transparent regions (faces, bodies, key holes) opaque paper."""
    solid = np.asarray(alpha) >= 128
    height, width = solid.shape
    outside = np.zeros_like(solid)
    queue = deque()
    for x in range(width):
        queue.extend(((x, 0), (x, height - 1)))
    for y in range(height):
        queue.extend(((0, y), (width - 1, y)))
    while queue:
        x, y = queue.popleft()
        if not (0 <= x < width and 0 <= y < height) or solid[y, x] or outside[y, x]:
            continue
        outside[y, x] = True
        queue.extend(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
    return Image.fromarray((~outside).astype(np.uint8) * 255)


def seal_sprite_mask(opaque):
    """Close pixel-wide leaks and fill transparent holes at the final scale.

    Padding protects thin parts at the image edge during closing. The union
    preserves every original opaque pixel; only white paper is added.
    """
    padded = np.pad(opaque, 2)
    image = Image.fromarray(padded.astype(np.uint8) * 255)
    closed = np.asarray(image.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))) > 0
    filled = fill_silhouette(Image.fromarray((closed | padded).astype(np.uint8) * 255))
    return np.asarray(filled)[2:-2, 2:-2] > 0


def encode_mask2(black, opaque):
    """JSP columns with guards for vertical shifts above and below the artwork."""
    height, width = black.shape
    # JSP subtracts the sub-cell Y shift from the pixels pointer. The first
    # column needs a leading guard; later columns use the preceding bottom pad.
    data = bytearray((255, 0) * 8)
    for col in range(0, width, 8):
        for row in range(0, height, 8):
            for y in range(row, row + 8):
                graph = mask = 0
                for x in range(col, col + 8):
                    bit = 128 >> (x - col)
                    if black[y, x]:
                        graph |= bit
                    if not opaque[y, x]:
                        mask |= bit
                data.extend((mask, graph))
        data.extend((255, 0) * 8)
    return data


def append_mask2(pool, data):
    """Share identical bytes while retaining every sprite's complete guards."""
    guard = bytes((255, 0) * 8)
    assert data[:16] == data[-16:] == guard
    start = pool.find(data)
    if start < 0:
        overlap = min(len(pool), len(data))
        while overlap and pool[-overlap:] != data[:overlap]:
            overlap -= 1
        start = len(pool) - overlap
        pool.extend(data[overlap:])
    return start + 16


def rasterize_source_pose(sheet, pose):
    """Import the Phaser artwork once; normal builds read editable native PNGs."""
    if 'pixel_label' in pose:
        return rasterize_label(pose['pixel_label'])
    if 'pixel_icon' in pose:
        return rasterize_icon(pose['pixel_icon'])
    frame, scale = pose["frame"], pose["scale"]
    left, top = (frame % SHEET_COLUMNS) * FRAME_WIDTH, (frame // SHEET_COLUMNS) * FRAME_HEIGHT
    alpha = sheet.crop((left, top, left + FRAME_WIDTH, top + FRAME_HEIGHT)).getchannel("A")
    # Transform artwork and centers together. Scaling only centers vertically
    # leaves feet below platforms and separates carried swords from hands.
    render_x, render_y = pose.get('render_scale', (1, 1))
    anchor_x, anchor_y = pose.get('render_anchor', (pose['x'], pose['y']))
    if pose.get('anchor') == 'feet':
        bottom = alpha.point(lambda value: 255 if value >= 128 else 0).getbbox()[3]
        anchor_y = pose['y'] + (bottom - FRAME_HEIGHT / 2) * scale
    center_x = (anchor_x + (pose['x'] - anchor_x) * render_x) * SCALE_X
    center_y = (anchor_y + (pose['y'] - anchor_y) * render_y) * SCALE_Y
    size = (round(FRAME_WIDTH * scale * SCALE_X * render_x), round(FRAME_HEIGHT * scale * SCALE_Y * render_y))
    threshold = pose.get("ink_threshold", 100)
    black_image = alpha.resize(size, Image.Resampling.LANCZOS).point(lambda value: 255 if value >= threshold else 0)
    silhouette = fill_silhouette(alpha).resize(size, Image.Resampling.LANCZOS).point(lambda value: 255 if value >= threshold else 0)
    if 'eyes' in pose:
        # These source landmarks keep both eyes when averaging a tiny face
        # would erase an eye or join it to the hair. Author at final resolution.
        points = sorted((int(x * size[0] / FRAME_WIDTH), int(y * size[1] / FRAME_HEIGHT)) for x,y in pose['eyes'])
        if points[1][0] - points[0][0] < 2:
            points[0] = (points[1][0] - 2, points[0][1])
        ink, paper = ImageDraw.Draw(black_image), ImageDraw.Draw(silhouette)
        for x,y in points:
            ink.rectangle((x-1, y-1, x+1, y+1), fill=0)
            paper.rectangle((x-1, y-1, x+1, y+1), fill=255)
        for x,y in points:
            ink.point((x,y), fill=255)
    ink, paper = ImageDraw.Draw(black_image), ImageDraw.Draw(silhouette)
    for x,y in pose.get('paper_points', ()):
        point = (int(x * size[0] / FRAME_WIDTH), int(y * size[1] / FRAME_HEIGHT))
        ink.point(point, fill=0)
        paper.point(point, fill=255)
    for start, end in pose.get('ink_lines', ()):
        line = [(int(x * size[0] / FRAME_WIDTH), int(y * size[1] / FRAME_HEIGHT)) for x,y in (start,end)]
        ink.line(line, fill=255)
        paper.line(line, fill=255)
    black_image = Image.fromarray(np.pad(np.asarray(black_image), 1))
    silhouette = Image.fromarray(np.pad(np.asarray(silhouette), 1)).filter(ImageFilter.MaxFilter(3))
    # Source contours can open while shrinking. Seal the actual target mask,
    # including holes created after source-level filling and feature edits.
    silhouette = Image.fromarray(seal_sprite_mask(np.asarray(silhouette) > 0).astype(np.uint8) * 255)
    bounds = silhouette.getbbox()
    if bounds is None:
        raise ValueError(f"Empty source frame: {pose}")
    black_image, silhouette = black_image.crop(bounds), silhouette.crop(bounds)
    width = (black_image.width + 7) // 8 * 8
    height = (black_image.height + 7) // 8 * 8
    black = np.zeros((height, width), dtype=bool)
    opaque = np.zeros_like(black)
    black[:black_image.height, :black_image.width] = np.asarray(black_image) > 0
    opaque[:silhouette.height, :silhouette.width] = np.asarray(silhouette) > 0
    offset_x, offset_y = pose.get("screen_offset", (0, 0))
    x = round(center_x - size[0] / 2) - 1 + bounds[0] + offset_x
    y = round(center_y - size[1] / 2) - 1 + bounds[1] + offset_y
    assert not np.any(black & ~opaque), f"Unmasked ink in {pose}"
    return black, opaque, x, y


def export_statics(root, build_dir, background, c_array):
    assets = root / "c/assets"
    poses = json.loads((assets / "source/statics.json").read_text())
    scene = background.convert("RGBA")
    layer = Image.new("RGBA", scene.size)
    upper_platform = json.loads((assets / "source/upper-platform.json").read_text())
    platform_y, platform_height = upper_platform["y"], upper_platform["height"]
    assert platform_height > 0 and 0 <= platform_y < platform_y + platform_height <= 192
    assert platform_y // 8 == (platform_y + platform_height - 1) // 8
    for image in (scene, layer):
        paint_upper_platform(image)
    arrays, definitions, report = [], [], []
    # Share the previous sprite's trailing guard with the next leading guard,
    # just as the world artwork does. No runtime decoding buffer is required.
    guard = bytes((255, 0) * 8)
    pixels = bytearray(guard)
    header = ["#ifndef HP_STATICS_GRAPHICS_H", "#define HP_STATICS_GRAPHICS_H",
              "#include <stdint.h>", f"#define STATIC_COUNT {len(poses)}",
              "enum { " + ", ".join("STATIC_" + p["name"].upper() for p in poses) + " };",
              "typedef struct {",
              "    const uint8_t *pixels;",
              "    uint8_t x, y, rows, cols;",
              "} StaticPose;",
              f"#define UPPER_PLATFORM_ROW {platform_y // 8}",
              "extern const uint8_t upper_platform_ink[8];",
              "extern const StaticPose static_poses[STATIC_COUNT];"]
    platform_ink = upper_platform_ink()
    arrays.append(c_array("upper_platform_ink", platform_ink))
    byte_count = 0
    for pose in poses:
        black, opaque, x, y = read_sprite(pose)
        height, width = black.shape
        ink_y, ink_x = np.where(black)
        # Cell-alignment padding may extend beyond the last row; JSP clips it.
        assert 0 <= x and 0 <= y and x + ink_x.max() < 256 and y + ink_y.max() < 192, pose["name"]
        sprite_pixels = np.zeros((height, width, 4), dtype=np.uint8)
        sprite_pixels[:, :, :3] = np.where(black[:, :, None], 0, 255)
        sprite_pixels[:, :, 3] = opaque.astype(np.uint8) * 255
        sprite = Image.fromarray(sprite_pixels)
        if pose.get("initially_visible", True):
            scene.alpha_composite(sprite, (x, y))
            layer.alpha_composite(sprite, (x, y))
        data = encode_mask2(black, opaque)
        byte_count += len(data)
        offset = append_mask2(pixels, data)
        definitions.append(f"    {{ static_pixels + {offset}, {x}, {y}, {height // 8}, {width // 8} }}")
        report.append({**pose, "screen_bounds": [x, y, width, height], "bytes": len(data)})
    header.append("#endif\n")
    arrays.append(c_array('static_pixels', list(pixels)))
    (build_dir / "statics_graphics.h").write_text("\n".join(header))
    (build_dir / "statics_graphics.c").write_text(
        '#include "statics_graphics.h"\n\n' + "\n".join(arrays) +
        "\nconst StaticPose static_poses[STATIC_COUNT] = {\n" + ",\n".join(definitions) + "\n};\n")
    layer.save(assets / "preview/statics-layer.png")
    (assets / "statics-report.json").write_text(json.dumps({"sprite_bytes": len(pixels),
        "shared_guard_bytes": byte_count - len(pixels), "upper_platform": upper_platform, "poses": report}, indent=2) + "\n")
    return scene.convert("1")
