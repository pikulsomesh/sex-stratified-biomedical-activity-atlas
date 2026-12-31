"""One look for every figure in the paper: the atlas palette, one sans-serif face and the
final print size, so lettering is never rescaled. Imported by figures.py."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import seaborn as sns  # noqa: E402

ATLAS = {
    "red": "#A31F34", "red_dark": "#750014", "red_light": "#D88A96",
    "gray_dark": "#4B4B4B", "gray": "#8A8B8C", "gray_light": "#C2C0BF", "gray_bg": "#EDEDED",
    "blue": "#1F5A96", "blue_light": "#8FB3D9",
}
INK = "#222222"
# Record counts on maps: one hue, light to dark, the same steps as docs/style.css.
RAMP = ["#F6E3E6", "#EBC0C6", "#D88A96", "#C4586A", "#A31F34", "#8A0F25", "#750014", "#45000C"]

TEXT_WIDTH = 6.5  # inches: the text width of a letter page with one-inch margins

sns.set_theme(context="paper", style="ticks")
matplotlib.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "Liberation Sans", "DejaVu Sans"],
    "pdf.fonttype": 42, "ps.fonttype": 42,
    "svg.fonttype": "path", "svg.hashsalt": "atlas",  # the same file from the same numbers
    "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 10,
    "legend.fontsize": 9, "axes.linewidth": 0.8, "lines.linewidth": 1.5,
    "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 300,
})

# The metadata that would change from run to run, left out of each format.
_QUIET = {".svg": {"Date": None, "Creator": None}, ".pdf": {"CreationDate": None, "Creator": None, "Producer": None},
          ".eps": {"Creator": "atlas"}, ".png": {"Software": None}}


def save(figure, path) -> None:
    """Write one figure in the format its name asks for, at its drawn size, and close it."""
    figure.savefig(path, metadata=_QUIET.get(path.suffix, {}))
    if path.suffix == ".svg":  # no trailing spaces, so the file is stable under git
        path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")
    plt.close(figure)
