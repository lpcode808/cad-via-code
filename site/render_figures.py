#!/usr/bin/env python3
"""Draw the lesson figures in assets/figures/ as SVG. Standard library only.
assets/figures/figures.json says which lesson each figure explains, with its alt text and caption. The SVGs are committed, so the site build never
needs this. Run it only after editing a figure.
Rules: angles and proportions are computed, gaps are drawn oversized, and any number shown comes from the lesson.
Usage: python3 render_figures.py"""
import math, pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent / 'draft' if (HERE.parent / 'draft').is_dir() else HERE.parent
OUT = ROOT / 'assets' / 'figures'
W = 480                       # every figure is this wide, so 16 px text stays near 12 px on a phone
BG, INK, SOFT, RULE = '#0f1722', '#efe9dc', '#b4bdc9', '#3b5a7a'
PART, EDGE, PART2 = '#2c4460', '#9dbbd8', '#6b4a2f'
EDGE2, GOOD, BAD, WARN = '#e3b27a', '#7fcf98', '#f0806a', '#e2bd62'

# ---------- helpers ----------
def f(v): return f'{v:.2f}'.rstrip('0').rstrip('.')
def pts(p): return ' '.join(f'{f(x)},{f(y)}' for x, y in p)
def poly(p, fill=PART, stroke=EDGE, sw=1.5, extra=''): return f'<polygon points="{pts(p)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" {extra}/>'
def path(d, fill=PART, stroke=EDGE, sw=1.5, extra=''): return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" {extra}/>'
def rect(x, y, w, h, fill=PART, stroke=EDGE, sw=1.5, rx=0, extra=''): return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>'
def circ(x, y, r, fill=PART, stroke=EDGE, sw=1.5, extra=''): return f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>'
def line(x1, y1, x2, y2, c=INK, sw=1.5, dash='', arrow=''):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    a = {'': '', 'end': f' marker-end="url(#a{c[1:]})"', 'both': f' marker-end="url(#a{c[1:]})" marker-start="url(#a{c[1:]})"'}[arrow]
    return f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" stroke="{c}" stroke-width="{sw}"{d}{a}/>'
def text(x, y, s, size=16, c=INK, anchor='middle', weight=400):
    s = s.replace('&', '&amp;').replace('<', '&lt;')
    return f'<text x="{f(x)}" y="{f(y)}" font-size="{size}" fill="{c}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'
def lines(x, y, rows, c=SOFT, size=16, anchor='middle'): return ''.join(text(x, y + 20 * i, r, size, c, anchor) for i, r in enumerate(rows))
def head(x, title, ok=None, y=30):
    """Panel title with a tick or a cross, so colour is never the only signal."""
    if ok is None: return text(x, y, title, 17, INK, weight=700)
    w = 17 * sum(.29 if ch in " iljtf.:,'-" else .86 if ch in 'mwMW' else .7 if ch.isupper() else .57 for ch in title); mx = x - w / 2 - 6; c = GOOD if ok else BAD
    mark = f'M{f(mx-5)},{y-6} l3.6,4 l7,-8' if ok else f'M{f(mx-4.5)},{y-10.5} l9,9 M{f(mx+4.5)},{y-10.5} l-9,9'
    return circ(mx, y - 6, 10, 'none', c, 1.8) + path(mark, 'none', c, 2.2) + text(x + 11, y, title, 17, INK, weight=700)
def bed(x, y, w): return rect(x, y, w, 7, '#55606e', 'none', 0) + ''
def split(h, n=2, foot=14): return ''.join(line(W * i / n, 14, W * i / n, h - foot, RULE, 1) for i in range(1, n))
def arc(cx, cy, r, a0, a1, c=WARN, sw=2):
    """Arc between two angles measured clockwise from straight up."""
    p = lambda a: (cx + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a)))
    (x0, y0), (x1, y1) = p(a0), p(a1)
    return f'<path d="M{f(x0)},{f(y0)} A{r},{r} 0 0 1 {f(x1)},{f(y1)}" fill="none" stroke="{c}" stroke-width="{sw}"/>'
FIGS = {}
def fig(name, h):
    def deco(fn): FIGS[name] = (h, fn); return fn
    return deco

