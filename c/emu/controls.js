// Touch controls and screen size for zx84, ported from emu/index.html.
// zx84 reads e.code from keydown/keyup on document, so fake presses are sent there.

// take keyboard focus inside the itch.io frame, so keys work without clicking the game first
window.focus();

// PC (mouse) 200%; phone or tablet held sideways 150% (room left for the controls); upright 100%
document.body.style.setProperty('--zoom',
    !matchMedia('(pointer: coarse)').matches ? 2 : matchMedia('(orientation: landscape)').matches ? 1.5 : 1);

document.body.insertAdjacentHTML('beforeend', `
    <div id="dpad">
        <button data-code="KeyQ" style="grid-area: q">Q</button>
        <button data-code="KeyO" style="grid-area: o">O</button>
        <button data-code="KeyP" style="grid-area: p">P</button>
        <button data-code="KeyA" style="grid-area: a">A</button>
    </div>
    <button id="fire" data-code="Space">SPACE</button>
    <div id="keysl" class="keys">
        <button data-code="Digit1">1</button><button data-code="Digit2">2</button><button data-code="Digit3">3</button>
    </div>
    <div id="keysr" class="keys">
        <button data-code="KeyM">MENU</button>
    </div>`);

function key(type, code) {
    const k = code === 'Space' ? ' ' : code.slice(-1).toLowerCase();
    document.dispatchEvent(new KeyboardEvent(type, {code: code, key: k, bubbles: true}));
}

// arrows are cursor keys (CAPS+5..8) on the Spectrum; the game's keyboard control is Q/A/O/P
const arrows = {ArrowLeft: 'KeyO', ArrowUp: 'KeyQ', ArrowRight: 'KeyP', ArrowDown: 'KeyA'};
for (const type of ['keydown', 'keyup']) {
    window.addEventListener(type, e => {
        if (e.isTrusted && arrows[e.code]) {
            e.stopImmediatePropagation();
            e.preventDefault();
            if (!e.repeat) key(type, arrows[e.code]);
        }
    }, true);
}

// a quick tap is held 250 ms: during music the Beepola engine reads keys only every few frames
for (const b of document.querySelectorAll('button[data-code]')) {
    const code = b.dataset.code;
    let down = 0;
    b.addEventListener('pointerdown', e => { e.preventDefault(); down = Date.now(); key('keydown', code); });
    for (const t of ['pointerup', 'pointerleave', 'pointercancel']) {
        b.addEventListener(t, () => {
            if (!down) return;
            setTimeout(() => key('keyup', code), Math.max(0, 250 - (Date.now() - down)));
            down = 0;
        });
    }
}
