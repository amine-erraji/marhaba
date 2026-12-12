"""Generated SVG illustrations in a Moroccan style.

Riads, cities and guides get a unique picture without needing any photo
files: a horseshoe-arch doorway framing a city-specific courtyard scene,
decorated with zellige (8-point star) tile patterns. Admin-uploaded images
replace these automatically.
"""
import math
import random

from flask import Blueprint, Response, abort

from .db import get_db

bp = Blueprint("art", __name__, url_prefix="/art")

PALETTES = {
    #          sky top,  sky bottom, wall,     wall dark, accent,   tile A,   tile B
    "blue": ("#8EC3EE", "#E9F4FD", "#2F6DB5", "#1B4F8F", "#E9B949", "#1F5AA6", "#F4F8FD"),
    "terracotta": ("#F3B98A", "#FDEBD8", "#C0583A", "#8E3B24", "#E9B949", "#1F5AA6", "#F6E7CC"),
    "green": ("#B9DFC8", "#EEF8F1", "#2E7D5B", "#1D5A40", "#E9B949", "#1F5AA6", "#F3EBD8"),
    "teal": ("#A9DCEA", "#ECF8FB", "#2A8C8C", "#1C6464", "#E9B949", "#1F5AA6", "#F4F1E6"),
    "sand": ("#F7CF97", "#FFF2DE", "#D29A52", "#A06D33", "#1F5AA6", "#1F5AA6", "#FBF0DC"),
}


def star_points(cx, cy, r_out, r_in, n=8, rot=0.0):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + math.pi * i / n
        pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
    return " ".join(pts)


def zellige_pattern(pid, a, b, size=48, opacity=0.18):
    s = size
    return (
        f'<pattern id="{pid}" width="{s}" height="{s}" patternUnits="userSpaceOnUse">'
        f'<polygon points="{star_points(s / 2, s / 2, s * 0.42, s * 0.2)}" fill="{b}" opacity="{opacity}"/>'
        f'<polygon points="{star_points(s / 2, s / 2, s * 0.18, s * 0.08, rot=math.pi / 8)}" fill="{a}" opacity="{opacity + 0.15}"/>'
        f'<circle cx="0" cy="0" r="{s * 0.12}" fill="{b}" opacity="{opacity}"/>'
        f'<circle cx="{s}" cy="0" r="{s * 0.12}" fill="{b}" opacity="{opacity}"/>'
        f'<circle cx="0" cy="{s}" r="{s * 0.12}" fill="{b}" opacity="{opacity}"/>'
        f'<circle cx="{s}" cy="{s}" r="{s * 0.12}" fill="{b}" opacity="{opacity}"/>'
        "</pattern>"
    )


