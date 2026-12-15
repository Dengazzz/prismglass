#!/usr/bin/env python3
"""PrismGlass — a glass theme for KDE Plasma 6 (Dark + Light).

Generates and installs into ~/.local/share:
  * a Plasma theme (panel, menus, dialogs, tooltips, widget backgrounds)
  * color schemes
  * an Aurorae window decoration (traffic-light buttons, glass title bar)
  * Kvantum themes (based on KvMojave / KvMojaveLight)
  * global themes (Look and Feel)

Settings come from ~/.config/prismglassrc (PrismGlass Settings); the base
palette is in VARIANTS below. After editing, run the script again and
re-apply the theme.
"""
import json
import os
import re
import shutil
from pathlib import Path

HOME = Path.home()
SHARE = HOME / ".local/share"
KV_DIR = HOME / ".config/Kvantum"
KV_SYS = Path("/usr/share/Kvantum")

# ----------------------------------------------------------------- palette --
VARIANTS = {
    "Dark": dict(
        # panel/menu glass: fill, lighter towards the top — the "highlight"
        fill=(20, 22, 30, 0.40), fill_top=(64, 68, 84, 0.46),
        rim_top=(255, 255, 255, 0.34), rim_side=(255, 255, 255, 0.13),
        rim_bot=(255, 255, 255, 0.07), shadow=0.50,
        # window title bar — the same tone as Kvantum windows
        title=(26, 28, 36, 0.62), title_top=(52, 55, 68, 0.66),
        title_inactive=(26, 28, 36, 0.50), title_text="235,238,245",
        title_text_inactive="140,145,158",
        # color scheme
        window="30,32,40", view="24,26,33", button="44,47,58", alt="34,36,45",
        text="236,239,245", text_inactive="150,156,170", accent="76,141,255",
        accent_hover="110,165,255", header="30,32,40", tooltip="28,30,38",
        link="110,170,255", visited="180,140,255", negative="255,99,99",
        neutral="255,190,80", positive="70,205,120",
        # Kvantum
        kv_base="KvMojave", kv_window="#1e2028", kv_base_color="#14161cd9",
        kv_alt="#1d1f27cc", kv_button="#2c2f3a", kv_light="#4a4e5e",
        kv_mid="#363946", kv_dark="#121318", kv_text="#eceff5",
        kv_hl="#4c8dff", kv_hl_inactive="#3a5f9e", kv_hl_text="#ffffff",
        kv_disabled="#8a8f9c", kv_link="#6eaaff", kv_window_opacity=38,
        kv_menu_opacity=22,
    ),
    "Light": dict(
        fill=(246, 248, 252, 0.46), fill_top=(255, 255, 255, 0.66),
        rim_top=(255, 255, 255, 0.95), rim_side=(255, 255, 255, 0.55),
        rim_bot=(255, 255, 255, 0.32), shadow=0.30,
        title=(242, 244, 248, 0.66), title_top=(255, 255, 255, 0.74),
        title_inactive=(242, 244, 248, 0.54), title_text="28,30,36",
        title_text_inactive="130,134,145",
        window="240,242,246", view="252,252,254", button="232,235,241",
        alt="244,246,250", text="28,30,36", text_inactive="110,114,125",
        accent="47,123,245", accent_hover="80,145,250", header="240,242,246",
        tooltip="248,249,252", link="30,110,235", visited="120,80,210",
        negative="220,50,60", neutral="210,140,20", positive="30,160,80",
        kv_base="KvMojaveLight", kv_window="#eef0f5", kv_base_color="#ffffffd9",
        kv_alt="#f3f5f9d9", kv_button="#e8ebf1", kv_light="#ffffff",
        kv_mid="#d6dae2", kv_dark="#aab0bc", kv_text="#1c1e24",
        kv_hl="#2f7bf5", kv_hl_inactive="#8fb5f2", kv_hl_text="#ffffff",
        kv_disabled="#1c1e2470", kv_link="#1e6eeb", kv_window_opacity=32,
        kv_menu_opacity=18,
    ),
}

# traffic-light colors (own shades)
BTN = {"close": "#f2545b", "minimize": "#f5b83d", "maximize": "#3cc86b"}


def rgba(c):
    r, g, b, a = c
    return f"rgb({r},{g},{b})", a


