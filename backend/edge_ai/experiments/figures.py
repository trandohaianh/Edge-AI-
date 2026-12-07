"""Vẽ toàn bộ hình cho báo cáo và slide, song ngữ Việt – Anh.

Chạy:  python -m edge_ai.experiments.figures   (trong backend/; sinh cả hai
ngôn ngữ vào docs/fig)

Các hình nằm ở ``figures_diagrams.py`` (minh hoạ) và ``figures_results.py``
(số liệu); kiểu vẽ và ngôn ngữ ở ``figure_style.py``. Tệp này giữ ``main`` và
nhập lại tên các hàm vẽ để lệnh cũ và test vẫn gọi được ``figures.fig_*``.
"""

from __future__ import annotations

from edge_ai.config import RESULTS_DIR
from edge_ai.experiments import figure_style as style
from edge_ai.experiments.figures_diagrams import fig_architecture, fig_rfspec, fig_signatures
from edge_ai.experiments.figures_results import (
    fig_accuracy,
    fig_adversarial,
    fig_latency,
    fig_scenarios,
    fig_tracking,
)

__all__ = [
    "fig_accuracy",
    "fig_adversarial",
    "fig_architecture",
    "fig_latency",
    "fig_rfspec",
    "fig_scenarios",
    "fig_signatures",
    "fig_tracking",
    "main",
]


def main():
    for lang in ("vi", "en"):
        style.L = lang
        fig_architecture()
        fig_signatures()
        fig_rfspec()
        fig_accuracy()
        fig_tracking()
        fig_latency()
        fig_scenarios()
        if (RESULTS_DIR / "adversarial.json").exists():
            fig_adversarial()
        print("figures done:", lang, flush=True)


if __name__ == "__main__":
    main()
