"""Every figure of the paper, drawn from committed aggregates and never typed in by hand.

    python3 scripts/render_paper.py --month YYYY-MM    records by category and the two maps
    python3 paper/figures.py                           the female-to-male comparison figure

Titles and notes live in the captions, not in the artwork.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import style  # noqa: E402
from matplotlib import pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, PathPatch, Rectangle  # noqa: E402
from matplotlib.path import Path as Outline  # noqa: E402

WORLD_FILE = HERE.parent / "docs" / "world.js"
COMPARISONS_FILE = HERE.parent / "config" / "comparisons.json"
RED, BLUE, GRAY = style.ATLAS["red"], style.ATLAS["blue"], style.ATLAS["gray"]
GRAY_DARK, GRAY_LIGHT = style.ATLAS["gray_dark"], style.ATLAS["gray_light"]
CUTS = [1, 10, 100, 1_000, 10_000, 100_000, 300_000, 1_000_000]
CLASSES = ["0", "1 to 9", "10 to 99", "100 to 999", "1,000 to 9,999", "10,000 to 99,999",
           "100,000 to 299,999", "300,000 to 999,999", "1,000,000 or more"]
# Panel letters. A journal that asks for lower case sets this before drawing.
LETTERS = "ABCD"
SHORT_CLASSES = ["0", "1–9", "10–99", "100–999", "1k–9.9k", "10k–99k", "100k–299k", "300k–999k", "1M+"]


def group_fill(group: str) -> str:
    """One solid color a side; the label says anatomy or predominant."""
    return {"f": RED, "m": BLUE}.get(group[:1].lower(), GRAY)


def median_text(value: float) -> str:
    """Small medians keep their half, so 0.5 is not shown as 0."""
    return f"{value:,.0f}" if value >= 100 else f"{value:g}"


def _page(height: float):
    figure = plt.figure(figsize=(style.TEXT_WIDTH, height))

    def axes(left: float, top: float, width: float, tall: float):
        """An axes placed in inches from the top left corner."""
        return figure.add_axes((left / style.TEXT_WIDTH, 1 - (top + tall) / height,
                                width / style.TEXT_WIDTH, tall / height))

    def write(left: float, top: float, words: str, **look):
        figure.text(left / style.TEXT_WIDTH, 1 - top / height, words, va="top", ha="left", **look)

    return figure, axes, write


def _heading(write, left: float, top: float, letter: str, name: str) -> None:
    write(left, top, letter, fontsize=11.5, fontweight="bold")
    write(left + 0.2, top + 0.015, name, fontsize=10)


def group_chart(panels: list[tuple[str, list[tuple[str, float, float]]]]):
    """Small multiples, one per measure, two to a row. Each row is (category, median, total);
    every panel has its own scale. The bar is the median; the total is printed in parentheses."""
    rows = max(len(body) for _, body in panels)
    bar, head, gap = 0.235, 0.27, 0.14
    block = head + bar * rows + gap
    figure, axes, write = _page(block * ((len(panels) + 1) // 2) - gap + 0.03)
    for i, (name, body) in enumerate(panels):
        column, line = i % 2, i // 2
        left, width = (1.56, 2.3) if column == 0 else (4.12, 2.36)
        top = line * block
        _heading(write, 0 if column == 0 else left, top, LETTERS[i], name)
        ax = axes(left, top + head, width, bar * rows)
        peak = max([1, *(median for _, median, _ in body)])
        for j, (label, median, total) in enumerate(body):
            length = max(median / peak, 0.006 if median else 0)
            ax.add_patch(Rectangle((0, j + 0.16), length, 0.68, facecolor=group_fill(label), linewidth=0))
            ax.text(length + 0.025, j + 0.52, f"{median_text(median)} ({int(total):,})",
                    va="center", ha="left", fontsize=8.5)
        ax.set_xlim(0, 1.78)
        ax.set_ylim(len(body), 0)
        ax.set_xticks([])
        ax.set_yticks([j + 0.5 for j in range(len(body))])
        ax.set_yticklabels([label for label, _, _ in body] if column == 0 else [], fontsize=8.5)
        ax.tick_params(length=0, pad=3)
        ax.spines["bottom"].set_visible(False)
        ax.spines["left"].set_color(GRAY_LIGHT)
    return figure


def _outline(d: str) -> Outline | None:
    """The rings of one outline written as SVG path data (move, line and close only)."""
    points, codes = [], []
    for ring in filter(None, d.split("Z")):
        for part in filter(None, ring.split("M")):
            pairs = [tuple(map(float, p.split(","))) for p in part.split("L") if p]
            if len(pairs) < 2:
                continue
            points += [*pairs, pairs[0]]
            codes += [Outline.MOVETO, *[Outline.LINETO] * (len(pairs) - 1), Outline.CLOSEPOLY]
    return Outline(points, codes) if points else None


def world() -> dict:
    """The outlines the website ships in docs/world.js."""
    source = WORLD_FILE.read_text(encoding="utf-8")
    return json.loads(source[source.index("window.ATLAS_WORLD=") + 19:].rstrip().rstrip(";"))


def map_fill(value: float) -> str:
    return ["#FFFFFF", *style.RAMP][sum(value >= cut for cut in CUTS)]


def world_map(counts: dict[str, float]):
    """Record counts by country (ISO alpha-2); white is zero, gray is a shape with no country code."""
    data = world()
    map_height = style.TEXT_WIDTH * data["height"] / data["width"]
    figure, axes, write = _page(map_height + 0.5)
    ax = axes(0, 0, style.TEXT_WIDTH, map_height)
    ax.set_xlim(0, data["width"])
    ax.set_ylim(data["height"], 0)
    ax.set_axis_off()
    ax.add_patch(PathPatch(_outline(data["sphere"]), facecolor="#FBFBFB", edgecolor=GRAY_LIGHT, linewidth=0.6))
    for country in data["countries"]:
        fill = map_fill(counts.get(country["c"], 0)) if country["c"] else GRAY_LIGHT
        shape = _outline(country["d"])
        if shape is not None:
            ax.add_patch(PathPatch(shape, facecolor=fill, edgecolor=GRAY, linewidth=0.25))
        if country["s"] and country["c"] and counts.get(country["c"], 0) >= 1:
            ax.add_patch(Circle((float(country["x"]), float(country["y"])), 2.4,
                                facecolor=fill, edgecolor=GRAY, linewidth=0.25, zorder=3))
    step, box, top = 0.645, 0.645, map_height + 0.1
    key = axes(0, top, style.TEXT_WIDTH, 0.14)
    key.set_xlim(0, style.TEXT_WIDTH)
    key.set_ylim(0, 1)
    key.set_axis_off()
    for i, (label, fill) in enumerate(zip([*SHORT_CLASSES, "no code"], ["#FFFFFF", *style.RAMP, GRAY_LIGHT])):
        left = 0.02 + i * step
        key.add_patch(Rectangle((left, 0.04), box - 0.05, 0.92, facecolor=fill, edgecolor=GRAY, linewidth=0.5))
        write(left, top + 0.18, label, fontsize=8.5)
    return figure


def comparison_data(source: Path = COMPARISONS_FILE) -> dict:
    return json.loads(source.read_text(encoding="utf-8"))


def ratio_chart(data: dict):
    """Median female-to-male multiple per unit of burden with its 95% interval: one panel for each
    definition, one row for each measure, circles for the measure's own burden region."""
    measures = data["measures"]
    cell = {(c["measure"], c["definition"], c["burden"]): c for c in data["comparisons"]
            if c["estimator"] == "median"}
    bar, head, foot = 0.31, 0.3, 0.27
    block = head + bar * len(measures) + foot
    figure, axes, write = _page(block * 2 + 0.3)
    names = [re.sub(r", (FDA|EU|all years|\d{4} to \d{4})$", r",\n\1", m["label"]) for m in measures]
    low_edge, high_edge = 0.045, 80
    for i, definition in enumerate("ABCD"):
        column, line = i % 2, i // 2
        left, width = (1.52, 2.36) if column == 0 else (4.06, 2.36)
        top = line * block
        first = cell[(measures[0]["id"], definition, "main")]
        # Lower-case panel letters no longer name the definitions A to D, so the heading does.
        _heading(write, 0 if column == 0 else left, top, LETTERS[i],
                 f"{first['n_female']} female v {first['n_male']} male conditions" if LETTERS[i] == definition
                 else f"Definition {definition}: {first['n_female']} v {first['n_male']}")
        ax = axes(left, top + head, width, bar * len(measures))
        ax.set_xscale("log")
        ax.set_xlim(low_edge, high_edge)
        ax.set_ylim(len(measures) - 0.5, -0.5)
        ax.axvline(1, color=GRAY, linewidth=0.8, linestyle=(0, (4, 3)), zorder=1)
        for row, measure in enumerate(measures):
            missing = []
            for burden, offset, color, marker in (("main", -0.17, style.INK, "o"), ("other", 0.17, GRAY, "s")):
                found = cell[(measure["id"], definition, burden)]
                if found["high"] is None or found["ratio"] is None:
                    missing.append(offset)
                    continue
                y = row + offset
                low, high = max(found["low"], low_edge), min(found["high"], high_edge)
                ax.plot([low, high], [y, y], color=color, linewidth=1.2, solid_capstyle="butt", zorder=2)
                for edge, beyond, arrow in ((low_edge, found["low"] < low_edge, "<"),
                                            (high_edge, found["high"] > high_edge, ">")):
                    if beyond:
                        ax.plot([edge], [y], marker=arrow, color=color, markersize=4, clip_on=False, zorder=3)
                ax.plot([found["ratio"]], [y], marker=marker, color=color,
                        markersize=4.8 if marker == "o" else 4.2, linestyle="none", zorder=4)
            if missing:
                y = row + (missing[0] if len(missing) == 1 else 0)
                ax.text(1.25, y, "n/e", va="center", ha="left", fontsize=8, color=GRAY_DARK)
        ax.set_xticks([0.1, 1, 10])
        ax.set_xticklabels(["0.1", "1", "10"])
        ax.minorticks_off()
        ax.set_yticks(range(len(measures)))
        ax.set_yticklabels(names if column == 0 else [], fontsize=8.5, linespacing=1.05)
        ax.tick_params(axis="y", length=0, pad=3)
        ax.spines["left"].set_visible(False)
        for row in range(1, len(measures)):
            ax.axhline(row - 0.5, color=style.ATLAS["gray_bg"], linewidth=0.8, zorder=0)
    foot_top = block * 2
    write(1.52, foot_top - 0.02, "Female-to-male multiple per unit of burden (log scale)", fontsize=9)
    marks = axes(1.52, foot_top + 0.16, 4.9, 0.14)
    marks.set_xlim(0, 4.9)
    marks.set_ylim(0, 1)
    marks.set_axis_off()
    for left, color, marker, words in ((0.06, style.INK, "o", "Own burden region"),
                                       (1.72, GRAY, "s", "Other burden region")):
        marks.plot([left], [0.5], marker=marker, color=color, linestyle="none", markersize=5)
        marks.text(left + 0.11, 0.5, words, va="center", ha="left", fontsize=8.5)
    return figure