# ---------- stage 1 and 2 ----------
@fig('contact_patch', 262)
def _():
    o = [split(262)]
    base, com = 190, 92
    for cx, half, title, ok, note in ((120, 15, 'Short foot', False, 'Tips after a small lean'), (360, 34, 'Longer foot', True, 'Takes a bigger lean')):
        a = math.degrees(math.atan2(half, base - com))
        o += [head(cx, title, ok), bed(cx - 80, base, 160),
              path(f'M{cx-half},{base} C{cx-half},{base-26} {cx-13},{base-30} {cx-14},{base-52} C{cx-36},{base-80} {cx-32},{base-132} {cx},{base-134} C{cx+32},{base-132} {cx+36},{base-80} {cx+14},{base-52} C{cx+13},{base-30} {cx+half},{base-26} {cx+half},{base} Z'),
              line(cx - half, base, cx + half, base, WARN, 5),
              line(cx + half, base, cx + half, com - 32, SOFT, 1.2, '4 4'), line(cx + half, base, cx, com, WARN, 1.8), circ(cx, com, 5.5, INK, BG, 1.5),
              arc(cx + half, base, 84, -a, 0), text(cx, 236, note, 16, SOFT)]
    return o

@fig('tool_layers', 318)
def _():
    o = [text(76, 28, 'The job', 16, SOFT), text(240, 28, 'Use', 16, SOFT), text(400, 28, 'You get', 16, SOFT)]
    rows = [(('Part with', 'dimensions'), ('build123d', 'or CadQuery'), ('exact solid,', 'STEP')), (('Quick shapes,', 'readable code'), ('OpenSCAD',), ('triangle mesh,', 'STL')),
            (('Organic form,', 'repair, render'), ('Blender',), ('triangle mesh,', 'pictures')), (('Checks, clean', 'booleans'), ('trimesh and', 'Manifold'), ('measured', 'numbers'))]
    for i, r in enumerate(rows):
        y = 44 + i * 68
        for x, w, t, fill, c in ((8, 136, r[0], '#1a2433', INK), (176, 128, r[1], PART, INK), (336, 136, r[2], '#1a2433', INK)):
            o += [rect(x, y, w, 54, fill, RULE if fill != PART else EDGE, 1.5, 4), lines(x + w / 2, y + (33 if len(t) == 1 else 23), t, c)]
        o += [line(147, y + 27, 168, y + 27, SOFT, 1.8, arrow='end'), line(307, y + 27, 328, y + 27, SOFT, 1.8, arrow='end')]
    return o

@fig('stl_units', 262)
def _():
    s = 178; small = s / 25.4                 # true ratio
    return [rect(24, 42, s, s, PART, EDGE), text(24 + s / 2, 124, 'You meant', 16, SOFT), text(24 + s / 2, 148, '1 inch', 20, INK, weight=700),
            rect(292, 42 + s - small, small, small, WARN, 'none', 0), line(258, 42 + s, 340, 42 + s, RULE, 1.5),
            line(330, 172, 304, 42 + s - small - 5, SOFT, 1.5, arrow='end'), text(352, 140, 'The slicer reads', 16, SOFT), text(352, 163, '1 mm', 20, WARN, weight=700),
            text(352, 66, 'The STL only says', 16, SOFT), text(352, 94, '1', 26, INK, weight=700), text(240, 248, 'Same file, 25.4 times too small. Drawn to scale.', 16, SOFT)]

# ---------- stage 3 ----------
@fig('cutter_overshoot', 268)
def _():
    o = [split(268)]
    for cx, over, title, ok, n in ((120, 0, 'Flush cutter', False, ('Faces coincide:', 'a thin skin can stay')), (360, 16, 'Overshoot 1 mm', True, ('The cutter passes', 'both faces: clean hole'))):
        t, b = 88, 168
        o += [head(cx, title, ok), rect(cx - 88, t, 56, b - t), rect(cx + 32, t, 56, b - t)]
        if not ok: o += [line(cx - 32, t, cx + 32, t, BAD, 4), line(cx - 32, b, cx + 32, b, BAD, 4)]
        o += [rect(cx - 32, t - over, 64, b - t + 2 * over, 'none', WARN, 2, 0, 'stroke-dasharray="6 4"'), text(cx, 133, 'cutter', 16, WARN), lines(cx, 222, n)]
    return o

def clip_above(p, y):
    """Part of polygon p above height y (Sutherland-Hodgman)."""
    out = []
    for i, a in enumerate(p):
        b = p[(i + 1) % len(p)]
        if a[1] <= y: out.append(a)
        if (a[1] < y) != (b[1] < y):
            t = (y - a[1]) / (b[1] - a[1]); out.append((a[0] + t * (b[0] - a[0]), y))
    return out
