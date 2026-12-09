"""svglib — tiny toolkit for building self-contained, animated, rainy-night SVGs.

Everything is plain SVG + CSS keyframes + SMIL, so it animates inside a GitHub
README <img>. Text is converted to outlines (from open-license fonts) so it
looks identical on every device and needs no font loading.
"""
import html
import math
import os
import random

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

FONT_DIR = os.environ.get("FONT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts"))

PAL = dict(
    ink="#03050a", night="#070c18", mid="#0d1530", slate="#18233f", line="#2a3b63",
    steel="#9fb9dc", mist="#d3e0f5", white="#f1f6ff", amber="#ffc94a", amber2="#ffe08f",
    teal="#43e0d2", pink="#ff4f8b", blue="#6fb7ff",
)


class Font:
    def __init__(self, fid, fn):
        self.id = fid
        self.tt = TTFont(os.path.join(FONT_DIR, fn))
        self.gs = self.tt.getGlyphSet()
        self.cmap = self.tt.getBestCmap()
        self.upm = self.tt["head"].unitsPerEm
        self.hmtx = self.tt["hmtx"]
        self._d = {}

    def gname(self, ch):
        return self.cmap.get(ord(ch)) or self.cmap.get(ord("?"))

    def adv(self, ch):
        return self.hmtx[self.gname(ch)][0]

    def d(self, ch):
        if ch not in self._d:
            pen = SVGPathPen(self.gs, ntos=lambda v: str(int(round(v))))
            self.gs[self.gname(ch)].draw(pen)
            self._d[ch] = pen.getCommands()
        return self._d[ch]

    def width(self, s, size, ls=0):
        k = size / self.upm
        return sum(self.adv(c) for c in s) * k + ls * max(len(s) - 1, 0)


BEBAS = Font("b", "BebasNeue-Regular.ttf")
MONO = Font("c", "CourierPrime-Regular.ttf")
MONOB = Font("d", "CourierPrime-Bold.ttf")
SERIF = Font("q", "CormorantGaramond-Italic[wght].ttf")


def wrap(font, size, text, maxw, ls=0):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if font.width(t, size, ls) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def wrap_tokens(font, size, tokens, maxw, sep=" · "):
    lines, cur = [], []
    for t in tokens:
        cand = sep.join(cur + [t])
        if font.width(cand, size) <= maxw or not cur:
            cur.append(t)
        else:
            lines.append(cur)
            cur = [t]
    if cur:
        lines.append(cur)
    return lines


class Svg:
    def __init__(self, w, h, title, desc="", radius=12):
        self.w, self.h, self.radius = w, h, radius
        self.title, self.desc = title, desc
        self.defs, self.css, self.body = [], [], []
        self.glyphs = {}
        self._n = 0
        common(self)

    # -- plumbing -----------------------------------------------------------
    def uid(self, p="a"):
        self._n += 1
        return f"{p}{self._n}"

    def add(self, *xs):
        self.body.extend(xs)

    def df(self, *xs):
        self.defs.extend(xs)

    def style(self, x):
        self.css.append(x)

    # -- text as outlines ---------------------------------------------------
    def T(self, s, x, y, font, size, fill, anchor="start", ls=0, attrs=""):
        k = size / font.upm
        lsu = ls / k
        advs = [font.adv(c) for c in s]
        total = sum(advs) + lsu * max(len(s) - 1, 0)
        x0 = x - (total * k if anchor == "end" else total * k / 2 if anchor == "middle" else 0)
        parts, cur = [], 0.0
        for c, a in zip(s, advs):
            if c != " ":
                gid = f"{font.id}{ord(c):x}"
                if gid not in self.glyphs:
                    self.glyphs[gid] = font.d(c)
                parts.append(f'<use xlink:href="#{gid}" x="{cur:.0f}"/>')
            cur += a + lsu
        return (f'<g transform="translate({x0:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})" fill="{fill}" {attrs}>'
                + "".join(parts) + "</g>")

    def runs(self, items, x, y, font, size, ls=0):
        """items: [(text, fill)] drawn one after another from x. Returns markup."""
        out, cx = [], x
        for text, fill in items:
            out.append(self.T(text, cx, y, font, size, fill, ls=ls))
            cx += font.width(text, size, ls) + ls
        return "".join(out)

    # -- output -------------------------------------------------------------
    def render(self):
        defs = "".join(f'<path id="{i}" d="{d}"/>' for i, d in self.glyphs.items()) + "".join(self.defs)
        css = "".join(self.css) + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        clip = (f'<clipPath id="frame"><rect width="{self.w}" height="{self.h}" rx="{self.radius}"/></clipPath>')
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" aria-labelledby="t d">'
            f'<title id="t">{html.escape(self.title)}</title><desc id="d">{html.escape(self.desc)}</desc>'
            f"<defs>{clip}{defs}</defs><style>{css}</style>"
            f'<g clip-path="url(#frame)">{"".join(self.body)}</g></svg>'
        )


