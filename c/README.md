# Hero and Princess: Spectrum C port

The game is playable: the original 34-state hero FSM, fixed poses,
automatic movement, key/sword inventory, sword poses, platform support, falling,
three lives, death flashing, four-lock rescue, and retry/menu controls.

The bird cycles through five poses. The monkey patrols, throws at most two
balls, and switches to fighting on the upper floor. Balls follow the original
floor-dependent routes and fixed collision positions. Nine sword hits push the
monkey to the next stage; defeating the right stage opens an eight-second
window before recovery. Left punches cost a life; middle/right punches knock
the player left. Enemies pause on player death and reset on retry/rescue.

The source's third right-stage fight choice was unreachable. This port makes
that punch reachable: idle has 60% probability, with the remaining 40% shared
between the available actions. Other weighted patrol choices are exported
directly from `Enemies.js`.

## Build and controls

Requirements: z88dk/SDCC, the JSP checkout used by `lrunner`, Node.js, ffmpeg,
and Python packages from `requirements.txt`. From this directory:

```sh
make PYTHON=/usr/local/bin/python3 JSP_ROOT=../../jsp
```

Load `build/hero-and-princess.tap`. Its loading artwork appears during tape
loading, followed by the control menu:

1. **Keyboard:** O/P left/right, Q/A up/down, Space action.
2. **Kempston:** joystick directions and fire.
3. **Sinclair:** Sinclair 1, keys 6/7 left/right, 8/9 down/up, 0 fire.

The keyboard mapping matches the existing Misifu game. Release controls after
selection before moving. The menu shows **v0.3** and the three control choices.
**R** displays all 104 sprite positions for two seconds, then starts a fresh
game with the selected controls. Before selecting controls, it returns to the
menu instead. **M** returns to the menu. After the last life, **GAME OVER**
appears for two seconds, then the menu returns automatically. Held controls
must be released before starting or moving again.
Three small hearts beside `GAME A` show remaining lives from the start.
The rightmost heart disappears on each death; a fresh game restores all three.

Action means jump or sword swing according to the current state. Held controls
repeat every 100 ms, with priority right, left, up, down, action.
Entering a ball's occupied position immediately costs a life and starts the
normal death flash and beeper effect. This applies to either direction,
held-key repeats, and automatic landings. Jump over the ball or move away safely.
Automatic transitions retain the source's 800 ms threshold checked on a 250 ms fast tick.
Opening a lock takes ten fast ticks; death flashes for fourteen. The first
three locks require the return journey for another key. The fourth rescue
starts a new four-lock cycle, retaining lives, as in the JavaScript version.

## Source responsibilities

| File | Responsibility |
| --- | --- |
| `src/main.c` | Run read-input → update → draw and schedule sound output. |
| `src/controls.h`, `sound.h` | Define logical device-independent inputs and sound requests. |
| `src/game.c`, `game.h` | Own menu selection, the hero, locks, platform timing, and game lifecycle. |
| `src/hero.c`, `hero.h` | Interpret tagged FSM transitions, timers, inventory, sword actions, and lives. |
| `src/enemies.c`, `enemies.h` | Advance patrol/fighting FSMs, bird/ball routes, hazards, punches, and recovery. |
| `build/hero_nodes.c`, `hero_ids.h` | Generated immutable FSM data, preserving all distinct source states. |
| `build/enemy_nodes.c`, `enemy_ids.h` | Generated enemy transitions, weighted choices, and collision states. |
| `platform/input_zx.c` | Normalize keyboard, Kempston, and Sinclair input; detect menu/reset edges. |
| `platform/spectrum.c` | Frame clock, menu text, scene setup, and draw coordination. |
| `platform/spectrum_guard.asm` | Save IY and interrupt state; protect JSP drawing from ROM interrupts. |
| `platform/player_draw.c` | Decode and draw the current hero/item poses; restore old footprints through JSP. |
| `platform/enemy_draw.c` | Draw five independent actors: bird, monkey, arm, and two balls. |
| `platform/reset_draw.c`, `reset_stamp.asm` | Draw all 104 positions using existing sprite data and a shared decode buffer. |
| `platform/scene.c` | Draw menus directly from ROM glyphs without a duplicate font table. |
| `platform/statics.c` | Draw independent pickups, support, alternating platform poses, and the upper ledge. |
| `platform/world_draw.c` | Draw princess, locks in their original removal order, life indicators, and GAME A. |
| `platform/beeper.c`, `beeper.asm` | Sequence beeper patterns and emit individual ROM-beeper notes. |
| `tools/collect_poses.mjs` | Record the real Phaser object creation data and action tables without Phaser. |
| `tools/export_player.py` | Validate/export the FSM, share duplicate artwork, and compress player frames independently. |
| `tools/export_enemies.py` | Export enemy FSMs, collision data, shared artwork, and pose tables. |
| `tools/package_game.py` | Package the backdrop and executable in a TAP with a safe BASIC stack. |
| `tools/editable_graphics.py` | Read editable native PNGs, masks, and loading-screen colours. |
| `tools/convert_graphics.py` | Convert PNG sources into Spectrum screens, packed sprites, and generated C. |
| `tools/convert_statics.py` | Pack statics and retain the one-time Phaser rasterizer for importing artwork. |
| `tools/reset_view.py` | Produce the all-segments diagnostic, group views, and position report. |

