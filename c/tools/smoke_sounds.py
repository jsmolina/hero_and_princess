#!/usr/bin/env python3
"""Run the real ROM-beeper driver; inspect port edges, elapsed cycles, and video RAM."""

import json
from pathlib import Path
import re
import shutil
import subprocess

from check_graphics import read_symbols

PORT = Path(__file__).resolve().parents[1]
BUILD = PORT / "build"
CLOCK = 3500000


def main():
    z88dk_root = Path(shutil.which("zcc")).resolve().parents[1]
    rom = z88dk_root / "src/z80asm/t/data/zx48.rom"
    if not rom.is_file():
        raise FileNotFoundError(f"Audio smoke test needs the local z88dk Spectrum test ROM: {rom}")
    symbols = read_symbols(BUILD / "sound-smoke.map")
    binary = (BUILD / "sound-smoke.bin").read_bytes()
    screen = (PORT / "assets/screens/all-segments.scr").read_bytes()
    report = json.loads((PORT / "assets/beeper-report.json").read_text())
    for sound_id, sound in enumerate(report["sounds"], start=1):
        for irq in (0, 1):
            memory = bytearray(65536)
            memory[:16384] = rom.read_bytes()
            memory[0x4000:0x5b00] = screen
            memory[0x5b00:0x5b02] = bytes((sound_id, irq))
            memory[0x5c48] = 7 << 3  # White border; audio must preserve it.
            memory[0x8000:0x8000 + len(binary)] = binary
            image = BUILD / "sound-memory.bin"
            dump = BUILD / "sound-result.bin"
            image.write_bytes(memory)
            result = subprocess.run([
                "z88dk-ticks", "-mz80", "-pc", "8000", "-start", f"{symbols['_sound_begin']:x}",
                "-end", f"{symbols['_sound_done']:x}", "-counter", "20000000", "-iochar", "254",
                "-output", str(dump), str(image),
            ], capture_output=True, timeout=30, check=True)
            match = re.search(rb"([0-9]+)\s*$", result.stdout)
            assert match, result.stdout[-100:]
            cycles = int(match.group(1))
            writes = result.stdout[:match.start()].strip(b"\r\n")
            assert writes and set(writes) <= {15, 31}, f"{sound['name']}: border or MIC bits changed"
            high = sum(bool(value & 16) for value in writes)
            expected_high = sum(step["count"] for step in sound["steps"] if step["hz"]) * sound["repeat"]
            assert high == expected_high, (sound["name"], high, expected_high)
            assert not writes[-1] & 16, "Speaker must finish low"
            actual_seconds = cycles / CLOCK
            assert abs(actual_seconds - sound["actual_seconds"]) < .012, (sound["name"], actual_seconds, sound["actual_seconds"])
            ram = dump.read_bytes()
            assert ram[0x4000:0x5b00] == screen, "Sound modified the screen"
            assert bool(ram[0x1001a]) == bool(irq), "Interrupt enable state was not restored"
        print(f"Z80 {sound['name']}: {sound['pulses']} pulses, {actual_seconds:.3f}s; border, screen, and interrupt state preserved")


if __name__ == "__main__":
    main()
