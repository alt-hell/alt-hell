#!/usr/bin/env python3
"""Generates every SVG in ../assets. Edit the text/colours below and re-run:

    pip install fonttools
    FONT_DIR=./fonts python3 tools/build_assets.py

Needs BebasNeue-Regular.ttf, CourierPrime-Regular.ttf, CourierPrime-Bold.ttf and
CormorantGaramond-Italic[wght].ttf (all SIL OFL, from github.com/google/fonts) in FONT_DIR.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svglib import *  # noqa: E402,F403

OUT = os.environ.get("OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets"))
os.makedirs(OUT, exist_ok=True)
P = PAL


def save(name, s):
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(s.render())
    print(f"{name:28s} {os.path.getsize(path) / 1024:6.1f} KB")


def chrome_gradient(s, y0=0, y1=0, top="#ffffff", bot="#7f9ac6", gid="chrome"):
    """Per-glyph vertical gradient (objectBoundingBox): bright top, steel-blue bottom."""
    s.df(f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{bot}"/>'
         f'<stop offset=".55" stop-color="#c9d8f2"/><stop offset="1" stop-color="{top}"/></linearGradient>')
    return f"url(#{gid})"


def shield(s, x, y, w, h, op=.7, col="#02040a"):
    """soft dark pool behind text so it always reads"""
    gid = s.uid("sh")
    s.df(f'<radialGradient id="{gid}"><stop offset="0" stop-color="{col}" stop-opacity="{op}"/>'
         f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
    s.add(f'<ellipse cx="{x}" cy="{y}" rx="{w}" ry="{h}" fill="url(#{gid})"/>')


def chase_button(s, x, y, w, h, accent, label, size=22, ls=3, arrow=True, fill="#050912"):
    perim = 2 * (w + h)
    k = s.uid("ch")
    s.style(f"@keyframes {k}{{to{{stroke-dashoffset:-{perim}}}}}.{k}{{animation:{k} 3.4s linear infinite}}"
            f"@keyframes {k}n{{50%{{transform:translateX(5px)}}}}.{k}n{{animation:{k}n 1.2s ease-in-out infinite}}")
    tw = BEBAS.width(label, size, ls)
    cx = x + w / 2 - (9 if arrow else 0)
    out = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" fill-opacity=".92" stroke="{accent}" stroke-opacity=".35"/>'
           f'<rect class="{k}" x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="none" stroke="{accent}" stroke-width="2.2" '
           f'stroke-dasharray="54 {perim - 54}" filter="url(#glowS)"/>'
           + s.T(label, cx, y + h / 2 + size * .36, BEBAS, size, P["white"], "middle", ls=ls))
    if arrow:
        ax = cx + tw / 2 + 12
        out += (f'<g class="{k}n"><path d="M{ax:.0f} {y + h / 2 - 7:.0f}l8 7l-8 7M{ax + 8:.0f} {y + h / 2 - 7:.0f}l8 7l-8 7" '
                f'fill="none" stroke="{accent}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></g>')
    return out


def typewriter(s, phrases, cx, y, font, size, fill, ls, slot=4.0):
    n = len(phrases)
    dur = n * slot

    def collapse(pairs):
        out = []
        for kt, v in pairs:
            if out and abs(out[-1][0] - kt) < 1e-6:
                out[-1] = (kt, v)
            else:
                out.append((kt, v))
        if out[0][0] > 0:
            out.insert(0, (0, out[0][1]))
        if out[-1][0] < 1:
            out.append((1, out[-1][1]))
        return out

    for i, p in enumerate(phrases):
        wd = font.width(p, size, ls)
        x0 = cx - wd / 2
        t0 = i / n

        def u(f):
            return t0 + f / n

        wp = collapse([(0, 0), (u(0), 0), (u(.3), wd), (u(.84), wd), (u(1), 0), (1, 0)])
        kt = ";".join(f"{a:.4f}" for a, _ in wp)
        cid = s.uid("tw")
        s.df(f'<clipPath id="{cid}"><rect x="{x0 - 3:.1f}" y="{y - size:.1f}" width="0" height="{size * 1.5:.1f}">'
             f'<animate attributeName="width" dur="{dur}s" repeatCount="indefinite" keyTimes="{kt}" '
             f'values="{";".join(f"{v:.1f}" for _, v in wp)}"/></rect></clipPath>')
        cp = collapse([(0, x0), (u(0), x0), (u(.3), x0 + wd), (u(.84), x0 + wd), (u(1), x0), (1, x0)])
        op = collapse([(0, 0), (u(0), 1), (u(1) - 1e-4, 0), (1, 0)])
        s.add(f'<g clip-path="url(#{cid})">{s.T(p, cx, y, font, size, fill, "middle", ls=ls)}</g>')
        s.add(f'<g class="blink"><rect y="{y - size * .86:.1f}" width="3" height="{size * 1.05:.1f}" fill="{P["amber"]}" '
              f'filter="url(#glowS)" opacity="0"><animate attributeName="x" dur="{dur}s" repeatCount="indefinite" '
              f'keyTimes="{";".join(f"{a:.4f}" for a, _ in cp)}" values="{";".join(f"{v + 3:.1f}" for _, v in cp)}"/>'
              f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" '
              f'keyTimes="{";".join(f"{a:.4f}" for a, _ in op)}" values="{";".join(str(v) for _, v in op)}"/></rect></g>')


def cathedral(s, x, base, w, top):
    cx = x + w / 2
    d = (f"M{x - 78} {base}V{base - 112}H{x - 54}L{x - 49} {base - 136}L{x - 44} {base - 112}H{x}V{top}L{x + 4} {top - 42}L{x + 8} {top}"
         f"H{cx - 14}L{cx} {top - 108}L{cx + 14} {top}H{x + w - 8}L{x + w - 4} {top - 42}L{x + w} {top}V{base}Z")
    s.add(f'<path d="{d}" fill="#03050a"/>')
    # buttress ribs
    s.add(f'<path d="M{x - 22} {base}V{base - 150}M{x - 54} {base}V{base - 112}" stroke="#0a1224" stroke-width="3" fill="none"/>')

    def lancet(lx, ly, ww, hh, cls):
        r = ww * .9
        return (f'<path class="{cls}" d="M{lx} {ly + hh}V{ly + r}Q{lx} {ly + r * .3} {lx + ww / 2} {ly}'
                f'Q{lx + ww} {ly + r * .3} {lx + ww} {ly + r}V{ly + hh}Z" fill="#ffc94a" opacity=".85" filter="url(#glowS)"/>')

    s.add(lancet(x + 14, top + 26, 14, 44, "wf1"), lancet(x + w - 28, top + 26, 14, 44, ""),
          lancet(x - 66, base - 96, 12, 36, "wf2"), lancet(x - 44, base - 96, 12, 36, ""),
          lancet(x - 22 + 6, base - 96, 12, 36, "wf3"))
    rose = "".join(f'<line x1="0" y1="0" x2="{13 * math.cos(a):.1f}" y2="{13 * math.sin(a):.1f}"/>'
                   for a in [i * math.pi / 4 for i in range(8)])
    s.add(f'<g transform="translate({cx} {top + 112})" stroke="{P["amber"]}" fill="none" stroke-width="1.3" class="pulse" '
          f'style="animation-duration:5s" filter="url(#glowS)"><circle r="15"/><circle r="5"/>{rose}</g>')


# ===================================================================== HERO
def hero():
    s = Svg(1000, 470, "Sohail Ansari — Data Science, Artificial Intelligence, Machine Learning",
            "Animated rainy night skyline with drifting storm clouds, a sweeping searchlight, bats and lightning. "
            "The tagline types out Data Explorer, AI/ML Builder and Lifelong Learner.")
    sky(s, [(0, "#010206"), (.38, "#07101f"), (.62, "#0f1c38"), (.78, "#1a2c52")], glow=(500, 345, 560, 96, "#3a5a96", .55))
    clouds(s, 11, 20, 190, n=7, color="#1a2a4e", op=.85, dur=60)
    clouds(s, 12, 70, 230, n=4, color="#2c4373", op=.3, dur=44, amp=90)
    searchlight(s, 330, 352, 170, 66, spread=62, sway=3.2, dur=11, op=.62)
    k = lightning(s, 13, 3.5, bolt_x=655, bolt_y=215, peak=.3, seed=5)
    layers = [
        dict(fill="#0e1a36", hmin=70, hmax=172, wmin=26, wmax=64, win=.03, wo=.35, fog=("#22345f", .55)),
        dict(fill="#091124", hmin=50, hmax=132, wmin=30, wmax=72, win=.08, wo=.7, fog=("#101c38", .5)),
        dict(fill="#04070d", hmin=30, hmax=82, wmin=34, wmax=86, win=.14, wo=.95),
    ]
    skyline(s, 352, layers, seed=21)
    cathedral(s, 884, 476, 92, 196)
    s.df('<linearGradient id="gnd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c1730"/><stop offset=".25" stop-color="#070d1c"/>'
         '<stop offset="1" stop-color="#020307"/></linearGradient>')
    s.add(f'<rect y="352" width="1000" height="120" fill="url(#gnd)"/>',
          '<rect y="352" width="1000" height="1.2" fill="#3a5a96" opacity=".5"/>')
    reflections(s, 356, 440, 4, n=22)
    ripples(s, 372, 462, 26, 8)
    cid = lamp(s, 96, 440, 132)
    rain(s, [RAIN_FAR], 31)
    rain(s, [RAIN_MID], 32)
    rain(s, [(30, 8, 18, 1.2, .85, .6, "#fff0c0", .2)], 33, clip=cid)
    bats(s, [(70, 40, 1.0, 26, 3, False), (150, 110, .7, 34, 17, True), (46, 80, .55, 41, 9, False),
             (120, 60, .85, 30, 22, True), (90, 135, .45, 46, 31, False)])
    shield(s, 500, 232, 470, 92, .55)
    s.add(f'<g filter="url(#glowS)">{s.T("SOHAIL ANSARI", 500, 240, BEBAS, 134, chrome_gradient(s, 140, 244), "middle", ls=9)}</g>')
    s.add(s.T("DATA SCIENCE · ARTIFICIAL INTELLIGENCE · MACHINE LEARNING", 500, 286, MONOB, 15.5, "#c9d8ef", "middle", ls=3.2))
    kk = s.uid("gl")
    s.df(f'<linearGradient id="{kk}g"><stop offset="0" stop-color="#ffc94a" stop-opacity="0"/><stop offset=".5" stop-color="#ffe08f"/>'
         f'<stop offset="1" stop-color="#ffc94a" stop-opacity="0"/></linearGradient>')
    s.style(f"@keyframes {kk}{{from{{transform:translateX(-200px)}}to{{transform:translateX(780px)}}}}.{kk}{{animation:{kk} 5s ease-in-out infinite}}")
    s.add('<rect x="150" y="304" width="700" height="1.2" fill="#9fb9dc" opacity=".35"/>',
          f'<rect class="{kk}" x="150" y="303.4" width="200" height="2.4" fill="url(#{kk}g)" filter="url(#glowS)"/>')
    typewriter(s, ["> DATA EXPLORER", "> AI / ML BUILDER", "> LIFELONG LEARNER"], 500, 408, MONOB, 22, P["amber"], 6.5)
    rain(s, [RAIN_NEAR], 34)
    flash(s, k)
    vignette(s)
    save("hero.svg", s)


# =================================================================== BADGES
def badges():
    items = [("DATA SCIENCE FACULTY", "#7aa2ff"), ("RED & WHITE SKILL EDUCATION", "#ff6b81"),
             ("3+ YEARS", "#43e0d2"), ("BCA · ISBM", "#ffc94a")]
    sz, ls, pad, gap = 22, 2.4, 20, 12
    widths = [BEBAS.width(t, sz, ls) + pad * 2 + 8 for t, _ in items]
    total = sum(widths) + gap * (len(items) - 1)
    s = Svg(1000, 56, "Data Science Faculty · Red & White Skill Education · 3+ Years · BCA, ISBM",
            "Four badges: Data Science Faculty, Red & White Skill Education, 3+ years of experience, BCA at ISBM.", radius=0)
    x = (1000 - total) / 2
    for i, ((t, c), w) in enumerate(zip(items, widths)):
        cid, g = s.uid("bp"), s.uid("bs")
        s.df(f'<clipPath id="{cid}"><rect x="{x:.1f}" y="8" width="{w:.1f}" height="40" rx="5"/></clipPath>',
             f'<linearGradient id="{g}"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".28"/>'
             f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
        s.style(f"@keyframes {g}k{{0%,55%{{transform:translateX(-80px)}}100%{{transform:translateX({w + 80:.0f}px)}}}}"
                f".{g}c{{animation:{g}k 6s ease-in-out infinite;animation-delay:{i * .55}s}}")
        s.add(f'<rect x="{x:.1f}" y="8" width="{w:.1f}" height="40" rx="5" fill="#070c18" stroke="{c}" stroke-opacity=".55"/>',
              f'<rect x="{x:.1f}" y="8" width="5" height="40" rx="2" fill="{c}"/>',
              s.T(t, x + w / 2 + 3, 36, BEBAS, sz, P["white"], "middle", ls=ls),
              f'<g clip-path="url(#{cid})"><g transform="skewX(-18)"><rect class="{g}c" x="{x:.1f}" y="8" width="60" height="40" fill="url(#{g})"/></g></g>')
        x += w + gap
    save("badges.svg", s)


# ============================================================== BUTTON ASSETS
def button(name, label, accent, w=360, title=""):
    s = Svg(w, 76, title or label, f"Button: {label}", radius=0)
    s.add(chase_button(s, 6, 10, w - 12, 56, accent, label, size=25, ls=3.2))
    save(name, s)


# ================================================================== BANNERS
def banner(n, title, sub, scene):
    s = Svg(1000, 170, f"Chapter {n:02d} — {title}", f"Chapter banner for the {title} section: a rainy night scene.")
    sky(s, [(0, "#02040a"), (.6, "#0b1530"), (1, "#162a52")], glow=(720, 150, 520, 66, "#35558f", .5))
    clouds(s, n * 7, 6, 80, n=4, color="#1b2c52", op=.85, dur=48 + n * 5)
    state = scene(s, "pre") or {}
    layers = [dict(fill="#0e1a36", hmin=40, hmax=96, wmin=26, wmax=62, win=.03, wo=.35, fog=("#22345f", .55)),
              dict(fill="#091124", hmin=28, hmax=74, wmin=30, wmax=70, win=.09, wo=.75),
              dict(fill="#04070d", hmin=16, hmax=40, wmin=34, wmax=84, win=.16, wo=.95)]
    skyline(s, 152, layers, seed=40 + n)
    s.df('<linearGradient id="bgnd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a1428"/><stop offset="1" stop-color="#02040a"/></linearGradient>')
    s.add('<rect y="152" width="1000" height="18" fill="url(#bgnd)"/><rect y="152" width="1000" height="1" fill="#3a5a96" opacity=".4"/>')
    scene(s, "post")
    rain(s, [RAIN_FAR, RAIN_MID], 50 + n)
    sg = s.uid("tg")
    s.df(f'<linearGradient id="{sg}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#02040a" stop-opacity=".88"/>'
         f'<stop offset=".7" stop-color="#02040a" stop-opacity=".55"/><stop offset="1" stop-color="#02040a" stop-opacity="0"/></linearGradient>')
    s.add(f'<rect width="640" height="170" fill="url(#{sg})"/>',
          s.T(f"CHAPTER {n:02d}", 48, 48, MONOB, 14, P["amber"], ls=5),
          f'<g filter="url(#glowS)">{s.T(title, 46, 108, BEBAS, 64, chrome_gradient(s, 62, 110), ls=5)}</g>',
          s.T(sub, 48, 134, MONO, 14.5, "#a9bfdf", ls=.6))
    rain(s, [RAIN_NEAR], 60 + n)
    if state.get("flash"):
        flash(s, state["flash"])
    vignette(s)
    save(f"ch{n}-{title.lower().replace(' ', '-').replace(chr(39), '')}.svg", s)


def scene_about(s, phase):
    if phase == "pre":
        moon(s, 862, 56, 25)
        clouds(s, 99, 40, 70, n=2, color="#16254a", op=.75, dur=36, amp=70)
    else:
        bats(s, [(40, 20, .8, 22, 4, False), (90, 60, .55, 30, 14, True), (24, 50, .5, 36, 21, False)])


def scene_tech(s, phase):
    if phase == "post":
        s.df('<radialGradient id="nglow"><stop offset="0" stop-color="#43e0d2" stop-opacity=".5"/><stop offset="1" stop-color="#43e0d2" stop-opacity="0"/></radialGradient>')
        s.style("@keyframes neon{0%,17%,22%,61%,64%,100%{opacity:1}19%,62.5%{opacity:.2}20.5%{opacity:.7}}.neon{animation:neon 6.5s linear infinite}"
                "@keyframes neon2{0%,40%,44%,100%{opacity:1}42%{opacity:.25}}.neon2{animation:neon2 4.1s linear infinite}")
        s.add('<ellipse cx="800" cy="84" rx="150" ry="70" fill="url(#nglow)" class="pulse" style="animation-duration:6s"/>',
              '<rect x="700" y="26" width="200" height="126" fill="#060b16"/>',
              '<rect x="722" y="42" width="156" height="66" rx="5" fill="#04070f" stroke="#43e0d2" stroke-width="1.6" class="neon" filter="url(#glow)"/>',
              f'<g class="neon" filter="url(#glow)">{s.T("DATA", 800, 92, BEBAS, 50, P["teal"], "middle", ls=6)}</g>',
              f'<g class="neon2" filter="url(#glow)"><rect x="740" y="120" width="120" height="3" rx="1.5" fill="{P["pink"]}"/></g>',
              f'<g class="neon2" filter="url(#glowS)">{s.T("OPEN ALL NIGHT", 800, 142, MONOB, 11, P["pink"], "middle", ls=3)}</g>')
        bats(s, [(36, 26, .6, 28, 8, True)])


def scene_projects(s, phase):
    if phase == "post":
        deck = 138
        pts = lambda p0, c, p1: (lambda t: ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0],
                                           (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]))
        tw = [(610, 36), (930, 36)]
        cab = [("M610 40Q770 112 930 40", pts((610, 40), (770, 112), (930, 40))),
               ("M380 130Q500 60 610 40", pts((380, 130), (500, 60), (610, 40))),
               ("M930 40Q985 70 1010 100", pts((930, 40), (970, 62), (1010, 100)))]
        out = [f'<rect x="0" y="{deck}" width="1000" height="5" fill="#02040a"/>',
               f'<rect x="0" y="{deck + 5}" width="1000" height="40" fill="#050a16"/>',
               '<rect x="0" y="152" width="1000" height="1" fill="#3a5a96" opacity=".4"/>']
        for x, y in tw:
            out.append(f'<path d="M{x - 6} {deck + 6}V{y}L{x} {y - 8}L{x + 6} {y}V{deck + 6}Z" fill="#02040a"/>')
        d = "".join(c for c, _ in cab)
        out.append(f'<path d="{d}" stroke="#7d93bd" stroke-width="1.4" fill="none" opacity=".8"/>')
        hang = []
        f = cab[0][1]
        for i in range(1, 20):
            x, y = f(i / 20)
            hang.append(f"M{x:.0f} {y:.0f}V{deck}")
        out.append(f'<path d="{"".join(hang)}" stroke="#7d93bd" stroke-width=".7" opacity=".55"/>')
        s.add("".join(out))
        r = random.Random(3)
        cars = []
        for i in range(9):
            right = i % 2 == 0
            k = s.uid("car")
            dur = r.uniform(7, 14)
            xa, xb = (-20, 1020) if right else (1020, -20)
            s.style(f"@keyframes {k}{{from{{transform:translateX({xa}px)}}to{{transform:translateX({xb}px)}}}}"
                    f".{k}{{animation:{k} {dur:.1f}s linear infinite;animation-delay:-{r.uniform(0, dur):.1f}s}}")
            col = "#fff4d0" if right else "#ff4a4a"
            y = deck - 2.5 if right else deck - 1.5
            cars.append(f'<g class="{k}"><rect x="0" y="{y}" width="8" height="2.4" rx="1" fill="{col}"/>'
                        f'<circle cx="{"8" if right else "0"}" cy="{y + 1.2}" r="2.4" fill="{col}" opacity=".8"/></g>')
        s.add(f'<g filter="url(#glowS)">{"".join(cars)}</g>')
        s.add('<g class="pulse" style="animation-duration:4s" opacity=".28" filter="url(#blur2)">'
              + "".join(f'<rect x="{x}" y="156" width="3" height="{h}" fill="{c}"/>' for x, h, c in
                        [(120, 12, "#ffcf6b"), (240, 9, "#ffcf6b"), (610, 14, "#fff4d0"), (700, 10, "#ff4a4a"), (820, 12, "#fff4d0")])
              + "</g>")


def scene_next(s, phase):
    if phase == "pre":
        return {"flash": lightning(s, 12, 5, bolt_x=760, bolt_y=70, peak=.28, seed=9)}
    s.add('<path d="M846 152V62L870 14L894 62V152Z" fill="#02040a"/>',
          '<circle cx="870" cy="82" r="19" fill="#0b1226" stroke="#ffc94a" stroke-width="1.4" class="pulse" style="animation-duration:6s" filter="url(#glowS)"/>')
    ticks = "".join(f'<line x1="0" y1="-15" x2="0" y2="-17.5" transform="rotate({a})"/>' for a in range(0, 360, 30))
    s.style("@keyframes hmin{to{transform:rotate(360deg)}}.cmin{animation:hmin 14s linear infinite}"
            "@keyframes hhr{to{transform:rotate(360deg)}}.chr{animation:hhr 168s linear infinite}")
    s.add(f'<g transform="translate(870 82)" stroke="#ffc94a" stroke-width="1.2" stroke-linecap="round">{ticks}'
          '<g class="chr"><line x1="0" y1="0" x2="0" y2="-9"/></g><g class="cmin"><line x1="0" y1="0" x2="0" y2="-14"/></g>'
          '<circle r="1.6" fill="#ffc94a"/></g>')
    bats(s, [(60, 30, .7, 24, 6, False)])


def scene_connect(s, phase):
    if phase == "pre":
        searchlight(s, 770, 152, 770, 18, spread=34, sway=15, dur=8, op=.62)
    else:
        bats(s, [(30, 26, .9, 17, 3, True), (70, 50, .6, 25, 11, False)])


# ==================================================================== ABOUT
def about():
    s = Svg(1000, 600, "The person behind the pixels — Sohail Ansari",
            "Case-file style profile card. Sohail Ansari is a Data Science Faculty and AI/ML enthusiast at Red & White Skill Education "
            "with 3+ years of experience and a BCA from ISBM. His work sits at the intersection of data science, machine learning, "
            "deep learning and Generative AI. Curiosity is the interface. Data is the language. Innovation is the output.")
    sky(s, [(0, "#02040a"), (.55, "#0a1328"), (1, "#14244a")], glow=(500, 600, 600, 160, "#35558f", .4))
    clouds(s, 3, 10, 120, n=5, color="#1a2a4e", op=.7, dur=55)
    skyline(s, 600, [dict(fill="#0b1630", hmin=120, hmax=300, wmin=30, wmax=80, win=.03, wo=.3, fog=("#22345f", .6)),
                     dict(fill="#060c1b", hmin=80, hmax=190, wmin=34, wmax=90, win=.06, wo=.5)], seed=77)
    rain(s, [RAIN_FAR, RAIN_MID], 71)
    lx, ly, lw, lh = 32, 32, 600, 536
    s.add(panel(lx, ly, lw, lh, fo=.82), brackets(lx, ly, lw, lh))
    scan(s, lx, ly, lw, lh, dur=7, delay=2)
    s.add(s.T("FILE 001 // SUBJECT PROFILE", lx + 28, 72, MONOB, 14, P["amber"], ls=4),
          f'<circle cx="{lx + lw - 34}" cy="66" r="4" fill="{P["amber"]}" class="blink" filter="url(#glowS)"/>',
          s.T("THE PERSON BEHIND THE PIXELS", lx + 26, 128, BEBAS, 50, chrome_gradient(s, 90, 130, gid="c2"), ls=2))
    kd = s.uid("dl")
    s.style(f"@keyframes {kd}{{from{{stroke-dashoffset:540}}to{{stroke-dashoffset:0}}}}.{kd}{{animation:{kd} 2.2s ease-out both}}")
    s.add(f'<path class="{kd}" d="M{lx + 28} 144H{lx + lw - 28}" stroke="{P["amber"]}" stroke-width="1.4" stroke-dasharray="540" opacity=".7"/>')
    paras = ["Hey, I'm Sohail Ansari, a Data Science Faculty and AI/ML enthusiast who enjoys turning raw information "
             "into meaningful insights and practical intelligent systems.",
             "My work lives at the intersection of data science, machine learning, deep learning, and Generative AI. "
             "I enjoy exploring ideas, experimenting with models, solving real-world problems, and making technology easier to understand.",
             "I believe technology becomes powerful when knowledge is shared and ideas are put into action."]
    y = 178
    for p in paras:
        for ln in wrap(MONO, 15.6, p, lw - 56):
            s.add(s.T(ln, lx + 28, y, MONO, 15.6, "#d3e0f5"))
            y += 23.5
        y += 13
    y += 12
    for i, q in enumerate(["Curiosity is the interface.", "Data is the language.", "Innovation is the output."]):
        s.add(s.T(q, lx + 28, y + i * 30, SERIF, 27, P["amber2"]))
    # ID card ------------------------------------------------------------
    cx0, cw = 664, 304
    s.add(panel(cx0, ly, cw, lh, fo=.86), brackets(cx0, ly, cw, lh))
    scan(s, cx0, ly, cw, lh, dur=6, delay=0, color="#43e0d2", op=.16)
    s.add(s.T("SUBJECT", cx0 + 24, 72, MONOB, 14, P["teal"], ls=4))
    rc = (cx0 + cw / 2, 158)
    sweep = "M0 0L64 0A64 64 0 0 1 49 41Z"
    s.df('<linearGradient id="swp" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#43e0d2" stop-opacity="0"/>'
         '<stop offset="1" stop-color="#43e0d2" stop-opacity=".65"/></linearGradient>')
    rings = "".join(f'<circle r="{r}" fill="none" stroke="#43e0d2" stroke-opacity="{.5 - i * .1:.2f}"/>' for i, r in enumerate([16, 32, 48, 64]))
    blips = "".join(f'<circle cx="{bx}" cy="{by}" r="2.6" fill="{P["amber"]}" class="pulse" style="animation-delay:-{i * .8}s" filter="url(#glowS)"/>'
                    for i, (bx, by) in enumerate([(-30, -22), (34, 10), (12, 44), (-8, 28)]))
    s.add(f'<g transform="translate({rc[0]} {rc[1]})">{rings}<line x1="-72" x2="72" y1="0" y2="0" stroke="#43e0d2" stroke-opacity=".3"/>'
          f'<line y1="-72" y2="72" x1="0" x2="0" stroke="#43e0d2" stroke-opacity=".3"/><g class="spin" style="animation-duration:5s">'
          f'<path d="{sweep}" fill="url(#swp)" transform="rotate(-30)"/></g>{blips}</g>')
    fields = [("ROLE", ["Data Science Faculty"]), ("ORGANIZATION", ["Red & White", "Skill Education"]),
              ("EXPERIENCE", ["3+ Years"]), ("EDUCATION", ["BCA · ISBM"])]
    y = 252
    for lab, vals in fields:
        s.add(s.T(lab, cx0 + 28, y, MONOB, 12.5, P["steel"], ls=3))
        for j, v in enumerate(vals):
            vs = 32
            while BEBAS.width(v, vs, 1.2) > cw - 56:
                vs -= 1
            s.add(s.T(v, cx0 + 28, y + 28 + j * 27, BEBAS, vs, P["white"], ls=1.2))
        y += 28 + 27 * (len(vals) - 1) + 30
    s.add(f'<rect x="{cx0 + 28}" y="{ly + lh - 52}" width="{cw - 56}" height="30" rx="3" fill="none" stroke="{P["amber"]}" stroke-opacity=".6"/>',
          f'<circle cx="{cx0 + 46}" cy="{ly + lh - 37}" r="4" fill="{P["amber"]}" class="blink" filter="url(#glowS)"/>',
          s.T("STATUS: ALWAYS LEARNING", cx0 + 60, ly + lh - 32, MONOB, 11, P["amber"], ls=1.3))
    rain(s, [RAIN_NEAR], 72)
    vignette(s)
    save("about.svg", s)


# =================================================================== ARSENAL
SKILLS = [
    ("PROGRAMMING & DATA", ["Python", "SQL", "NumPy", "Pandas", "Data Cleaning", "EDA", "Statistics", "Feature Engineering", "Data Analysis"]),
    ("MACHINE LEARNING", ["Scikit-learn", "XGBoost", "LightGBM", "CatBoost", "Regression", "Classification", "Clustering", "Model Evaluation", "Ensemble Learning", "Feature Selection"]),
    ("DEEP LEARNING & VISION", ["Neural Networks", "CNN", "RNN", "Computer Vision", "OpenCV", "Image Processing", "TensorFlow", "PyTorch", "Keras"]),
    ("GENERATIVE AI & LLMS", ["Generative AI", "LLMs", "RAG", "Agentic AI", "Prompt Engineering", "AI Agents", "LangChain", "LangGraph", "Multi-Agent Systems", "Hugging Face", "OpenAI", "Gemini", "FAISS", "ChromaDB"]),
    ("VISUALIZATION & BI", ["Power BI", "Microsoft Excel", "Matplotlib", "Seaborn", "Plotly", "Dashboards", "Business Intelligence"]),
    ("BUILD & DEPLOY", ["FastAPI", "Docker", "Streamlit", "Git & GitHub", "Jupyter Notebook", "VS Code", "MySQL"]),
]


def arsenal():
    fs, lh_, pw, ph, gx, gy, pad = 15.4, 24, 468, 224, 16, 16, 24
    s = Svg(1000, pad * 2 + ph * 3 + gy * 2, "Tech universe — skills by category",
            "Six terminal panels: " + "; ".join(f"{t.title()}: {', '.join(k)}" for t, k in SKILLS) + ".")
    sky(s, [(0, "#02040a"), (.6, "#09112a"), (1, "#122244")])
    skyline(s, s.h, [dict(fill="#0b1630", hmin=140, hmax=330, wmin=34, wmax=90, win=.03, wo=.3, fog=("#22345f", .6))], seed=12)
    rain(s, [RAIN_FAR, RAIN_MID], 81)
    accents = [P["amber"], P["blue"], P["teal"], P["pink"], P["amber"], P["blue"]]
    for i, ((title, toks), ac) in enumerate(zip(SKILLS, accents)):
        x = pad + (i % 2) * (pw + gx)
        y = pad + (i // 2) * (ph + gy)
        s.add(panel(x, y, pw, ph, fo=.84), brackets(x, y, pw, ph, c=ac))
        scan(s, x, y, pw, ph, dur=6 + i * .7, delay=i * 1.3, color=ac, op=.14)
        s.add(s.T(title, x + 22, y + 42, BEBAS, 32, P["white"], ls=2.4),
              f'<g fill="{ac}">{eq(s, x + pw - 70, y + 38, n=5, bw=5, gap=3.5, hmax=22, color=ac, seed=i + 2)}</g>',
              f'<rect x="{x + 22}" y="{y + 56}" width="{pw - 44}" height="1" fill="{ac}" opacity=".4"/>')
        yy = y + 84
        for line in wrap_tokens(MONO, fs, toks, pw - 44):
            items = []
            for j, t in enumerate(line):
                if j:
                    items.append((" · ", ac))
                items.append((t, "#d3e0f5"))
            s.add(s.runs(items, x + 22, yy, MONO, fs))
            yy += lh_
        s.add(s.T("> _", x + 22, y + ph - 12, MONOB, 13, ac, ls=1) .replace('<g ', '<g class="blink" ', 1))
    rain(s, [RAIN_NEAR], 82)
    vignette(s)
    save("arsenal.svg", s)


# ============================================================== PROJECT CARDS
def card(fname, accent, tag, case, title, desc, tags, button, lab=False, link_title=""):
    W, H = 480, 392
    s = Svg(W, H, link_title or title, f"{tag}. {title}. {desc}")
    sky(s, [(0, "#03050c"), (.7, "#0a1328"), (1, "#122244")])
    clouds(s, len(title), 0, 70, n=3, color="#1a2a4e", op=.7, dur=40)
    skyline(s, H, [dict(fill="#0b1630", hmin=60, hmax=140, wmin=26, wmax=60, win=.04, wo=.4, fog=("#22345f", .5)),
                   dict(fill="#050a15", hmin=36, hmax=84, wmin=30, wmax=70, win=.08, wo=.7)], seed=len(desc))
    rain(s, [RAIN_FAR, RAIN_MID], 90 + len(title))
    s.add(panel(10, 10, W - 20, H - 20, fo=.8, stroke=accent, r=8).replace('stroke-width="1"', 'stroke-width="1" stroke-opacity=".45"'),
          brackets(10, 10, W - 20, H - 20, l=16, c=accent))
    scan(s, 10, 10, W - 20, H - 20, dur=7, delay=len(title) % 5, color=accent, op=.12)
    s.add(s.T(tag, 32, 46, MONOB, 12.5, accent, ls=3.2),
          s.T(case, W - 32, 46, MONOB, 12.5, P["steel"], "end", ls=3),
          f'<rect x="32" y="58" width="{W - 64}" height="1" fill="{accent}" opacity=".35"/>')
    maxw = W - 64
    size = 58
    while size > 30:
        lines = wrap(BEBAS, size, title, maxw, ls=1.5)
        if len(lines) <= 2 and all(BEBAS.width(l, size, 1.5) <= maxw for l in lines):
            break
        size -= 4
    y = 58 + size * .98
    for ln in lines:
        s.add(f'<g filter="url(#glowS)">{s.T(ln, 32, y, BEBAS, size, chrome_gradient(s, y - size, y, gid=s.uid("cg")), ls=1.5)}</g>')
        y += size * .92
    last_base = y - size * .92
    y += 12
    for ln in wrap(MONO, 14.4, desc, maxw):
        s.add(s.T(ln, 32, y, MONO, 14.4, "#cfdcf2"))
        y += 21
    by = H - 62
    if tags:
        tl = wrap_tokens(MONOB, 12, tags, maxw)
        ty = by - 20 - 17 * (len(tl) - 1)
        for line in tl:
            items = []
            for j, t_ in enumerate(line):
                if j:
                    items.append((" · ", P["steel"]))
                items.append((t_, accent))
            s.add(s.runs(items, 32, ty, MONOB, 12))
            ty += 17
    if lab:
        r0 = (392, last_base - size * .34)
        orbit = "".join(
            f'<g class="spin" style="animation-duration:{d}s"><ellipse rx="{rx}" ry="{ry}" fill="none" stroke="{accent}" stroke-opacity=".35" transform="rotate({rot})"/></g>'
            for d, rx, ry, rot in [(9, 34, 12, 0), (13, 34, 12, 60), (17, 34, 12, 120)])
        dots = "".join(f'<g class="spin" style="animation-duration:{d}s;animation-delay:-{dl}s"><circle cx="{rx}" cy="0" r="3" fill="{accent}" filter="url(#glowS)"/></g>'
                       for d, rx, dl in [(4, 30, 0), (6, 24, 2), (8, 36, 4)])
        s.add(f'<g transform="translate({r0[0]} {r0[1]:.0f})">{orbit}<circle r="7" fill="{accent}" class="pulse" filter="url(#glow)"/>{dots}</g>')
        by_bar = y + 2
        s.add(f'<rect x="32" y="{by_bar:.0f}" width="{maxw}" height="6" rx="3" fill="#0a1226" stroke="{accent}" stroke-opacity=".4"/>')
        k = s.uid("ld")
        s.style(f"@keyframes {k}{{0%{{width:8px}}60%{{width:{maxw - 4}px}}100%{{width:8px}}}}.{k}{{animation:{k} 4.5s ease-in-out infinite}}")
        s.add(f'<rect class="{k}" x="34" y="{by_bar + 2:.0f}" height="2" rx="1" fill="{accent}" filter="url(#glowS)"/>')
    s.add(chase_button(s, 32, by, 220 if not lab else 300, 40, accent, button, size=19, ls=2.6))
    rain(s, [RAIN_NEAR], 95)
    vignette(s)
    save(fname, s)


# ===================================================================== NEXT
def nxt():
    W, H = 1000, 400
    s = Svg(W, H, "What's next — MLOps, fine-tuning, multimodal AI, teaching",
            "Four things on the horizon: MLOps (deployment, monitoring and production workflows), fine-tuning (LoRA, PEFT, and adapting "
            "open models to real tasks), multimodal AI (vision and language models working together) and teaching (turning projects into "
            "hands-on lessons and workshops). Learn deeply. Build boldly. Share generously.")
    sky(s, [(0, "#02040a"), (.6, "#0a1328"), (1, "#14244a")])
    clouds(s, 5, 0, 110, n=5, color="#1a2a4e", op=.75, dur=52)
    k = lightning(s, 14, 6, bolt_x=520, bolt_y=60, peak=.22, seed=14)
    skyline(s, H, [dict(fill="#0b1630", hmin=120, hmax=260, wmin=34, wmax=90, win=.03, wo=.3, fog=("#22345f", .6))], seed=33)
    rain(s, [RAIN_FAR, RAIN_MID], 101)
    pw, ph, gap, x0, y0 = 226, 286, 16, 24, 22
    items = [("MLOPS", "Deployment, monitoring, and production workflows", P["amber"]),
             ("FINE-TUNING", "LoRA, PEFT, and adapting open models to real tasks", P["blue"]),
             ("MULTIMODAL AI", "Vision and language models working together", P["teal"]),
             ("TEACHING", "Turning projects into hands-on lessons and workshops", P["pink"])]
    for i, (t, d, ac) in enumerate(items):
        x = x0 + i * (pw + gap)
        cx, cy = x + pw / 2, y0 + 82
        s.add(panel(x, y0, pw, ph, fo=.84), brackets(x, y0, pw, ph, c=ac))
        scan(s, x, y0, pw, ph, dur=7, delay=i * 1.7, color=ac, op=.13)
        if i == 0:
            s.add(f'<g transform="translate({cx - 24} {cy - 6})"><g class="spin" style="animation-duration:10s">{gear(0, 0, 25, 10, 6, stroke=ac)}</g></g>'
                  f'<g transform="translate({cx + 26} {cy + 12})"><g class="spinr" style="animation-duration:7.2s">{gear(0, 0, 17, 8, 5, stroke=ac)}</g></g>')
        elif i == 1:
            cols = [[-36, 0, 36], [-54, -18, 18, 54], [-36, 0, 36]]
            xs = [-52, 0, 52]
            edges = "".join(f'<line x1="{xs[a]}" y1="{ya}" x2="{xs[a + 1]}" y2="{yb}"/>' for a in range(2) for ya in cols[a] for yb in cols[a + 1])
            nodes = "".join(f'<circle cx="{xs[a]}" cy="{y}" r="4.5" fill="#060a14" stroke="{ac}" stroke-width="1.4"/>' for a in range(3) for y in cols[a])
            kk = s.uid("lr")
            s.style(f"@keyframes {kk}{{to{{stroke-dashoffset:-60}}}}.{kk}{{animation:{kk} 1.6s linear infinite}}")
            s.add(f'<g transform="translate({cx} {cy})"><g stroke="{ac}" stroke-opacity=".25">{edges}</g>'
                  f'<path class="{kk}" d="M-52 -36L0 18L52 -36" fill="none" stroke="{ac}" stroke-width="2.2" stroke-dasharray="14 46" filter="url(#glowS)"/>{nodes}</g>')
        elif i == 2:
            kk = s.uid("mm")
            s.style(f"@keyframes {kk}{{to{{stroke-dashoffset:-24}}}}.{kk}{{animation:{kk} 1s linear infinite}}")
            s.add(f'<g transform="translate({cx} {cy})"><rect x="-80" y="-30" width="50" height="40" rx="4" fill="none" stroke="{ac}" stroke-width="1.6"/>'
                  f'<path d="M-76 6L-62 -12L-52 -2L-44 -9L-34 6" fill="none" stroke="{ac}" stroke-width="1.6"/><circle cx="-40" cy="-20" r="3.4" fill="{ac}"/>'
                  f'<path class="{kk}" d="M-24 -10H24" stroke="{ac}" stroke-width="2" stroke-dasharray="8 4" filter="url(#glowS)"/>'
                  f'<g fill="{ac}"><rect x="32" y="-30" width="48" height="4" rx="2"/><rect x="32" y="-18" width="40" height="4" rx="2" opacity=".8"/>'
                  f'<rect x="32" y="-6" width="46" height="4" rx="2" opacity=".6"/><rect x="32" y="6" width="28" height="4" rx="2" opacity=".4"/></g>'
                  f'<g transform="translate(0 38)"><path d="M-30 0Q0 -18 30 0Q0 18 -30 0Z" fill="none" stroke="{ac}" stroke-width="1.6"/>'
                  f'<circle r="6" fill="{ac}" class="pulse"/></g></g>')
        else:
            kk = s.uid("ch")
            s.style(f"@keyframes {kk}{{0%{{stroke-dashoffset:200}}55%,85%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:-200}}}}.{kk}{{animation:{kk} 5s ease-in-out infinite}}")
            s.add(f'<g transform="translate({cx} {cy})"><rect x="-64" y="-44" width="128" height="80" rx="5" fill="#071018" stroke="{ac}" stroke-width="1.6"/>'
                  f'<path class="{kk}" d="M-50 20Q-30 -34 -6 -4T44 -28" fill="none" stroke="#f1f6ff" stroke-width="2.2" stroke-linecap="round" stroke-dasharray="200" filter="url(#glowS)"/>'
                  f'<rect x="-30" y="36" width="60" height="4" rx="2" fill="{ac}" opacity=".7"/></g>')
            s.add(s.T("f(x)", cx - 50, cy - 24, MONOB, 14, ac))
        s.add(s.T(t, x + 22, y0 + 178, BEBAS, 34, P["white"], ls=2.2),
              f'<rect x="{x + 22}" y="{y0 + 192}" width="{pw - 44}" height="1" fill="{ac}" opacity=".45"/>')
        yy = y0 + 220
        for ln in wrap(MONO, 14.2, d, pw - 44):
            s.add(s.T(ln, x + 22, yy, MONO, 14.2, "#cfdcf2"))
            yy += 21
    s.add(f'<g filter="url(#glowS)">{s.T("LEARN DEEPLY. BUILD BOLDLY. SHARE GENEROUSLY.", 500, 370, BEBAS, 36, chrome_gradient(s, 344, 372, top="#ffffff", bot="#b9ccee", gid="c3"), "middle", ls=6)}</g>')
    rain(s, [RAIN_NEAR], 102)
    flash(s, k)
    vignette(s)
    save("next.svg", s)


# =================================================================== CONNECT
def connect():
    s = Svg(1000, 400, "Let's connect", "Searchlight sweeping across a rainy night skyline above the text: Building something meaningful "
            "in Data or AI? Let's connect, exchange ideas, and create.")
    sky(s, [(0, "#010206"), (.4, "#08122a"), (.8, "#16294f")], glow=(500, 380, 600, 110, "#3a5a96", .55))
    clouds(s, 31, 10, 150, n=7, color="#1a2a4e", op=.85, dur=58)
    searchlight(s, 500, 372, 500, 30, spread=70, sway=24, dur=10, op=.6)
    k = lightning(s, 15, 9, bolt_x=170, bolt_y=190, peak=.28, seed=17)
    layers = [dict(fill="#0e1a36", hmin=70, hmax=170, wmin=26, wmax=64, win=.03, wo=.35, fog=("#22345f", .55)),
              dict(fill="#091124", hmin=50, hmax=130, wmin=30, wmax=72, win=.08, wo=.7),
              dict(fill="#04070d", hmin=30, hmax=80, wmin=34, wmax=86, win=.14, wo=.95)]
    skyline(s, 380, layers, seed=55)
    s.add('<rect y="380" width="1000" height="20" fill="#02030a"/>')
    rain(s, [RAIN_FAR, RAIN_MID], 111)
    bats(s, [(60, 40, .9, 20, 2, False), (150, 100, .65, 29, 13, True), (100, 130, .5, 35, 24, False)])
    shield(s, 500, 168, 430, 100, .6)
    lets = s.T("LET'S CONNECT", 500, 186, BEBAS, 118, chrome_gradient(s, 96, 190, gid="c4"), "middle", ls=8)
    s.add(f'<g filter="url(#glowS)">{lets}</g>',
          s.T("Building something meaningful in Data or AI?", 500, 236, MONOB, 19, "#e3ecfb", "middle", ls=.8),
          s.T("Let's connect, exchange ideas, and create.", 500, 266, MONO, 19, P["amber2"], "middle", ls=.8))
    rain(s, [RAIN_NEAR], 112)
    flash(s, k)
    vignette(s)
    save("connect.svg", s)


# =================================================================== FOOTER
def footer():
    s = Svg(1000, 300, "Thanks for visiting my corner of the internet",
            "A wet street at night with two street lamps, puddle ripples and distant lightning. Thanks for visiting my corner of the internet. "
            "Designed in Markdown, powered by curiosity.")
    sky(s, [(0, "#010206"), (.45, "#08122a"), (.7, "#15284d")], glow=(500, 176, 600, 70, "#3a5a96", .5))
    clouds(s, 41, 0, 90, n=5, color="#1a2a4e", op=.85, dur=50)
    k = lightning(s, 16, 12, bolt_x=820, bolt_y=130, peak=.26, seed=23)
    skyline(s, 186, [dict(fill="#0e1a36", hmin=50, hmax=120, wmin=26, wmax=64, win=.03, wo=.35, fog=("#22345f", .55)),
                     dict(fill="#091124", hmin=34, hmax=90, wmin=30, wmax=72, win=.09, wo=.75),
                     dict(fill="#04070d", hmin=18, hmax=50, wmin=34, wmax=86, win=.15, wo=.95)], seed=63)
    s.df('<linearGradient id="gnd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c1730"/><stop offset=".3" stop-color="#070d1c"/><stop offset="1" stop-color="#020307"/></linearGradient>')
    s.add('<rect y="186" width="1000" height="114" fill="url(#gnd)"/>', '<rect y="186" width="1000" height="1.2" fill="#3a5a96" opacity=".5"/>')
    reflections(s, 190, 270, 9, n=28)
    ripples(s, 200, 292, 30, 12)
    c1 = lamp(s, 150, 262, 118)
    c2 = lamp(s, 850, 262, 118)
    rain(s, [RAIN_FAR, RAIN_MID], 121)
    rain(s, [(26, 8, 18, 1.2, .85, .6, "#fff0c0", .2)], 122, clip=c1)
    rain(s, [(26, 8, 18, 1.2, .85, .6, "#fff0c0", .2)], 123, clip=c2)
    bats(s, [(40, 22, .7, 26, 5, True), (96, 60, .5, 38, 19, False)])
    shield(s, 500, 100, 420, 60, .55)
    s.add(s.T("Thanks for visiting my corner of the internet.", 500, 108, SERIF, 40, "#eaf1ff", "middle"),
          f'<rect x="380" y="130" width="240" height="1.4" fill="{P["amber"]}" opacity=".7" filter="url(#glowS)"/>',
          s.T("DESIGNED IN MARKDOWN · POWERED BY CURIOSITY", 500, 234, MONOB, 14, P["steel"], "middle", ls=4.5))
    rain(s, [RAIN_NEAR], 124)
    flash(s, k)
    vignette(s)
    save("footer.svg", s)


if __name__ == "__main__":
    hero()
    badges()
    button("btn-explore.svg", "EXPLORE MY WORK", P["amber"], 360)
    button("btn-github.svg", "FOLLOW MY JOURNEY", P["amber"], 360)
    button("btn-projects.svg", "EXPLORE THE LAB", P["blue"], 360)
    banner(1, "ABOUT", "The person behind the pixels", scene_about)
    banner(2, "TECH UNIVERSE", "Tools are the medium / thinking is the superpower", scene_tech)
    banner(3, "PROJECTS", "Ideas in motion / experiments turned into built work", scene_projects)
    banner(4, "WHAT'S NEXT", "Learn deeply. Build boldly. Share generously.", scene_next)
    banner(5, "CONNECT", "Let's build something meaningful together", scene_connect)
    about()
    arsenal()
    card("proj-interviewiq.svg", P["amber"], "AI / INTERVIEW", "CASE 001", "INTERVIEWIQ",
         "An interview-focused project exploring smarter preparation, structured evaluation, and AI-supported interview workflows.",
         ["Interview preparation", "Structured evaluation", "AI-assisted workflows"], "VIEW PROJECT")
    card("proj-resume.svg", P["blue"], "RECOMMENDATION SYSTEM", "CASE 002", "AI RESUME RECOMMENDATION SYSTEM",
         "A project exploring resume intelligence, candidate matching, and recommendation workflows powered by data-driven approaches.",
         ["Resume analysis", "Candidate matching", "Recommendation logic"], "VIEW PROJECT")
    card("proj-mxpertz.svg", P["teal"], "RECRUITMENT AI", "CASE 003", "MXPERTZ",
         "A recruitment-focused resume evaluation and candidate-screening project using Llama 3 and the Groq API.",
         ["Resume evaluation", "Candidate screening", "LLM-powered analysis"], "VIEW PROJECT")
    card("proj-lab.svg", P["pink"], "IN THE LAB", "CASE ???", "MORE EXPERIMENTS LOADING...",
         "The lab is always active. I keep exploring new concepts, testing approaches, and building projects that connect data with real-world use cases.",
         None, "EXPLORE ALL REPOSITORIES", lab=True)
    nxt()
    connect()
    footer()
