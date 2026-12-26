"""One picture for the README."""
from __future__ import annotations

from pathlib import Path

from .shifts import CHECKS

STYLE = {"share": ("#b5421b", 3), "past": ("#2a6f77", 2), "quiet": ("#8b8178", 2)}


def draw(s: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t, ink = s["study"]["cities"]["All"]["checks"], "#2b211b"
    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=150)
    for k, (color, w) in STYLE.items():
        y = [100 * t[str(h)][k]["share"] for h in CHECKS]
        ax.plot(CHECKS, y, color=color, lw=w, marker="o", ms=7)
        ax.text(17.12, y[-1], f"{s['rules'][k]}\n{y[-1]:.0f}%", va="center", fontsize=10.5, color=ink)
    g = 100 * s["study"]["guess"]
    ax.axhline(g, color="#c9bfb5", lw=1.5, ls=(0, (4, 4)))
    ax.text(17.12, g, f"Picking at random\n{g:.0f}%", va="center", fontsize=10.5, color="#6d6159")
    ax.set_xlim(10.8, 19.4)
    ax.set_ylim(30, 72)
    ax.set_xticks(CHECKS, [f"{h}:00" for h in CHECKS])
    ax.set_yticks([40, 50, 60, 70], ["40%", "50%", "60%", "70%"])
    ax.grid(axis="y", color="#eee6dd")
    ax.set_axisbelow(True)
    ax.tick_params(length=0, labelsize=10.5, colors="#6d6159")
    for side in ax.spines.values():
        side.set_visible(False)
    ax.set_title("Short days found with three calls to a team of eight", loc="left", fontsize=13.5, fontweight="bold", color=ink, pad=14)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
