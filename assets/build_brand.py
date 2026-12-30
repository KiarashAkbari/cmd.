"""Builds the cmd. logo, icon and banners as SVG with all text turned into outlines,
so they look identical everywhere (GitHub renders SVGs without web fonts).

Type: Nimbus Sans (URW's metric clone of Helvetica, sudo apt install fonts-urw-base35)
for the wordmark, and DejaVu Sans Mono for the small labels. Run:  python3 assets/build_brand.py
"""
import os

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

URW = "/usr/share/fonts/opentype/urw-base35/"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"   # labels (fonts-dejavu-core)
OUT = os.path.dirname(os.path.abspath(__file__))

INK = "#111111"        # near black
PAPER = "#F4F4F1"      # warm off-white
ORANGE = "#FF4F00"     # signal orange
GREY = "#8A8A85"
LINE_L = "#E3E3DE"
NIGHT = "#0D0D0D"
NIGHT_INK = "#F2F2EE"
LINE_D = "#232323"
GREY_D = "#7C7C77"

_fonts = {}


def font(name):
    if name not in _fonts:
        f = TTFont(name if name.startswith("/") else URW + name)
        _fonts[name] = (f, f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm)
    return _fonts[name]


def text(s, x, y, size, fill, face="NimbusSans-Bold.otf", tracking=0.0, anchor="start", colors=None):
    """Outlined text. tracking in em. colors: {index: fill} to color single letters."""
    f, gs, cmap, upm = font(face)
    scale = size / upm
    hmtx = f["hmtx"]
    widths = [hmtx[cmap[ord(c)]][0] * scale + tracking * size for c in s]
    total = sum(widths) - tracking * size
    if anchor == "middle":
        x -= total / 2
    elif anchor == "end":
        x -= total
    out, cx = [], x
    for i, c in enumerate(s):
        g = cmap[ord(c)]
        pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        gs[g].draw(TransformPen(pen, (scale, 0, 0, -scale, cx, y)))
        d = pen.getCommands()
        if d:
            out.append(f'<path d="{d}" fill="{(colors or {}).get(i, fill)}"/>')
        cx += widths[i]
    return "".join(out), total


def width(s, size, face="NimbusSans-Bold.otf", tracking=0.0):
    return text(s, 0, 0, size, "#000", face, tracking)[1]


def mono(s, x, y, size, fill, anchor="start", tracking=0.06):
    return text(s, x, y, size, fill, MONO, tracking, anchor)[0]


def logo(x, y, size, ink):
    """'cmd.' with an orange full stop. Returns svg, width."""
    return text("cmd.", x, y, size, ink, tracking=-0.045, colors={3: ORANGE})


def svg(w, h, body, bg=None, rx=0):
    rect = f'<rect width="{w}" height="{h}" rx="{rx}" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'{rect}{body}</svg>\n')


def write(name, content):
    with open(os.path.join(OUT, name), "w") as f:
        f.write(content)
    print("wrote", name)


def build_logo():
    size = 200
    for name, ink in (("logo.svg", INK), ("logo-dark.svg", NIGHT_INK)):
        body, w = logo(0, 0, size, ink)
        # crop to the ink: cap of 'd' is ~0.73em above baseline, nothing below
        top, pad = 0.75 * size, 0.04 * size
        write(name, f'<svg xmlns="http://www.w3.org/2000/svg" width="{w + 2 * pad:.0f}" '
                    f'height="{top + 2 * pad:.0f}" viewBox="{-pad:.1f} {-top - pad:.1f} '
                    f'{w + 2 * pad:.1f} {top + 2 * pad:.1f}">{body}</svg>\n')


def build_icon():
    s = 1024
    body, w = logo(0, 0, 330, NIGHT_INK)
    x, y = (s - w) / 2, s / 2 + 0.36 * 330 * 0.75 + 20
    body, _ = logo(x, y, 330, NIGHT_INK)
    corner = mono("01", 96, 140, 44, GREY_D)
    write("icon.svg", svg(s, s, corner + body, NIGHT, rx=230))