def backdrop(theme, rng, w, h, horizon):
    """City-specific scenery drawn behind the courtyard."""
    p = PALETTES[theme]
    out = []
    if theme == "blue":  # Rif mountains + blue houses
        out.append(f'<path d="M0 {horizon - 40} L{w * .2:.0f} {horizon - 150} L{w * .38:.0f} {horizon - 70} '
                   f'L{w * .6:.0f} {horizon - 175} L{w * .82:.0f} {horizon - 80} L{w} {horizon - 130} L{w} {horizon} L0 {horizon} Z" fill="#7FA7C9" opacity=".55"/>')
        for i in range(9):
            x = i * w / 8 - 20 + rng.randint(-10, 10)
            bh = rng.randint(40, 90)
            out.append(f'<rect x="{x:.0f}" y="{horizon - bh}" width="{rng.randint(55, 80)}" height="{bh}" '
                       f'fill="{rng.choice(["#4F8FD6", "#6AA6E3", "#3B7BC6", "#8DBDEB"])}"/>')
            out.append(f'<rect x="{x + 18:.0f}" y="{horizon - bh + 14}" width="10" height="14" rx="5" fill="#1B4F8F" opacity=".6"/>')
    elif theme == "terracotta":  # minaret + palms
        mx = w * rng.uniform(.58, .72)
        out.append(f'<rect x="{mx:.0f}" y="{horizon - 230}" width="46" height="230" fill="#B8664A"/>')
        out.append(f'<rect x="{mx + 8:.0f}" y="{horizon - 262}" width="30" height="34" fill="#A85A40"/>')
        out.append(f'<circle cx="{mx + 23:.0f}" cy="{horizon - 270}" r="7" fill="{p[4]}"/>')
        for k in range(3):
            out.append(f'<rect x="{mx + 15:.0f}" y="{horizon - 210 + k * 60}" width="16" height="22" rx="8" fill="#7E3A26" opacity=".7"/>')
        out.append(f'<rect x="0" y="{horizon - 60}" width="{w}" height="60" fill="#D27B57" opacity=".75"/>')
        for px in (w * .18, w * .86):
            out.append(palm(px, horizon - 40, rng))
    elif theme == "green":  # Fès roofs with green tiles
        for i in range(7):
            x = i * w / 6 - 30
            bh = rng.randint(60, 120)
            out.append(f'<rect x="{x:.0f}" y="{horizon - bh}" width="{w / 6 + 10:.0f}" height="{bh}" fill="{rng.choice(["#E6D3B3", "#D9C29C", "#EADCC2"])}"/>')
            out.append(f'<path d="M{x - 6:.0f} {horizon - bh} L{x + w / 12 + 5:.0f} {horizon - bh - 26} L{x + w / 6 + 16:.0f} {horizon - bh} Z" fill="#2E7D5B"/>')
    elif theme == "teal":  # Atlantic, ramparts, boats
        out.append(f'<rect x="0" y="{horizon - 90}" width="{w}" height="90" fill="#3BA3B5" opacity=".8"/>')
        for i in range(4):
            bx = rng.uniform(.05, .9) * w
            out.append(f'<path d="M{bx:.0f} {horizon - 50} h46 l-8 14 h-30 Z" fill="#1F5AA6"/>')
        for i in range(12):
            x = i * w / 11
            out.append(f'<rect x="{x:.0f}" y="{horizon - 28}" width="{w / 22:.0f}" height="12" fill="#C9B48A"/>')
        out.append(f'<rect x="0" y="{horizon - 18}" width="{w}" height="18" fill="#C9B48A"/>')
        out.append(f'<path d="M{w * .3:.0f} {horizon - 140} q12 -10 24 0 q12 -10 24 0" stroke="#fff" stroke-width="3" fill="none"/>')
    else:  # sand: Sahara dunes
        out.append(f'<path d="M0 {horizon - 60} Q{w * .25:.0f} {horizon - 170} {w * .5:.0f} {horizon - 80} '
                   f'T{w} {horizon - 110} L{w} {horizon} L0 {horizon} Z" fill="#E9B472"/>')
        out.append(f'<path d="M0 {horizon - 20} Q{w * .35:.0f} {horizon - 100} {w * .7:.0f} {horizon - 30} '
                   f'T{w} {horizon - 50} L{w} {horizon} L0 {horizon} Z" fill="#DA9C55"/>')
        out.append(f'<circle cx="{w * .78:.0f}" cy="{horizon - 210}" r="34" fill="#FBD38D" opacity=".9"/>')
    return "".join(out)


def palm(x, base, rng):
    hgt = rng.randint(110, 150)
    leaves = "".join(
        f'<path d="M{x:.0f} {base - hgt} q{dx} -18 {dx * 2} {dy}" stroke="#2E6B4A" stroke-width="7" fill="none" stroke-linecap="round"/>'
        for dx, dy in ((-26, 8), (26, 8), (-22, 30), (22, 30), (0, -2))
    )
    return f'<path d="M{x:.0f} {base} q6 -{hgt / 2:.0f} 0 -{hgt}" stroke="#8B6A43" stroke-width="8" fill="none"/>{leaves}'