Rules contain no drawing, clock reads, keyboard polling, or JSP types. Drawing
reads the game state without changing it. Positions and collisions remain
discrete state IDs; this port adds no continuous physics.

## Artwork and memory

Edit the native PNGs in [`assets/editable/`](assets/editable/README.md) with
Aseprite. That directory contains the bare background, loading screen, upper
ledge, and 70 unique black/white/transparent sprite frames shared by 104 poses.
Keep the canvas sizes and use solid black, solid white, or full transparency.
`make graphics` regenerates previews and native graphics; `make` also builds
the TAP. PNG edits are detected automatically and are never overwritten by the
converter. The editable directory's README explains masks and shared frames.

The playfield is 256×192, with two wall regions of 256×90 and 256×102. Background
assets contain only brickwork and halftone shading; game objects are separate
masked sprites. The upper ledge is a two-pixel solid line at y=89.

The initial conversion mapped the original 600×680 playfield to 256×192:
`x = source_x * 256/600` and `y = source_y * 192/680`, including source sprite
scale and its center anchor. The editable PNGs retain that final scale and
`assets/editable/sprites.json` retains their coordinates. This preserves the
relationships between feet, platforms, hands, carried items, and locks.
The earlier per-object offsets are removed. `assets/source/hero-eyes.json`
records both original eye locations in every frame. The initial import preserved
two separate black eye pixels with white paper around them at native resolution.
White masks keep faces readable over the dots. The friend's platform swaps
between resting and extended poses, restoring the resting pose on departure.
The imported masks seal one- and two-pixel leaks and fill enclosed transparent
regions with opaque white paper. Normal builds validate the hand-edited masks
without changing their pixels. Paint interiors white and keep the silhouette
closed when editing.
`GAME A` uses native 3×5 lettering: 23×5 pixels for the text, 25×7 with padding,
positioned at (3,3), clear of the life indicators.
The snake is 25% taller, anchored at its original feet. The monkey is 10%
narrower and 25% taller, with its arms transformed around the same foot anchors.
Eye and mouth landmarks preserve its face at native resolution. The raised
anger gesture retains its original height so it stays inside the top edge.
Princess artwork uses nearly equal horizontal/vertical source scales, avoiding
the flattened head and dress. Her held pose stays below the top edge and her
free pose keeps its foot anchor. Carried swords use grip anchors while restoring
their blade proportions; the pickup stays below the upper ledge. These changes
are saved directly in the editable PNGs. World artwork shares transparent
guard padding to leave room for the larger shapes in 48K RAM.

The original backgrounds and loading illustration came from the saved imagegen
masters and prompts in `assets/source/`. The Phaser sprite sheets supplied the
initial sprite conversion. Builds now read the editable PNGs at native size;
they do not rescale or re-dither them. No image service is used by the build.

Native layout:

- Background cells: `0x6000–0x77ff`, loaded directly from tape.
- Hero pose buffer: `0x7800–0x799f`; carried-item buffer: `0x79a0–0x7a0f`.
- Playable program: starts at `0x7a10`; build enforces program/data end ≤ `0xe000`.
- Stack: `0xe800`, leaving at least 2 KiB below it.
- JSP fixed tables: `0xe840–0xffff`; registry capacity is 29 sprites.

The build links JSP as a library so unused modules do not consume program RAM.
The game TAP loads the backdrop and code together from `0x6000`, with BASIC's
stack below it, then enters the executable at `0x7a10`. This removes the runtime
compressed copy of the backdrop. Menus address ROM glyphs directly, saving a
512-byte table. The preview retains its self-contained compressed screens.
SDCC reserves IY throughout the C code because the Spectrum ROM interrupt
handler expects it to address system variables at `0x5c3a`. JSP assembly uses
IY temporarily, so the drawing boundary disables interrupts, saves/restores IY,
and restores the caller's interrupt state after drawing. This applies to both
the playable build and the graphics diagnostic.

The player uses 37 shared, individually compressed artworks for 34 body states
and 13 item poses, decoded only when a pose changes. Unchanged statics/world
sprites are not marked dirty on each player step. Enemies share 16 compressed
artworks across 35 poses, with independent decode buffers for all five actors.
The reset display reuses those artworks and the parked player's decode buffer.
It clears all sprite masks first, then combines their black pixels so that
overlapping poses stay visible. It needs no additional full-screen asset in RAM.

## Beeper sounds

The four OGG recordings are references for pitch and rhythm. The game contains
tone/rest/repeat patterns, not PCM samples. Patterns plus scheduling metadata
occupy 150 bytes. Pitches are 1024, 2048, and 4096 Hz; periods are quantized for
the 3.5 MHz ROM beeper. The source waveform's piezo resonance and recording
noise are not copied.

