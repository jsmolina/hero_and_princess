PYTHON ?= python3
ZCC ?= zcc
CC ?= cc
JSP_ROOT ?= ../../jsp
BUILD := build
GAME_ORIGIN := 31248
JSP_C := $(filter-out $(JSP_ROOT)/lib/jsp_tiles.c $(JSP_ROOT)/lib/jsp_print.c,$(wildcard $(JSP_ROOT)/lib/*.c))
JSP_ASM := $(wildcard $(JSP_ROOT)/lib/*.asm) $(wildcard $(JSP_ROOT)/lib/zx/*.asm)
JSP_OBJ := $(patsubst $(JSP_ROOT)/lib/%.c,$(BUILD)/jsp/%.o,$(JSP_C)) \
	$(patsubst $(JSP_ROOT)/lib/%.asm,$(BUILD)/jsp/%.o,$(JSP_ASM))
CFLAGS := +zx -compiler=sdcc -vn -SO3 --opt-code-size --max-allocs-per-node200000 -Cs--reserve-regs-iy \
	-Isrc -Iplatform -I$(JSP_ROOT)/include -I$(BUILD) -DJSP_SPRITE_REGISTRY_SIZE=29
EDITABLE := $(shell find assets/editable -type f \( -name '*.png' -o -name '*.json' \))
MASTERS := $(EDITABLE) assets/source/statics.json assets/source/upper-platform.json assets/source/pose-layout.json assets/source/hero-eyes.json \
	../public/assets/spritesheet_others.png ../public/assets/spritesheet.png \
	$(wildcard ../src/scenes/objects/*.js) ../src/scenes/constants.js
TOOLS := tools/convert_graphics.py tools/editable_graphics.py tools/spectrum.py tools/convert_statics.py tools/tiny_font.py \
	tools/reset_view.py tools/collect_poses.mjs tools/export_player.py tools/export_enemies.py
GENERATED := $(BUILD)/graphics.c $(BUILD)/game_graphics.c $(BUILD)/statics_graphics.c \
	$(BUILD)/player_graphics.c $(BUILD)/world_graphics.c $(BUILD)/hero_nodes.c $(BUILD)/enemy_nodes.c $(BUILD)/enemy_graphics.c
GENERATED_HEADERS := $(BUILD)/graphics.h $(BUILD)/statics_graphics.h \
	$(BUILD)/player_graphics.h $(BUILD)/world_graphics.h $(BUILD)/hero_ids.h $(BUILD)/enemy_ids.h $(BUILD)/enemy_graphics.h
HEADERS := $(wildcard src/*.h platform/*.h) $(GENERATED_HEADERS) $(BUILD)/beeper_patterns.h
COMMON := platform/statics.c platform/unpack.asm platform/beeper.c platform/beeper.asm platform/spectrum_guard.asm platform/scene.c
CORE := src/game.c src/hero.c src/enemies.c $(BUILD)/hero_nodes.c $(BUILD)/enemy_nodes.c
GAME_PLATFORM := platform/spectrum.c platform/input_zx.c platform/player_draw.c platform/world_draw.c platform/enemy_draw.c platform/reset_draw.c platform/reset_stamp.asm $(COMMON)
GAME_GRAPHICS := $(BUILD)/game_graphics.c $(BUILD)/statics_graphics.c \
	$(BUILD)/player_graphics.c $(BUILD)/world_graphics.c $(BUILD)/enemy_graphics.c $(BUILD)/beeper_patterns.c
RENDER_PLATFORM := $(filter-out platform/input_zx.c platform/beeper.c platform/beeper.asm,$(GAME_PLATFORM))
RENDER_GRAPHICS := $(filter-out $(BUILD)/beeper_patterns.c,$(GAME_GRAPHICS))
PREVIEW_PLATFORM := platform/spectrum_preview.c $(COMMON)
PREVIEW_GRAPHICS := $(BUILD)/graphics.c $(BUILD)/statics_graphics.c $(BUILD)/beeper_patterns.c
SOUND_INPUTS := assets/source/beeper-patterns.json $(wildcard ../public/assets/sounds/*.ogg)

.PHONY: all preview assets graphics graphics-test check test smoke sound-smoke game-smoke input-smoke route-smoke clean
all: $(BUILD)/hero-and-princess.tap
preview: $(BUILD)/hero-and-princess-preview.tap
assets: $(BUILD)/graphics.stamp $(BUILD)/sounds.stamp
graphics: $(BUILD)/graphics.stamp
graphics-test:
	$(PYTHON) tests/editable_graphics_test.py

$(BUILD)/graphics.stamp: $(TOOLS) $(MASTERS)
	mkdir -p $(BUILD)
	$(PYTHON) tools/convert_graphics.py --build-dir $(BUILD)
	touch $@

$(GENERATED) $(GENERATED_HEADERS): $(BUILD)/graphics.stamp
	@test -f $@

$(BUILD)/sounds.stamp: tools/convert_sounds.py $(SOUND_INPUTS)
	mkdir -p $(BUILD)
	$(PYTHON) tools/convert_sounds.py --build-dir $(BUILD) --analyze
	touch $@

$(BUILD)/beeper_patterns.c $(BUILD)/beeper_patterns.h: $(BUILD)/sounds.stamp
	@test -f $@

$(BUILD)/jsp/%.o: $(JSP_ROOT)/lib/%.c Makefile
	mkdir -p $(dir $@)
	$(ZCC) $(CFLAGS) -c $< -o $@

$(BUILD)/jsp/%.o: $(JSP_ROOT)/lib/%.asm Makefile
	mkdir -p $(dir $@)
	$(ZCC) $(CFLAGS) -c $< -o $@

$(BUILD)/jsp.lib: $(JSP_OBJ)
	z88dk-z80asm -x$@ $(JSP_OBJ)

$(BUILD)/hero-and-princess.tap: src/main.c $(CORE) $(HEADERS) $(GAME_PLATFORM) $(GAME_GRAPHICS) $(BUILD)/jsp.lib tools/package_game.py
	$(ZCC) $(CFLAGS) -pragma-define:CRT_ORG_CODE=$(GAME_ORIGIN) -DHP_GAME_BUILD -m -lndos src/main.c $(CORE) $(GAME_PLATFORM) \
		$(GAME_GRAPHICS) -L$(BUILD) -ljsp -o $(BUILD)/hero-and-princess
	$(PYTHON) tools/package_game.py
	$(PYTHON) tools/check_graphics.py --map $(BUILD)/hero-and-princess.map

$(BUILD)/hero-and-princess-preview.tap: src/preview_main.c src/preview.c $(HEADERS) $(PREVIEW_PLATFORM) $(PREVIEW_GRAPHICS) $(JSP_OBJ)
	$(ZCC) $(CFLAGS) -pragma-define:CRT_ORG_CODE=30720 -m -lndos \
		src/preview_main.c src/preview.c $(PREVIEW_PLATFORM) $(PREVIEW_GRAPHICS) $(JSP_OBJ) \
		-o $(BUILD)/hero-and-princess-preview -create-app -Cz--screen=assets/screens/loading.scr
	$(PYTHON) tools/check_graphics.py --map $(BUILD)/hero-and-princess-preview.map

check: assets
	$(PYTHON) tools/check_graphics.py

$(BUILD)/hero-test: tests/hero_test.c $(CORE) src/hero.h src/game.h src/controls.h $(BUILD)/hero_ids.h
	$(CC) -std=c99 -Wall -Wextra -Werror -Isrc -I$(BUILD) $(CORE) tests/hero_test.c -o $@

$(BUILD)/enemy-test: tests/enemy_test.c $(CORE) src/enemies.h $(BUILD)/enemy_ids.h
	$(CC) -std=c99 -Wall -Wextra -Werror -Isrc -I$(BUILD) $(CORE) tests/enemy_test.c -o $@

test: $(BUILD)/hero-test $(BUILD)/enemy-test
	$(BUILD)/hero-test
	$(BUILD)/enemy-test

$(BUILD)/render-smoke.bin: tests/render_smoke.c tests/capture.asm $(HEADERS) $(PREVIEW_PLATFORM) $(PREVIEW_GRAPHICS) $(JSP_OBJ)
	$(ZCC) $(CFLAGS) -pragma-define:CRT_ORG_CODE=30720 -m -lndos tests/render_smoke.c tests/capture.asm \
		$(PREVIEW_PLATFORM) $(PREVIEW_GRAPHICS) $(JSP_OBJ) -o $@

smoke: $(BUILD)/render-smoke.bin
	$(PYTHON) tools/smoke_render.py

$(BUILD)/sound-smoke.bin: tests/sound_smoke.c tests/sound_capture.asm $(HEADERS) platform/beeper.c platform/beeper.asm $(BUILD)/beeper_patterns.c
	$(ZCC) $(CFLAGS) -m -lndos tests/sound_smoke.c tests/sound_capture.asm \
		platform/beeper.c platform/beeper.asm $(BUILD)/beeper_patterns.c -o $@

sound-smoke: $(BUILD)/sound-smoke.bin
	$(PYTHON) tools/smoke_sounds.py

$(BUILD)/game-smoke.bin: tests/game_smoke.c tests/game_capture.asm $(CORE) $(HEADERS) $(GAME_PLATFORM) $(GAME_GRAPHICS) $(BUILD)/jsp.lib
	$(ZCC) $(CFLAGS) -pragma-define:CRT_ORG_CODE=31248 -DHP_GAME_BUILD -m -lndos tests/game_smoke.c tests/game_capture.asm $(CORE) \
		$(RENDER_PLATFORM) $(RENDER_GRAPHICS) -L$(BUILD) -ljsp -o $@

game-smoke: $(BUILD)/game-smoke.bin
	$(PYTHON) tools/smoke_game.py

$(BUILD)/input-smoke.bin: tests/input_smoke.c tests/input_capture.asm platform/input_zx.c $(HEADERS)
	$(ZCC) $(CFLAGS) -m -lndos tests/input_smoke.c tests/input_capture.asm platform/input_zx.c -o $@

input-smoke: $(BUILD)/input-smoke.bin
	$(PYTHON) tools/smoke_input.py

$(BUILD)/route-smoke.bin: tests/route_smoke.c tests/route_probe.asm $(CORE) $(HEADERS) $(GAME_PLATFORM) $(GAME_GRAPHICS) $(BUILD)/jsp.lib
	$(ZCC) $(CFLAGS) -pragma-define:CRT_ORG_CODE=31248 -DHP_GAME_BUILD -m -lndos tests/route_smoke.c tests/route_probe.asm $(CORE) \
		$(RENDER_PLATFORM) $(RENDER_GRAPHICS) -L$(BUILD) -ljsp -o $@

route-smoke: $(BUILD)/route-smoke.bin
	$(PYTHON) tools/smoke_route.py

clean:
	$(RM) -r $(BUILD)