def courtyard(p, rng, w, h, horizon):
    """Tiled floor in perspective with a central fountain."""
    a, b = p[5], p[6]
    out = [f'<rect x="0" y="{horizon}" width="{w}" height="{h - horizon}" fill="{b}"/>']
    rows = 6
    for r in range(rows):
        y0 = horizon + (h - horizon) * (r / rows) ** 1.4
        y1 = horizon + (h - horizon) * ((r + 1) / rows) ** 1.4
        cols = 10
        for c in range(cols):
            if (r + c) % 2:
                x0, x1 = c * w / cols, (c + 1) * w / cols
                out.append(f'<rect x="{x0:.0f}" y="{y0:.1f}" width="{x1 - x0:.0f}" height="{y1 - y0:.1f}" fill="{a}" opacity=".85"/>')
    cx, cy = w / 2, horizon + (h - horizon) * .55
    out.append(f'<ellipse cx="{cx}" cy="{cy + 22}" rx="110" ry="26" fill="#000" opacity=".12"/>')
    out.append(f'<ellipse cx="{cx}" cy="{cy}" rx="104" ry="28" fill="{p[3]}"/>')
    out.append(f'<ellipse cx="{cx}" cy="{cy - 4}" rx="92" ry="21" fill="#7CC4E4"/>')
    out.append(f'<rect x="{cx - 9}" y="{cy - 58}" width="18" height="56" rx="6" fill="{p[6]}" stroke="{p[3]}" stroke-width="3"/>')
    out.append(f'<ellipse cx="{cx}" cy="{cy - 60}" rx="30" ry="9" fill="{p[6]}" stroke="{p[3]}" stroke-width="3"/>')
    out.append(f'<path d="M{cx} {cy - 66} q-22 -26 -38 6 M{cx} {cy - 66} q22 -26 38 6" stroke="#BFE6F5" stroke-width="3" fill="none"/>')
    return "".join(out)


def lantern(x, y, color):
    return (f'<line x1="{x}" y1="0" x2="{x}" y2="{y - 24}" stroke="#5A4630" stroke-width="2"/>'
            f'<path d="M{x - 14} {y - 22} h28 l-5 -10 h-18 Z" fill="#8C6A2F"/>'
            f'<path d="M{x - 15} {y - 22} q15 54 30 0 Z" fill="{color}" opacity=".95"/>'
            f'<path d="M{x - 8} {y - 18} q8 34 16 0 Z" fill="#FFE7A3" opacity=".9"/>'
            f'<circle cx="{x}" cy="{y + 12}" r="4" fill="#8C6A2F"/>')


def plant(x, base, color):
    return (f'<path d="M{x - 26} {base - 50} h52 l-8 50 h-36 Z" fill="{color}"/>'
            f'<path d="M{x - 26} {base - 50} h52" stroke="#fff" stroke-width="3" opacity=".5"/>'
            + "".join(f'<ellipse cx="{x + dx}" cy="{base - 70 - dy}" rx="14" ry="30" fill="#3E8E5E" '
                      f'transform="rotate({rot} {x + dx} {base - 70 - dy})"/>'
                      for dx, dy, rot in ((-14, 0, -25), (14, 0, 25), (0, 14, 0))))


