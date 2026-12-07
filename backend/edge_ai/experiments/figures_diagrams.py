"""Ba hình minh hoạ: kiến trúc, chữ ký micro-Doppler, phổ tín hiệu RF."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from edge_ai.config import RADAR_CLASSES, RF_CLASSES
from edge_ai.experiments.figure_style import INK, MUTED, RED, T, out


# ------------------------------------------------------------------ 1. kiến trúc
def fig_architecture():
    fig, ax = plt.subplots(figsize=(10.2, 4.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 46)
    ax.axis("off")

    def box(x, y, w, h, title, sub, fc="white", ec="#CCCCCC", tc=INK, bold=True):
        ax.add_patch(
            FancyBboxPatch(
                (x, y), w, h, boxstyle="round,pad=0.5,rounding_size=1.2", fc=fc, ec=ec, lw=1.2
            )
        )
        ax.text(
            x + w / 2,
            y + h - 3.0,
            title,
            ha="center",
            va="top",
            fontsize=8.4,
            weight="bold" if bold else "normal",
            color=tc,
        )
        if sub:
            ax.text(
                x + w / 2,
                y + h - 7.2,
                sub,
                ha="center",
                va="top",
                fontsize=6.6,
                color=tc if fc != "white" else MUTED,
                linespacing=1.45,
            )

    def arrow(x1, y1, x2, y2, col="#999999"):
        ax.add_patch(
            FancyArrowPatch(
                (x1, y1),
                (x2, y2),
                arrowstyle="-|>",
                mutation_scale=9,
                lw=1.0,
                color=col,
                shrinkA=0,
                shrinkB=0,
            )
        )

    sens = [
        (
            T("RADAR băng X", "X-band radar"),
            T("cự ly · góc\nvận tốc xuyên tâm", "range · angles\nradial velocity"),
        ),
        (
            T("RF (I/Q)", "RF (I/Q)"),
            T("chỉ phương vị\nlink điều khiển", "bearing only\ncontrol link"),
        ),
        (T("EO/IR", "EO/IR"), T("chỉ góc\nảnh ngày & nhiệt", "angles only\nday & thermal")),
        (T("LiDAR", "LiDAR"), T("toạ độ 3D\ntầm ngắn", "3D position\nshort range")),
    ]
    for i, (n, s) in enumerate(sens):
        box(1.5, 35 - i * 9.2, 17, 8, n, s, fc="#F7F7F8")
        arrow(18.5, 39 - i * 9.2, 24, 39 - i * 9.2)

    box(
        24,
        26.5,
        20,
        17,
        T("TIỀN XỬ LÝ", "PRE-PROCESSING"),
        T(
            "STFT cho I/Q\nmicro-Doppler cho radar\nchuẩn hoá số đo",
            "STFT for I/Q\nmicro-Doppler for radar\nmeasurement scaling",
        ),
        fc="#F7F7F8",
    )
    box(
        24,
        6,
        20,
        17,
        T("PHÁT HIỆN SỚM", "EARLY DETECTION"),
        T(
            "CNN RF  96,4%\nCNN micro-Doppler  95,4%\n(phi hình ảnh, thấy trước camera)",
            "RF CNN  96.4%\nmicro-Doppler CNN  95.4%\n(non-imaging, sees first)",
        ),
        fc=RED,
        ec=RED,
        tc="white",
    )
    arrow(44, 35, 50, 30)
    arrow(44, 14.5, 50, 20)

    box(
        50,
        14,
        21,
        18,
        T("HỢP NHẤT", "FUSION"),
        T(
            "EKF đa cảm biến\n(mỗi cảm biến một mô hình đo)\n"
            "+ cộng bằng chứng nhận dạng\ncó trọng số tin cậy",
            "Multi-sensor EKF\n(per-sensor measurement model)\n"
            "+ identity evidence with\nreliability weights",
        ),
        fc="#F7F7F8",
    )
    arrow(71, 23, 77, 23)
    box(
        77,
        24,
        21.5,
        15,
        T("BÁM QUỸ ĐẠO", "TRACKING"),
        T(
            "EKF + Transformer nhẹ\ndự đoán khi mất dấu",
            "EKF + tiny Transformer\npredicts through dropouts",
        ),
        fc="#F7F7F8",
    )
    box(
        77,
        4,
        21.5,
        16,
        T("CHUYÊN VIÊN QUYẾT ĐỊNH", "HUMAN DECIDES"),
        T(
            "toạ độ · nhận dạng\nđiểm tin cậy + bằng chứng\nxác nhận / bỏ qua → nhật ký",
            "position · identity\nconfidence + evidence\nconfirm / dismiss → audit log",
        ),
        fc=INK,
        ec=INK,
        tc="white",
    )
    arrow(87.7, 24, 87.7, 20.5, col=RED)
    ax.text(
        50,
        1.2,
        T(
            "Hệ thống dừng ở mức đề xuất cho người. "
            "Không có tự động chọn mục tiêu hay điều khiển khí tài.",
            "The system stops at advice for a human. No autonomous targeting or weapon control.",
        ),
        ha="center",
        fontsize=7.4,
        color=RED,
        style="italic",
        weight="bold",
    )
    ax.text(
        1.5,
        44.4,
        T("LUỒNG XỬ LÝ — ngân sách 50 ms mỗi khung", "PIPELINE — 50 ms budget per frame"),
        fontsize=9.6,
        weight="bold",
        color=INK,
    )
    fig.savefig(out("arch"))
    plt.close(fig)


# -------------------------------------------------- 2. chữ ký micro-Doppler
def fig_signatures():
    from edge_ai.sim.radar_sim import micro_doppler

    rng = np.random.default_rng(7)
    names = {
        "clutter": T("Nhiễu địa hình", "Ground clutter"),
        "bird": T("Chim", "Bird"),
        "fixed_wing": T("Drone cánh bằng", "Fixed-wing drone"),
        "multirotor": T("Drone đa cánh quạt", "Multirotor drone"),
    }
    fig, axes = plt.subplots(1, 4, figsize=(10.2, 2.7))
    for ax, c in zip(axes, RADAR_CLASSES):
        S = micro_doppler(c, rng, snr_db=18)
        ax.imshow(S, aspect="auto", cmap="magma", origin="lower", extent=[0, 0.35, -10, 10])
        ax.set_title(names[c], fontsize=8.6)
        ax.set_xlabel(T("thời gian (s)", "time (s)"), fontsize=7)
        ax.tick_params(labelsize=6.5)
    axes[0].set_ylabel(T("tần số Doppler (kHz)", "Doppler (kHz)"), fontsize=7)
    fig.suptitle(
        T(
            "Chữ ký micro-Doppler: cánh quạt trải phổ rộng, chim chỉ là một hình sin chậm",
            "Micro-Doppler: rotors spread a wide pedestal, a bird is a slow sinusoid",
        ),
        fontsize=9,
        y=1.04,
    )
    fig.savefig(out("signatures"))
    plt.close(fig)


def fig_rfspec():
    from edge_ai.sim.rf_sim import make_segment

    rng = np.random.default_rng(5)
    names = {
        "noise": T("Nhiễu nền", "Noise floor"),
        "wifi": "WiFi",
        "bluetooth": "Bluetooth",
        "drone_ctrl": T("Link điều khiển drone", "Drone control link"),
    }

    def spec(x, nfft=128, hop=16):
        """Lấy mốc 0 dB là TRUNG VỊ của chính ảnh (xấp xỉ nền nhiễu).

        Nếu lấy mốc là giá trị lớn nhất của từng ảnh thì ảnh chỉ có nhiễu
        cũng sáng y như ảnh có tín hiệu, và hình vẽ không nói lên điều gì.
        """
        F = [
            np.fft.fftshift(np.abs(np.fft.fft(x[i : i + nfft] * np.hanning(nfft))) ** 2)
            for i in range(0, len(x) - nfft, hop)
        ]
        S = 10 * np.log10(np.asarray(F).T + 1e-9)
        return S - np.median(S)

    fig, axes = plt.subplots(1, 4, figsize=(10.2, 2.7))
    for ax, c in zip(axes, RF_CLASSES):
        # Hình minh hoạ vẽ ở SNR cao và chọn mẫu rõ nhất trong 8 mẫu. Mô hình
        # thì vẫn được huấn luyện và chấm điểm trên dải SNR đầy đủ −6..24 dB;
        # đây chỉ là hình cho người đọc nhìn ra dấu hiệu, không phải số liệu.
        cands = [spec(make_segment(c, rng, snr_db=24)) for _ in range(8)]
        S = cands[0] if c == "noise" else max(cands, key=lambda a: np.percentile(a, 99.5))
        ax.imshow(
            S,
            aspect="auto",
            cmap="viridis",
            origin="lower",
            extent=[0, 1.02, -1, 1],
            vmin=-4,
            vmax=22,
        )
        ax.set_title(names[c], fontsize=8.6)
        ax.set_xlabel(T("thời gian (ms)", "time (ms)"), fontsize=7)
        ax.tick_params(labelsize=6.5)
    axes[0].set_ylabel(T("tần số (MHz)", "frequency (MHz)"), fontsize=7)
    fig.suptitle(
        T(
            "Tín hiệu vô tuyến (dB trên nền nhiễu): WiFi là khối rộng, Bluetooth hẹp, "
            "drone nhảy tần nhanh",
            "RF signals (dB above the noise floor): WiFi a wide block, Bluetooth narrow, "
            "the drone link hops fast",
        ),
        fontsize=9,
        y=1.04,
    )
    fig.text(
        0.5,
        -0.06,
        T(
            "Hình minh hoạ ở SNR 24 dB. Mô hình được chấm điểm trên dải −6..24 dB.",
            "Illustration at 24 dB SNR; the model is scored over −6..24 dB.",
        ),
        ha="center",
        fontsize=6.8,
        color=MUTED,
        style="italic",
    )
    fig.savefig(out("rfspec"))
    plt.close(fig)
