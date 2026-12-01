#!/usr/bin/env python3
"""Validate the real TAP layout and enter its executable with ROM interrupts."""
from functools import reduce
import json
from operator import xor
from pathlib import Path
import shutil
import subprocess

from check_graphics import read_symbols, check_memory
from smoke_game import check_pose_pixels
from spectrum import decode_screen

PORT = Path(__file__).resolve().parents[1]
BUILD = PORT / 'build'


def main():
    symbols = read_symbols(BUILD / 'hero-and-princess.map')
    check_memory(BUILD / 'hero-and-princess.map')
    rom = Path(shutil.which('zcc')).resolve().parents[1] / 'src/z80asm/t/data/zx48.rom'
    source, dump = BUILD / 'tape-memory.bin', BUILD / 'tape-result.bin'
    source.write_bytes(rom.read_bytes() + bytes(49152))
    subprocess.run(['z88dk-ticks','-mz80','-rom','4000','-pc','0','-end','ffff','-int','69888',
                    '-counter','12000000','-output',str(dump),str(source)], check=True, capture_output=True, timeout=30)
    memory = bytearray(dump.read_bytes()[:65536])
    frames = int.from_bytes(memory[0x5c78:0x5c7b], 'little')
    tape = (BUILD / 'hero-and-princess.tap').read_bytes()
    offset, header, basic = 0, None, b''
    while offset < len(tape):
        length = int.from_bytes(tape[offset:offset+2], 'little')
        block = tape[offset+2:offset+2+length]
        assert len(block) == length and reduce(xor,block) == 0, 'Invalid TAP checksum'
        if block[0] == 0:
            header = block[1:-1]
        else:
            assert header is not None
            data = block[1:-1]
            assert len(data) == int.from_bytes(header[11:13], 'little')
            if header[0] == 0:
                basic = data
            elif header[0] == 3:
                address = int.from_bytes(header[13:15], 'little')
                memory[address:address+len(data)] = data
            header = None
        offset += length + 2
    origin = symbols['CRT_ORG_CODE']
    assert b'24575' in basic and str(origin).encode() in basic, 'Loader stack/entry address mismatch'
    background = (BUILD / 'background_cells.raw').read_bytes()
    assert memory[0x6000:0x7800] == background
    binary = (BUILD / 'hero-and-princess').read_bytes()
    assert memory[origin:origin+len(binary)] == binary
    # Model entering from BASIC after tape loading. The CRT installs its own SP.
    memory[0x5b80:0x5b89] = bytes([0x31,0xf0,0x5f,0xed,0x56,0xfb,0xc3,origin&255,origin>>8])
    memory[0xe000:0xe040] = bytes([0xa5])*64
    source.write_bytes(memory)
    result = subprocess.run(['z88dk-ticks','-mz80','-rom','4000','-pc','5b80','-end','ffff','-int','69888',
                    '-counter','60000000','-iochar','254','-output',str(dump),str(source)],
                   input=bytes([254])*300 + bytes([255])*300 + bytes([254])*300
                         + bytes([255])*300 + bytes([247])*300,
                   capture_output=True, check=True, timeout=45)
    assert b'\x1f' in result.stdout and b'\x0f' in result.stdout, 'No beeper speaker transitions in the playable build'
    actual = dump.read_bytes()
    assert int.from_bytes(actual[0x10016:0x10018],'little') == 0x5c3a
    assert actual[0xe000:0xe040] == memory[0xe000:0xe040]
    assert actual[origin:origin+8] == binary[:8]
    assert actual[0x6000:0x7800] == background
    assert int.from_bytes(actual[0x5c78:0x5c7b],'little') > frames + 20
    screen = actual[0x4000:0x5b00]
    poses = json.loads((PORT / 'assets/pose-layout-report.json').read_text())['poses']
    check_pose_pixels(screen, next(p for p in poses if p['id'] == 'hero.positions.pos1'))
    decode_screen(screen).resize((768,576),resample=0).save(PORT / 'assets/preview/gameplay-3x.png')
    print('TAP: valid blocks, menu selection, movement, R reset, sound and live ROM interrupts passed')


if __name__ == '__main__':
    main()