def riad_svg(seed, theme, label=""):
    rng = random.Random(seed)
    p = PALETTES.get(theme, PALETTES["blue"])
    w, h = 800, 560
    ax0, ax1, spring = 245, 555, 290
    half = (ax1 - ax0) / 2
    r = half * 1.12
    arch = f"M{ax0} {h} L{ax0} {spring} A{r:.0f} {r:.0f} 0 1 1 {ax1} {spring} L{ax1} {h} Z"
    horizon = 400
    sid = f"s{seed}"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice" role="img" aria-label="{label}">',
        "<defs>",
        f'<linearGradient id="sky{sid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{p[0]}"/><stop offset="1" stop-color="{p[1]}"/></linearGradient>',
        f'<linearGradient id="wall{sid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{p[2]}"/><stop offset="1" stop-color="{p[3]}"/></linearGradient>',
        zellige_pattern(f"z{sid}", p[4], "#FFFFFF", 52, .14),
        f'<clipPath id="arch{sid}"><path d="{arch}"/></clipPath>',
        "</defs>",
        f'<rect width="{w}" height="{h}" fill="url(#wall{sid})"/>',
        f'<rect width="{w}" height="{h}" fill="url(#z{sid})"/>',
        f'<g clip-path="url(#arch{sid})">',
        f'<rect width="{w}" height="{h}" fill="url(#sky{sid})"/>',
        backdrop(theme, rng, w, h, horizon),
        courtyard(p, rng, w, h, horizon),
        "</g>",
        # arch frame: carved plaster band + gold line + tile ring
        f'<path d="{arch}" fill="none" stroke="{p[6]}" stroke-width="26" opacity=".95"/>',
        f'<path d="{arch}" fill="none" stroke="{p[5]}" stroke-width="26" stroke-dasharray="6 10" opacity=".55"/>',
        f'<path d="{arch}" fill="none" stroke="{p[4]}" stroke-width="4" transform="translate(0 0)"/>',
        # bottom zellige band
        f'<rect x="0" y="{h - 46}" width="{ax0 - 13}" height="46" fill="{p[6]}"/>',
        f'<rect x="{ax1 + 13}" y="{h - 46}" width="{w - ax1 - 13}" height="46" fill="{p[6]}"/>',
    ]
    for x in range(0, w, 34):
        if x + 30 < ax0 - 13 or x > ax1 + 13:
            parts.append(f'<polygon points="{star_points(x + 17, h - 23, 14, 6)}" fill="{p[5]}"/>')
    parts.append(f'<rect x="0" y="{h - 50}" width="{w}" height="4" fill="{p[4]}"/>')
    lantern_colors = ["#E9B949", "#D9643A", "#2E8B77", "#5B7FD6"]
    for x in rng.sample([70, 130, 670, 730], 2):
        parts.append(lantern(x, rng.randint(150, 230), rng.choice(lantern_colors)))
    parts.append(plant(150, h - 50, p[5] if theme != "blue" else "#C0583A"))
    parts.append(plant(650, h - 50, p[5] if theme != "blue" else "#C0583A"))
    parts.append("</svg>")
    return "".join(parts)


def guide_svg(seed, theme, initials):
    rng = random.Random(seed)
    p = PALETTES.get(theme, PALETTES["blue"])
    rot = rng.choice([0, math.pi / 8])
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300" role="img">'
        f'<defs><linearGradient id="g{seed}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{p[2]}"/>'
        f'<stop offset="1" stop-color="{p[3]}"/></linearGradient>{zellige_pattern(f"gz{seed}", p[4], "#fff", 40, .16)}</defs>'
        f'<rect width="300" height="300" fill="url(#g{seed})"/><rect width="300" height="300" fill="url(#gz{seed})"/>'
        f'<polygon points="{star_points(150, 150, 118, 92, rot=rot)}" fill="{p[6]}"/>'
        f'<polygon points="{star_points(150, 150, 104, 82, rot=rot)}" fill="none" stroke="{p[4]}" stroke-width="4"/>'
        f'<circle cx="150" cy="150" r="70" fill="{p[2]}"/>'
        f'<text x="150" y="150" text-anchor="middle" dominant-baseline="central" font-family="Georgia, serif" '
        f'font-size="58" fill="#fff" letter-spacing="2">{initials}</text></svg>'
    )


def svg_response(body):
    resp = Response(body, mimetype="image/svg+xml")
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp


@bp.route("/riad/<int:riad_id>.svg")
def riad_art(riad_id):
    row = get_db().query("SELECT r.name, c.theme FROM riads r JOIN cities c ON c.id = r.city_id WHERE r.id = ?",
                         (riad_id,), one=True)
    if not row:
        abort(404)
    return svg_response(riad_svg(riad_id * 7919, row["theme"], row["name"]))


@bp.route("/city/<int:city_id>.svg")
def city_art(city_id):
    row = get_db().query("SELECT name_en, theme FROM cities WHERE id = ?", (city_id,), one=True)
    if not row:
        abort(404)
    return svg_response(riad_svg(city_id * 104729, row["theme"], row["name_en"]))


@bp.route("/guide/<int:guide_id>.svg")
def guide_art(guide_id):
    row = get_db().query("SELECT gd.name, c.theme FROM guides gd JOIN cities c ON c.id = gd.city_id WHERE gd.id = ?",
                         (guide_id,), one=True)
    if not row:
        abort(404)
    initials = "".join(part[0] for part in row["name"].split()[:2]).upper()
    return svg_response(guide_svg(guide_id, row["theme"], initials))