def grid(w, h, step, color, inset=0):
    lines = []
    for gx in range(inset, w - inset + 1, step):
        lines.append(f'<line x1="{gx}" y1="{inset}" x2="{gx}" y2="{h - inset}"/>')
    for gy in range(inset, h - inset + 1, step):
        lines.append(f'<line x1="{inset}" y1="{gy}" x2="{w - inset}" y2="{gy}"/>')
    return f'<g stroke="{color}" stroke-width="1">{"".join(lines)}</g>'


def banner(w, h, dark, compact=False):
    bg, ink, line, grey = (NIGHT, NIGHT_INK, LINE_D, GREY_D) if dark else (PAPER, INK, LINE_L, GREY)
    card_bg, card_line = ("#161616", "#2A2A2A") if dark else ("#FFFFFF", "#DADAD4")
    m = 80                                     # outer margin
    parts = [grid(w, h, 40, line)]
    # top rail: mono labels, like a device faceplate
    parts.append(mono("CMD. / 1.0", m, m + 4, 18, grey))
    parts.append(mono("NATURAL LANGUAGE → SHELL", w / 2, m + 4, 18, grey, anchor="middle"))
    parts.append(mono("LINUX · BASH · ZSH", w - m, m + 4, 18, grey, anchor="end"))
    parts.append(f'<circle cx="{w - m - width("LINUX · BASH · ZSH", 18, MONO, 0.06) - 22}" '
                 f'cy="{m - 3}" r="6" fill="{ORANGE}"/>')
    # wordmark + tagline
    size = 230 if not compact else 190
    base = h * 0.56
    lg, lw = logo(m - 8, base, size, ink)
    parts.append(lg)
    parts.append(text("Say it. Get the command.", m, base + 76, 44, grey, "NimbusSans-Regular.otf", -0.01)[0])
    # terminal card on the right
    cw, ch = (560, 236) if not compact else (500, 220)
    cx, cy = w - m - cw, base - ch + 40
    parts.append(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="18" fill="{card_bg}" '
                 f'stroke="{card_line}" stroke-width="1.5"/>')
    for i, col in enumerate(("#3A3A3A" if dark else "#D6D6D0",) * 3):
        parts.append(f'<circle cx="{cx + 30 + i * 22}" cy="{cy + 30}" r="6" fill="{col}"/>')
    parts.append(mono("ZSH", cx + cw - 28, cy + 36, 16, grey, anchor="end"))
    ty = cy + 96
    parts.append(mono("$", cx + 32, ty, 26, grey, tracking=0))
    parts.append(mono("cmd how much space is left", cx + 62, ty, 26, ink, tracking=0))
    parts.append(mono("df -h", cx + 62, ty + 56, 26, ink, tracking=0))
    parts.append(mono(">", cx + 32, ty + 56, 26, ORANGE, tracking=0))
    cur_x = cx + 62 + width("df -h ", 26, MONO, 0)
    parts.append(f'<rect x="{cur_x:.1f}" y="{ty + 56 - 22}" width="14" height="28" fill="{ORANGE}"/>')
    parts.append(mono("ENTER RUNS · CTRL+C CANCELS", cx + 32, cy + ch - 30, 15, grey))
    # bottom rail: numbered specs
    specs = ["01  OFFLINE", "02  ANY CPU", "03  3.4 MB", "04  ANY AI MODEL", "05  SAFE BY DEFAULT"]
    if compact:
        specs = specs[:4] + ["05  SAFE"]
    col = (w - 2 * m) / len(specs)
    yb = h - m + 8
    parts.append(f'<line x1="{m}" y1="{yb - 40}" x2="{w - m}" y2="{yb - 40}" stroke="{ink}" stroke-width="1.5"/>')
    for i, s in enumerate(specs):
        parts.append(mono(s, m + i * col, yb, 19, ink if i else ORANGE))
    return svg(w, h, "".join(parts), bg)


if __name__ == "__main__":
    build_logo()
    build_icon()
    write("banner.svg", banner(1600, 640, dark=False))
    write("banner-dark.svg", banner(1600, 640, dark=True))
    write("social-preview.svg", banner(1280, 640, dark=False, compact=True))
