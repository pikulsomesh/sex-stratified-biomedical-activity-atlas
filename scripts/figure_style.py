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


def _page(width, height, title, note, body):
    """Frame, title and note. The page grows by one line for each extra line of note."""
    lines = textwrap.wrap(note, int((width - 24) / 5.9)) or [""]
    base = height - 10
    height += 14 * (len(lines) - 1)
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{FONT}">',
        f'<rect width="{width}" height="{height}" fill="{WHITE}"/>',
        f'<rect x="12" y="8" width="4" height="16" fill="{RED}"/>',
        _text(24, 21, title, size=14, extra='font-weight="600"'), *body,
        *(_text(12, base + 14 * i, line, GRAY_DARK, 11) for i, line in enumerate(lines)),
        "</svg>"]) + "\n"


def bar_chart(title: str, pairs: list[tuple[str, float]], note: str,
              fills: list[str] | None = None, legend: list[tuple[str, str]] | None = None) -> str:
    """A horizontal bar chart. Bars without a sex meaning stay dark gray."""
    width, left, step = 760, 270, 24
    peak = max((v for _, v in pairs), default=0) or 1
    top = 58 if legend else 34
    body = _legend(legend, left, 34) if legend else []
    for index, (label, value) in enumerate(pairs):
        y = top + index * step
        fill = fills[index] if fills else GRAY_DARK
        length = max((width - left - 90) * value / peak, 1 if value else 0)
        body.append(_text(left - 8, y + 13, textwrap.shorten(label, 40, placeholder=" ..."),
                          GRAY_DARK, extra='text-anchor="end"'))
        body.append(f'<rect x="{left}" y="{y + 2}" width="{length:.1f}" height="14" rx="3" '
                    f'fill="{fill}"/>')
        body.append(_text(left + length + 6, y + 13, f"{int(value):,}"))
    return _page(width, top + 28 + step * len(pairs), title, note, body)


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


def sex_split_chart(title: str, rows: list[tuple[str, list[float]]], note: str) -> str:
    """One 100% bar per kind of record: female only, male only, both, no term."""
    width, left, right, step = 760, 205, 20, 44
    body = _legend(zip(SEX_LABELS, SEX_FILLS), left, 34)
    for index, (label, values) in enumerate(rows):
        y, total, x = 58 + index * step, sum(values) or 1, float(left)
        body.append(_text(left - 8, y + 14, label, GRAY_DARK, extra='text-anchor="end"'))
        for value, fill in zip(values, SEX_FILLS):
            length = (width - left - right) * value / total
            if length:
                gap = 2 if length > 4 else 0
                body.append(f'<rect x="{x:.1f}" y="{y}" width="{length - gap:.1f}" height="20" '
                            f'fill="{fill}"/>')
                x += length
        parts = " · ".join(f"{name.lower()} {100 * v / total:.1f}%"
                           for name, v in zip(SEX_LABELS, values))
        body.append(_text(left, y + 34, f"{parts} · n = {int(sum(values)):,}", GRAY_DARK, 11))
    return _page(width, 80 + step * len(rows), title, note, body)


def world_map(title: str, counts: dict[str, float], note: str,
              white: str = "none found") -> str:
    """Counts by country (ISO alpha-2). Uses the outlines the website ships in docs/world.js."""
    source = WORLD_FILE.read_text(encoding="utf-8")
    world = json.loads(source[source.index("window.ATLAS_WORLD=") + 19:].rstrip().rstrip(";"))
    width, height = world["width"], world["height"] + 110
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
    x, y = 12, height - 62
    for label, fill in zip(CLASSES, [WHITE, *RAMP]):
        body.append(f'<rect x="{x}" y="{y}" width="14" height="11" fill="{fill}" '
                    f'stroke="{GRAY}"/>')
        body.append(_text(x + 19, y + 10, label, size=11))
        x += 32 + 5.9 * len(label)
    body.append(_text(12, height - 28, f"White = {white}. Not adjusted for population. "
                      "Map: Natural Earth.", GRAY_DARK, 11))
    return _page(width, height, title, note, body)
