"""Kiểu vẽ và trạng thái chung của các hình (ngôn ngữ, thư mục ra).

Các hàm vẽ đọc ``L`` (ngôn ngữ hiện tại) và ``FIG`` (thư mục ra) qua ``T`` và
``out`` ở đây, nên muốn đổi ngôn ngữ hoặc thư mục (như ``main`` và test) thì
gán lại cho module này: ``figure_style.L = "en"``.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from edge_ai.config import ROOT

FIG = ROOT / "docs" / "fig"
FIG.mkdir(parents=True, exist_ok=True)

RED, INK, MUTED, OK, WARN = "#D7153A", "#111111", "#888888", "#1a9e5c", "#E8A317"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.edgecolor": "#CCCCCC",
        "axes.linewidth": 0.8,
        "axes.titlesize": 10,
        "axes.titleweight": "bold",
        "figure.dpi": 170,
        "savefig.bbox": "tight",
        "savefig.facecolor": "white",
    }
)
L = "vi"


def T(vi, en):
    return en if L == "en" else vi


def out(name):
    return FIG / f"{name}_{L}.png"