def common(s):
    s.df(
        '<filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="3.2" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        '<filter id="glowS" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="1.6" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        '<filter id="blur2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2"/></filter>',
        '<filter id="blur6" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6"/></filter>',
        '<radialGradient id="vig" cx="50%" cy="48%" r="75%"><stop offset=".55" stop-color="#000" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#000" stop-opacity=".62"/></radialGradient>',
    )
    s.style(
        "@keyframes blink{50%{opacity:0}}.blink{animation:blink 1s steps(1) infinite}"
        "@keyframes eq{from{transform:scaleY(.18)}to{transform:scaleY(1)}}"
        ".eq{transform-box:fill-box;transform-origin:50% 100%;animation:eq 1s ease-in-out infinite alternate}"
        "@keyframes pulse{0%,100%{opacity:.25}50%{opacity:1}}.pulse{animation:pulse 2.4s ease-in-out infinite}"
        "@keyframes spin{to{transform:rotate(360deg)}}.spin{animation:spin 9s linear infinite}"
        "@keyframes spinr{to{transform:rotate(-360deg)}}.spinr{animation:spinr 6s linear infinite}"
        "@keyframes wf1{0%,100%{opacity:1}46%{opacity:1}48%{opacity:.15}50%{opacity:1}}.wf1{animation:wf1 7s linear infinite}"
        "@keyframes wf2{0%,100%{opacity:1}30%{opacity:1}31%{opacity:.1}33%{opacity:1}70%{opacity:1}71%{opacity:0}74%{opacity:1}}"
        ".wf2{animation:wf2 5.3s linear infinite}"
        "@keyframes wf3{0%,55%{opacity:1}56%,70%{opacity:0}71%,100%{opacity:1}}.wf3{animation:wf3 13s linear infinite}"
    )


def vignette(s):
    s.add(f'<rect width="{s.w}" height="{s.h}" fill="url(#vig)"/>')


