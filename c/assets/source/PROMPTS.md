# Artwork provenance

Generated using the built-in imagegen tool. These source masters are retained
for deterministic export; rerunning the build does not regenerate them.

## Loading master

Reference: `/Users/jordism/Desktop/hp.png`, copied as `hp-reference.png`.

Prompt:

> Use case: style-transfer. Asset type: source artwork for an actual ZX Spectrum 256x192 loading screen. Redraw the attached Hero and Princess handheld artwork as a very faithful 1980s ZX Spectrum loading illustration. Retain exactly these three characters, their identities and poses: crowned princess with yellow dress on left, smiling crowned prince in green with raised yellow sword at center, huge brown gorilla crouching behind them on right. Preserve friendly hand-drawn faces. Landscape 4:3 composition, intended to read at just 256x192 logical pixels. Big legible chunky pixel clusters, very clean dark outlines, flat large areas and sparse ordered pixel stipple shading; NO smooth gradients, no photographic texture, no antialiasing aesthetics. Restrained classic Spectrum palette black, white, yellow, green, red, blue/cyan as needed; brown gorilla implied by black/red/yellow stipple instead of realistic brown. Use black background around illustration, fit all characters entirely with margins. Illustration fills upper 150 of 192 logical rows; bottom 42 rows are a clean black title strip. In title strip draw exact centered uppercase text 'HERO AND PRINCESS' in bright yellow chunky pixel lettering. Small white 'PRESS SPACE' below title. No extra text, logos, ornaments or characters. This is the source master that will subsequently be quantized to real two-colours-per-8x8-cell hardware constraints, so prefer large areas of one colour and accept vintage colour clash. Output just the loading-screen illustration, no mockup, border device, perspective, side panels or scaling grid.

## Earlier wall master (retained; no longer used)

References: `public/assets/top_bg.png` and `public/assets/bottom_bg.png` in the
original game, in that order.

Prompt:

> Use case: style-transfer. Asset type: monochrome ZX Spectrum 256x192 fixed-screen background master for Hero and Princess handheld game. Input 1 is the original top LCD brick wall background; input 2 original bottom LCD wall background. Convert their visual language into one clean 4:3 black and white pixel-art background, divided into TWO stacked equal-height panels: upper reference wall in upper half, lower reference wall in lower half. A one-logical-pixel black horizontal divider exactly at mid-height. Preserve the subtle irregular exposed-brick and worn plaster character, but remove all photographic grain. Pure white paper with sparse BLACK pixels only. Very light thin broken mortar outlines, occasional tiny ordered dither patches in corners, lots of completely white negative space in the center for black handheld character silhouettes that will be added later. Aim for at least 90 percent white pixels overall; brickwork is a faint supporting texture, not a dense wall pattern. Draw in chunky clean logical pixels suitable for actual 256x192 display, no grayscale, no antialiasing, no gradients, no text, no border, no platforms, no ladders, no characters, no HUD, no handheld casing or buttons. Do not invent level geometry. Output just a flat 4:3 pixel background; it will be resized and exported as 1-bit hardware data.

## Current halftone wall masters

Generated with built-in imagegen, one edit per original background. References:
`public/assets/top_bg.png` for `top-halftone.png`, and
`public/assets/bottom_bg.png` for `bottom-halftone.png`.
The user requested ochre, brown, and amber tones as black dithering/halftone on
white, and approved the new treatment. The build re-rasterizes the shading with
a 4×4 ordered dither at the native screen resolution.

Upper prompt:

> Use case: style-transfer. Edit target: the attached original game background. Convert the ochre brown and amber tones of this image into a BLACK dithering / halftone DOT pattern on a CLEAN WHITE background. This is an image conversion, so preserve the actual original layout and silhouettes of the weathered brick wall and irregular plaster patches, the brick sizes, and the positions of all tonal areas. Replace the pale grey/green stone faces with clean white; map gold/ochre mortar and plaster to light black stipple, deeper amber/brown to medium or denser black stipple. Shading must be made of visibly separated BLACK DOTS with white gaps, never grey fills, smudges, smooth gradients, noisy photographic grain, crosshatching or scratch lines. Keep the shapes of the original warm-coloured areas, do not replace them with invented outline-only bricks. Pure black and pure white only, no colour. Intended for a 256-pixel-wide Spectrum background, so use a deliberate coarse pixel-halftone dot pitch approximately one black logical pixel in every 2x2 or 3x3 logical pixel area for light regions; vary density for deeper regions. Preserve large clean white stone faces. No actors, princess, monkey, enemies, inventory, keys, swords, locks, platforms, ladders, UI, text, labels, decorative borders or new scenery. Output only the converted background artwork in the same wide landscape aspect ratio as the input, no mockup. Keep all original wall geometry, not a new wall design. This is the UPPER wall, source 600x319. Retain the broad ochre upper band, the irregular pale exposed-brick area across the center, its stepped brown plaster boundary, and the lighter bottom edge. Remove the thin photographed frame/shadow at the image perimeter.

Lower prompt:

> Use case: style-transfer. Edit target: the attached original game background. Convert the ochre brown and amber tones of this image into a BLACK dithering / halftone DOT pattern on a CLEAN WHITE background. This is an image conversion, so preserve the actual original layout and silhouettes of the weathered brick wall and irregular plaster patches, the brick sizes, and the positions of all tonal areas. Replace the pale grey/green stone faces with clean white; map gold/ochre mortar and plaster to light black stipple, deeper amber/brown to medium or denser black stipple. Shading must be made of visibly separated BLACK DOTS with white gaps, never grey fills, smudges, smooth gradients, noisy photographic grain, crosshatching or scratch lines. Keep the shapes of the original warm-coloured areas, do not replace them with invented outline-only bricks. Pure black and pure white only, no colour. Intended for a 256-pixel-wide Spectrum background, so use a deliberate coarse pixel-halftone dot pitch approximately one black logical pixel in every 2x2 or 3x3 logical pixel area for light regions; vary density for deeper regions. Preserve large clean white stone faces. No actors, princess, monkey, enemies, inventory, keys, swords, locks, platforms, ladders, UI, text, labels, decorative borders or new scenery. Output only the converted background artwork in the same wide landscape aspect ratio as the input, no mockup. Keep all original wall geometry, not a new wall design. This is the LOWER wall, source 600x360. Retain the brickwork across the upper half and the irregular deeper brown plaster areas rising from the bottom and sides; convert those brown shapes to separated black halftone dots on white, using more dots in the darkest bottom areas, while leaving the exposed pale brick faces white. Remove the photographed shadow at the image perimeter.
