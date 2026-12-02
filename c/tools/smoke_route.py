#!/usr/bin/env python3
"""Exercise real movement, sprite changes, LCD resets, and ROM interrupts."""
from pathlib import Path
import shutil
import subprocess

from check_graphics import read_symbols, check_memory

PORT = Path(__file__).resolve().parents[1]
BUILD = PORT / "build"


def run(source, dump, *args):
    subprocess.run(["z88dk-ticks", "-mz80", "-rom", "4000", *args,
                    "-output", str(dump), str(source)], capture_output=True, check=True, timeout=60)
    return dump.read_bytes()


def main():
    rom = Path(shutil.which("zcc")).resolve().parents[1] / "src/z80asm/t/data/zx48.rom"
    source, dump = BUILD / "route-memory.bin", BUILD / "route-result.bin"
    source.write_bytes(rom.read_bytes() + bytes(49152))
    # Boot the ROM to obtain real keyboard/system variables, as tape loading does.
    boot = run(source, dump, "-pc", "0", "-end", "ffff", "-int", "69888", "-counter", "12000000")
    symbols = read_symbols(BUILD / "route-smoke.map")
    check_memory(BUILD / "route-smoke.map")
    binary = (BUILD / "route-smoke.bin").read_bytes()
    origin = symbols["CRT_ORG_CODE"]
    for irq, period in ((0, 69888), (1, 69888), (1, 70908)):
        memory = bytearray(boot[:65536])
        memory[0x6000:0x7800] = (BUILD / 'background_cells.raw').read_bytes()
        memory[origin:origin + len(binary)] = binary
        memory[0x5b00] = irq
        memory[0x7a10:origin] = bytes([0xa5]) * (origin - 0x7a10)
        memory[0xe000:0xe040] = bytes([0xa5]) * 64
        frames = int.from_bytes(memory[0x5c78:0x5c7b], "little")
        source.write_bytes(memory)
        actual = run(source, dump, "-pc", f"{origin:x}", "-end", f"{symbols['_route_done']:x}",
                     "-int", str(period), "-counter", "800000000")
        pc = int.from_bytes(actual[0x10006:0x10008], "little")
        status, state, lives, locks = actual[0x5b10:0x5b14]
        iy = int.from_bytes(actual[0x5b14:0x5b16], "little")
        draws = int.from_bytes(actual[0x5b16:0x5b18], "little")
        assert pc == symbols["_route_done"], ("Route did not finish", irq, period, hex(pc))
        assert status == 0, ("Route failure", status, "IY", hex(iy), "state", state, "draws", draws)
        assert lives == 3 and locks == 3 and draws > 500, (lives, locks, draws)
        # The harness starts directly after the pose buffers. Its immutable
        # startup instructions also detect overruns when there is no gap.
        assert actual[origin:origin + 8] == binary[:8], "Pose buffer overflow into startup code"
        assert actual[0x7a10:origin] == memory[0x7a10:origin], "Pose buffer overflow"
        assert actual[0xe000:0xe040] == memory[0xe000:0xe040], "Stack overflow"
        elapsed_frames = (int.from_bytes(actual[0x5c78:0x5c7b], "little") - frames) % (1 << 24)
        if irq:
            assert elapsed_frames > 1000, elapsed_frames
        else:
            assert elapsed_frames == 0, elapsed_frames
        print(f"Z80 route: IRQ={irq}, period={period}, {draws} draws, {elapsed_frames} ROM frames; 3 climbs and 24 upper loops passed")


if __name__ == "__main__":
    main()