@fig('pose_walk', 268)
def _():
    o = [split(268, 3)]
    L, t, piv, ceil = 78, 74, 178, 97
    for i, (ang, title, ok, n) in enumerate(((0, 'Closed', True, 'clear'), (26, 'Part way', False, 'collides'), (90, 'Open', True, 'clear'))):
        cx = 80 + 160 * i - (0 if ang < 90 else 34); a = math.radians(ang)
        p = [(cx + x * math.cos(a) - y * math.sin(a), piv + x * math.sin(a) + y * math.cos(a)) for x, y in ((-t / 2, 0), (-t / 2, -L), (t / 2, -L), (t / 2, 0))]
        c0 = 80 + 160 * i
        o += [head(c0, title, ok), rect(c0 - 66, 62, 132, ceil - 62, PART2, EDGE2), poly(p)]
        hit = clip_above(p, ceil)
        if len(hit) > 2: o += [poly(hit, BAD, BAD, 2)]
        o += [circ(cx, piv, 5, INK, BG), text(c0, 246, n, 16, SOFT)]
    return o

def extrude(shape, n, fill, dark, edge):
    """Stack shifted copies of a shape to fake an extrusion. shape(dx, dy, fill, stroke) -> svg."""
    return [shape(0, 0, dark, edge)] + [shape(0, -k, dark, dark) for k in range(1, n)] + [shape(0, -n, fill, edge)]
@fig('svg_to_bodies', 268)
def _():
    iso = lambda x, y, z=0: (x + .45 * y, z - .5 * y)
    def ring(cx, cy):
        def s(dx, dy, fl, st):
            sq = [iso(x, y) for x, y in ((-62, -62), (62, -62), (62, 62), (-62, 62))]; c = [iso(34 * math.cos(q * math.pi / 24), 34 * math.sin(q * math.pi / 24)) for q in range(48)]
            m = lambda P: 'M' + ' L'.join(f'{f(cx+dx+x)},{f(cy+dy+y)}' for x, y in P) + ' Z'
            return path(m(sq) + m(c), fl, st, 1.2, 'fill-rule="evenodd"')
        return s
    def disc(cx, cy):
        return lambda dx, dy, fl, st: poly([(cx + dx + iso(33 * math.cos(q * math.pi / 24), 33 * math.sin(q * math.pi / 24))[0], cy + dy + iso(33 * math.cos(q * math.pi / 24), 33 * math.sin(q * math.pi / 24))[1]) for q in range(48)], fl, st, 1.2)
    return [split(268), head(120, 'SVG: two fills'), rect(58, 62, 124, 124, PART, EDGE), circ(120, 124, 34, PART2, EDGE2), lines(120, 222, ('Millimetre units,', 'text as outlines')),
            head(360, 'Solids: one per fill'), *extrude(ring(360, 167), 18, '#36557a', '#22374f', EDGE), *extrude(disc(360, 93), 18, '#855c3a', '#553a24', EDGE2),
            lines(360, 222, ('Two bodies, so each', 'can take a colour'))]

@fig('voxel_pitch', 276)
def _():
    cw, ch, x0, y0, nx, ny = 32, 16, 72, 52, 8, 8     # 0.4 by 0.2 mm cells, true proportion
    o = []
    for r in range(ny):
        for c in range(nx):
            cut = r < 2 and 2 <= c < 5
            o.append(rect(x0 + c * cw, y0 + r * ch, cw, ch, 'none' if cut else PART, '#54708e' if not cut else '#2a3b50', 1))
    o += [line(x0 + 2 * cw, y0 - 12, x0 + 5 * cw, y0 - 12, WARN, 1.8, arrow='both'), text(x0 + 3.5 * cw, y0 - 22, 'stroke 1.2 mm = 3 cells', 16, WARN),
          line(x0 + nx * cw + 9, y0 + 1, x0 + nx * cw + 9, y0 + 2 * ch - 1, WARN, 3), text(x0 + nx * cw + 18, y0 + 21, 'cut = 2 layers', 16, WARN, 'start'),
          rect(x0, y0 + (ny - 1) * ch, cw, ch, WARN, BG, 1), text(x0 - 6, y0 + ny * ch - 2, '0.2 mm', 16, INK, 'end'), text(x0 + cw / 2 + 4, y0 + ny * ch + 20, '0.4 mm', 16, INK),
          rect(x0 + 2 * cw + 1, y0 + 4 * ch + 1, 3 * cw - 2, 2 * ch - 2, PART, 'none', 0), text(x0 + 3.5 * cw, y0 + 5 * ch + 5, 'solid behind', 16, INK), text(240, 236, 'One cell is one line wide and one layer tall,', 16, SOFT), text(240, 257, 'so a cut never ends half a cell.', 16, SOFT)]
    return o

