"""Export enemy artwork and weighted FSM tables from the JavaScript source."""
import json
import subprocess
from PIL import Image
from convert_statics import rasterize_pose, encode_mask2


def export_enemies(root, build, c_array, compress):
    assets = root / 'c/assets'
    poses = json.loads((assets / 'pose-layout-report.json').read_text())['poses']
    groups = {name: [p for p in poses if p['group'] == group]
              for name, group in [('bird', 'bird'), ('monkey', 'monkey'), ('arm', 'monkey_arms'), ('ball', 'balls')]}
    ids = {group: {p['id'].split('.')[-1]: i for i, p in enumerate(items)} for group, items in groups.items()}
    # Hero IDs are local to the group, not indices into the complete inventory.
    hero = {p['id'].split('.')[-1]: i for i, p in enumerate(p for p in poses if p['group'] == 'hero')}
    result = subprocess.run(['node', str(root / 'c/tools/collect_poses.mjs'), str(root), '--enemy-fsm'],
                            capture_output=True, text=True, check=True)
    fsm = json.loads(result.stdout)
    (assets / 'enemy-fsm.json').write_text(json.dumps(fsm, indent=2) + '\n')
    header = ['#ifndef HP_ENEMY_IDS_H', '#define HP_ENEMY_IDS_H']
    for group, items in ids.items():
        suffix = '_ID' if group == 'monkey' else ''
        header += ['enum {'] + [f'    {group.upper()}_{name.upper()}{suffix} = {i},' for name, i in items.items()]
        header += [f'    {group.upper()}_COUNT = {len(items)}', '};']
    tables = []
    for mode in ('patrol', 'fight'):
        nodes = fsm[mode]
        names = {name: i for i, name in enumerate(nodes)}
        header += ['enum {'] + [f'    {mode.upper()}_{name.upper()} = {i},' for name, i in names.items()] + ['};']
        choices, definitions = [], []
        for node in nodes.values():
            nexts = node['noAction']
            offset = len(choices)
            choices += [names[name] for name in nexts]
            definitions.append(f"    {{ {ids['monkey'][node['position']]}, {ids['arm'].get(node['arm'], 255)}, {int(node['drop'])}, {offset}, {len(nexts)} }}")
        tables += [f'const MonkeyNode {mode}_nodes[{len(nodes)}] = {{\n' + ',\n'.join(definitions) + '\n};',
                   f'const uint8_t {mode}_choices[] = {{ ' + ', '.join(map(str, choices)) + ' };']
    header += [f'#define MONKEY_HITS {fsm["hits"]}', '#define ENEMY_NONE 255', '#endif\n']
    (build / 'enemy_ids.h').write_text('\n'.join(header))
    bird_defs, ball_defs = [], []
    for p in groups['bird']:
        a = p['actions']
        bird_defs.append(f"    {{ {ids['bird'][a['noAction']]}, {hero.get(next(iter(a.get('death', [])), ''), 255)} }}")
    for p in groups['ball']:
        a = p['actions']; nexts = a['noAction']
        ball_defs.append(f"    {{ {ids['ball'].get(nexts[0],255)}, {ids['ball'].get(nexts[-1],255)}, {hero.get(next(iter(a.get('death', [])), ''),255)} }}")
    (build / 'enemy_nodes.c').write_text('#include "enemies.h"\n' + '\n'.join(tables) +
        '\nconst BirdNode bird_nodes[BIRD_COUNT] = {\n' + ',\n'.join(bird_defs) + '\n};\n' +
        'const BallNode ball_nodes[BALL_COUNT] = {\n' + ',\n'.join(ball_defs) + '\n};\n')
    sheet = Image.open(root / 'public/assets/spritesheet_others.png').convert('RGBA')
    cache, arrays, definitions, maxima = {}, [], [], {}
    for group, items in groups.items():
        entries = []
        maximum = 0
        for pose in items:
            ink, mask, x, y = rasterize_pose(sheet, pose)
            raw = bytes(encode_mask2(ink, mask)); maximum = max(maximum, len(raw))
            if raw not in cache:
                name = f'enemy_art_{len(cache)}'; cache[raw] = name
                arrays.append(c_array(name, list(compress(name, raw, build))))
            entries.append(f'    {{ {cache[raw]}, {x}, {y}, {ink.shape[0]//8}, {ink.shape[1]//8} }}')
        maxima[group] = maximum
        definitions.append(f'const PackedPose {group}_poses[{group.upper()}_COUNT] = {{\n' + ',\n'.join(entries) + '\n};')
    (build / 'enemy_graphics.h').write_text('#ifndef HP_ENEMY_GRAPHICS_H\n#define HP_ENEMY_GRAPHICS_H\n#include "player_graphics.h"\n#include "enemy_ids.h"\n' +
        '\n'.join(f'#define {g.upper()}_PIXEL_BYTES {n}\nextern const PackedPose {g}_poses[{g.upper()}_COUNT];' for g,n in maxima.items()) + '\n#endif\n')
    (build / 'enemy_graphics.c').write_text('#include "enemy_graphics.h"\n' + '\n'.join(arrays + definitions))
    print(f'Enemies: {len(cache)} compressed artworks, buffers {maxima}')