def ratio_caption(data: dict) -> str:
    """The takeaway first, then what is drawn. Worded from the numbers, so it cannot drift."""
    own = [c for c in data["comparisons"] if c["burden"] == "main" and c["estimator"] == "median"
           and c["high"] is not None and c["low"] is not None]
    apart = sum(c["low"] > 1 or c["high"] < 1 for c in own)
    lead = ("With each measure divided by its own region’s burden, every median interval includes 1."
            if not apart else
            f"With each measure divided by its own region’s burden, {apart} of {len(own)} median intervals "
            "exclude 1.")
    other = ("global in place of US and EU, US in place of global" if data["includes_research"]
             else "global in place of US and EU")
    return (f"{lead} Median female-to-male multiple per unit of burden with its 95% interval, for definitions "
            f"A to D. Circles use the measure’s own burden region and squares the other region ({other}). "
            "Right of the dashed line, the female-linked side has more activity per unit of burden. Arrowheads "
            "mark intervals that run past the axis. n/e, not estimable, because the interval has no upper limit.")


if __name__ == "__main__":
    (HERE / "figures").mkdir(exist_ok=True)
    style.save(ratio_chart(comparison_data()), HERE / "figures" / "multiples.svg")
    from matplotlib import font_manager
    print("drawn with", Path(font_manager.findfont(font_manager.FontProperties(family=["sans-serif"]))).name)