# ---------- stage 4 ----------
@fig('ray_thickness', 262)
def _():
    o = [split(262)]
    for cx, ok, title, n in ((120, True, 'Far side: count it', ('The two faces point', 'opposite ways')), (360, False, 'Graze: ignore it', ('The ray clips the side', 'of an engraved letter'))):
        x, y = cx - 85, 78
        o += [head(cx, title, ok), path(f'M{x},{y} h62 v32 h34 v-32 h74 v80 h-170 Z')]
        if ok: o += [line(cx + 48, y - 14, cx + 48, y + 74, GOOD, 2.4, arrow='end'), circ(cx + 48, y, 4, GOOD, BG), circ(cx + 48, y + 80, 4, GOOD, BG), text(cx + 6, y + 60, 'real wall', 16, INK)]
        else: o += [line(x + 34, y - 16, x + 60, y + 20, BAD, 2.4, arrow='end'), circ(x + 62, y + 22, 4, BAD, BG), text(cx, y + 64, 'false thin wall', 16, BAD)]
        o += [lines(cx, 210, n)]
    return o

@fig('midair_start', 268)
def _():
    o = [split(268)]
    for cx, ok, title, n in ((120, False, 'Starts in mid-air', ('This layer has nothing', 'under it')), (360, True, 'Solid underneath', ('Every layer rests on', 'the one below'))):
        o += [head(cx, title, ok), bed(cx - 88, 196, 176)]
        step = 12 * math.tan(math.radians(40))    # the arm grows by 40 degrees from vertical, so it needs no support
        for k in range(11):                       # layers from the bed up
            y, arm = 196 - 12 * (k + 1), max(0, k - 3) * step
            o.append(rect(cx - 74, y, 40 + arm, 12, PART, EDGE, 1))
            edge = cx - 34 + arm; tip = max(edge, cx + 12)
            if tip < cx + 40 and (ok or k >= 4): o.append(rect(tip, y, cx + 40 - tip, 12, BAD if k == 4 and not ok else PART, BAD if k == 4 and not ok else EDGE, 1))
        if not ok: o += [line(cx + 26, 172, cx + 26, 152, BAD, 1.8, arrow='end'), text(cx + 26, 189, 'air', 16, BAD)]
        o += [lines(cx, 226, n)]
    return o

@fig('polygon_hole', 262)
def _():
    cx, cy, r, n = 130, 122, 82, 8
    P = [(cx + r * math.cos((i + .5) * 2 * math.pi / n), cy + r * math.sin((i + .5) * 2 * math.pi / n)) for i in range(n)]
    a = r * math.cos(math.pi / n)
    return [circ(cx, cy, r, BAD, 'none', 0, 'fill-opacity="0.45"'), poly(P, BG, EDGE, 2), circ(cx, cy, r, 'none', INK, 1.6, 'stroke-dasharray="5 4"'),
            line(cx - a + 3, cy, cx + a - 3, cy, WARN, 2, arrow='both'), text(cx, cy - 10, 'd × cos(π/n)', 16, WARN),
            text(240, 66, 'Dashed: the circle you drew', 16, INK, 'start'), text(240, 98, 'Solid: the mesh, n flat sides', 16, EDGE, 'start'), text(240, 130, 'Red: hole you lost', 16, BAD, 'start'),
            text(240, 168, 'Then the printer closes', 16, SOFT, 'start'), text(240, 189, 'it by a bit more.', 16, SOFT, 'start'), text(240, 244, '8 sides, so you can see it. A real mesh uses many more.', 16, SOFT)]

