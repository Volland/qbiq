---
type: Decision
---
# Brand

Choices about how Qbiq looks: its logo and the colours that come with it.

## Cubical Q logo

The logo is a Q built from a cube: an isometric cube with a hexagonal counter, so its three shaded faces read as the bowl, crossed by an orange iso bar as the tail.

The geometry is generated, not drawn by hand, so every angle stays on the isometric axes. `brand/build.py` writes `brand/logo.svg` and the light and dark wordmarks; the PNGs are rendered from those SVGs with `rsvg-convert`.

<option id="cavity" outcome="rejected">

A shaded hollow cube as the counter read as a notch cut from the corner, not as the bowl of a Q, so the counter is left open.

</option>

Palette: sky blues for the cube faces (`#7DD3FC`, `#0EA5E9`, `#0369A1`) and oranges for the tail (`#FDBA74`, `#F97316`, `#C2410C`).
