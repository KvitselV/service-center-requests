"""Иллюстрации к отчётам по ТПИС (matplotlib)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon, Rectangle

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["font.size"] = 11

IMG = Path(__file__).with_name("img")
IMG.mkdir(exist_ok=True)

FILL = {"rect": "#eef3fb", "round": "#e8f5e9", "ellipse": "#fff8e1", "diamond": "#fdecea",
        "db": "#ede7f6", "actor": "white", "start": "#cfd8dc", "note": "#fffde7"}


def _node(ax, n):
    x, y, w, h = n["x"], n["y"], n.get("w", 2.2), n.get("h", 0.8)
    shape = n.get("shape", "rect")
    fill = n.get("fill", FILL.get(shape, "white"))
    if shape == "ellipse":
        patch = Ellipse((x, y), w, h, fc=fill, ec="black", lw=1)
    elif shape == "diamond":
        patch = Polygon([(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)], fc=fill, ec="black", lw=1)
    elif shape == "start":
        patch = FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={h / 2}",
                               fc=fill, ec="black", lw=1)
    elif shape == "round":
        patch = FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.15",
                               fc=fill, ec="black", lw=1)
    elif shape == "actor":
        ax.add_patch(plt.Circle((x, y + 0.35), 0.13, fc="white", ec="black"))
        ax.plot([x, x], [y + 0.22, y - 0.15], color="black", lw=1)
        ax.plot([x - 0.25, x + 0.25], [y + 0.1, y + 0.1], color="black", lw=1)
        ax.plot([x, x - 0.2], [y - 0.15, y - 0.45], color="black", lw=1)
        ax.plot([x, x + 0.2], [y - 0.15, y - 0.45], color="black", lw=1)
        ax.text(x, y - 0.62, n["text"], ha="center", va="top", fontsize=n.get("fs", 11))
        patch = Rectangle((x - 0.35, y - 0.5), 0.7, 1.05, fc="none", ec="none")
        ax.add_patch(patch)
        return patch
    elif shape == "db":
        patch = Rectangle((x - w / 2, y - h / 2), w, h, fc=fill, ec="black", lw=1)
        ax.add_patch(Ellipse((x, y + h / 2), w, 0.25, fc=fill, ec="black", lw=1, zorder=3))
    else:
        patch = Rectangle((x - w / 2, y - h / 2), w, h, fc=fill, ec="black", lw=1,
                          ls=n.get("ls", "-"))
    ax.add_patch(patch)
    ax.text(x, y, n["text"], ha="center", va="center", fontsize=n.get("fs", 11), zorder=4,
            fontweight=n.get("weight", "normal"))
    return patch


def _half_size(n):
    if n.get("shape") == "actor":
        return 0.35, 0.55
    return n.get("w", 2.2) / 2, n.get("h", 0.8) / 2


def _boundary(n, dx, dy):
    """Точка на границе фигуры n в направлении (dx, dy) от её центра."""
    hw, hh = _half_size(n)
    shape = n.get("shape", "rect")
    if dx == 0 and dy == 0:
        return n["x"], n["y"]
    if shape == "diamond":
        t = 1 / (abs(dx) / hw + abs(dy) / hh)
    elif shape == "ellipse":
        t = 1 / ((dx / hw) ** 2 + (dy / hh) ** 2) ** 0.5
    else:
        t = min(hw / abs(dx) if dx else float("inf"), hh / abs(dy) if dy else float("inf"))
    return n["x"] + dx * t, n["y"] + dy * t


def diagram(name, nodes, edges, size=(10, 6), xlim=(0, 10), ylim=(0, 6), title=None):
    fig, ax = plt.subplots(figsize=size)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.axis("off")
    for v in nodes.values():
        _node(ax, v)
    for e in edges:
        a, b = e[0], e[1]
        label = e[2] if len(e) > 2 else ""
        opts = e[3] if len(e) > 3 else {}
        xa, ya = nodes[a]["x"], nodes[a]["y"]
        xb, yb = nodes[b]["x"], nodes[b]["y"]
        sa = opts.get("from", (xb - xa, yb - ya))
        sb = opts.get("to", (xa - xb, ya - yb))
        p1 = _boundary(nodes[a], *sa)
        p2 = _boundary(nodes[b], *sb)
        if "via" in opts:
            pts = [p1, *opts["via"]]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color="black", lw=1, ls=opts.get("ls", "-"))
            p1 = pts[-1]
        ax.annotate("", xy=p2, xytext=p1,
                    arrowprops=dict(arrowstyle=opts.get("arrow", "-|>"), color="black", lw=1,
                                    fc=opts.get("fc", "black"), ls=opts.get("ls", "-"),
                                    shrinkA=0, shrinkB=0, mutation_scale=14,
                                    connectionstyle=opts.get("conn", "arc3,rad=0")))
        if label:
            lx, ly = opts.get("at", ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2))
            ax.text(lx, ly, label, ha="center", va="center", fontsize=opts.get("fs", 9.5),
                    bbox=dict(fc="white", ec="none", pad=1), zorder=5)
    if title:
        ax.set_title(title)
    path = IMG / f"{name}.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path


# ---------------------------------------------------------------- Лаба 1