# ---------- stage 5 ----------
@fig('overhang_angle', 276)
def _():
    o = [split(276, foot=44)]
    for cx, a, ok, title, n in ((120, 40, True, 'Design to 40°', 'Room for error'), (360, 45, False, 'Not to 45°', 'Already on the limit')):
        base, k, lh = 186, 11, 11; x = cx - 72; s = math.tan(math.radians(a)) * lh; c = GOOD if ok else BAD
        o += [head(cx, title, ok), bed(cx - 88, base, 176)]
        o += [rect(x + s * i, base - lh * (i + 1), 34, lh, PART, EDGE, 1) for i in range(k)]
        px = x + 34; H = lh * k
        o += [line(px, base, px, base - H, SOFT, 1.4, '4 4'), line(px, base, px + math.tan(math.radians(a)) * H, base - H, c, 2.2), arc(px, base, 58, 0, a, c, 2), text(px + 58, base - 26, f'{a}°', 20, c, weight=700), text(cx, 220, n, 16, SOFT)]
    return o + [text(240, 254, 'Measure from vertical. From horizontal, 40° reads as 50°.', 16, INK)]

@fig('elephant_foot', 268)
def _():
    o = [split(268)]
    for cx, ok, title, n in ((120, False, 'Square edge', ('The squashed first layer', 'sticks out past the wall')), (360, True, 'Small chamfer', ('The squash stays', 'inside the outline'))):
        b, l, r = 186, cx - 80, cx + 28; c = 0 if not ok else 20
        o += [head(cx, title, ok), bed(cx - 88, b, 176)]
        o += [path(f'M{l},{b} V62 H{r} V{b-c} L{r-c},{b} Z')]
        x = r - c
        o += [path(f'M{x},{b-13} C{x+12},{b-13} {x+17},{b-9} {x+17},{b} H{x} Z', WARN if ok else BAD, 'none', 0), line(r, 54, r, b, SOFT, 1.4, '4 4'), text(r + 8, 76, 'outline', 16, SOFT, 'start')]
        if ok: o += [text(r + 8, b - 24, '0.4 mm', 16, INK, 'start')]
        o += [lines(cx, 222, n)]
    return o

@fig('teardrop_hole', 268)
def _():
    o = [split(268)]; cy, r, a = 128, 38, math.radians(40)
    for cx, ok, title, n in ((120, False, 'Round hole', ('Flat top: this part', 'prints over air')), (360, True, 'Teardrop roof', ('Both roof faces stay', '40° from vertical'))):
        o += [head(cx, title, ok), rect(cx - 82, 50, 164, 142)]
        if ok:
            tx, ty, ap = r * math.cos(a), r * math.sin(a), r / math.sin(a)     # tangent points and apex, exact
            o += [path(f'M{f(cx-tx)},{f(cy-ty)} L{f(cx)},{f(cy-ap)} L{f(cx+tx)},{f(cy-ty)} A{r},{r} 0 1 1 {f(cx-tx)},{f(cy-ty)} Z', BG, EDGE), line(cx - tx, cy - ty, cx, cy - ap, GOOD, 3.5), line(cx, cy - ap, cx + tx, cy - ty, GOOD, 3.5)]
        else:
            q = math.radians(45); dx, dy = r * math.sin(q), r * math.cos(q)    # steeper than 45 degrees from vertical
            o += [circ(cx, cy, r, BG, EDGE), f'<path d="M{f(cx-dx)},{f(cy-dy)} A{r},{r} 0 0 1 {f(cx+dx)},{f(cy-dy)}" fill="none" stroke="{BAD}" stroke-width="4"/>']
        o += [lines(cx, 222, n)]
    return o

@fig('load_layers', 262)
def _():
    o = [split(262)]
    o += [head(120, 'Across the layers', False)] + [rect(80, 86 + 12 * i, 80, 12, PART, EDGE, 1) for i in range(4)] + [rect(80, 142 + 12 * i, 80, 12, PART, EDGE, 1) for i in range(4)]
    o += [line(120, 82, 120, 52, BAD, 3, arrow='end'), line(120, 194, 120, 218, BAD, 3, arrow='end'), line(72, 138, 168, 138, BAD, 2, '5 4'), text(120, 246, 'Pulls the layers apart', 16, SOFT)]
    o += [head(360, 'Along the layers', True)] + [rect(300, 92 + 12 * i, 120, 12, PART, EDGE, 1) for i in range(8)]
    return o + [line(296, 140, 262, 140, GOOD, 3, arrow='end'), line(424, 140, 458, 140, GOOD, 3, arrow='end'), text(360, 246, 'Pulls along each line', 16, SOFT)]