Gameplay sequences one note at a time, leaving rests available for input and
animation. Individual 31–50 ms notes still occupy the CPU, as a Spectrum beeper
does; their duration is credited to the game clock. Low-priority input clicks
do not interrupt pickup/death patterns. The preview's audition function still
plays a whole effect synchronously for exact timing checks.

`assets/source/beeper-patterns.json` contains the notes. `assets/beeper-report.json`
contains source pulse measurements and quantized timing. `assets/audio/*.wav`
are host-only auditions, generated from the patterns and excluded from the TAP.

## Graphics diagnostic

The earlier all-segments viewer also remains available as a separate build:

```sh
make preview PYTHON=/usr/local/bin/python3
```

Load `build/hero-and-princess-preview.tap`. It starts with all 104 named poses
visible indefinitely; **R** returns to that view. **Space** cycles reset → loading
→ bare background → statics. **1–4** audition click, key, sword, and death.
The diagnostic starts at `0x7800`, since it does not use the player buffers.

Useful artifacts:

- `assets/preview/menu-3x.png`, `playing-3x.png`: native Z80 captures.
- `assets/preview/gameplay-3x.png`: the packaged executable running with real ROM interrupts.
- `assets/preview/player-route.png`, `platform-poses.png`: native landing, pickup,
  lock, and alternating-platform reviews.
- `assets/preview/all-segments-3x.png`: all named poses on simultaneously.
- `assets/preview/hero-poses.png`, `position-groups.png`: detailed pose reviews.
- `assets/pose-inventory.json`, `pose-layout-report.json`: source IDs and ink bounds.
- `assets/player-fsm.json`, `enemy-fsm.json`: exported movement/action graphs.
- `assets/screens/*.scr`: real 6,912-byte Spectrum screens and reference scenes.

## Verification

```sh
make test input-smoke game-smoke PYTHON=/usr/local/bin/python3
make graphics-test PYTHON=/usr/local/bin/python3
make route-smoke PYTHON=/usr/local/bin/python3
make preview smoke sound-smoke PYTHON=/usr/local/bin/python3
python3 tools/smoke_tape.py
python3 tools/check_sprite_masks.py
```

- Host FSM tests cover movement, input priority/repeat, automatic transitions,
  cancellation, inventory, sword/guard hooks, lock cycles, lives, timed reset,
  automatic game-over return, and menu release gates.
- Editable-artwork checks change one pixel in an isolated copy, run the real
  converter, and verify the corresponding native bit changes while source PNGs
  remain untouched. They also check mask colours, loading pixels, and Make dependencies.
- Enemy tests cover immediate collision deaths for both ball slots, held-key
  repeats, automatic landings, safe jumps and retreat, ball branches and throw slots, punch windup,
  knockback, nine-hit stages, the recovery window, and game lifecycle integration.
- Native input tests inject actual keyboard/joystick port bytes: all menu choices,
  OPQA/Space, Kempston, Sinclair, simultaneous inputs, and held-key edges.
- The route regression boots the real ROM and exercises frame timing,
  three full climbs, and 24 upper-route loops with jumps,
  sword swings, lock opening, and restarts. It checks IY and interrupt state,
  ROM frame-clock progress, pose-buffer boundaries, and stack canaries with interrupts
  disabled and with 48K/128K frame periods. Its larger harness starts directly
  after the pose buffers at `0x7a10`, retaining the same stack/memory limits.
  AI is frozen and fight health reduced in this rendering/interrupt fixture;
  full nine-hit combat is checked separately on the host and native Z80.
- Native game rendering compares every byte of the initial scene, all 34 body
  states from the editable PNGs, all 13 sword poses, all 35 enemy poses, two
  simultaneous balls, remaining-life counts from three to zero, support
  swaps/restoration, both platform phases, the all-segments reset display,
  return from reset, game-over/menu screens, and a
  complete nine-hit fight with the PNG-based reference. Optional
  `python3 tools/smoke_game.py --check-phaser-art` also checks the original eye
  landmarks and an independent projection against the Phaser sheets. Use it
  when checking the original conversion rather than intentionally redrawn art.
- Graphics diagnostics verify all 104 ink bounds fit and compare complete video
  RAM after view changes, including sprite removal/background restoration.
- Mask checks cover all 104 target poses, including the actual JSP mask/ink
  encoding. They reject enclosed transparent holes and narrow leaks, exercise
  open limb gaps separately, and generate `assets/preview/sprite-mask-review.png`
  on a contrasting checkerboard for inspection.
- Native sound tests verify port-254 pulse counts and timing, unchanged screen
  and border, final speaker-low state, and restored interrupt enable state.
- The TAP check validates checksums, load/entry addresses, the BASIC stack, and
  the backdrop, then runs the actual executable through menu selection and
  movement, beeper output, and R reset with real ROM interrupts and memory guards.

Native checks use `z88dk-ticks`; game/audio checks use the Spectrum test ROM in
the local z88dk source installation. Physical joystick hardware and display/
contention timing still benefit from testing on a real machine or full emulator.
