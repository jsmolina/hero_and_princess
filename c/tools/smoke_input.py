#!/usr/bin/env python3
"""Feed keyboard/joystick port bytes to the real Z80 input adapter."""
from pathlib import Path
import subprocess
from check_graphics import read_symbols

PORT = Path(__file__).resolve().parents[1]
BUILD = PORT / "build"


def main():
    symbols = read_symbols(BUILD / "input-smoke.map")
    binary = (BUILD / "input-smoke.bin").read_bytes()
    cases = []
    for key, matrix in ((1, [255, 255, 254]), (2, [255, 255, 255, 253]), (3, [255, 255, 255, 255, 251])):
        cases.append((f"menu {key}", 0, 0, 254, matrix, [0, key, 0, 0]))
    for key, index, mask, logical in (("Space", 2, 1, 128), ("P", 3, 1, 8), ("O", 4, 2, 4), ("A", 5, 1, 2), ("Q", 6, 1, 1)):
        matrix = [255] * 7
        matrix[index] &= ~mask
        cases.append((key, 1, 1, 254, matrix, [logical, 0, 0, 0]))
    for raw, logical in ((1, 8), (2, 4), (4, 2), (8, 1), (16, 128), (17, 136), (0, 0)):
        cases.append((f"Kempston {raw}", 1, 2, 31, [raw], [logical, 0, 0, 0]))
    for mask, logical in ((16, 4), (8, 8), (4, 2), (2, 1), (1, 128), (9, 136)):
        cases.append((f"Sinclair {mask}", 1, 3, 254, [255, 255, 255 & ~mask], [logical, 0, 0, 0]))
    cases.append(("M edge", 1, 0, 254, [251, 255], [0, 0, 1, 0]))
    cases.append(("R edge", 1, 0, 254, [255, 247], [0, 0, 0, 1]))
    for name, mode, control, port, rows, expected in cases:
        memory = bytearray(65536)
        memory[0x8000:0x8000 + len(binary)] = binary
        memory[0x5b00:0x5b02] = bytes((mode, control))
        source, dump = BUILD / "input-memory.bin", BUILD / "input-result.bin"
        source.write_bytes(memory)
        subprocess.run(["z88dk-ticks", "-mz80", "-pc", "8000", "-end", f"{symbols['_input_capture']:x}",
                        "-counter", "1000000", "-iochar", str(port), "-output", str(dump), str(source)],
                       input=bytes(rows * 2), capture_output=True, check=True, timeout=15)
        output = dump.read_bytes()[0x5b10:0x5b18]
        assert list(output[:4]) == expected, (name, list(output), expected)
        held = expected.copy()
        held[2] = held[3] = 0
        assert list(output[4:]) == held, (name, "held edge", list(output))
    print(f"Z80 inputs: {len(cases)} menu, OPQA/Space, Kempston, Sinclair, and held-key cases passed")


if __name__ == "__main__":
    main()
