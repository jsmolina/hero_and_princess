#!/usr/bin/env python3
"""Execute the linked Z80 renderer and compare video RAM to the exported .scr."""

import subprocess
from pathlib import Path

from check_graphics import read_symbols
from spectrum import decode_screen

PORT = Path(__file__).resolve().parents[1]
BUILD = PORT / "build"


def main():
    symbols = read_symbols(BUILD / "render-smoke.map")
    # This harness performs no ROM calls or keyboard polling. Load the linked
    # program at its real origin; stop at explicit markers after each draw.
    for capture, screen in (("loading", "loading"), ("background", "background"),
                            ("statics", "statics"), ("all_segments", "all-segments"),
                            ("statics_again", "statics"), ("background_again", "background"),
                            ("loading_again", "loading")):
        dump = BUILD / f"{capture}-ram.bin"
        result = subprocess.run([
            "z88dk-ticks", "-mz80", "-l", "30720", "-pc", "7800",
            "-end", f"{symbols['_capture_' + capture]:x}", "-counter", "100000000",
            "-output", str(dump), str(BUILD / "render-smoke.bin"),
        ], capture_output=True, text=True, timeout=45, check=True)
        ram = dump.read_bytes()
        actual = ram[0x4000:0x5B00]
        expected = (PORT / "assets/screens" / f"{screen}.scr").read_bytes()
        if actual != expected:
            mismatch = sum(a != b for a, b in zip(actual, expected))
            raise AssertionError(f"{capture}: {mismatch} screen bytes differ\n{result.stdout}\n{result.stderr}")
        decode_screen(actual).resize((768, 576), resample=0).save(BUILD / f"{capture}-emulated.png")
        print(f"Z80 {capture}: all 6912 video-RAM bytes match")


if __name__ == "__main__":
    main()
