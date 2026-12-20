"""Generate the Qbiq logo: an isometric cube ring (the bowl of the Q) pierced by a bar along the iso x-axis (the tail).

Run: python3 brand/build.py  -> writes brand/*.svg; render PNGs with rsvg-convert.
"""
from math import cos, radians, sin
from pathlib import Path

OUT = Path(__file__).parent

# Palette: cool cube, warm tail.
TOP, LEFT, RIGHT = "#7DD3FC", "#0EA5E9", "#0369A1"
TAIL_TOP, TAIL_FRONT, TAIL_END = "#FDBA74", "#F97316", "#C2410C"

X = (cos(radians(30)), sin(radians(30)))     # iso x: lower right
Y = (-cos(radians(30)), sin(radians(30)))    # iso y: lower left
Z = (0.0, -1.0)                              # iso z: up


def add(p, *vs):
    x, y = p
    for k, v in vs:
        x += k * v[0]
        y += k * v[1]
    return (x, y)


def hexagon(c, r):
    """Pointy-top hexagon: top, upper-right, lower-right, bottom, lower-left, upper-left."""
    return [add(c, (r, (cos(radians(a)), sin(radians(a))))) for a in (-90, -30, 30, 90, 150, 210)]


def poly(points, fill):
    d = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return f'<polygon points="{d}" fill="{fill}"/>'


def mark(c=(232.0, 240.0), R=184.0, r=92.0, t=48.0, tail_from=40.0, tail_to=226.0, drop=40.0):
    T, UR, LR, B, LL, UL = hexagon(c, R)
    t_, ur, lr, b, ll, ul = hexagon(c, r)
    shapes = [
        # Outer cube: three faces meeting at the near corner c.
        poly([T, UR, c, UL], TOP),
        poly([UL, c, B, LL], LEFT),
        poly([c, UR, LR, B], RIGHT),
    ]
    # Punch the counter of the Q: an open hexagon, so the cube faces read as a ring.
    hole = " ".join(f"{x:.2f},{y:.2f}" for x, y in (t_, ur, lr, b, ll, ul))
    shapes = [
        f'<mask id="counter" maskUnits="userSpaceOnUse" x="0" y="0" width="512" height="512">'
        f'<rect width="512" height="512" fill="#fff"/>'
        f'<polygon points="{hole}" fill="#000"/></mask>',
        '<g mask="url(#counter)">', *shapes, '</g>',
    ]
    # Tail: an iso bar along +x, centred on the centre->LR diagonal, thickness t.
    a = add(c, (tail_from, X), (drop - t / 2, Y), (t / 2, Z))   # top-front edge start; drop slides it toward the bottom edge
    e = add(c, (tail_to, X), (drop - t / 2, Y), (t / 2, Z))     # top-front edge end
    back = (-t, Y)   # toward -y, the far side of the bar's top face
    down = (t, (0.0, 1.0))
    shapes += [
        poly([a, e, add(e, back), add(a, back)], TAIL_TOP),
        poly([a, e, add(e, down), add(a, down)], TAIL_FRONT),
        poly([e, add(e, back), add(e, back, down), add(e, down)], TAIL_END),
    ]
    return "\n  ".join(shapes)


def svg(body, w, h, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{title}">\n  <title>{title}</title>\n  {body}\n</svg>\n'
    )


if __name__ == "__main__":
    m = mark()
    (OUT / "logo.svg").write_text(svg(m, 512, 512, "Qbiq"))
    word = (
        f'<g transform="translate(0,0) scale(0.25)">\n  {m}\n  </g>\n  '
        '<text x="140" y="88" font-family="Inter, \'Helvetica Neue\', Arial, sans-serif" '
        'font-size="84" font-weight="800" letter-spacing="-2" fill="{fill}">qbiq</text>'
    )
    (OUT / "logo-wordmark-light.svg").write_text(svg(word.replace("{fill}", "#0C4A6E"), 360, 128, "Qbiq"))
    (OUT / "logo-wordmark-dark.svg").write_text(svg(word.replace("{fill}", "#E0F2FE"), 360, 128, "Qbiq"))