# ============================================================ SVG helpers ==
class Svg:
    def __init__(self):
        self.defs = []
        self.body = []
        self.n = 0

    def grad(self, x1, y1, x2, y2, stops):
        self.n += 1
        gid = f"g{self.n}"
        s = "".join(
            f'<stop offset="{o}" style="stop-color:{rgba(c)[0]};stop-opacity:{rgba(c)[1]}"/>'
            for o, c in stops)
        self.defs.append(
            f'<linearGradient id="{gid}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'gradientUnits="objectBoundingBox">{s}</linearGradient>')
        return f"url(#{gid})"

    def rgrad(self, cx, cy, r, stops):
        self.n += 1
        gid = f"g{self.n}"
        s = "".join(
            f'<stop offset="{o}" style="stop-color:{rgba(c)[0]};stop-opacity:{rgba(c)[1]}"/>'
            for o, c in stops)
        self.defs.append(
            f'<radialGradient id="{gid}" cx="{cx}" cy="{cy}" r="{r}" fx="{cx}" fy="{cy}" '
            f'gradientUnits="userSpaceOnUse">{s}</radialGradient>')
        return f"url(#{gid})"

    def piece(self, pid, x, y, w, h, content):
        """FrameSvg element: a group with an invisible bounding rectangle."""
        self.body.append(
            f'<g id="{pid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'style="fill:none;stroke:none"/>{content}</g>')

    def render(self, w, h):
        # stretch the edges instead of tiling them (tiling shows seams)
        self.body.append('<rect id="hint-stretch-borders" x="0" y="0" width="1" height="1" style="fill:none"/>')
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
                f'viewBox="0 0 {w} {h}"><defs>{"".join(self.defs)}</defs>'
                f'{"".join(self.body)}</svg>\n')


def fill_style(paint):
    if paint.startswith("url("):
        return f"fill:{paint}"
    return f"fill:{paint}"


def solid(c):
    col, a = rgba(c)
    return f"fill:{col};fill-opacity:{a}"


def stroke(c, w=1):
    col, a = rgba(c)
    return f"fill:none;stroke:{col};stroke-opacity:{a};stroke-width:{w}"


def shade(a):
    return (0, 0, 0, a)


def glass_frame(svg, ox, oy, R, v, prefix="", mask=True, margins=(10, 10, 10, 10),
                fill=None, fill_top=None, rims=None):
    """9-slice glass frame with radius R. Returns the right edge."""
    E = 8  # length of the stretched segment
    p = prefix
    fill = fill or v["fill"]
    fill_top = fill_top or v["fill_top"]
    rt, rs, rb = rims or (v["rim_top"], v["rim_side"], v["rim_bot"])
    top_fill = svg.grad(0, 0, 0, 1, [(0, fill_top), (1, fill)])
    side_rim = svg.grad(0, 0, 0, 1, [(0, rs), (1, rs)])
    X = [ox, ox + R + 2, ox + R + 2 + E + 2]  # columns
    Y = [oy, oy + R + 2, oy + R + 2 + E + 2]  # rows
    h = 0.5

    def q(cx, cy, sx, sy):
        """Quarter disc of radius R, corner at (cx,cy), direction sx,sy."""
        # the arc center is the inner corner
        x0, y0 = cx + (R if sx < 0 else 0), cy + (R if sy < 0 else 0)
        return x0, y0

    # --- corners
    def corner(pid, x, y, kind, rim, fillp):
        # the highlight ring is a filled shape (a stroke grows the piece's
        # bounds, and gaps appear when it is stretched)
        r1 = R - 1
        if kind == "tl":
            d = f"M{x},{y+R} A{R},{R} 0 0 1 {x+R},{y} L{x+R},{y+R} Z"
            a = (f"M{x},{y+R} A{R},{R} 0 0 1 {x+R},{y} L{x+R},{y+1} "
                 f"A{r1},{r1} 0 0 0 {x+1},{y+R} Z")
        elif kind == "tr":
            d = f"M{x},{y} A{R},{R} 0 0 1 {x+R},{y+R} L{x},{y+R} Z"
            a = (f"M{x},{y} A{R},{R} 0 0 1 {x+R},{y+R} L{x+R-1},{y+R} "
                 f"A{r1},{r1} 0 0 0 {x},{y+1} Z")
        elif kind == "bl":
            d = f"M{x},{y} L{x+R},{y} L{x+R},{y+R} A{R},{R} 0 0 1 {x},{y} Z"
            a = (f"M{x+R},{y+R} A{R},{R} 0 0 1 {x},{y} L{x+1},{y} "
                 f"A{r1},{r1} 0 0 0 {x+R},{y+R-1} Z")
        else:  # br
            d = f"M{x},{y} L{x+R},{y} A{R},{R} 0 0 1 {x},{y+R} Z"
            a = (f"M{x+R},{y} A{R},{R} 0 0 1 {x},{y+R} L{x},{y+R-1} "
                 f"A{r1},{r1} 0 0 0 {x+R-1},{y} Z")
        svg.piece(f"{p}{pid}", x, y, R, R,
                  f'<path d="{d}" style="{fillp}"/><path d="{a}" style="{solid(rim)}"/>')
        if mask:
            svg.piece(f"mask-{p}{pid}", x + 300, y, R, R,
                      f'<path d="{d}" transform="translate(300,0)" style="fill:#000"/>')

    corner("topleft", X[0], Y[0], "tl", rt, f"fill:{top_fill}")
    corner("topright", X[2], Y[0], "tr", rt, f"fill:{top_fill}")
    corner("bottomleft", X[0], Y[2], "bl", rb, solid(fill))
    corner("bottomright", X[2], Y[2], "br", rb, solid(fill))

    # --- edges and center
    def rect(pid, x, y, w, hh, fillp, line=None):
        c = f'<rect x="{x}" y="{y}" width="{w}" height="{hh}" style="{fillp}"/>'
        if line:
            c += line
        svg.piece(f"{p}{pid}", x, y, w, hh, c)
        if mask:
            svg.piece(f"mask-{p}{pid}", x + 300, y, w, hh,
                      f'<rect x="{x+300}" y="{y}" width="{w}" height="{hh}" style="fill:#000"/>')

    rect("top", X[1], Y[0], E, R, f"fill:{top_fill}",
         f'<rect x="{X[1]}" y="{Y[0]}" width="{E}" height="1" style="{solid(rt)}"/>')
    rect("bottom", X[1], Y[2], E, R, solid(fill),
         f'<rect x="{X[1]}" y="{Y[2]+R-1}" width="{E}" height="1" style="{solid(rb)}"/>')
    rect("left", X[0], Y[1], R, E, solid(fill),
         f'<rect x="{X[0]}" y="{Y[1]}" width="1" height="{E}" style="fill:{side_rim}"/>')
    rect("right", X[2], Y[1], R, E, solid(fill),
         f'<rect x="{X[2]+R-1}" y="{Y[1]}" width="1" height="{E}" style="fill:{side_rim}"/>')
    rect("center", X[1], Y[1], E, E, solid(fill))

    # --- content margins
    t, r_, b, l_ = margins
    hy = Y[2] + R + 6
    svg.piece(f"{p}hint-top-margin", ox, hy, 1, t, "")
    svg.piece(f"{p}hint-bottom-margin", ox + 4, hy, 1, b, "")
    svg.piece(f"{p}hint-left-margin", ox + 8, hy, l_, 1, "")
    svg.piece(f"{p}hint-right-margin", ox + 8, hy + 4, r_, 1, "")
    return X[2] + R


def shadow_frame(svg, ox, oy, S, a, prefix="shadow-", R=0):
    """Soft 9-slice shadow (drawn by KWin around the panel/menus).

    Pieces are S + R thick: the outer S is shadow, the inner R is clear (no
    shadow under the glass), and in the corners the shadow follows the
    radius-R rounding. Hints margin = S (outwards) and inset = R (under the
    window) tell Plasma this geometry."""
    E = 8
    T = S + R
    TSs = [0, 0.25, 0.55, 0.8, 1]
    TAa = [1, 0.62, 0.22, 0.05, 0]
    lin_st = [(t, shade(a * k)) for t, k in zip(TSs, TAa)]
    rad_st = [(0, shade(a))] + [(round((R + t * S) / T, 4), shade(a * k)) for t, k in zip(TSs, TAa)]
    X = [ox, ox + T + 2, ox + T + 2 + E + 2]
    Y = [oy, oy + T + 2, oy + T + 2 + E + 2]

    def edge(pid, x, y, w, h, gx, gy, gw, gh, x1, y1, x2, y2):
        g = svg.grad(x1, y1, x2, y2, lin_st)
        svg.piece(prefix + pid, x, y, w, h,
                  f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" style="fill:{g}"/>')
    edge("top", X[1], Y[0], E, T, X[1], Y[0], E, S, 0, 1, 0, 0)
    edge("bottom", X[1], Y[2], E, T, X[1], Y[2] + R, E, S, 0, 0, 0, 1)
    edge("left", X[0], Y[1], T, E, X[0], Y[1], S, E, 1, 0, 0, 0)
    edge("right", X[2], Y[1], T, E, X[2] + R, Y[1], S, E, 0, 0, 1, 0)
    # corners: top-left in local coordinates (0..T), the others mirrored
    def corner(x, y, mx, my):
        tr = f"translate({x + (T if mx else 0)},{y + (T if my else 0)}) scale({-1 if mx else 1},{-1 if my else 1})"
        g = svg.rgrad(T, T, T, rad_st)
        if R > 0:
            d = (f"M0,0 H{T} V{S} H{S+R} A{R},{R} 0 0 0 {S},{S+R} V{T} H0 Z")
        else:
            d = f"M0,0 H{T} V{T} H0 Z"
        return f'<g transform="{tr}"><path d="{d}" style="fill:{g}"/></g>'
    for pid, x, y, mx, my in (("topleft", X[0], Y[0], False, False),
                              ("topright", X[2], Y[0], True, False),
                              ("bottomleft", X[0], Y[2], False, True),
                              ("bottomright", X[2], Y[2], True, True)):
        svg.piece(prefix + pid, x, y, T, T, corner(x, y, mx, my))
    svg.piece(prefix + "center", X[1], Y[1], E, E,
              f'<rect x="{X[1]}" y="{Y[1]}" width="{E}" height="{E}" style="fill:none"/>')
    if prefix == "shadow-":
        hx, hy = X[2] + T + 20, oy
        for side in ("top", "bottom"):
            svg.body.append(f'<rect id="shadow-hint-{side}-margin" x="{hx}" y="{hy}" width="2" height="{S}" style="fill:#ff00ff"/>')
            if R:
                svg.body.append(f'<rect id="shadow-hint-{side}-inset" x="{hx+4}" y="{hy}" width="2" height="{R}" style="fill:#00ff00"/>')
            hx += 10
        for side in ("left", "right"):
            svg.body.append(f'<rect id="shadow-hint-{side}-margin" x="{hx}" y="{hy}" width="{S}" height="2" style="fill:#ff00ff"/>')
            if R:
                svg.body.append(f'<rect id="shadow-hint-{side}-inset" x="{hx}" y="{hy+4}" width="{R}" height="2" style="fill:#00ff00"/>')
            hy += 10


def glass_frame_shadowed(svg, ox, oy, R, v, W, a, margins=(10, 10, 10, 10), WT=None, WS=None):
    """Glass frame with a soft shadow drawn inside the window itself, in a
    clear band around the glass: W below, WT above, WS on the sides (default W).
    For Plasma popups: KWin draws no shadow for them, so it is part of the frame.
    The blur mask covers only the glass; content margins are band + margins.
    Notification popups stretch their header (app name, close button) over the
    whole top, left and right margins: with a band there it sat outside the
    glass, so popups use WT = WS = 0 (the shadow is only below)."""
    E = 8
    WT = W if WT is None else WT
    WS = W if WS is None else WS
    T = W + R                  # sprite spacing and the gradient scale
    CW = WS + R                # corner width
    fill, fill_top = v["fill"], v["fill_top"]
    rt, rs, rb = v["rim_top"], v["rim_side"], v["rim_bot"]
    TSs = [0, 0.2, 0.45, 0.72, 1]
    TAa = [1, 0.6, 0.24, 0.06, 0]
    lin_st = [(t, shade(a * k)) for t, k in zip(TSs, TAa)]
    rad_st = [(0, shade(a))] + [(round((R + t * W) / T, 4), shade(a * k)) for t, k in zip(TSs, TAa)]
    X = [ox, ox + T + 2, ox + T + 2 + E + 2]
    Y = [oy, oy + T + 2, oy + T + 2 + E + 2]
    MO = 300   # offset for the mask pieces

    def piece(pid, x, y, w, h, content, mask_content):
        svg.piece(pid, x, y, w, h, content)
        svg.piece(f"mask-{pid}", x + MO, y, w, h,
                  f'<g transform="translate({MO},0)">{mask_content}</g>')

    # corners: built as the top-left one in local coordinates and mirrored
    def corner(pid, x, y, mx, my, fillp, rim):
        wy = W if my else WT          # band above (top) / below (bottom)
        wx = WS
        H = wy + R
        tr = f"translate({x + (CW if mx else 0)},{y + (H if my else 0)}) scale({-1 if mx else 1},{-1 if my else 1})"
        g = svg.rgrad(CW, H, T, rad_st)
        disc = f"M{wx},{H} A{R},{R} 0 0 1 {CW},{wy} L{CW},{H} Z"
        ring = f"M{wx},{H} A{R},{R} 0 0 1 {CW},{wy} L{CW},{wy+1} A{R-1},{R-1} 0 0 0 {wx+1},{H} Z"
        if wx and wy:
            sh = f'<path d="M0,0 H{CW} V{wy} A{R},{R} 0 0 0 {wx},{H} H0 Z" style="fill:{g}"/>'
        elif wy:   # band only above/below: under the rounded corner too
            sh = (f'<path d="M0,0 H{CW} V{wy} A{R},{R} 0 0 0 0,{H} Z" style="fill:{g}"/>')
        elif wx:
            sh = f'<path d="M0,0 H{wx} V{H} H0 Z" style="fill:{g}"/>'
        else:
            sh = ""
        body = (f'<g transform="{tr}">{sh}<path d="{disc}" style="{fillp}"/>'
                f'<path d="{ring}" style="{solid(rim)}"/></g>')
        mk = f'<g transform="{tr}"><path d="{disc}" style="fill:#000"/></g>'
        piece(pid, x, y, CW, H, body, mk)

    top_fill = svg.grad(0, 0, 0, 1, [(0, fill_top), (1, fill)])
    corner("topleft", X[0], Y[0], False, False, f"fill:{top_fill}", rt)
    corner("topright", X[2], Y[0], True, False, f"fill:{top_fill}", rt)
    corner("bottomleft", X[0], Y[2], False, True, solid(fill), rb)
    corner("bottomright", X[2], Y[2], True, True, solid(fill), rb)

    def rect(x, y, w, h, st):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" style="{st}"/>'

    def lin(x, y, w, h, x1, y1, x2, y2):
        if not (w and h):
            return ""
        return rect(x, y, w, h, f"fill:{svg.grad(x1, y1, x2, y2, lin_st)}")
    side_rim = svg.grad(0, 0, 0, 1, [(0, rs), (1, rs)])
    tf = svg.grad(0, 0, 0, 1, [(0, fill_top), (1, fill)])
    # top: shadow above, glass below
    x, y = X[1], Y[0]
    piece("top", x, y, E, WT + R,
          lin(x, y, E, WT, 0, 1, 0, 0) + rect(x, y + WT, E, R, f"fill:{tf}") + rect(x, y + WT, E, 1, solid(rt)),
          rect(x, y + WT, E, R, "fill:#000"))
    x, y = X[1], Y[2]
    piece("bottom", x, y, E, T,
          rect(x, y, E, R, solid(fill)) + rect(x, y + R - 1, E, 1, solid(rb)) + lin(x, y + R, E, W, 0, 0, 0, 1),
          rect(x, y, E, R, "fill:#000"))
    x, y = X[0], Y[1]
    piece("left", x, y, CW, E,
          lin(x, y, WS, E, 1, 0, 0, 0) + rect(x + WS, y, R, E, solid(fill)) + rect(x + WS, y, 1, E, f"fill:{side_rim}"),
          rect(x + WS, y, R, E, "fill:#000"))
    x, y = X[2], Y[1]
    piece("right", x, y, CW, E,
          rect(x, y, R, E, solid(fill)) + rect(x + R - 1, y, 1, E, f"fill:{side_rim}") + lin(x + R, y, WS, E, 0, 0, 1, 0),
          rect(x, y, R, E, "fill:#000"))
    piece("center", X[1], Y[1], E, E, rect(X[1], Y[1], E, E, solid(fill)), rect(X[1], Y[1], E, E, "fill:#000"))
    t, r_, b_, l_ = margins
    hy = Y[2] + T + 6
    svg.piece("hint-top-margin", ox, hy, 1, WT + t, "")
    svg.piece("hint-bottom-margin", ox + 4, hy, 1, W + b_, "")
    svg.piece("hint-left-margin", ox + 8, hy, WS + l_, 1, "")
    svg.piece("hint-right-margin", ox + 8, hy + 4, WS + r_, 1, "")
    # the visible glass is inset from the window edge by the shadow band:
    # headers and footers (launcher, tray) stretch only to the glass edge
    for side, w_, dx, dy, horiz in (("top", WT, 20, 0, False), ("bottom", W, 24, 0, False),
                                    ("left", WS, 28, 0, True), ("right", WS, 28, 4, True)):
        if w_:
            svg.piece(f"hint-{side}-inset", ox + dx, hy + dy, w_ if horiz else 1, 1 if horiz else w_, "")
    return X[2] + T


def plasma_svg_floating(v, R, margins, W, a, WT=None, WS=None):
    svg = Svg()
    glass_frame_shadowed(svg, 0, 0, R, v, W, a, margins, WT, WS)
    return svg.render(800, 300)


def plasma_svg(v, R, margins, shadow=0, w=700, h=200):
    svg = Svg()
    glass_frame(svg, 0, 0, R, v, margins=margins)
    if shadow:
        shadow_frame(svg, 0, 100, shadow, v["shadow"], R=R)
    return svg.render(w, h + 200)


# ============================================================== Plasma ======
def colors_file(v, name):
    def sec(bg, alt, fg=v["text"], fg_in=v["text_inactive"]):
        return (f"BackgroundAlternate={alt}\nBackgroundNormal={bg}\n"
                f"DecorationFocus={v['accent']}\nDecorationHover={v['accent_hover']}\n"
                f"ForegroundActive={v['accent']}\nForegroundInactive={fg_in}\n"
                f"ForegroundLink={v['link']}\nForegroundNegative={v['negative']}\n"
                f"ForegroundNeutral={v['neutral']}\nForegroundNormal={fg}\n"
                f"ForegroundPositive={v['positive']}\nForegroundVisited={v['visited']}\n")
    dark = name.endswith("Dark")
    comp_bg, comp_fg = ("20,22,28", "236,239,245") if dark else ("30,32,40", "236,239,245")
    out = f"""[ColorEffects:Disabled]
Color=56,56,56
ColorAmount=0
ColorEffect=0
ContrastAmount=0.65
ContrastEffect=1
IntensityAmount=0.1
IntensityEffect=2

[ColorEffects:Inactive]
ChangeSelectionColor=true
Color=112,111,110
ColorAmount=0.025
ColorEffect=2
ContrastAmount=0.1
ContrastEffect=2
Enable=false
IntensityAmount=0
IntensityEffect=0

[Colors:Button]
{sec(v['button'], v['alt'])}
[Colors:Complementary]
{sec(comp_bg, comp_bg, comp_fg, '150,156,170')}
[Colors:Header]
{sec(v['header'], v['alt'])}
[Colors:Header][Inactive]
{sec(v['header'], v['alt'])}
[Colors:Selection]
{sec(v['accent'], v['accent_hover'], '255,255,255', '230,235,245')}
[Colors:Tooltip]
{sec(v['tooltip'], v['alt'])}
[Colors:View]
{sec(v['view'], v['alt'])}
[Colors:Window]
{sec(v['window'], v['alt'])}
[General]
ColorScheme={name}
Name=PrismGlass {'Dark' if dark else 'Light'}
shadeSortColumn=true

[KDE]
contrast=4

[WM]
activeBackground={v['header']}
activeBlend={v['text']}
activeForeground={v['text']}
inactiveBackground={v['header']}
inactiveBlend={v['text_inactive']}
inactiveForeground={v['text_inactive']}
"""
    return out


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def tasks_svg(v):
    """Task buttons: normal has no background, hover/active is a glass pill."""
    svg = Svg()
    dark = v["fill"][0] < 128
    w = 255
    clear = (0, 0, 0, 0.0)
    states = {
        "normal": (clear, clear, (clear, clear, clear)),
        "minimized": (clear, clear, (clear, clear, clear)),
        "hover": ((w, w, w, 0.08 if dark else 0.30), (w, w, w, 0.14 if dark else 0.45),
                  ((w, w, w, 0.30), (w, w, w, 0.10), (w, w, w, 0.05))),
        "focus": ((w, w, w, 0.14 if dark else 0.50), (w, w, w, 0.22 if dark else 0.70),
                  ((w, w, w, 0.45), (w, w, w, 0.16), (w, w, w, 0.08))),
        "attention": ((255, 150, 40, 0.30), (255, 180, 80, 0.40),
                      ((255, 220, 160, 0.6), (255, 200, 120, 0.2), (255, 200, 120, 0.1))),
        "progress": (tuple(int(x) for x in v["accent"].split(",")) + (0.30,),
                     tuple(int(x) for x in v["accent_hover"].split(",")) + (0.40,),
                     ((w, w, w, 0.35), (w, w, w, 0.12), (w, w, w, 0.06))),
    }
    oy = 0
    for name, (f, ft, rims) in states.items():
        glass_frame(svg, 0, oy, 10, v, prefix=f"{name}-", mask=False,
                    margins=(4, 6, 4, 6), fill=f, fill_top=ft, rims=rims)
        oy += 70
    # grouping arrows
    col = "rgb(%s)" % v["text"]
    for i, (pid, d) in enumerate((("group-expander-top", "M0,6 L5,0 L10,6 Z"),
                                  ("group-expander-bottom", "M0,0 L10,0 L5,6 Z"),
                                  ("group-expander-left", "M6,0 L6,10 L0,5 Z"),
                                  ("group-expander-right", "M0,0 L6,5 L0,10 Z"))):
        x = 200 + i * 20
        svg.piece(pid, x, 0, 10, 10, f'<path transform="translate({x},0)" d="{d}" style="fill:{col};fill-opacity:0.7"/>')
    return svg.render(320, oy + 40)


def viewitem_svg(v):
    """Item highlight in Plasma menus/lists: rounded "pills"."""
    svg = Svg()
    dark = v["fill"][0] < 128
    acc = tuple(int(x) for x in v["accent"].split(","))
    w = 255
    states = {
        "hover": ((w, w, w, 0.10 if dark else 0.45), (w, w, w, 0.14 if dark else 0.60),
                  ((w, w, w, 0.22 if dark else 0.8), (w, w, w, 0.08), (w, w, w, 0.04))),
        "selected": (acc + (0.55,), acc + (0.62,),
                     ((w, w, w, 0.35), (w, w, w, 0.12), (w, w, w, 0.06))),
        "selected+hover": (acc + (0.70,), acc + (0.78,),
                           ((w, w, w, 0.45), (w, w, w, 0.16), (w, w, w, 0.08))),
    }
    oy = 0
    for name, (f, ft, rims) in states.items():
        glass_frame(svg, 0, oy, 8, v, prefix=f"{name}-", mask=False,
                    margins=(4, 6, 4, 6), fill=f, fill_top=ft, rims=rims)
        oy += 60
    return svg.render(320, oy + 40)


def build_plasma(var, v, vm=None):
    """v — panel and widget glass, vm — menus and popups."""
    vm = vm or v
    name = f"PrismGlass-{var}"
    root = SHARE / "plasma/desktoptheme" / name
    if root.exists():
        shutil.rmtree(root)
    write(root / "metadata.json", json.dumps({
        "KPlugin": {
            "Authors": [{"Name": "PrismGlass"}],
            "Category": "",
            "Description": f"Glass theme with blur, highlight and a glowing edge ({var})",
            "EnabledByDefault": True, "Id": name, "License": "GPL-3.0",
            "Name": f"PrismGlass {var}", "Version": "1.0", "Website": ""},
        "X-Plasma-API": "5.0"}, ensure_ascii=False, indent=2))
    write(root / "plasmarc", "[AdaptiveTransparency]\nenabled=false\n")
    write(root / "colors", colors_file(v, f"PrismGlass{var}"))

    h = menu_level()
    # panel shadow is outside (see the hints in shadow_frame), above windows, below menus
    PS = round(10 + 16 * h)
    panel = plasma_svg(v, 18, (5, 10, 5, 10), shadow=PS)
    # menus and popups "float" above windows: larger and denser shadow
    h = menu_level()
    vm = dict(vm)
    vm["shadow"] = min(0.7, vm["shadow"] * (0.75 + 0.7 * h))
    DS, TS_ = round(14 + 34 * h), round(10 + 18 * h)
    # KWin draws no shadow for Plasma popups (launcher, tray, calendar),
    # so the shadow is drawn inside their frame
    PW = round(8 + 12 * h)
    # shadow only below popups: notifications put their header (and close
    # button) over the top and side margins
    dialog = plasma_svg_floating(vm, 16, (12, 12, 12, 12), PW, min(0.55, vm["shadow"]), WT=0, WS=0)
    tooltip = plasma_svg(vm, 12, (8, 10, 8, 10), shadow=TS_)
    bg = plasma_svg(v, 18, (14, 14, 14, 14), shadow=22)
    write(root / "widgets/tasks.svg", tasks_svg(v))
    write(root / "widgets/viewitem.svg", viewitem_svg(v))
    for sub in ("", "translucent/"):
        write(root / f"{sub}widgets/panel-background.svg", panel)
        write(root / f"{sub}dialogs/background.svg", dialog)
        write(root / f"{sub}widgets/tooltip.svg", tooltip)
        write(root / f"{sub}widgets/background.svg", bg)
    # the "opaque" variant — the same glass, denser (for the no-blur mode)
    dense = dict(v)
    dense_m = dict(vm)
    dense_m["fill"] = vm["fill"][:3] + (0.88,)
    dense_m["fill_top"] = vm["fill_top"][:3] + (0.92,)
    dense["fill"] = v["fill"][:3] + (0.88,)
    dense["fill_top"] = v["fill_top"][:3] + (0.92,)
    write(root / "opaque/widgets/panel-background.svg", plasma_svg(dense, 18, (5, 10, 5, 10), PS))
    write(root / "opaque/dialogs/background.svg",
          plasma_svg_floating(dense_m, 16, (12, 12, 12, 12), PW, min(0.55, vm["shadow"]), WT=0, WS=0))
    write(root / "opaque/widgets/tooltip.svg", plasma_svg(dense_m, 12, (8, 10, 8, 10), TS_))


def build_colorscheme(var, v):
    write(SHARE / f"color-schemes/PrismGlass{var}.colors", colors_file(v, f"PrismGlass{var}"))


# ============================================================= Aurorae ======
P = 0           # room for the window shadow; set from [Windows] Shadow at build time
SHADOW_K = 1.0  # shadow strength (Shadow / 100)
TT, TH, TB = 7, 18, 7   # top padding, title height, bottom padding
TOP = TT + TH + TB      # full title bar height (32; taller with big buttons, see __main__)
BRD = 1         # side/bottom borders


def rc_int(section, key, default, lo=0, hi=100):
    try:
        return max(lo, min(hi, int(rc_get(section, key, str(default)))))
    except ValueError:
        return default


def depth_levels():
    """(active lift, inactive shadow size, inactive shadow density) as fractions.
    Without separate values they come from the overall Depth slider."""
    # the "flashlight" model: light comes from the viewer. The active window is
    # closer to the light — its shadow is wider, softer and lighter; an inactive
    # one rests against the wall (wallpaper) — short, dark and crisp shadow.
    d = rc_int("Windows", "Depth", 60) / 100
    lift = rc_int("Windows", "ActiveLift", round(25 * d), 0, 50) / 100
    size = rc_int("Windows", "InactiveShadowSize", round(100 - 65 * d), 10, 100) / 100
    dens = rc_int("Windows", "InactiveShadowStrength", round(100 + 40 * d), 10, 150) / 100
    return lift, size, dens


def menu_level():
    """How much higher menus and popups float than windows: 0..1."""
    return rc_int("Windows", "MenuDepth", 60) / 100


def window_radius():
    try:
        return max(0, min(24, int(rc_get("Windows", "Corners", "12"))))
    except ValueError:
        return 12


def aurorae_decoration(v):
    """Window title bar + a soft shadow along the rounded window outline.

    9-slice pieces are wider than the frame (P + R): a corner piece holds the
    whole rounded corner, so the shadow follows the curve exactly, without
    square corners or seams. The part of the pieces under the window is clear."""
    svg = Svg()
    a0 = min(0.5, v["shadow"] * 0.7 * SHADOW_K)
    TS = [0, 0.1, 0.25, 0.45, 0.68, 1]                 # from the window edge outwards
    PROF = {"active": [0.78, 0.68, 0.5, 0.29, 0.11, 0],   # soft, diffuse
            "inactive": [1, 0.66, 0.32, 0.11, 0.03, 0]}   # crisp, fades quickly
    TA = PROF["active"]
    # "depth": an inactive window rests on the wallpaper — shorter, lighter shadow;
    # the active one is lifted — full-length, denser shadow
    lift, isize, idens = depth_levels()
    LV = {"active": (1.0, 1.0 - 0.6 * lift), "inactive": (isize, idens)}
    cur = {"ext": 1.0, "a": a0, "prof": TA}

    def lin_stops():
        e, a, TA = cur["ext"], cur["a"], cur["prof"]
        return [(round(t * e, 4), shade(a * k)) for t, k in zip(TS, TA)] + ([(1, shade(0))] if e < 1 else [])

    R = max(window_radius(), BRD)
    E = 8
    L = P + R                    # width of the side and corner pieces
    T = P + TOP                  # height of the top pieces
    B = P + R                    # height of the bottom pieces

    def rad_stops():
        e, a, TA = cur["ext"], cur["a"], cur["prof"]
        st = [(0, shade(a))] + [(round((R + t * P * e) / L, 4) if L else 0, shade(a * k))
                                for t, k in zip(TS, TA)]
        return st + ([(1, shade(0))] if e < 1 else [])

    def lin(x, y, w, h, x1, y1, x2, y2):
        if P == 0 or w <= 0 or h <= 0:
            return ""
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" style="fill:{svg.grad(x1, y1, x2, y2, lin_stops())}"/>'

    def place(content, x, y, mirror, w):
        tr = f"translate({x + w},{y}) scale(-1,1)" if mirror else f"translate({x},{y})"
        return f'<g transform="{tr}">{content}</g>'

    def corner_top(tfill, rim, rims):
        """Top-left corner in local coordinates (0..L, 0..T)."""
        c = ""
        if P:
            g = svg.rgrad(L, L, L, rad_stops())
            c += (f'<path d="M0,0 H{L} V{P} H{P+R} A{R},{R} 0 0 0 {P},{P+R} V{L} H0 Z" '
                  f'style="fill:{g};fill-rule:evenodd"/>')
            if T > L:
                c += lin(0, L, P, T - L, 1, 0, 0, 0)
        c += (f'<path d="M{P},{T} V{P+R} A{R},{R} 0 0 1 {P+R},{P} H{L} V{T} Z" style="fill:{tfill}"/>')
        if rims:
            c += (f'<path d="M{P},{P+R} A{R},{R} 0 0 1 {P+R},{P} H{L} V{P+1} H{P+R} '
                  f'A{R-1},{R-1} 0 0 0 {P+1},{P+R} Z" style="{solid(rim)}"/>')
        return c

    def corner_bottom(title):
        """Bottom-left corner (0..L, 0..B): window above, rounding below."""
        c = ""
        if P:
            g = svg.rgrad(L, 0, L, rad_stops())
            c += (f'<path d="M0,0 H{P} A{R},{R} 0 0 0 {P+R},{R} H{L} V{B} H0 Z" '
                  f'style="fill:{g}"/>')
        c += (f'<path d="M{P},0 A{R},{R} 0 0 0 {P+R},{R} H{L} V{R-BRD} H{P+R} '
              f'A{R-BRD},{R-BRD} 0 0 1 {P+BRD},0 Z" style="{solid(title)}"/>')
        return c

    rt = v["rim_top"]

    def frame(prefix, ox, title, title_top, rims=True, level="active"):
        ext, k = LV[level]
        cur["ext"], cur["a"], cur["prof"] = ext, min(0.75, a0 * k), PROF[level]
        X = [ox, ox + L + 2, ox + L + 2 + E + 2]
        Y = [0, T + 2, T + 2 + E + 2]
        tfill = svg.grad(0, 0, 0, 1, [(0, title_top), (1, title)])
        # top
        x, y = X[1], Y[0]
        svg.piece(f"{prefix}-top", x, y, E, T,
                  lin(x, y, E, P, 0, 1, 0, 0) +
                  f'<rect x="{x}" y="{y+P}" width="{E}" height="{TOP}" style="fill:{tfill}"/>' +
                  (f'<rect x="{x}" y="{y+P}" width="{E}" height="1" style="{solid(rt)}"/>' if rims else ""))
        for pid, x, m in (("topleft", X[0], False), ("topright", X[2], True)):
            svg.piece(f"{prefix}-{pid}", x, Y[0], L, T, place(corner_top(tfill, rt, rims), x, Y[0], m, L))
        # sides: shadow outside, a thin window edge, the rest (under the window) empty
        for pid, x, m in (("left", X[0], False), ("right", X[2], True)):
            c = lin(0, 0, P, E, 1, 0, 0, 0) + f'<rect x="{P}" y="0" width="{BRD}" height="{E}" style="{solid(title)}"/>'
            svg.piece(f"{prefix}-{pid}", x, Y[1], L, E, place(c, x, Y[1], m, L))
        svg.piece(f"{prefix}-center", X[1], Y[1], E, E,
                  f'<rect x="{X[1]}" y="{Y[1]}" width="{E}" height="{E}" style="fill:none"/>')
        # bottom
        x, y = X[1], Y[2]
        svg.piece(f"{prefix}-bottom", x, y, E, B,
                  f'<rect x="{x}" y="{y+R-BRD}" width="{E}" height="{BRD}" style="{solid(title)}"/>' +
                  lin(x, y + R, E, P, 0, 0, 0, 1))
        for pid, x, m in (("bottomleft", X[0], False), ("bottomright", X[2], True)):
            svg.piece(f"{prefix}-{pid}", x, y, L, B, place(corner_bottom(title), x, y, m, L))
        return X[2] + L

    def mask(ox):
        """Mask = only the glass part (for the blur)."""
        X = [ox, ox + L + 2, ox + L + 2 + E + 2]
        Y = [0, T + 2, T + 2 + E + 2]
        blk = lambda x, y, w, h: f'<rect x="{x}" y="{y}" width="{w}" height="{h}" style="fill:#000"/>'
        tl = (f'<path d="M{P},{T} V{P+R} A{R},{R} 0 0 1 {P+R},{P} H{L} V{T} Z" style="fill:#000"/>')
        svg.piece("mask-top", X[1], Y[0], E, T, blk(X[1], Y[0] + P, E, TOP))
        svg.piece("mask-topleft", X[0], Y[0], L, T, place(tl, X[0], Y[0], False, L))
        svg.piece("mask-topright", X[2], Y[0], L, T, place(tl, X[2], Y[0], True, L))
        svg.piece("mask-left", X[0], Y[1], L, E, blk(X[0] + P, Y[1], BRD, E))
        svg.piece("mask-right", X[2], Y[1], L, E, blk(X[2] + L - P - BRD, Y[1], BRD, E))
        svg.piece("mask-center", X[1], Y[1], E, E, "")
        svg.piece("mask-bottom", X[1], Y[2], E, B, blk(X[1], Y[2] + R - BRD, E, BRD))
        svg.piece("mask-bottomleft", X[0], Y[2], L, B, blk(X[0] + P, Y[2], BRD, R))
        svg.piece("mask-bottomright", X[2], Y[2], L, B, blk(X[2] + L - P - BRD, Y[2], BRD, R))

    x = frame("decoration", 0, v["title"], v["title_top"])
    x = frame("decoration-inactive", x + 10, v["title_inactive"], v["title_inactive"],
              level="inactive")
    mask(x + 10)
    return svg.render(x * 3 + 200, 400)


def button_glyph(glyph, cx, cy, col, a, w=2.2):
    """Window button glyph (cross, dash, arrows), lines with round caps."""
    gs = f"stroke:rgb({col[0]},{col[1]},{col[2]});stroke-opacity:{a};stroke-width:{w};stroke-linecap:round;stroke-linejoin:round;fill:none"
    fs = f"fill:rgb({col[0]},{col[1]},{col[2]});fill-opacity:{a}"
    if glyph == "close":
        return f'<path d="M{cx-4.5},{cy-4.5} L{cx+4.5},{cy+4.5} M{cx+4.5},{cy-4.5} L{cx-4.5},{cy+4.5}" style="{gs}"/>'
    if glyph == "minimize":
        return f'<path d="M{cx-5},{cy} H{cx+5}" style="{gs}"/>'
    if glyph == "maximize":
        return (f'<path d="M{cx-4.5},{cy+1} V{cy-4.5} H{cx-1} Z M{cx+4.5},{cy-1} V{cy+4.5} H{cx+1} Z" style="{fs}"/>')
    if glyph == "restore":
        return (f'<path d="M{cx-1},{cy-1} V{cy-5.5} H{cx+4.5} Z M{cx+1},{cy+1} V{cy+5.5} H{cx-4.5} Z" style="{fs}"/>')
    return ""


def aurorae_button(color, glyph, dark, style="traffic", accent=(47, 123, 245)):
    """Window button. Styles:
    traffic        — colored traffic lights, glyph on hover (macOS);
    traffic_glyphs — traffic lights with glyphs always shown;
    glass          — colorless glass circles, glyph always, close turns red on hover;
    accent         — circles in the accent color, glyph on hover;
    tiles          — glass tiles with rounded corners and glyphs (Windows-like)."""
    S = 28
    svg = Svg()
    col = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
    idle = (120, 124, 135) if dark else (190, 194, 202)
    ink = (236, 239, 245) if dark else (40, 44, 54)
    red = (232, 72, 80)
    if style == "accent":
        col = tuple(accent)

    def hl_grad():
        return svg.grad(0, 0, 0, 1, [(0, (255, 255, 255, 0.55)), (0.5, (255, 255, 255, 0.0))])

    def round_btn(state, fillc, a, glyph_col, glyph_a, ox):
        cx, cy = ox + S / 2, S / 2
        c = (f'<circle cx="{cx}" cy="{cy}" r="{S/2-1}" style="{solid(fillc + (a,))}"/>'
             f'<circle cx="{cx}" cy="{cy}" r="{S/2-1.5}" style="fill:none;stroke:rgb(0,0,0);stroke-opacity:0.18;stroke-width:1"/>'
             f'<ellipse cx="{cx}" cy="{cy-4}" rx="{S/2-5}" ry="{S/2-8}" style="fill:{hl_grad()}"/>')
        if glyph_col is not None:
            c += button_glyph(glyph, cx, cy, glyph_col, glyph_a)
        svg.piece(f"{state}-center", ox, 0, S, S, c)

    def tile_btn(state, fillc, a, glyph_col, glyph_a, ox):
        x0, r = ox + 1, 7
        c = ""
        if fillc is not None:
            c += (f'<rect x="{x0}" y="1" width="{S-2}" height="{S-2}" rx="{r}" style="{solid(fillc + (a,))}"/>'
                  f'<rect x="{x0}" y="1" width="{S-2}" height="{(S-2)/2}" rx="{r}" style="fill:{hl_grad()}"/>')
        c += button_glyph(glyph, ox + S / 2, S / 2, glyph_col, glyph_a, 1.8)
        # a clear backing so Aurorae knows the button size
        c = f'<rect x="{ox}" y="0" width="{S}" height="{S}" style="fill:#000;fill-opacity:0"/>' + c
        svg.piece(f"{state}-center", ox, 0, S, S, c)

    darker = lambda c: tuple(max(0, int(x * 0.78)) for x in c)  # noqa: E731
    X = [i * (S + 4) for i in range(5)]
    if style in ("traffic", "accent", "traffic_glyphs"):
        always = style == "traffic_glyphs"
        gc = (70, 20, 20) if glyph == "close" else (90, 60, 0) if glyph == "minimize" else (20, 60, 25)
        if style == "accent":
            gc = (255, 255, 255)
        round_btn("active", col, 1.0, gc if always else None, 0.75, X[0])
        round_btn("hover", col, 1.0, gc, 0.8, X[1])
        round_btn("pressed", darker(col), 1.0, gc, 0.8, X[2])
        round_btn("inactive", idle, 0.85, None, 0, X[3])
        round_btn("deactivated", idle, 0.5, None, 0, X[4])
    elif style == "glass":
        base = (255, 255, 255) if dark else (255, 255, 255)
        ba = 0.16 if dark else 0.55
        hov = red if glyph == "close" else ((255, 255, 255) if dark else (225, 228, 236))
        hov_ink = (255, 255, 255) if glyph == "close" else ink
        round_btn("active", base, ba, ink, 0.85, X[0])
        round_btn("hover", hov, 0.95 if glyph == "close" else ba + 0.2, hov_ink, 0.95, X[1])
        round_btn("pressed", darker(hov), 0.95, hov_ink, 0.95, X[2])
        round_btn("inactive", base, ba * 0.6, ink, 0.45, X[3])
        round_btn("deactivated", base, ba * 0.4, ink, 0.3, X[4])
    else:  # tiles
        hov = red if glyph == "close" else ((255, 255, 255) if dark else (0, 0, 0))
        ha = 0.95 if glyph == "close" else (0.16 if dark else 0.08)
        hov_ink = (255, 255, 255) if glyph == "close" else ink
        tile_btn("active", None, 0, ink, 0.85, X[0])
        tile_btn("hover", hov, ha, hov_ink, 1.0, X[1])
        tile_btn("pressed", darker(hov) if glyph == "close" else hov, ha + 0.06, hov_ink, 1.0, X[2])
        tile_btn("inactive", None, 0, ink, 0.45, X[3])
        tile_btn("deactivated", None, 0, ink, 0.3, X[4])
    return svg.render(5 * (S + 4), S)


def build_aurorae(var, v):
    name = f"PrismGlass-{var}"
    root = SHARE / "aurorae/themes" / name
    if root.exists():
        shutil.rmtree(root)
    dark = var == "Dark"
    write(root / "decoration.svg", aurorae_decoration(v))
    st = rc_get("Windows", "ButtonStyle", "traffic")
    acc = tuple(int(x) for x in v["accent"].split(","))
    for fn, colr, gl in (("close", "close", "close"), ("minimize", "minimize", "minimize"),
                         ("maximize", "maximize", "maximize"), ("restore", "maximize", "restore")):
        write(root / f"{fn}.svg", aurorae_button(BTN[colr], gl, dark, st, acc))
    write(root / "metadata.desktop", f"""[Desktop Entry]
Name=PrismGlass {var}
Comment=Glass title bar with traffic-light buttons
Comment[ru]=Стеклянный заголовок с кнопками-светофором
X-KDE-PluginInfo-Author=PrismGlass
X-KDE-PluginInfo-Name={name}
X-KDE-PluginInfo-Version=1.0
X-KDE-PluginInfo-Category=
X-KDE-PluginInfo-License=GPL-3.0
X-KDE-PluginInfo-EnabledByDefault=true
X-Plasma-API=5.0
""")
    write(root / f"{name}rc", f"""[General]
ActiveTextColor={v['title_text']}
InactiveTextColor={v['title_text_inactive']}
TitleAlignment={rc_get("Windows", "TitleAlign", "Center")}
TitleVerticalAlignment=Center
UseTextShadow=false
Shadow={"true" if P else "false"}
Animation={rc_int("Windows", "DepthAnimation", 250, 0, 800)}

[Layout]
BorderLeft={BRD}
BorderRight={BRD}
BorderBottom={BRD}
TitleEdgeTop={TT}
TitleEdgeBottom={TB}
TitleEdgeLeft=12
TitleEdgeRight=12
TitleEdgeTopMaximized={TT}
TitleEdgeBottomMaximized={TB}
TitleEdgeLeftMaximized=12
TitleEdgeRightMaximized=12
TitleBorderLeft=8
TitleBorderRight=8
TitleHeight={max(TH, button_size())}
ButtonWidth={button_size()}
ButtonHeight={button_size()}
ButtonSpacing={8 if rc_get("Windows", "ButtonStyle", "traffic") != "tiles" else 4}
ButtonMarginTop=2
ExplicitButtonSpacer=10
PaddingTop={P}
PaddingBottom={P}
PaddingLeft={P}
PaddingRight={P}
""")


# ============================================================= Kvantum ======
# ================================================ own Kvantum elements ======
KV_FAMILIES = ("btn", "button", "prismtab", "le", "tlineedit", "checkbox", "radio",
               "slidercursor", "slider", "scrollbarslider", "progress-pattern",
               "progress", "itemview", "menuitem", "menubaritem")
KV_STATES = ("normal", "focused", "pressed", "toggled", "disabled")


def kv_widgets(var, v):
    """Glass buttons, fields, checkboxes, sliders etc. for Kvantum.
    Returns (svg fragment, {section: {key: value}})."""
    svg = Svg()
    dark = var == "Dark"
    W = (255, 255, 255)
    K = (0, 0, 0)
    acc = tuple(int(x) for x in v["accent"].split(","))
    acc2 = tuple(int(x) for x in v["accent_hover"].split(","))
    al = lambda c, a: c + (a,)
    clear = (0, 0, 0, 0.0)
    no_rims = (clear, clear, clear)

    if dark:
        glass = {
            "normal":   (al(W, .08), al(W, .13), (al(W, .22), al(W, .07), al(W, .03))),
            "focused":  (al(W, .13), al(W, .19), (al(W, .32), al(W, .10), al(W, .04))),
            "pressed":  (al(W, .04), al(W, .05), (al(W, .10), al(W, .05), al(W, .03))),
            "toggled":  (al(acc, .90), al(acc2, .95), (al(W, .45), al(W, .14), al(W, .05))),
            "disabled": (al(W, .03), al(W, .04), (al(W, .07), al(W, .03), al(W, .02))),
        }
        field = (al(K, .26), al(K, .34), (al(K, .35), al(W, .06), al(W, .12)))
        hover_row = (al(W, .07), al(W, .09), no_rims)
        soft = al(W, .14)
        thumb = [al(W, .30), al(W, .46), al(W, .58), al(W, .46), al(W, .14)]
        tab_sel = (al(W, .16), al(W, .22), (al(W, .32), al(W, .10), al(W, .04)))
        tab_hover = (al(W, .06), al(W, .08), no_rims)
    else:
        glass = {
            "normal":   (al(W, .72), al(W, .92), (al(W, 1.0), al(K, .10), al(K, .17))),
            "focused":  (al(W, .88), al(W, .98), (al(W, 1.0), al(K, .13), al(K, .20))),
            "pressed":  (al(K, .07), al(K, .09), (al(K, .16), al(K, .10), al(K, .06))),
            "toggled":  (al(acc, .92), al(acc2, .96), (al(W, .55), al(K, .10), al(K, .18))),
            "disabled": (al(W, .35), al(W, .40), (al(W, .5), al(K, .05), al(K, .08))),
        }
        field = (al(W, .78), al(W, .66), (al(K, .18), al(K, .10), al(K, .06)))
        hover_row = (al(K, .05), al(K, .06), no_rims)
        soft = al(K, .12)
        thumb = [al(K, .28), al(K, .42), al(K, .55), al(K, .42), al(K, .12)]
        tab_sel = (al(W, .92), al(W, 1.0), (al(W, 1.0), al(K, .10), al(K, .16)))
        tab_hover = (al(K, .04), al(K, .05), no_rims)
    ring = (al(acc, .95), al(acc, .85), al(acc, .95))
    sel = (al(acc, .80), al(acc2, .86), (al(W, .28), al(W, .08), al(W, .04)))
    sel_in = (al(acc, .45), al(acc, .50), no_rims)

    oy = [0]

    def frame(name, R, states):
        """9-slice with ids like name-state-top … and the center name-state."""
        for st, (f, ft, rims) in states.items():
            n0 = len(svg.body)
            glass_frame(svg, 4000, oy[0], R, v, prefix=f"{name}-{st}-", mask=False,
                        margins=(R, R, R, R), fill=f, fill_top=ft, rims=rims)
            for i in range(n0, len(svg.body)):
                svg.body[i] = svg.body[i].replace(f'id="{name}-{st}-center"', f'id="{name}-{st}"')
            oy[0] += 2 * R + 40

    frame("btn", 6, glass)
    frame("button", 6, glass)
    frame("prismtab", 6, {"normal": (clear, clear, no_rims), "focused": tab_hover,
                        "pressed": glass["pressed"], "toggled": tab_sel,
                        "disabled": (clear, clear, no_rims)})
    fl = {"normal": field, "focused": (field[0], field[1], ring), "pressed": (field[0], field[1], ring),
          "toggled": (field[0], field[1], ring), "disabled": (field[0], field[1], no_rims)}
    frame("le", 6, fl)
    frame("tlineedit", 6, fl)
    frame("itemview", 5, {"normal": (clear, clear, no_rims), "focused": hover_row,
                          "pressed": sel, "toggled": sel, "disabled": (clear, clear, no_rims)})
    frame("menuitem", 5, {"normal": (clear, clear, no_rims), "focused": sel, "pressed": sel,
                          "toggled": sel, "disabled": (clear, clear, no_rims)})
    frame("menubaritem", 5, {"normal": (clear, clear, no_rims), "focused": tab_hover,
                             "pressed": tab_sel, "toggled": tab_sel, "disabled": (clear, clear, no_rims)})
    frame("scrollbarslider", 6, {st: (thumb[i], thumb[i], no_rims) for i, st in enumerate(KV_STATES)})
    groove = (soft, soft, no_rims)
    fill_acc = (al(acc, .95), al(acc2, .98), (al(W, .35), clear, clear))
    frame("slider", 3, {"normal": groove, "focused": groove, "pressed": groove,
                        "toggled": fill_acc, "disabled": groove})
    frame("progress", 3, {st: groove for st in KV_STATES})
    frame("progress-pattern", 3, {st: fill_acc for st in KV_STATES})
    # inactive window: muted selection
    n0 = len(svg.body)
    glass_frame(svg, 4000, oy[0], 5, v, prefix="itemview-toggled-inactive-", mask=False,
                margins=(5, 5, 5, 5), fill=sel_in[0], fill_top=sel_in[1], rims=sel_in[2])
    for i in range(n0, len(svg.body)):
        svg.body[i] = svg.body[i].replace('id="itemview-toggled-inactive-center"', 'id="itemview-toggled-inactive"')
    oy[0] += 60

    # --- indicators: checkbox, radio, slider handle (18 / 16 px)
    def circ(cx, cy, r, c):
        col, a = rgba(c)
        return f'<circle cx="{cx}" cy="{cy}" r="{r}" style="fill:{col};fill-opacity:{a}"/>'

    def rrect(x, y, w, h, r, c, stroke_c=None):
        col, a = rgba(c)
        out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" style="fill:{col};fill-opacity:{a}"/>'
        if stroke_c:
            sc, sa = rgba(stroke_c)
            out += (f'<rect x="{x+.5}" y="{y+.5}" width="{w-1}" height="{h-1}" rx="{r-.5}" '
                    f'style="fill:none;stroke:{sc};stroke-opacity:{sa};stroke-width:1"/>')
        return out

    edge = al(K, .30) if dark else al(K, .22)
    ix = [6000]

    def ind(pid, S, content_fn):
        x = ix[0]
        svg.piece(pid, x, 0, S, S, content_fn(x))
        ix[0] += S + 6

    for st in KV_STATES:
        f, ft, rims = glass["pressed" if st == "pressed" else ("focused" if st == "focused" else
                                                            ("disabled" if st == "disabled" else "normal"))]
        on = glass["toggled"] if st != "disabled" else glass["disabled"]
        hl = svg.grad(0, 0, 0, 1, [(0, al(W, .5 if dark else .9)), (0.6, al(W, 0))])
        box = lambda x, fc, sc: (rrect(x + 1, 1, 16, 16, 4.5, fc, sc) +
                                 f'<rect x="{x+2}" y="2" width="14" height="7" rx="3.5" style="fill:{hl}"/>')
        tick = lambda x: (f'<path d="M{x+5},{9.3} L{x+7.8},{12.2} L{x+13},{6.2}" style="fill:none;stroke:#fff;'
                          f'stroke-width:2.1;stroke-linecap:round;stroke-linejoin:round"/>')
        dash = lambda x: f'<rect x="{x+5}" y="8" width="8" height="2" rx="1" style="fill:#fff"/>'
        st_s = "" if st == "normal" else f"-{st}"
        ind(f"checkbox-{st}", 18, lambda x: box(x, f, edge))
        ind(f"checkbox-checked-{st}", 18, lambda x: box(x, on[0], al(K, .25)) + tick(x))
        ind(f"checkbox-tristate-{st}", 18, lambda x: box(x, on[0], al(K, .25)) + dash(x))
        rad = lambda x, fc, sc: (circ(x + 9, 9, 8, sc) + circ(x + 9, 9, 7, fc) +
                                 f'<ellipse cx="{x+9}" cy="6" rx="5" ry="3.5" style="fill:{hl}"/>')
        ind(f"radio-{st}", 18, lambda x: rad(x, f, edge))
        ind(f"radio-checked-{st}", 18, lambda x: rad(x, on[0], al(K, .25)) + circ(x + 9, 9, 3.2, al(W, 1)))
        knob = {"normal": (250, 250, 252), "focused": (255, 255, 255), "pressed": (225, 228, 235),
                "toggled": (250, 250, 252), "disabled": (170, 174, 182)}[st]
        ind(f"slidercursor-{st}", 16, lambda x: (circ(x + 8, 8.6, 7.6, al(K, .28)) + circ(x + 8, 8, 7, al(knob, 1)) +
                                                 f'<ellipse cx="{x+8}" cy="5.5" rx="4.6" ry="3" style="fill:{hl}"/>'))

    # --- zone separators: thin dark lines, like the Plasma menu and panel separators
    sep = al(K, .50) if dark else al(K, .30)
    sep_hot = al(K, .65) if dark else al(K, .42)

    def line(x, y, w, h, c):
        col, a = rgba(c)
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" style="fill:{col};fill-opacity:{a}"/>'

    sy = 400
    sx = [6000]

    def sp(pid, w, h, content_fn):
        x = sx[0]
        svg.piece(pid, x, sy, w, h, content_fn(x))
        sx[0] += w + 6

    # menu bar and toolbar: glass (a faint tint over the window glass, not the
    # base theme's opaque band); the toolbar ends with a separator line
    bar = al(W, .05) if dark else al(W, .10)
    for st in ("normal", "focused", "pressed", "toggled", "disabled"):
        for el, bottom in (("prismbar", None), ("prismtoolbar", sep)):
            sp(f"{el}-{st}", 20, 20, lambda x: line(x, sy, 20, 20, bar))
            sp(f"{el}-{st}-bottom", 20, 1, lambda x, b=bottom: line(x, sy, 20, 1, b) if b else "")
            for side in ("top", "left", "right", "topleft", "topright", "bottomleft", "bottomright"):
                sp(f"{el}-{st}-{side}", 1, 1, lambda x: "")
    sp("toolbar-separator", 9, 24, lambda x: line(x + 4, sy + 3, 1, 18, sep))
    sp("menuitem-separator", 24, 9, lambda x: line(x, sy + 4, 24, 1, sep))
    for st, c in (("normal", sep), ("focused", sep_hot), ("pressed", sep_hot), ("disabled", sep)):
        sp(f"splitter-{st}", 9, 24, lambda x, c=c: line(x + 4, sy, 1, 24, c))

    frag_defs = "".join(svg.defs)
    frag_body = "".join(svg.body)
    # unique gradient ids, not to clash with the base theme's ids
    for i in range(svg.n, 0, -1):
        frag_defs = frag_defs.replace(f'id="g{i}"', f'id="pg{i}"')
        frag_body = frag_body.replace(f'url(#g{i})', f'url(#pg{i})')
    frag = f'<defs>{frag_defs}</defs><g id="prismglass-widgets">{frag_body}</g>'

    sections = {
        "Splitter": {"interior": "true", "interior.element": "splitter"},
        "MenuBar": {"frame.element": "prismbar", "interior.element": "prismbar", "frame.top": 0,
                    "frame.bottom": 0, "frame.left": 0, "frame.right": 0},
        "Toolbar": {"frame.element": "prismtoolbar", "interior.element": "prismtoolbar", "frame.top": 0,
                    "frame.bottom": 1, "frame.left": 0, "frame.right": 0},
        "PanelButtonCommand": {"frame.element": "btn", "interior.element": "btn",
                               "frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6,
                               "frame.expansion": 0, "text.margin.top": 0, "text.margin.bottom": 0,
                               "text.shadow": "false", "text.normal.color": v["kv_text"],
                               "text.focus.color": v["kv_text"], "text.press.color": v["kv_text"],
                               "text.toggle.color": "#ffffff", "text.toggle.inactive.color": "#ffffff",
                               "text.normal.inactive.color": v["kv_text"]},
        "Tab": {"frame.element": "prismtab", "interior.element": "prismtab",
                "frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6, "frame.expansion": 0,
                "text.shadow": "false", "text.bold": "false", "text.normal.color": v["kv_text"],
                "text.focus.color": v["kv_text"], "text.press.color": v["kv_text"],
                "text.toggle.color": v["kv_text"], "text.toggle.inactive.color": v["kv_text"],
                "text.normal.inactive.color": v["kv_text"]},
        "LineEdit": {"frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6,
                     "frame.expansion": 0, "text.margin.top": 0, "text.margin.bottom": 0},
        "ToolbarLineEdit": {"frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6, "frame.expansion": 0},
        "ItemView": {"frame.top": 5, "frame.bottom": 5, "frame.left": 5, "frame.right": 5, "frame.expansion": 0},
        "MenuItem": {"frame.top": 5, "frame.bottom": 5, "frame.left": 5, "frame.right": 5, "frame.expansion": 0},
        "MenuBarItem": {"frame.top": 5, "frame.bottom": 5, "frame.left": 5, "frame.right": 5, "frame.expansion": 0},
        "ScrollbarSlider": {"frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6,
                            "interior": "true", "frame.expansion": 0},
        "Slider": {"frame.top": 3, "frame.bottom": 3, "frame.left": 3, "frame.right": 3, "frame.expansion": 0},
        "Progressbar": {"frame.top": 3, "frame.bottom": 3, "frame.left": 3, "frame.right": 3, "frame.expansion": 0},
        "ProgressbarContents": {"frame.top": 3, "frame.bottom": 3, "frame.left": 3, "frame.right": 3,
                                "frame.expansion": 0},
    }
    return frag, sections


def kv_set_section(cfg, section, key, val):
    """Set a key in the [section] of a kvconfig file."""
    m = re.search(rf"^\[{re.escape(section)}\]\s*$", cfg, re.M)
    if not m:
        return cfg + f"\n[{section}]\n{key}={val}\n"
    start = m.end()
    nxt = re.search(r"^\[", cfg[start:], re.M)
    end = start + nxt.start() if nxt else len(cfg)
    body = cfg[start:end]
    pat = re.compile(rf"^{re.escape(key)}=.*$", re.M)
    body = pat.sub(f"{key}={val}", body, count=1) if pat.search(body) else f"\n{key}={val}" + body
    return cfg[:start] + body + cfg[end:]


def kv_menu_body_color(svg_text):
    """Menu body color in the base Kvantum theme (from the menu-normal fill)."""
    m = re.search(r'fill:url\(#([\w-]+)\)[^"]*"\s+id="menu-normal"', svg_text)
    gid = m.group(1) if m else None
    for _ in range(5):
        if not gid:
            break
        g = re.search(r'<(?:linear|radial)Gradient\b[^>]*\bid="%s"[^>]*?(/?)>' % re.escape(gid), svg_text)
        if not g:
            break
        href = re.search(r'xlink:href="#([\w-]+)"', g.group(0))
        if href:
            gid = href.group(1)
            continue
        body = svg_text[g.end():svg_text.find("</", g.end())]
        cols = re.findall(r'stop-color:(#[0-9a-fA-F]{3,6})', body)
        if cols:
            return cols[len(cols) // 2]
        break
    return "#f6f6f6"


def kv_popup_shadows(v, body, depths):
    """Kvantum menu and tooltip shadows (9-slice). The inner band of width BAND is
    the rounded edge of the menu itself (the base theme draws it in the same
    elements), then the shadow fades out smoothly."""
    h = menu_level()
    a = min(0.65, v["shadow"] * (1.0 + 1.0 * h))
    TS = [0, 0.15, 0.35, 0.6, 0.82, 1]
    TA = [1, 0.75, 0.42, 0.16, 0.04, 0]
    BAND = 4
    svg = Svg()
    for pre, oy in (("menu", 0), ("tooltip", 80)):
        dpx = depths[pre]
        D, M, ox = 20.0, 40, 8000
        fb = min(0.9, BAND / dpx)
        bw = D * fb                       # body band width in piece coordinates
        sw = D - bw                       # shadow width
        X = [ox, ox + D + 2, ox + D + 2 + M + 2]
        Y = [oy, oy + D + 2, oy + D + 2 + M + 2]
        body_st = f"fill:{body};fill-opacity:0.9"
        lst = [(t, (0, 0, 0, a * k)) for t, k in zip(TS, TA)]
        rst = [(0, (0, 0, 0, a))] + [(round(fb + t * (1 - fb), 4), (0, 0, 0, a * k)) for t, k in zip(TS, TA)]

        def side(pid, x, y, w, hh, horiz, outward_neg):
            # horiz: shadow along a horizontal side (top/bottom)
            if horiz:
                if outward_neg:   # top: body below, shadow above
                    sh = (x, y, w, sw, 0, 1, 0, 0); bd = (x, y + sw, w, bw)
                else:             # bottom
                    sh = (x, y + bw, w, sw, 0, 0, 0, 1); bd = (x, y, w, bw)
            else:
                if outward_neg:   # left
                    sh = (x, y, sw, hh, 1, 0, 0, 0); bd = (x + sw, y, bw, hh)
                else:             # right
                    sh = (x + bw, y, sw, hh, 0, 0, 1, 0); bd = (x, y, bw, hh)
            g = svg.grad(sh[4], sh[5], sh[6], sh[7], lst)
            svg.piece(f"{pre}-shadow-{pid}", x, y, w, hh,
                      f'<rect x="{sh[0]}" y="{sh[1]}" width="{sh[2]}" height="{sh[3]}" style="fill:{g}"/>'
                      f'<rect x="{bd[0]}" y="{bd[1]}" width="{bd[2]}" height="{bd[3]}" style="{body_st}"/>')
        side("top", X[1], Y[0], M, D, True, True)
        side("bottom", X[1], Y[2], M, D, True, False)
        side("left", X[0], Y[1], D, M, False, True)
        side("right", X[2], Y[1], D, M, False, False)
        # corners: the center is the inner corner; the body is a quarter circle of radius bw
        for pid, x, y, sx, sy in (("topleft", X[0], Y[0], 1, 1), ("topright", X[2], Y[0], -1, 1),
                                  ("bottomleft", X[0], Y[2], 1, -1), ("bottomright", X[2], Y[2], -1, -1)):
            cx = x + D if sx == 1 else x
            cy = y + D if sy == 1 else y
            g = svg.rgrad(cx, cy, D, rst)
            px, py = cx - sx * bw, cy - sy * bw
            sweep = 1 if sx * sy == 1 else 0
            svg.piece(f"{pre}-shadow-{pid}", x, y, D, D,
                      f'<path d="M{x},{y} h{D} v{D} h{-D} Z M{cx},{cy} L{px},{cy} '
                      f'A{bw},{bw} 0 0 {sweep} {cx},{py} Z" style="fill:{g};fill-rule:evenodd"/>'
                      f'<path d="M{cx},{cy} L{px},{cy} A{bw},{bw} 0 0 {sweep} {cx},{py} Z" style="{body_st}"/>')
        # Kvantum hints: shadow width on each side (pixels);
        # a bit less on top, more at the bottom — the menu seems to float
        top = max(2, round(dpx * 0.7))
        hx = ox + 200
        svg.body.append(f'<rect id="{pre}-shadow-hint-top" x="{hx}" y="{oy}" width="2" height="{top}" style="fill:#b74aff"/>')
        svg.body.append(f'<rect id="{pre}-shadow-hint-bottom" x="{hx+10}" y="{oy}" width="2" height="{dpx}" style="fill:#b74aff"/>')
        svg.body.append(f'<rect id="{pre}-shadow-hint-left" x="{hx+20}" y="{oy}" width="{dpx}" height="2" style="fill:#b74aff"/>')
        svg.body.append(f'<rect id="{pre}-shadow-hint-right" x="{hx+20}" y="{oy+10}" width="{dpx}" height="2" style="fill:#b74aff"/>')
    body_xml = "".join(svg.body).replace("url(#g", "url(#pgs")
    defs = "".join(svg.defs).replace('id="g', 'id="pgs')
    return f"<defs>{defs}</defs>{body_xml}"


def build_kvantum(var, v):
    # Kvantum: the light theme is PrismGlass, the dark one PrismGlassDark
    # (the kvantum-dark style picks the Dark-suffixed variant itself)
    name = "PrismGlass" if var == "Light" else "PrismGlassDark"
    base = v["kv_base"]
    d = KV_DIR / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    svg = (KV_SYS / base / f"{base}.svg").read_text()
    # Mojave accent -> our accent
    for old in ("#3273c3", "#295e9f", "#3273C3", "#295E9F"):
        svg = svg.replace(old, v["kv_hl"])
    # flat toolbar buttons (like macOS): no background normally,
    # highlighted only on hover/press
    svg = svg.replace('id="tbutton-normal', 'id="prism-off-tbutton-normal')
    # Mojave marks the default button with a dark corner triangle; its bold
    # text is enough (as in macOS dialogs without the accent fill)
    # (a missing element would be taken from Kvantum's built-in theme: put a clear one)
    svg = svg.replace('id="button-default-indicator"', 'id="prism-off-button-default-indicator"')
    svg = svg[:svg.rfind("</svg>")] + ('<rect id="button-default-indicator" x="-200" y="-200" '
                                       'width="8" height="8" fill="#000000" fill-opacity="0"/></svg>\n')
    # own glass elements instead of Mojave's: rename the old ones
    fam = "|".join(re.escape(f) for f in sorted(KV_FAMILIES, key=len, reverse=True))
    svg = re.sub(rf'id="({fam})-(normal|focused|pressed|toggled|disabled|checked|tristate)',
                 r'id="prism-old-\1-\2', svg)
    frag, kv_sections = kv_widgets(var, v)
    # soft menu and tooltip shadows instead of Mojave's short ones
    svg = re.sub(r'id="((?:menu|tooltip)-shadow-(?:top|bottom|left|right|topleft|topright|bottomleft|bottomright|hint-top|hint-bottom|hint-left|hint-right))"',
                 r'id="prism-old-\1"', svg)
    md, td = round(6 + 12 * menu_level()), round(5 + 7 * menu_level())
    frag += kv_popup_shadows(v, kv_menu_body_color(svg), {"menu": md, "tooltip": td})
    svg = svg[:svg.rfind("</svg>")] + frag + "</svg>\n"
    (d / f"{name}.svg").write_text(svg)
    cfg = (KV_SYS / base / f"{base}.kvconfig").read_text()
    sets = {
        "window.color": v["kv_window"], "base.color": v["kv_base_color"],
        "alt.base.color": v["kv_alt"], "button.color": v["kv_button"],
        "light.color": v["kv_light"], "mid.light.color": v["kv_light"],
        "dark.color": v["kv_dark"], "mid.color": v["kv_mid"],
        "highlight.color": v["kv_hl"], "inactive.highlight.color": v["kv_hl_inactive"],
        "text.color": v["kv_text"], "window.text.color": v["kv_text"],
        "button.text.color": v["kv_text"], "disabled.text.color": v["kv_disabled"],
        "highlight.text.color": v["kv_hl_text"], "link.color": v["kv_link"],
        # Mojave's own colors for inactive windows are solid grays: an inactive
        # window lost its glass (views turned 80-100 % opaque) and Mojave Dark
        # put near-black text on the accent selection. Inactive = active.
        "inactive.window.color": v["kv_window"], "inactive.base.color": v["kv_base_color"],
        "inactive.alt.base.color": v["kv_alt"],
        "inactive.text.color": v["kv_text"], "inactive.window.text.color": v["kv_text"],
        "inactive.highlight.text.color": v["kv_hl_text"],
        "translucent_windows": "true", "blurring": "true", "popup_blurring": "true",
        "reduce_window_opacity": str(v["kv_window_opacity"]),
        "reduce_menu_opacity": str(v["kv_menu_opacity"]),
        "transparent_dolphin_view": "true",
        "menu_shadow_depth": str(md),
        "tooltip_shadow_depth": str(td),
        "group_toolbar_buttons": "false",
        "comment": f"PrismGlass {var} — blurred glass (based on {base})",
    }
    for k, val in sets.items():
        pat = re.compile(rf"^{re.escape(k)}=.*$", re.M)
        if pat.search(cfg):
            cfg = pat.sub(f"{k}={val}", cfg, count=1)
        else:  # add to [%General] or [GeneralColors]
            sect = "[GeneralColors]" if k.endswith(".color") else "[%General]"
            cfg = cfg.replace(sect, f"{sect}\n{k}={val}", 1)
    # KDE QML apps: their QML part is always opaque, so a glass-only QWidget strip
    # (the System Settings button bar) would stand out — keep them uniform
    extra = ",file-sorter-app,python3,python3.14,obs,krita,blender,systemsettings,kinfocenter"
    cfg = re.sub(r"^(opaque=.*)$", lambda m: m.group(1) + extra, cfg, count=1, flags=re.M)
    for sec, kv in kv_sections.items():
        for k, val in kv.items():
            cfg = kv_set_section(cfg, sec, k, val)
    (d / f"{name}.kvconfig").write_text(cfg)


# ======================================================== Look and Feel =====
def build_lnf(var, v):
    name = f"org.prismglass.{var.lower()}"
    root = SHARE / "plasma/look-and-feel" / name
    if root.exists():
        shutil.rmtree(root)
    write(root / "metadata.json", json.dumps({
        "KPackageStructure": "Plasma/LookAndFeel",
        "KPlugin": {"Authors": [{"Name": "PrismGlass"}], "Category": "",
                    "Description": f"PrismGlass {var}: glass, blur, traffic lights",
                    "Id": name, "License": "GPL-3.0", "Name": f"PrismGlass {var}",
                    "Version": "1.0", "Website": ""},
        "X-Plasma-APIVersion": "2"}, ensure_ascii=False, indent=2))
    style = "kvantum-dark" if var == "Dark" else "kvantum"
    icons = f"PrismGlass-{var}-Icons"
    write(root / "contents/defaults", f"""[kdeglobals][KDE]
widgetStyle={style}

[kdeglobals][Icons]
Theme={icons}

[kdeglobals][General]
ColorScheme=PrismGlass{var}

[plasmarc][Theme]
name=PrismGlass-{var}

[kwinrc][org.kde.kdecoration2]
library=org.kde.kwin.aurorae
theme=__aurorae__svg__PrismGlass-{var}
ButtonsOnLeft={window_buttons()[0]}
ButtonsOnRight={window_buttons()[1]}
BorderSize=None
BorderSizeAuto=false
""")
    prev = Path(__file__).parent / f"preview-{var}.png"
    if prev.exists():
        (root / "contents/previews").mkdir(parents=True, exist_ok=True)
        shutil.copy(prev, root / "contents/previews/preview.png")
        shutil.copy(prev, root / "contents/previews/fullscreenpreview.jpg")


# =============================================================== Icons =======
# An overlay over Big Sur: monochrome tray icons (network, sound, Bluetooth,
# battery, notifications) come from Breeze — they are recolored to the theme's
# text color. Mkos draws them dark, invisible on dark glass.
ICON_BASE = {"Dark": "Mkos-Big-Sur-Panel-white", "Light": "Mkos-Big-Sur"}
ICON_PATTERNS = re.compile(
    r"^(network-|audio-volume|audio-input-microphone|bluetooth|battery|"
    r"notification|update-|system-suspend|media-playback|microphone-sensitivity|"
    r"preferences-desktop-notification|kdeconnect|input-keyboard-virtual)")


def build_icons(var):
    name = f"PrismGlass-{var}-Icons"
    root = SHARE / "icons" / name
    if root.exists():
        shutil.rmtree(root)
    src = Path("/usr/share/icons/breeze/status")
    dirs = []
    for size in ("16", "22", "24"):
        sd = src / size
        if not sd.is_dir():
            continue
        dd = root / "status" / size
        dd.mkdir(parents=True, exist_ok=True)
        for f in sd.iterdir():
            if f.suffix == ".svg" and ICON_PATTERNS.match(f.name):
                shutil.copy(f, dd / f.name, follow_symlinks=True)
        dirs.append((f"status/{size}", size))
    # small action icons (toolbars, menus) are monochrome Breeze,
    # recolored to the theme, like SF Symbols on macOS
    for size in ("16", "22", "24"):
        sd = Path("/usr/share/icons/breeze/actions") / size
        if sd.is_dir():
            (root / "actions").mkdir(parents=True, exist_ok=True)
            (root / "actions" / size).symlink_to(sd)
            dirs.append((f"actions/{size}", size))
    import importlib.util
    spec = importlib.util.spec_from_file_location("icons_glass", Path(__file__).parent / "icons_glass.py")
    ig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ig)
    acc = ACCENTS.get(rc_get("Color", "Accent", "blue"), ACCENTS["blue"])[1]
    tint = acc if rc_bool("Color", "TintFolders", True) else ACCENTS["blue"][1]
    glass_dir = ig.build_glass_icons(root, tint)
    idx = (f"[Icon Theme]\nName=PrismGlass {var} Icons\n"
           f"Comment=Big Sur + recolorable Breeze tray icons\n"
           f"Inherits={ICON_BASE[var]},breeze{'-dark' if var == 'Dark' else ''},hicolor\n"
           f"FollowsColorScheme=true\nHidden=false\n"
           f"Directories={','.join(d for d, _ in dirs)}\n\n")
    for d, size in dirs:
        if d.startswith("actions"):
            idx += f"[{d}]\nSize={size}\nContext=Actions\nType=Fixed\n\n"
        else:
            idx += f"[{d}]\nSize={size}\nContext=Status\nType=Scalable\nMinSize={size}\nMaxSize=256\n\n"
    idx = idx.replace("Directories=", f"Directories={glass_dir[0]},", 1)
    idx += (f"[{glass_dir[0]}]\nSize=64\nContext={glass_dir[1]}\nType=Scalable\n"
            f"MinSize=16\nMaxSize=512\n\n")
    write(root / "index.theme", idx)


GTK4_CSS = """@import 'colors.css';
/* PrismGlass: libadwaita (GTK4) takes its colors from the KDE scheme.
   KDE regenerates colors.css when the light/dark scheme changes,
   so GTK4 apps switch together with the theme. */
@define-color accent_bg_color @theme_selected_bg_color_breeze;
@define-color accent_fg_color @theme_selected_fg_color_breeze;
@define-color accent_color @theme_selected_bg_color_breeze;
@define-color window_bg_color @theme_bg_color_breeze;
@define-color window_fg_color @theme_fg_color_breeze;
@define-color view_bg_color @theme_base_color_breeze;
@define-color view_fg_color @theme_text_color_breeze;
@define-color headerbar_bg_color @theme_header_background_breeze;
@define-color headerbar_fg_color @theme_header_foreground_breeze;
@define-color headerbar_border_color @borders_breeze;
@define-color headerbar_backdrop_color @theme_header_background_backdrop_breeze;
@define-color headerbar_shade_color alpha(black, 0.25);
@define-color sidebar_bg_color @theme_bg_color_breeze;
@define-color sidebar_fg_color @theme_fg_color_breeze;
@define-color sidebar_backdrop_color @theme_unfocused_bg_color_breeze;
@define-color secondary_sidebar_bg_color @theme_bg_color_breeze;
@define-color secondary_sidebar_fg_color @theme_fg_color_breeze;
@define-color card_bg_color alpha(@theme_fg_color_breeze, 0.05);
@define-color card_fg_color @theme_fg_color_breeze;
@define-color card_shade_color alpha(black, 0.2);
@define-color dialog_bg_color @theme_bg_color_breeze;
@define-color dialog_fg_color @theme_fg_color_breeze;
@define-color popover_bg_color @theme_base_color_breeze;
@define-color popover_fg_color @theme_text_color_breeze;
@define-color thumbnail_bg_color @theme_base_color_breeze;
@define-color thumbnail_fg_color @theme_text_color_breeze;
@define-color destructive_bg_color @error_color_breeze;
@define-color destructive_color @error_color_breeze;
@define-color success_bg_color @success_color_breeze;
@define-color success_color @success_color_breeze;
@define-color warning_bg_color @warning_color_breeze;
@define-color warning_color @warning_color_breeze;
@define-color error_bg_color @error_color_breeze;
@define-color error_color @error_color_breeze;
"""


def build_gtk():
    for ver in ("gtk-3.0", "gtk-4.0"):
        d = HOME / ".config" / ver
        d.mkdir(parents=True, exist_ok=True)
        css = d / "gtk.css"
        if css.exists() and not (d / "gtk.css.before-prismglass").exists():
            shutil.copy(css, d / "gtk.css.before-prismglass")
        css.write_text(GTK4_CSS if ver == "gtk-4.0" else "@import 'colors.css';\n")


# ============================================================== Konsole ======
# Konsole paints the terminal background itself: a scheme with Opacity and
# Blur gives it the same glass as the other windows.
KONSOLE_COLORS = {
    "Dark": {"Background": "22,24,32", "Foreground": "236,239,245",
             "pal": ["35,38,48", "237,21,21", "17,209,22", "246,116,0", "29,153,243", "155,89,182", "26,188,156", "236,239,245"],
             "hi":  ["127,140,141", "192,57,43", "28,220,154", "253,188,75", "61,174,233", "142,68,173", "22,160,133", "255,255,255"]},
    "Light": {"Background": "246,247,251", "Foreground": "28,30,36",
              "pal": ["28,30,36", "192,28,40", "38,135,52", "176,110,0", "28,104,212", "133,64,170", "18,132,136", "200,204,212"],
              "hi":  ["90,96,108", "224,52,62", "52,170,72", "206,140,10", "60,130,240", "160,90,200", "34,160,164", "246,247,251"]},
}


def build_konsole(tw):
    d = SHARE / "konsole"
    opacity = round(max(0.35, 1 - tw * 0.6 / 100), 2)    # 50 -> 0.70, 75 -> 0.55
    for var, c in KONSOLE_COLORS.items():
        out = [f"[Background]\nColor={c['Background']}\n",
               f"[BackgroundIntense]\nColor={c['Background']}\n",
               f"[Foreground]\nColor={c['Foreground']}\n",
               f"[ForegroundIntense]\nColor={c['Foreground']}\n"]
        for i in range(8):
            out.append(f"[Color{i}]\nColor={c['pal'][i]}\n")
            out.append(f"[Color{i}Intense]\nColor={c['hi'][i]}\n")
        out.append(f"[General]\nBlur=true\nColorRandomization=false\n"
                   f"Description=PrismGlass {var}\nOpacity={opacity}\nWallpaper=\n")
        write(d / f"PrismGlass{var}.colorscheme", "\n".join(out))
    mode = rc_get("Color", "Mode", "keep")
    if mode not in ("dark", "light"):
        import subprocess
        cs = subprocess.run(["kreadconfig6", "--file", "kdeglobals", "--group", "General",
                             "--key", "ColorScheme"], capture_output=True, text=True).stdout
        mode = "dark" if "Dark" in cs else "light"
    write(d / "PrismGlass.profile",
          f"[Appearance]\nColorScheme=PrismGlass{mode.capitalize()}\n\n"
          "[General]\nName=PrismGlass\nParent=FALLBACK/\n")
    # the default profile: only when the user has not picked one of their own
    rc = HOME / ".config/konsolerc"
    import configparser
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    try:
        cp.read(rc)
    except configparser.Error:
        return
    cur = cp.get("Desktop Entry", "DefaultProfile", fallback="")
    if cur in ("", "PrismGlass.profile"):
        import subprocess
        subprocess.run(["kwriteconfig6", "--file", "konsolerc", "--group", "Desktop Entry",
                        "--key", "DefaultProfile", "PrismGlass.profile"])


# ======================================================== settings ==========
# ~/.config/prismglassrc, [Glass] Transparency=0..100 (50 is the default look).
# Edited by PrismGlass Settings (prismglass-settings.py).
RC = HOME / ".config/prismglassrc"


def rc_get(section, key, default):
    import configparser
    cp = configparser.ConfigParser()
    cp.optionxform = str
    try:
        cp.read(RC)
        return cp.get(section, key, fallback=str(default))
    except configparser.Error:
        return str(default)


def rc_bool(section, key, default):
    return rc_get(section, key, "true" if default else "false").strip().lower() == "true"


# macOS-like accent colors: (for the dark variant, for the light one)
ACCENTS = {
    "blue": ((76, 141, 255), (47, 123, 245)),
    "purple": ((175, 110, 255), (140, 80, 230)),
    "pink": ((255, 100, 170), (228, 62, 140)),
    "red": ((255, 92, 98), (222, 52, 62)),
    "orange": ((255, 152, 52), (238, 120, 20)),
    "yellow": ((255, 204, 40), (214, 158, 0)),
    "green": ((62, 200, 104), (36, 160, 74)),
    "graphite": ((150, 156, 168), (112, 118, 130)),
}


def apply_accent(v, var, name):
    pair = ACCENTS.get(name, ACCENTS["blue"])
    c = pair[0] if var == "Dark" else pair[1]
    hov = tuple(min(255, int(x + (255 - x) * 0.25)) for x in c)
    hexc = "#%02x%02x%02x" % c
    bg = (30, 32, 40) if var == "Dark" else (240, 242, 246)
    mid = tuple(int((a + b) / 2) for a, b in zip(c, bg))
    v = dict(v)
    v["accent"] = ",".join(map(str, c))
    v["accent_hover"] = ",".join(map(str, hov))
    v["kv_hl"] = hexc
    v["kv_hl_inactive"] = "#%02x%02x%02x" % mid
    return v


def button_size():
    sz = {"small": 12, "medium": 14, "large": 17, "xlarge": 20}
    n = sz.get(rc_get("Windows", "ButtonSize", "medium"), 14)
    return n + 6 if rc_get("Windows", "ButtonStyle", "traffic") == "tiles" else n


def window_buttons():
    """(ButtonsOnLeft, ButtonsOnRight) from the [Windows] settings."""
    mn = rc_bool("Windows", "ShowMinimize", True)
    mx = rc_bool("Windows", "ShowMaximize", True)
    if rc_get("Windows", "ButtonsSide", "left") == "right":
        return "", ("I" if mn else "") + ("A" if mx else "") + "X"
    return "X" + ("I" if mn else "") + ("A" if mx else ""), ""


def read_transparency():
    import configparser
    cp = configparser.ConfigParser()
    cp.optionxform = str
    try:
        cp.read(RC)
        t = int(cp.get("Glass", "Transparency", fallback="50"))
    except (ValueError, configparser.Error):
        t = 50
    return max(0, min(100, t))


def apply_transparency(v, t):
    """t=50 — unchanged; 100 — almost clear; 0 — almost solid."""
    k = (100 - t) / 50.0           # opacity multiplier: 2 … 0

    def a(c):
        return c[:3] + (round(max(0.04, min(0.97, c[3] * k)), 3),)
    v = dict(v)
    for key in ("fill", "fill_top", "title", "title_top", "title_inactive"):
        v[key] = a(v[key])
    # Kvantum: how many percent more transparent windows are (0 — solid)
    v["kv_window_opacity"] = max(0, min(90, round(v["kv_window_opacity"] * t / 50)))
    v["kv_menu_opacity"] = max(0, min(80, round(v["kv_menu_opacity"] * t / 50)))
    base = int(v["kv_base_color"][7:9], 16) / 255
    v["kv_base_color"] = v["kv_base_color"][:7] + "%02x" % round(255 * max(0.3, min(1, base * (k if k < 1 else 1 + (k - 1) * 0.15))))
    return v


def read_part(key, fallback):
    try:
        return max(0, min(100, int(rc_get("Glass", key, fallback))))
    except ValueError:
        return fallback


if __name__ == "__main__":
    try:
        SHADOW_K = max(0, min(150, int(rc_get("Windows", "Shadow", "100")))) / 100
    except ValueError:
        SHADOW_K = 1.0
    P = round(30 * min(SHADOW_K, 1.0) + 10 * max(0, SHADOW_K - 1.0)) if SHADOW_K > 0 else 0
    P = round(P * (1 + depth_levels()[0]))   # the active window is closer to the light — wider shadow
    # big buttons make the title bar taller than TH: the drawn title must match
    # the real one, or a see-through strip is left between the title and the window
    TOP = TT + max(TH, button_size() + 2) + TB   # + ButtonMarginTop
    T = read_transparency()                       # the former shared level
    TW = read_part("TransparencyWindows", T)      # windows: title bars, Kvantum, apps
    TP = read_part("TransparencyPanel", T)        # panel and desktop widgets
    TM = read_part("TransparencyMenus", T)        # menus, popups, tooltips
    build_gtk()
    build_konsole(TW)
    for var, v0 in VARIANTS.items():
        acc = rc_get("Color", "Accent", "blue")
        v = apply_accent(apply_transparency(v0, TW), var, acc)
        vp = apply_accent(apply_transparency(v0, TP), var, acc)
        vm = apply_accent(apply_transparency(v0, TM), var, acc)
        v["kv_menu_opacity"] = vm["kv_menu_opacity"]
        build_plasma(var, vp, vm)
        build_colorscheme(var, v)
        build_aurorae(var, v)
        build_kvantum(var, v)
        build_lnf(var, v)
        build_icons(var)
        print(f"PrismGlass {var}: done")
    kvc = KV_DIR / "kvantum.kvconfig"
    kvb = KV_DIR / "kvantum.kvconfig.before-prismglass"
    if kvc.exists() and not kvb.exists() and "theme=PrismGlass" not in kvc.read_text(errors="replace"):
        shutil.copy(kvc, kvb)   # uninstall.sh puts the user's own Kvantum theme back
    kvc.write_text("[General]\ntheme=PrismGlass\n")
    print("Kvantum: theme=PrismGlass (the dark variant is picked by the kvantum-dark style)")
    print(f"Transparency: windows {TW}, panel {TP}, menus {TM}")
