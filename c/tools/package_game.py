"""Load backdrop cells directly from tape, followed by the executable image."""
from pathlib import Path
import subprocess
from check_graphics import read_symbols

port = Path(__file__).resolve().parents[1]
build = port / 'build'
origin = read_symbols(build / 'hero-and-princess.map')['CRT_ORG_CODE']
background = (build / 'background_cells.raw').read_bytes()
assert len(background) == 6144 and origin >= 0x7a10
image = build / 'tape-image.bin'
image.write_bytes(background + bytes(origin - 0x6000 - len(background)) + (build / 'hero-and-princess').read_bytes())
subprocess.run(['z88dk-appmake', '+zx', '-b', str(image), '--org', '24576', '--clearaddr', '24575',
                '--usraddr', str(origin), '--screen', str(port / 'assets/screens/loading.scr'),
                '-o', str(build / 'hero-and-princess.tap')], check=True)