# ---------------------------------------------------------------- sky & clouds
def sky(s, stops, glow=None):
    st = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    s.df(f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">{st}</linearGradient>')
    s.add(f'<rect width="{s.w}" height="{s.h}" fill="url(#sky)"/>')
    if glow:
        cx, cy, rx, ry, col, op = glow
        s.df(f'<radialGradient id="hz"><stop offset="0" stop-color="{col}" stop-opacity="{op}"/>'
             f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
        s.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#hz)"/>')


def clouds(s, seed, y0, y1, n=6, color="#1a2a4e", op=.8, amp=60, dur=50, blur=11):
    r = random.Random(seed)
    gid = s.uid("cl")
    parts = []
    for _ in range(n):
        cx, cy = r.uniform(-40, s.w + 40), r.uniform(y0, y1)
        for _ in range(r.randint(3, 5)):
            parts.append(f'<ellipse cx="{cx + r.uniform(-80, 80):.0f}" cy="{cy + r.uniform(-8, 8):.0f}" '
                         f'rx="{r.uniform(60, 140):.0f}" ry="{r.uniform(10, 24):.0f}"/>')
    s.df(f'<filter id="{gid}f" x="-10%" y="-80%" width="120%" height="260%"><feGaussianBlur stdDeviation="{blur}"/></filter>')
    s.style(f"@keyframes {gid}k{{from{{transform:translateX({-amp}px)}}to{{transform:translateX({amp}px)}}}}"
            f".{gid}c{{animation:{gid}k {dur}s ease-in-out infinite alternate}}")
    s.add(f'<g class="{gid}c"><g filter="url(#{gid}f)" fill="{color}" opacity="{op}">{"".join(parts)}</g></g>')


def moon(s, cx, cy, r=24):
    s.df('<radialGradient id="moonh"><stop offset="0" stop-color="#cfe0ff" stop-opacity=".55"/>'
         '<stop offset="1" stop-color="#cfe0ff" stop-opacity="0"/></radialGradient>',
         '<radialGradient id="moond" cx="40%" cy="38%"><stop offset="0" stop-color="#f6f9ff"/>'
         '<stop offset="1" stop-color="#9db4dc"/></radialGradient>')
    s.add(f'<circle cx="{cx}" cy="{cy}" r="{r * 3.6}" fill="url(#moonh)" class="pulse" style="animation-duration:9s"/>'
          f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#moond)"/>'
          f'<circle cx="{cx - r * .3:.0f}" cy="{cy - r * .2:.0f}" r="{r * .22:.1f}" fill="#8aa2cc" opacity=".35"/>'
          f'<circle cx="{cx + r * .35:.0f}" cy="{cy + r * .3:.0f}" r="{r * .15:.1f}" fill="#8aa2cc" opacity=".3"/>')


# ------------------------------------------------------------------- skyline
WIN_COLORS = ["#ffcf6b", "#d6e6ff", "#5ff0e0"]
WIN_W = [.72, .2, .08]


def _building(r, x, bw, bh, base, kind, beacons):
    top = base - bh
    cx = x + bw / 2
    d = f"M{x:.0f} {base}V{top:.0f}"
    extra = ""
    if kind == "flat":
        d += f"H{x + bw:.0f}"
    elif kind == "step":
        ins, st = bw * r.uniform(.14, .28), bh * r.uniform(.08, .18)
        d += f"H{x + ins:.0f}V{top - st:.0f}H{x + bw - ins:.0f}V{top:.0f}H{x + bw:.0f}"
    elif kind == "spire":
        tw = bw * r.uniform(.3, .5)
        tx = cx - tw / 2
        th, sp = bh * r.uniform(.12, .22), bh * r.uniform(.3, .55)
        d += f"H{tx:.0f}V{top - th:.0f}L{cx:.0f} {top - th - sp:.0f}L{tx + tw:.0f} {top - th:.0f}V{top:.0f}H{x + bw:.0f}"
    elif kind == "gable":
        d += f"L{cx:.0f} {top - bw * r.uniform(.25, .5):.0f}L{x + bw:.0f} {top:.0f}"
    elif kind == "gothic":
        ph = r.uniform(14, 30)
        d += (f"L{x + 3:.0f} {top - ph:.0f}L{x + 7:.0f} {top:.0f}H{cx - 5:.0f}L{cx:.0f} {top - ph * 1.8:.0f}"
              f"L{cx + 5:.0f} {top:.0f}H{x + bw - 7:.0f}L{x + bw - 3:.0f} {top - ph:.0f}L{x + bw:.0f} {top:.0f}")
    elif kind == "tank":
        d += f"H{x + bw:.0f}"
        extra = (f"M{cx - 9:.0f} {top - 8:.0f}h18v-14h-18zM{cx - 7:.0f} {top:.0f}v-8h2v8zM{cx + 5:.0f} {top:.0f}v-8h2v8z"
                 f"M{cx - 10:.0f} {top - 22:.0f}L{cx:.0f} {top - 30:.0f}L{cx + 10:.0f} {top - 22:.0f}z")
    else:  # antenna
        d += f"H{x + bw:.0f}"
        h = r.uniform(18, 34)
        extra = f"M{cx - .8:.1f} {top:.0f}V{top - h:.0f}h1.6V{top:.0f}z"
        beacons.append((cx, top - h))
    return d + f"V{base}Z" + extra


def skyline(s, base, layers, seed, beacons=None):
    """layers: dicts with fill,hmin,hmax,wmin,wmax,win(prob),fog(color,opacity),kinds,wo(window opacity)"""
    r = random.Random(seed)
    beacons = beacons if beacons is not None else []
    for L in layers:
        d, wins, x = [], {}, -20
        kinds = L.get("kinds", ["flat", "step", "spire", "gable", "gothic", "tank", "antenna"])
        kw = L.get("kw", [3, 3, 2, 2, 2, 1, 1])
        while x < s.w + 20:
            bw, bh = r.uniform(L["wmin"], L["wmax"]), r.uniform(L["hmin"], L["hmax"])
            kind = r.choices(kinds, kw)[0]
            d.append(_building(r, x, bw, bh, base, kind, beacons))
            p = L.get("win", 0)
            if p:
                top = base - bh
                for ci in range(int((bw - 8) // 9)):
                    for ri in range(int((bh - 16) // 12)):
                        if r.random() < p:
                            col = r.choices(WIN_COLORS, WIN_W)[0]
                            cls = r.choices(["", "wf1", "wf2", "wf3"], [.72, .1, .1, .08])[0]
                            wins.setdefault((col, cls), []).append(
                                f"M{x + 5 + ci * 9:.0f} {top + 8 + ri * 12:.0f}h3v5h-3z")
            x += bw + r.uniform(L.get("g0", -4), L.get("g1", 6))
        s.add(f'<path d="{"".join(d)}" fill="{L["fill"]}"/>')
        wo = L.get("wo", .9)
        for (col, cls), segs in wins.items():
            delay = f' style="animation-delay:-{r.uniform(0, 9):.1f}s"' if cls else ""
            s.add(f'<path d="{"".join(segs)}" fill="{col}" opacity="{wo}"'
                  f'{(" class=%s" % chr(34) + cls + chr(34)) if cls else ""}{delay}/>')
        if L.get("fog"):
            fc, fo = L["fog"]
            gid = s.uid("fog")
            top = base - L["hmax"] * 1.7
            s.df(f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{fc}" stop-opacity="0"/>'
                 f'<stop offset="1" stop-color="{fc}" stop-opacity="{fo}"/></linearGradient>')
            s.add(f'<rect x="0" y="{top:.0f}" width="{s.w}" height="{base - top:.0f}" fill="url(#{gid})"/>')
    for i, (bx, by) in enumerate(beacons):
        s.add(f'<circle cx="{bx:.0f}" cy="{by:.0f}" r="1.9" fill="#ff4a4a" class="pulse" '
              f'style="animation-delay:-{i * .7:.1f}s;animation-duration:1.8s" filter="url(#glowS)"/>')
    return beacons


DEFAULT_LAYERS = [
    dict(fill="#0e1a36", hmin=60, hmax=150, wmin=26, wmax=64, win=.03, wo=.35, fog=("#22345f", .55)),
    dict(fill="#091124", hmin=45, hmax=118, wmin=30, wmax=70, win=.08, wo=.7, fog=("#101c38", .5)),
    dict(fill="#04070d", hmin=30, hmax=84, wmin=34, wmax=84, win=.14, wo=.95),
]


# ---------------------------------------------------------------------- rain
def rain(s, layers, seed, clip=None, tag="rn"):
    """layers: (count, len_min, len_max, stroke, opacity, seconds, color, slant)"""
    r = random.Random(seed)
    th, w = s.h, s.w
    out = []
    for cnt, l0, l1, sw, op, dur, col, sl in layers:
        gid = s.uid(tag)
        dur = max(dur * th / 470, .28)
        n = max(int(cnt * (th / 470) * (w + 2 * sl * th) / w), 8)
        d = []
        for _ in range(n):
            x, y, l = r.uniform(-sl * th, w + sl * th), r.uniform(0, th - l1), r.uniform(l0, l1)
            d.append(f"M{x + sl * l:.0f} {y:.0f}l{-sl * l:.1f} {l:.0f}")
        s.df(f'<path id="{gid}" d="{"".join(d)}" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" fill="none" opacity="{op}"/>')
        s.style(f"@keyframes {gid}k{{to{{transform:translate({-sl * th:.1f}px,{th}px)}}}}"
                f".{gid}c{{animation:{gid}k {dur}s linear infinite;animation-delay:-{r.uniform(0, dur):.2f}s}}")
        out.append(f'<g class="{gid}c"><use xlink:href="#{gid}"/>'
                   f'<use xlink:href="#{gid}" transform="translate({sl * th:.1f} {-th})"/></g>')
    g = "".join(out)
    s.add(f'<g clip-path="url(#{clip})">{g}</g>' if clip else g)


RAIN_FAR = (70, 8, 16, .7, .28, 1.1, "#8fb0e0", .16)
RAIN_MID = (46, 12, 24, .9, .4, .8, "#b4cdf3", .2)
RAIN_NEAR = (22, 20, 38, 1.3, .5, .55, "#dce9ff", .24)


def ripples(s, y0, y1, n, seed, color="#9fb9dc", maxr=16):
    r = random.Random(seed)
    for _ in range(n):
        cx, cy = r.uniform(10, s.w - 10), r.uniform(y0, y1)
        dur = r.uniform(1.3, 2.6)
        b = f'begin="-{r.uniform(0, dur):.2f}s" dur="{dur:.2f}s" repeatCount="indefinite"'
        mr = maxr * (0.5 + (cy - y0) / max(y1 - y0, 1))
        s.add(f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="1" ry=".3" fill="none" stroke="{color}" stroke-width=".8">'
              f'<animate attributeName="rx" values="1;{mr:.1f}" {b}/><animate attributeName="ry" values=".3;{mr * .26:.1f}" {b}/>'
              f'<animate attributeName="opacity" values=".7;0" {b}/></ellipse>')


# ------------------------------------------------------------------ lightning
def lightning(s, dur, phase, bolt_x=None, bolt_y=None, peak=.3, seed=1):
    k = s.uid("fl")
    s.style(f"@keyframes {k}{{0%,60%,64.5%,100%{{opacity:0}}61%{{opacity:{peak}}}61.7%{{opacity:.04}}"
            f"62.6%{{opacity:{peak * 1.5:.2f}}}64%{{opacity:.05}}}}"
            f"@keyframes {k}b{{0%,60.5%,64.5%,100%{{opacity:0}}61%{{opacity:1}}61.7%{{opacity:.12}}62.6%{{opacity:1}}64%{{opacity:.08}}}}"
            f".{k}{{animation:{k} {dur}s linear infinite;animation-delay:-{phase}s}}"
            f".{k}b{{animation:{k}b {dur}s linear infinite;animation-delay:-{phase}s}}")
    if bolt_x is not None:
        r = random.Random(seed)
        x, y, pts = bolt_x, 0, [(bolt_x, 0)]
        while y < bolt_y:
            y += r.uniform(10, 22)
            x += r.uniform(-16, 16)
            pts.append((x, y))
        d = "M" + "L".join(f"{px:.0f} {py:.0f}" for px, py in pts)
        bi = r.randint(2, max(len(pts) - 3, 2))
        bx, by = pts[bi]
        dirn = r.choice([-1, 1])
        d += f"M{bx:.0f} {by:.0f}"
        for _ in range(4):
            bx += dirn * r.uniform(6, 18)
            by += r.uniform(8, 16)
            d += f"L{bx:.0f} {by:.0f}"
        s.add(f'<path class="{k}b" d="{d}" stroke="#eaf1ff" stroke-width="2" fill="none" stroke-linejoin="round" '
              f'filter="url(#glow)"/>')
    return k  # call flash(s, k) later to lay the whole-scene flash on top


def flash(s, k, color="#b9cffa"):
    s.add(f'<rect class="{k}" width="{s.w}" height="{s.h}" fill="{color}"/>')


# ----------------------------------------------------------------------- bats
def bat_def(s):
    up = "M-4,-3Q-24,-26 -52,-22Q-44,-12 -45,-4Q-38,-9 -34,-1Q-28,-6 -22,3Q-17,-1 -12,6Q-8,3 -3,6Z"
    dn = "M-4,-3Q-24,-4 -50,10Q-42,12 -43,20Q-36,15 -33,23Q-27,17 -21,24Q-16,18 -11,22Q-7,15 -3,9Z"
    wing = (f'<path d="{up}"><animate attributeName="d" dur=".55s" repeatCount="indefinite" '
            f'values="{up};{dn};{up}"/></path>')
    body = '<path d="M-4,-4L-5.5,-12L-1.5,-7.5L1.5,-7.5L5.5,-12L4,-4Q5,4 0,13Q-5,4 -4,-4Z"/>'
    s.df(f'<g id="bat">{wing}<g transform="scale(-1 1)">{wing}</g>{body}</g>')


def bats(s, specs, color="#02030608"):
    """specs: (y_start, y_end, scale, seconds, phase, reverse)"""
    if 'id="bat"' not in "".join(s.defs):
        bat_def(s)
    for y0, y1, sc, dur, ph, rev in specs:
        k = s.uid("bt")
        xa, xb = (-90, s.w + 90) if not rev else (s.w + 90, -90)
        s.style(f"@keyframes {k}f{{from{{transform:translate({xa}px,{y0}px)}}to{{transform:translate({xb}px,{y1}px)}}}}"
                f"@keyframes {k}b{{from{{transform:translateY(-9px)}}to{{transform:translateY(9px)}}}}"
                f".{k}f{{animation:{k}f {dur}s linear infinite;animation-delay:-{ph}s}}"
                f".{k}b{{animation:{k}b {dur / 9:.2f}s ease-in-out infinite alternate}}")
        s.add(f'<g class="{k}f"><g class="{k}b"><use xlink:href="#bat" transform="scale({sc})" fill="#010204"/></g></g>')


# ---------------------------------------------------------------- searchlight
def searchlight(s, sx, sy, tx, ty, spread=40, sway=3, dur=9, color="#fff2c4", op=.5):
    gid = s.uid("bm")
    s.df(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{sx}" y1="{sy}" x2="{tx}" y2="{ty}">'
         f'<stop offset="0" stop-color="{color}" stop-opacity="{op}"/><stop offset="1" stop-color="{color}" stop-opacity="{op * .25:.2f}"/></linearGradient>',
         f'<radialGradient id="{gid}s"><stop offset="0" stop-color="{color}" stop-opacity="{min(op + .25, .9):.2f}"/>'
         f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')
    s.style(f"@keyframes {gid}k{{from{{transform:rotate({-sway}deg)}}to{{transform:rotate({sway}deg)}}}}"
            f".{gid}c{{transform-origin:{sx}px {sy}px;animation:{gid}k {dur}s ease-in-out infinite alternate}}")
    s.add(f'<g class="{gid}c" filter="url(#blur2)"><polygon points="{sx - 4},{sy} {sx + 4},{sy} {tx + spread},{ty} {tx - spread},{ty}" '
          f'fill="url(#{gid})"/><ellipse cx="{tx}" cy="{ty}" rx="{spread * 1.25:.0f}" ry="{spread * .38:.0f}" fill="url(#{gid}s)"/></g>')


# ------------------------------------------------------------------- street lamp
def lamp(s, x, ground, h, warm="#ffd98a", cone=54):
    top = ground - h
    cid = s.uid("lc")
    gid = s.uid("lg")
    s.df(f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{warm}" stop-opacity=".55"/>'
         f'<stop offset="1" stop-color="{warm}" stop-opacity=".04"/></linearGradient>',
         f'<clipPath id="{cid}"><polygon points="{x - 4},{top + 10} {x + 4},{top + 10} {x + cone},{ground} {x - cone},{ground}"/></clipPath>',
         f'<radialGradient id="{gid}h"><stop offset="0" stop-color="{warm}" stop-opacity=".8"/><stop offset="1" stop-color="{warm}" stop-opacity="0"/></radialGradient>')
    s.add(f'<polygon points="{x - 4},{top + 10} {x + 4},{top + 10} {x + cone},{ground} {x - cone},{ground}" fill="url(#{gid})" class="wf1"/>',
          f'<circle cx="{x}" cy="{top + 8}" r="26" fill="url(#{gid}h)"/>',
          f'<path d="M{x - 2} {ground}V{top + 16}h4V{ground}zM{x - 9} {top + 16}h18l-3 3h-12zM{x - 7} {top + 4}h14l2 8h-18zM{x - 9} {top + 2}h18l-9 -6z" fill="#03050a"/>',
          f'<rect x="{x - 5}" y="{top + 5}" width="10" height="6" fill="{warm}"/>')
    return cid


def reflections(s, y0, y1, seed, n=22, color="#ffcf6b"):
    r = random.Random(seed)
    parts = []
    for _ in range(n):
        x = r.uniform(10, s.w - 10)
        parts.append(f'<rect x="{x:.0f}" y="{y0 + r.uniform(0, 8):.0f}" width="{r.uniform(2, 5):.1f}" height="{r.uniform(14, y1 - y0):.0f}"/>')
    s.add(f'<g class="pulse" style="animation-duration:5s" filter="url(#blur2)" fill="{color}" opacity=".11">{"".join(parts)}</g>')


# ------------------------------------------------------------------ HUD helpers
def panel(x, y, w, h, fill="#060a14", fo=.8, stroke="#2a3b63", r=6):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" fill-opacity="{fo}" '
            f'stroke="{stroke}" stroke-width="1"/>')


def brackets(x, y, w, h, l=12, c="#ffc94a", sw=1.6):
    return (f'<path d="M{x} {y + l}V{y}H{x + l}M{x + w - l} {y}H{x + w}V{y + l}M{x + w} {y + h - l}V{y + h}H{x + w - l}'
            f'M{x + l} {y + h}H{x}V{y + h - l}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="square"/>')


def scan(s, x, y, w, h, dur=5, delay=0, color="#ffc94a", op=.2):
    cid, gid, k = s.uid("sc"), s.uid("sg"), s.uid("sk")
    s.df(f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/></clipPath>',
         f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{color}" stop-opacity="0"/>'
         f'<stop offset=".5" stop-color="{color}" stop-opacity="{op}"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient>')
    s.style(f"@keyframes {k}{{from{{transform:translateY({-60}px)}}to{{transform:translateY({h}px)}}}}"
            f".{k}{{animation:{k} {dur}s linear infinite;animation-delay:-{delay}s}}")
    s.add(f'<g clip-path="url(#{cid})"><rect class="{k}" x="{x}" y="{y}" width="{w}" height="60" fill="url(#{gid})"/></g>')


def eq(s, x, y, n=5, bw=4, gap=3, hmax=18, color="#ffc94a", seed=3):
    r = random.Random(seed)
    out = []
    for i in range(n):
        hh = r.uniform(.5, 1) * hmax
        out.append(f'<rect class="eq" x="{x + i * (bw + gap)}" y="{y - hh:.1f}" width="{bw}" height="{hh:.1f}" fill="{color}" '
                   f'style="animation-duration:{r.uniform(.6, 1.3):.2f}s;animation-delay:-{r.uniform(0, 1):.2f}s"/>')
    return "".join(out)


def gear(cx, cy, r, teeth, tooth=5, fill="#18233f", stroke="#9fb9dc", hole="#060a14"):
    pts, step = [], 2 * math.pi / teeth
    for i in range(teeth):
        a = i * step
        for da, rr in ((-.34, r), (-.2, r + tooth), (.2, r + tooth), (.34, r)):
            pts.append(f"{cx + rr * math.cos(a + da * step * 1.4):.1f},{cy + rr * math.sin(a + da * step * 1.4):.1f}")
    return (f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="{stroke}" stroke-width="1.4" stroke-linejoin="round"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * .36:.1f}" fill="{hole}" stroke="{stroke}" stroke-width="1.2"/>')