@fig('wall_lines', 236)
def _():
    o, lw = [split(236, 3)], 22
    for i, (n, mm, t) in enumerate(((1, '0.4 mm', ('test or', 'vase mode')), (2, '0.8 mm', ('practical', 'minimum')), (3, '1.2 mm', ('normal', 'strong wall')))):
        cx = 80 + 160 * i; x = cx - n * lw / 2
        o += [text(cx, 30, f'{n} line' + 's' * (n > 1), 17, INK, weight=700)] + [rect(x + lw * k + 1, 46, lw - 2, 96, PART, EDGE, 1.5, 9) for k in range(n)]
        o += [text(cx, 168, mm, 18, WARN, weight=700), lines(cx, 194, t)]
    return o

# ---------- stage 6 ----------
@fig('captive_joint', 330)
def _():
    o = [split(258)]; m, hh, g = 142, 56, 9; top, bot = m - hh, m + hh
    # left: V profile. core half-width 26 at the ends, 60 in the middle. slope = 34/56, about 31 degrees from vertical
    cx = 120; a, b = 26, 60
    core = [(cx - a, top), (cx + a, top), (cx + b, m), (cx + a, bot), (cx - a, bot), (cx - b, m)]
    o += [head(cx, 'V profile', True), poly(core, PART2, EDGE2)]
    for s in (-1, 1): o.append(poly([(cx + s * (a + g), top), (cx + s * (b + g), m), (cx + s * (a + g), bot), (cx + s * 98, bot), (cx + s * 98, top)]))
    num = lambda x, y, t: circ(x, y, 10, WARN, BG, 1) + text(x, y + 5.5, t, 15, BG, weight=700)
    o += [num(cx + 49, top + 14, '1'), num(cx + 60, m, '2'), num(cx - 49, bot - 14, '3')]
    # right: square lip
    cx = 360; a, b, t = 28, 58, 22
    core = [(cx - a, top), (cx + a, top), (cx + a, m - t), (cx + b, m - t), (cx + b, m + t), (cx + a, m + t), (cx + a, bot), (cx - a, bot), (cx - a, m + t), (cx - b, m + t), (cx - b, m - t), (cx - a, m - t)]
    o += [head(cx, 'Square lip', False), poly(core, PART2, EDGE2)]
    for s in (-1, 1):
        o.append(poly([(cx + s * (a + g), top), (cx + s * (a + g), m - t - g), (cx + s * (b + g), m - t - g), (cx + s * (b + g), m + t + g), (cx + s * (a + g), m + t + g), (cx + s * (a + g), bot), (cx + s * 98, bot), (cx + s * 98, top)]))
        o += [line(cx + s * (a + g), m - t - g, cx + s * (b + g), m - t - g, BAD, 4), line(cx + s * a, m + t, cx + s * b, m + t, BAD, 4)]
    o += [text(120, 230, 'Sloped faces print', 16, SOFT), text(360, 230, 'Leaves flat ceilings', 16, SOFT)]
    return o + [line(14, 252, 466, 252, RULE, 1), text(20, 278, '1  A gap everywhere', 16, INK, 'start'), text(240, 278, '2  The exit is blocked', 16, INK, 'start'), text(20, 304, '3  The gap can print: every face over it within the limit', 16, INK, 'start')]

@fig('two_islands', 262)
def _():
    o = [split(262, foot=34)]; cy = 122
    for cx, ok, title, n in ((120, True, 'Two islands', 'The pin is free'), (360, False, 'One region', 'The pin is fused')):
        o += [head(cx, title, ok), rect(cx - 76, cy - 68, 152, 136, PART, EDGE), circ(cx, cy, 46, BG, EDGE), circ(cx, cy, 34, PART2 if ok else PART, EDGE2 if ok else EDGE)]
        if not ok:
            for q0, q1 in ((-24, 20), (150, 205)):
                q = [math.radians(q0 + (q1 - q0) * k / 12) for k in range(13)]
                o.append(poly([(cx + 47 * math.cos(z), cy + 47 * math.sin(z)) for z in q] + [(cx + 33 * math.cos(z), cy + 33 * math.sin(z)) for z in reversed(q)], BAD, 'none', 0))
        o += [text(cx, 222, n, 16, SOFT)]
    return o + [text(240, 249, 'One layer, seen from above', 16, INK)]

