"""One look for every figure written for the manuscript: the same red, blue, grays and type
as the website. Standard library only; each function returns a self-contained SVG."""
from __future__ import annotations

import html
import json
import textwrap
from pathlib import Path

WORLD_FILE = Path(__file__).resolve().parent.parent / "docs" / "world.js"

RED, BLUE = "#A31F34", "#1F5A96"
INK, GRAY_DARK, GRAY, GRAY_LIGHT, WHITE = "#222222", "#4B4B4B", "#8A8B8C", "#C2C0BF", "#FFFFFF"
NONE = "#D6D5D4"
# Record counts on maps: the colors and class steps of docs/map.js and docs/style.css.
RAMP = ["#CBDDF0", "#A9C5E4", "#86ABD6", "#6390C5", "#4176B0", "#1F5A96", "#143F6D", "#092241"]
CUTS = [1, 10, 100, 1_000, 10_000, 100_000, 300_000, 1_000_000]
CLASSES = ["0", "1 to 9", "10 to 99", "100 to 999", "1,000 to 9,999", "10,000 to 99,999",
           "100,000 to 299,999", "300,000 to 999,999", "1,000,000 or more"]
FONT = "Helvetica Neue, Helvetica, Arial, Liberation Sans, sans-serif"
# Female, male, both, no term. Solid fills, named by the legend and the printed values.
SEX_LABELS = ["Female terms only", "Male terms only", "Both", "No sex term"]
SEX_FILLS = [RED, BLUE, GRAY, NONE]
# The sex group of a condition: one solid color a side; the label says anatomy or predominant.
GROUP_LEGEND = [("Female groups", RED), ("Male groups", BLUE), ("Shared", GRAY)]


def group_fill(group: str) -> str:
    return {"f": RED, "m": BLUE}.get(group[:1].lower(), GRAY)


def median_text(value: float) -> str:
    """Small medians keep their half, so 0.5 is not shown as 0."""
    return f"{value:,.0f}" if value >= 100 else f"{value:g}"


def _text(x, y, value, fill=INK, size=12, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" {extra}>'
            f'{html.escape(str(value))}</text>')


def _legend(items, x, y, extra=34, per_char=7.0):
    body = []
    for label, fill in items:
        body.append(f'<rect x="{x:.0f}" y="{y}" width="12" height="12" fill="{fill}"/>')
        body.append(_text(x + 17, y + 10, label))
        x += extra + per_char * len(label)
    return body


def _page(width, height, title, note, body, size=11):
    """Frame, title and note. The page grows by one line for each extra line of note."""
    lines = textwrap.wrap(note, int((width - 24) / (size * 0.54))) or [""]
    base = height - 10
    step = size + 3
    height += step * (len(lines) - 1)
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{FONT}">',
        f'<rect width="{width}" height="{height}" fill="{WHITE}"/>',
        f'<rect x="12" y="8" width="4" height="16" fill="{RED}"/>',
        _text(24, 21, title, size=14, extra='font-weight="600"'), *body,
        *(_text(12, base + step * i, line, GRAY_DARK, size) for i, line in enumerate(lines)),
        "</svg>"]) + "\n"


def group_chart(title: str, panels: list[tuple[str, list[tuple[str, float, float]]]],
                note: str) -> str:
    """Small multiples, one per measure. Each row is (sex group, median, total); every panel
    has its own scale. The bar is the median and the total is printed beside it."""
    width, left, bar, step = 760, 175, 330, 22
    body, y = [], 36
    for name, rows in panels:
        peak = max([1, *(median for _, median, _ in rows)])
        body.append(_text(12, y + 12, name, extra='font-weight="600"'))
        y += 20
        for label, median, total in rows:
            length = max(bar * median / peak, 1 if median else 0)
            body.append(_text(left - 8, y + 13, label, GRAY_DARK, extra='text-anchor="end"'))
            if length:
                body.append(f'<rect x="{left}" y="{y + 2}" width="{length:.1f}" height="14" '
                            f'rx="3" fill="{group_fill(label)}"/>')
            body.append(_text(left + length + 6, y + 13,
                              f"{median_text(median)} (total {int(total):,})"))
            y += step
        y += 12
    return _page(width, y + 22, title, note, body)


def world_map(title: str, counts: dict[str, float], note: str,
              white: str = "none found") -> str:
    """Counts by country (ISO alpha-2). Uses the outlines the website ships in docs/world.js."""
    source = WORLD_FILE.read_text(encoding="utf-8")
    world = json.loads(source[source.index("window.ATLAS_WORLD=") + 19:].rstrip().rstrip(";"))
    # The map is 960 wide, so its lettering is larger than the charts' to stay readable in print.
    width, height, size = world["width"], world["height"] + 160, 16
    body = ['<g transform="translate(0 32)">',
            f'<path d="{world["sphere"]}" fill="#FBFBFB" stroke="{GRAY_LIGHT}"/>']
    for country in world["countries"]:
        if not country["c"]:
            fill = GRAY_LIGHT
        else:
            value = counts.get(country["c"], 0)
            fill = [WHITE, *RAMP][sum(value >= cut for cut in CUTS)]
        body.append(f'<path d="{country["d"]}" fill="{fill}" stroke="{GRAY}" '
                    f'stroke-width="0.4"/>')
        if country["s"] and country["c"] and counts.get(country["c"], 0) >= 1:
            body.append(f'<circle cx="{country["x"]}" cy="{country["y"]}" r="2.4" '
                        f'fill="{fill}" stroke="{GRAY}" stroke-width="0.4"/>')
    body.append("</g>")
    x, y = 12, height - 110
    for label, fill in zip(CLASSES, [WHITE, *RAMP]):
        if x + 24 + 8.6 * len(label) > width:
            x, y = 12, y + 24
        body.append(f'<rect x="{x:.0f}" y="{y}" width="18" height="15" fill="{fill}" '
                    f'stroke="{GRAY}"/>')
        body.append(_text(x + 24, y + 13, label, size=size))
        x += 44 + 8.6 * len(label)
    body.append(_text(12, height - 36, f"White = {white}. Gray = no country code. "
                      "Not adjusted for population. Map: Natural Earth.", GRAY_DARK, size))
    return _page(width, height, title, note, body, size=size)
