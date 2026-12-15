"""Диаграмма жизненного цикла заявки (lab3/status_diagram.png)."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.workflow import STATUSES, TRANSITIONS  # noqa: E402

POS = {"new": (0, 2), "diagnostics": (2.6, 2), "waiting_approval": (5.2, 3.2), "waiting_parts": (5.2, 0.8),
       "in_repair": (7.8, 2), "ready": (10.4, 2), "issued": (13, 2), "cancelled": (2.6, -0.8)}
W, H = 2.0, 0.8


def main():
    fig, ax = plt.subplots(figsize=(14, 5.5))
    for k, (x, y) in POS.items():
        color = "#d7f5e0" if k == "issued" else "#f6d5d1" if k == "cancelled" else "#dbeafe"
        ax.add_patch(FancyBboxPatch((x - W / 2, y - H / 2), W, H, boxstyle="round,pad=0.05", fc=color, ec="#333"))
        ax.text(x, y, STATUSES[k], ha="center", va="center", fontsize=9)
    for a, targets in TRANSITIONS.items():
        for b in targets:
            (x1, y1), (x2, y2) = POS[a], POS[b]
            if b == "cancelled":
                ax.add_patch(FancyArrowPatch((x1, y1 - H / 2), (x2 + (0.6 if x1 > x2 else 0), y2 + H / 2),
                                             arrowstyle="->", mutation_scale=10, color="#c0392b", lw=0.8,
                                             connectionstyle="arc3,rad=0.1", linestyle="--"))
                continue
            if x1 == x2:
                s = -1 if y2 < y1 else 1
                p1, p2 = (x1, y1 + s * H / 2), (x2, y2 - s * H / 2)
            else:
                s = 1 if x2 > x1 else -1
                p1, p2 = (x1 + s * W / 2, y1), (x2 - s * W / 2, y2)
            rad = -0.35 if {a, b} == {"ready", "in_repair"} else 0.0
            if (a, b) == ("in_repair", "waiting_parts"):
                rad = -0.2
            ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="->", mutation_scale=12,
                                         connectionstyle=f"arc3,rad={rad}", color="#1f4e78"))
    ax.text(7.5, -1.5, "Пунктир: «Отменена» достижима из «Новая», «Диагностика», «Ожидает согласования», "
            "«Ожидает запчасти», «В ремонте»", ha="center", fontsize=8, color="#c0392b")
    ax.set_xlim(-1.3, 14.3); ax.set_ylim(-2, 4.2); ax.axis("off")
    ax.set_title("Жизненный цикл заявки сервисного центра")
    fig.tight_layout()
    fig.savefig(os.path.join(os.path.dirname(__file__), "status_diagram.png"), dpi=150)


if __name__ == "__main__":
    main()
