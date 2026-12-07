"""Năm hình số liệu: độ chính xác, bám quỹ đạo, độ trễ, 7 kịch bản, chống đánh lừa."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from edge_ai.config import LATENCY_BUDGET_MS, RADAR_CLASSES, RESULTS_DIR, RF_CLASSES
from edge_ai.experiments.figure_style import INK, MUTED, OK, RED, WARN, T, out
from edge_ai.io_utils import read_json


# ---------------------------------------------------------- 3. độ chính xác
def fig_accuracy():
    rf = read_json(RESULTS_DIR / "rf_metrics.json")
    md = read_json(RESULTS_DIR / "md_metrics.json")
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.0))

    def cm(ax, m, classes, title):
        M = np.array(m, dtype=float)
        Mn = M / M.sum(1, keepdims=True)
        ax.imshow(Mn, cmap="Reds", vmin=0, vmax=1)
        for i in range(len(classes)):
            for j in range(len(classes)):
                ax.text(
                    j,
                    i,
                    f"{Mn[i, j] * 100:.0f}",
                    ha="center",
                    va="center",
                    fontsize=7,
                    color="white" if Mn[i, j] > 0.55 else INK,
                )
        lab = [c.replace("_", " ")[:9] for c in classes]
        ax.set_xticks(range(len(classes)))
        ax.set_xticklabels(lab, rotation=35, fontsize=6.5, ha="right")
        ax.set_yticks(range(len(classes)))
        ax.set_yticklabels(lab, fontsize=6.5)
        ax.set_title(title, fontsize=8.6)
        ax.set_xlabel(T("mô hình đoán", "predicted"), fontsize=7)

    cm(
        axes[0],
        rf["confusion"],
        RF_CLASSES,
        T("RF · %.1f%%" % (rf["test_acc"] * 100), "RF · %.1f%%" % (rf["test_acc"] * 100)),
    )
    axes[0].set_ylabel(T("sự thật", "true"), fontsize=7)
    cm(
        axes[1],
        md["confusion"],
        RADAR_CLASSES,
        T(
            "Micro-Doppler · %.1f%%" % (md["test_acc"] * 100),
            "Micro-Doppler · %.1f%%" % (md["test_acc"] * 100),
        ),
    )

    ax = axes[2]
    ks = list(rf["by_snr"].keys())
    vs = [rf["by_snr"][k] * 100 for k in ks]
    ax.plot(range(len(ks)), vs, "o-", color=RED, lw=2, ms=5)
    ax.set_xticks(range(len(ks)))
    ax.set_xticklabels(ks, rotation=35, fontsize=6.5, ha="right")
    ax.set_ylim(70, 102)
    ax.grid(alpha=0.25)
    ax.set_title(T("RF: độ chính xác theo SNR", "RF accuracy vs SNR"), fontsize=8.6)
    ax.set_ylabel("%", fontsize=7)
    ax.tick_params(labelsize=6.5)
    for i, v in enumerate(vs):
        ax.annotate(
            f"{v:.1f}",
            (i, v),
            textcoords="offset points",
            xytext=(0, 6),
            ha="center",
            fontsize=6.3,
            color=INK,
        )
    fig.savefig(out("accuracy"))
    plt.close(fig)


# ------------------------------------------------------------- 4. bám & mất dấu
def fig_tracking():
    sc = read_json(RESULTS_DIR / "scenario_results.json")
    tj = read_json(RESULTS_DIR / "traj_metrics.json")
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.2))

    ax = axes[0]
    cur = None
    for s in sc["scenarios"]:
        if "blind_curve" in s:
            cur = s["blind_curve"]
    if cur:
        t = [r["t_s"] for r in cur]
        ax.plot(
            t,
            [r["const_vel_m"] for r in cur],
            "--",
            color=MUTED,
            lw=2,
            label=T("EKF ngoại suy vận tốc không đổi", "EKF constant-velocity"),
        )
        ax.plot(
            t,
            [r["transformer_m"] for r in cur],
            "-",
            color=RED,
            lw=2.2,
            label=T("EKF + Transformer", "EKF + Transformer"),
        )
        ax.set_xlabel(T("thời gian đã mất dấu (giây)", "time since dropout (s)"), fontsize=7.5)
        ax.set_ylabel(T("sai số vị trí (m)", "position error (m)"), fontsize=7.5)
        ax.set_title(
            T(
                "Khi mất dấu giữa chừng (trong hệ thống thật)",
                "During a mid-track dropout (in the live system)",
            ),
            fontsize=8.6,
        )
        ax.legend(fontsize=6.8, frameon=False)
        ax.grid(alpha=0.25)
        ax.tick_params(labelsize=6.5)

    ax = axes[1]
    hz = tj["horizon_s"]
    ax.plot(
        hz,
        tj["ekf_const_vel_rmse_m"],
        "--",
        color=MUTED,
        lw=2,
        label=T("vận tốc không đổi", "constant velocity"),
    )
    ax.plot(hz, tj["transformer_rmse_m"], "-", color=RED, lw=2.2, label="Transformer")
    ax.set_xlabel(T("dự đoán trước bao lâu (giây)", "prediction horizon (s)"), fontsize=7.5)
    ax.set_ylabel("RMSE (m)", fontsize=7.5)
    ax.set_title(
        T("Trên tập quỹ đạo chuẩn (lịch sử sạch hơn)", "On the benchmark set (cleaner history)"),
        fontsize=8.6,
    )
    ax.legend(fontsize=6.8, frameon=False)
    ax.grid(alpha=0.25)
    ax.tick_params(labelsize=6.5)
    fig.savefig(out("tracking"))
    plt.close(fig)


# ----------------------------------------------------------------- 5. độ trễ
def fig_latency():
    sc = read_json(RESULTS_DIR / "scenario_results.json")
    lat = sc["latency_ms"]
    names = {
        "preproc": T("tiền xử lý", "pre-process"),
        "rf_net": T("mạng RF", "RF net"),
        "md_net": T("mạng micro-Doppler", "micro-Doppler net"),
        "assoc": T("liên kết số đo", "association"),
        "ekf": "EKF",
        "fuse": T("hợp nhất", "fusion"),
        "traj": T("dự đoán quỹ đạo", "trajectory"),
    }
    ks = [k for k in names if k in lat]
    fig, ax = plt.subplots(figsize=(8.0, 3.1))
    y = np.arange(len(ks))
    ax.barh(y, [lat[k]["p99_ms"] for k in ks], color=RED, height=0.55)
    ax.barh(y, [lat[k]["mean_ms"] for k in ks], color=INK, height=0.25)
    ax.set_yticks(y)
    ax.set_yticklabels([names[k] for k in ks], fontsize=7.5)
    ax.invert_yaxis()
    for i, k in enumerate(ks):
        ax.text(lat[k]["p99_ms"] + 0.1, i, f"{lat[k]['p99_ms']:.2f} ms", va="center", fontsize=6.8)
    tot = lat["total"]
    ax.axvline(LATENCY_BUDGET_MS, color=OK, lw=1.8, ls="--")
    ax.text(
        LATENCY_BUDGET_MS - 0.8,
        len(ks) - 0.45,
        T("ngân sách 50 ms", "50 ms budget"),
        color=OK,
        fontsize=8,
        ha="right",
        weight="bold",
    )
    ax.axvspan(tot["p99_ms"], LATENCY_BUDGET_MS, color=OK, alpha=0.06)
    ax.text(
        (tot["p99_ms"] + LATENCY_BUDGET_MS) / 2,
        len(ks) / 2.0,
        T(
            f"còn dư {LATENCY_BUDGET_MS - tot['p99_ms']:.0f} ms",
            f"{LATENCY_BUDGET_MS - tot['p99_ms']:.0f} ms of headroom",
        ),
        color=OK,
        fontsize=7.6,
        ha="center",
        style="italic",
    )
    # Trục phải kéo tới 50 ms, nếu không thì vạch ngân sách nằm ngoài khung và
    # hình mất đi đúng điều nó cần cho thấy: phần đã dùng nhỏ thế nào so với
    # phần được phép dùng.
    ax.set_xlim(0, 54)
    ax.set_xlabel(
        T(
            "mili giây (cột đậm = trung bình, cột đỏ = p99)",
            "milliseconds (dark = mean, red = p99)",
        ),
        fontsize=7.5,
    )
    ax.set_title(
        T(
            f"Một khung hợp nhất: tổng p99 = {tot['p99_ms']:.2f} ms / 50 ms",
            f"One fused frame: total p99 = {tot['p99_ms']:.2f} ms / 50 ms",
        ),
        fontsize=9,
    )
    ax.grid(axis="x", alpha=0.25)
    ax.tick_params(labelsize=6.8)
    fig.savefig(out("latency"))
    plt.close(fig)


# ------------------------------------------------------------- 6. kịch bản
def fig_scenarios():
    sc = read_json(RESULTS_DIR / "scenario_results.json")["scenarios"]
    short = {
        "S1": T("Trời quang", "Clear"),
        "S2": T("Đêm + sương mù", "Night + fog"),
        "S3": T("Nhiễu RF", "RF jamming"),
        "S4": T("Mưa to", "Heavy rain"),
        "S5": T("Chim", "Bird"),
        "S6": T("Nhãn ngụy trang", "Adversarial patch"),
        "S7": T("Mất dấu 4 s", "4 s dropout"),
    }
    lab = [short[s["scenario"][:2]] for s in sc]
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 2.9))
    y = np.arange(len(sc))

    tconf = [s["time_to_confirm_s"] or 0 for s in sc]
    axes[0].barh(y, tconf, color=RED, height=0.6)
    axes[0].set_title(
        T("Thời gian đến khi đủ tin để báo người (giây)", "Time to operator-grade confidence (s)"),
        fontsize=8.1,
    )
    axes[0].set_xlim(0, max(tconf) * 1.25)
    axes[1].barh(y, [s["rmse_m"] for s in sc], color=INK, height=0.6)
    axes[1].set_title(T("Sai số bám trung bình (m)", "Mean track error (m)"), fontsize=8.6)
    axes[2].barh(y, [s["operator_ask_rate"] * 100 for s in sc], color="#555555", height=0.6)
    axes[2].set_title(
        T("Tỉ lệ khung hỏi người trực (%)", "Frames escalated to operator (%)"), fontsize=8.6
    )
    axes[2].set_xlim(0, 105)
    for i, ax in enumerate(axes):
        ax.set_yticks(y)
        ax.invert_yaxis()
        ax.grid(axis="x", alpha=0.25)
        ax.tick_params(labelsize=6.6)
        ax.set_yticklabels(lab if i == 0 else [""] * len(lab), fontsize=7)
    for i, s in enumerate(sc):
        axes[0].text(tconf[i] + max(tconf) * 0.02, i, f"{tconf[i]:.1f}s", va="center", fontsize=6.4)
        axes[1].text(s["rmse_m"] + 0.3, i, f"{s['rmse_m']:.1f}", va="center", fontsize=6.4)
        axes[2].text(
            s["operator_ask_rate"] * 100 + 1.5,
            i,
            f"{s['operator_ask_rate'] * 100:.0f}",
            va="center",
            fontsize=6.4,
        )
    fig.suptitle(
        T(
            "Bảy kịch bản hiện trường · mỗi kịch bản 8 lần chạy độc lập · "
            "nhận dạng đúng 100% ở cả bảy",
            "Seven field scenarios · 8 independent runs each · identity correct 100% in all seven",
        ),
        fontsize=9,
        y=1.05,
    )
    fig.savefig(out("scenarios"))
    plt.close(fig)


# ---------------------------------------------------- 7. chống đánh lừa camera
def fig_adversarial():
    d = read_json(RESULTS_DIR / "adversarial.json")
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    names = [
        T("Hợp nhất có hạ quyền\nkhi phát hiện mâu thuẫn", "Fusion with conflict\ndown-weighting"),
        T("Hợp nhất cộng đều\n(không phòng vệ)", "Naive equal-weight\nfusion"),
        T("Chỉ dùng camera", "Camera only"),
    ]
    vals = [d["defended_acc"] * 100, d["naive_acc"] * 100, d["eo_only_acc"] * 100]
    cols = [OK, WARN, RED]
    ax.barh(range(3), vals, color=cols, height=0.55)
    for i, v in enumerate(vals):
        ax.text(v + 1.5, i, f"{v:.1f}%", va="center", fontsize=8, weight="bold")
    ax.set_yticks(range(3))
    ax.set_yticklabels(names, fontsize=7.4)
    ax.invert_yaxis()
    ax.set_xlim(0, 112)
    ax.grid(axis="x", alpha=0.25)
    ax.set_xlabel(
        T(
            "nhận dạng đúng khi mục tiêu bị dán nhãn ngụy trang (%)",
            "correct identity when the target wears an adversarial patch (%)",
        ),
        fontsize=7.4,
    )
    ax.set_title(
        T(
            "Camera bị đánh lừa, radar và RF thì không",
            "The camera is fooled; radar and RF are not",
        ),
        fontsize=9,
    )
    ax.tick_params(labelsize=6.8)
    fig.savefig(out("adversarial"))
    plt.close(fig)