@fig('offset_split', 268)
def _():
    o = [split(268)]; n = 40; X = lambda t: 26 * math.sin(math.pi * t); t0, b0 = 56, 190
    seam = [(X(i / n), t0 + (b0 - t0) * i / n) for i in range(n + 1)]
    def off(d):
        r = []
        for i, (x, y) in enumerate(seam):
            t = i / n; dx = 26 * math.pi * math.cos(math.pi * t); dy = b0 - t0; L = math.hypot(dx, dy); r.append((x + d * dy / L, y - d * dx / L))
        return [(x, min(max(y, t0), b0)) for x, y in r]
    for cx, ok, title, g, nt in ((120, False, 'Split at the seam', 0, ('Zero gap: the two', 'halves will fuse')), (360, True, 'Offset the cut', 10, ('The gap follows', 'the curved seam'))):
        o += [head(cx, title, ok), poly([(cx - 84, t0)] + [(cx + x, y) for x, y in seam] + [(cx - 84, b0)]), poly([(cx + 92, t0)] + [(cx + x, y) for x, y in off(g)] + [(cx + 92, b0)], PART2, EDGE2)]
        if not ok: o.append(f'<polyline points="{pts([(cx+x, y) for x, y in seam])}" fill="none" stroke="{BAD}" stroke-width="3.5"/>')
        o.append(lines(cx, 222, nt))
    return o

@fig('scale_gaps', 282)
def _():
    def joint(cx, cy, wo, ho, p, g): return [rect(cx - wo / 2, cy - ho / 2, wo, ho), rect(cx - p / 2 - g, cy - ho / 2, p + 2 * g, ho, BG, EDGE), rect(cx - p / 2, cy - ho / 2 - 8, p, ho + 16, PART2, EDGE2)]
    o = [split(282, 3)]
    o += [head(80, 'Original')] + joint(80, 118, 120, 96, 44, 12) + [text(80, 206, 'gap 0.4 mm', 17, WARN, weight=700), lines(80, 236, ('the gap', 'that works'))]
    o += [head(240, 'Scaled 50%', False)] + joint(240, 118, 60, 48, 22, 6) + [text(240, 206, 'gap 0.2 mm', 17, BAD, weight=700), lines(240, 236, ('the gap', 'shrank too'))]
    return o + [head(400, 'Rebuilt', True)] + joint(400, 118, 60, 48, 22, 12) + [text(400, 206, 'gap 0.4 mm', 17, GOOD, weight=700), lines(400, 236, ('smaller part,', 'same gap'))]

# ---------- stage 7, 8, 9 ----------
@fig('low_camera', 262)
def _():
    b = 206
    cam = lambda x, y, r, c: f'<g transform="translate({x},{y}) rotate({r})">' + rect(-20, -11, 28, 22, '#1a2433', c, 2, 3) + poly([(8, -5), (20, -11), (20, 11), (8, 5)], '#1a2433', c, 2) + '</g>'
    return [bed(150, b, 170), poly([(190, b), (190, 96), (330, 96), (330, 122), (236, 122), (236, b)]), line(238, 122, 330, 122, WARN, 5),
            cam(262, 34, 90, BAD), line(262, 60, 262, 90, BAD, 2, '5 4', 'end'), text(290, 42, 'From above: hidden', 16, BAD, 'start'),
            cam(432, 184, 205, GOOD), line(406, 172, 296, 128, GOOD, 2, '5 4', 'end'), text(472, 226, 'From below: visible', 16, GOOD, 'end'),
            text(178, 112, 'The face that', 16, WARN, 'end'), text(178, 133, 'points down', 16, WARN, 'end')]

@fig('drop_to_bed', 268)
def _():
    o = [split(268)]; b = 194
    for cx, ok, title, n in ((120, False, 'Two bodies', ('The upper one is', 'dropped to the bed')), (360, True, 'One union', ('The part stays', 'in one piece'))):
        o += [head(cx, title, ok), bed(cx - 92, b, 184)]
        if ok: o += [path(f'M{cx-54},{b} V{b-56} H{cx-28} V{b-112} H{cx+28} V{b-56} H{cx+54} V{b} Z')]
        else: o += [rect(cx - 88, b - 56, 108, 56), rect(cx - 62, b - 112, 56, 56, 'none', EDGE2, 1.5, 0, 'stroke-dasharray="5 4"'), rect(cx + 30, b - 56, 56, 56, PART2, BAD, 2),
                    f'<path d="M{cx},{b-90} Q{cx+54},{b-96} {cx+58},{b-64}" fill="none" stroke="{BAD}" stroke-width="2.2" marker-end="url(#a{BAD[1:]})"/>']
        o += [lines(cx, 226, n)]
    return o

