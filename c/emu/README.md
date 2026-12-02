# Browser emulator

Serve this directory over HTTP and open `index.html`. It loads `hero.tap` in the
bundled ZX84 0.8.2 emulator. The C build's beeper effects use the Spectrum ULA;
they do not require AY music support.

The bundled ULA audio mixing is patched for ROM BEEP compatibility. Previously
`getAudioEarBit()` combined the speaker and MIC bits with bitwise OR. ROM BEEP
writes 15/31: MIC stays high, so OR produced a constant 1 and lost the tone.
Vicentin's music writes 0/16 with MIC low, so that routine remained audible.

The ULA now mixes speaker plus MIC at lower gain (`beeperBit + micBit * 0.1`).
This keeps speaker-only routines unchanged and retains MIC-only audio without
allowing a constant MIC bit to mask the speaker. The mixer's `accumulate()`
accepts that level directly instead of reducing it to one bit. Tape monitoring
is unchanged. These are two focused edits in `assets/index-CRUO-Ch-.js`;
retain them when updating the emulator bundle.

The ScriptProcessor deprecation message indicates the older fallback audio
backend, not this mixing fault. AudioWorklet currently requires SharedArrayBuffer
in ZX84, so ordinary hosting can select ScriptProcessor. A mouse click may
still be needed to unlock browser audio after automatic startup.

Run the local regression check from the repository root:

```sh
node c/tests/emu_audio_test.cjs
```

It checks both games' port patterns, MIC-only output, the actual mixer and
ScriptProcessor fallback. If the native sound fixture is built, it also replays
real ULA writes from the game's beeper using this emulator's 48K ROM.

If sound remains muted, open ZX84 without `&kiosk` to check its Volume, Beep/AY
mixer, and speed settings, and check the browser tab's mute setting. Audio is
generated at normal emulation speed.