@fig('colour_choice', 268)
def _():
    o, b = [split(268, 3)], 170
    o += [head(80, 'By layer'), bed(16, b, 128), rect(28, b - 60, 104, 60), rect(28, b - 90, 104, 30, PART2, EDGE2), lines(80, 206, ('Height bands.', 'Few filament', 'changes'))]
    o += [head(240, 'By part'), bed(176, b, 128), rect(188, b - 90, 104, 90), rect(218, b - 90, 44, 44, PART2, EDGE2), lines(240, 206, ('Two bodies that', 'share a layer'))]
    return o + [head(400, 'By painting'), bed(336, b, 128), rect(348, b - 90, 104, 90), path(f'M364,{b-62} C372,{b-88} 404,{b-80} 418,{b-70} C446,{b-60} 438,{b-28} 412,{b-30} C390,{b-22} 356,{b-36} 364,{b-62} Z', PART2, EDGE2), lines(400, 206, ('Only if one body', 'cannot be split'))]

@fig('colour_change_layer', 262)
def _():
    o = []; x, w, lh, b = 40, 240, 22, 206
    names = [None, None, '3.2 mm: last full layer', '3.4 mm: first artwork layer', None]
    for k in range(5):
        y = b - lh * (k + 1)
        if k < 3: o.append(rect(x, y, w, lh))
        else: o += [rect(x + 36, y, 56, lh, PART2, EDGE2), rect(x + 132, y, 72, lh, PART2, EDGE2)]
        if names[k]: o.append(text(x + w + 14, y + 16, names[k], 15, INK if k == 2 else GOOD, 'start'))
    y = b - lh * 3
    return [text(40, 34, 'Start the new colour here', 17, GOOD, 'start', 700), line(24, y, x + w + 6, y, GOOD, 3), line(30, 44, 30, y - 8, GOOD, 2, arrow='end')] + o + [
        f'<path d="M{x},{b} l10,8 l10,-8 l10,8 l10,-8 l10,8 l10,-8 l10,8 l10,-8 l10,8 l10,-8 l10,8 l10,-8 l10,8 l10,-8 l10,8 l10,-8 l10,8 l10,-8 l10,8 l10,-8 l10,8 l10,-8 l10,8 l10,-8" fill="none" stroke="{SOFT}" stroke-width="1.2"/>', text(240, 246, 'One layer earlier would colour the whole background.', 16, SOFT)]

@fig('screw_window', 282)
def _():
    o = [split(282)]
    for cx, ok, title, tip, n in ((120, True, 'Tip shows', 182, ('Past the window edge:', 'long enough')), (360, False, 'Nothing shows', 128, ('Too short: use the', 'longer screw'))):
        o += [head(cx, title, ok), rect(cx - 70, 64, 140, 26, PART2, EDGE2), rect(cx - 70, 90, 140, 118), rect(cx - 9, 90, 18, 104, BG, 'none', 0), rect(cx - 26, 152, 96, 42, BG, WARN, 2, 0, 'stroke-dasharray="5 4"'),
              poly([(cx - 20, 54), (cx + 20, 54), (cx + 20, 64), (cx + 7, 64), (cx + 7, tip - 8), (cx, tip), (cx - 7, tip - 8), (cx - 7, 64), (cx - 20, 64)], '#c9d2dc', BG, 1)]
        o += [f'<path d="M{cx-7},{y} l14,5" stroke="#6d7a88" stroke-width="1.4"/>' for y in range(70, tip - 14, 9)]
        o += [text(cx + 39, 179, 'window', 15, WARN), text(cx - 40, 83, 'panel', 15, INK), lines(cx, 236, n)]
    return o

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    marks = ''.join(f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in (SOFT, WARN, BAD, GOOD))
    for name, (h, fn) in FIGS.items():
        (OUT / f'{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" font-family="Arial, Helvetica, sans-serif"><defs>{marks}</defs><rect width="{W}" height="{h}" fill="{BG}"/>' + '\n'.join(fn()) + '</svg>\n')
    print(f'drew {len(FIGS)} figures')

if __name__ == '__main__': main()
