"""Kiểm công cụ đo độ trễ một khung (experiments/frame_latency.py, E4-A).

Số p50/p95/p99 trong ``data/results/frame_latency.json`` là căn cứ để nói hệ
thống có kịp ngân sách 50 ms hay không (TEST_PLAN mục 7). Test ở đây kiểm cách
tính và cấu trúc kết quả, KHÔNG kiểm giá trị mili-giây (CONVENTIONS mục 6).
"""

import json
import platform

import numpy as np
import pytest

from edge_ai.config import LATENCY_BUDGET_MS
from edge_ai.experiments import evaluate_mtt as EM
from edge_ai.experiments import frame_latency as FL
from edge_ai.io_utils import read_json

KHOA_THONG_KE = {"n", "p50_ms", "p95_ms", "p99_ms", "max_ms", "over_budget"}


def test_stats_tinh_phan_vi_va_chi_dem_khung_vuot_han_muc_ngat():
    """Khung đúng bằng ngân sách (50 ms) chưa tính là vượt: chỉ đếm khung > 50."""
    a = [10.0] * 94 + [LATENCY_BUDGET_MS] + [60.0, 70.0, 80.0, 90.0, 100.0]
    s = FL.stats(a)
    assert s["n"] == 100
    assert s["p50_ms"] == pytest.approx(10.0)
    assert s["p95_ms"] == pytest.approx(50.5)  # nội suy giữa 50 và 60
    assert s["p99_ms"] == pytest.approx(90.1)
    assert s["max_ms"] == 100.0
    assert s["over_budget"] == 5


def test_stats_nhan_mang_numpy_va_ra_duoc_json():
    s = FL.stats(np.array([1.0, 2.0, 3.0]))
    assert set(s) == KHOA_THONG_KE
    assert json.loads(json.dumps(s)) == s  # không còn kiểu numpy lọt vào tệp kết quả


def test_cpu_model_doc_ten_cpu_tu_proc_cpuinfo(monkeypatch):
    import io

    cpuinfo = "processor\t: 0\nmodel name\t: Chip Thu 2.6GHz\nflags\t: x\n"
    monkeypatch.setattr(FL, "open", lambda *a, **k: io.StringIO(cpuinfo), raising=False)
    assert FL.cpu_model() == "Chip Thu 2.6GHz"


def test_cpu_model_roi_ve_platform_khi_khong_co_proc(monkeypatch):
    """Windows không có /proc/cpuinfo: không được ném lỗi, phải có tên nào đó."""

    def khong_mo_duoc(*a, **k):
        raise FileNotFoundError

    monkeypatch.setattr(FL, "open", khong_mo_duoc, raising=False)
    assert FL.cpu_model() == platform.processor()


def test_main_ghi_ket_qua_dung_cau_truc_voi_so_khung_nho(tmp_path):
    """Chạy đủ ba phần (một mục tiêu, 4 kịch bản nhiều mục tiêu, 10 mục tiêu)
    nhưng với vài khung mỗi phần. Mặc định của ``main`` vẫn là 8x220, 5x200, 5x120
    như số đã công bố, nên hạ xuống ở đây không đổi cách đo."""
    out = tmp_path / "ket_qua" / "frame_latency.json"
    FL.main(out=out, runs=(1, 1, 1), frames=(24, 14, 14))
    res = read_json(out)

    assert res["budget_ms"] == LATENCY_BUDGET_MS
    assert res["host"]["runtime"] == "PyTorch eager (CPU)"
    assert res["host"]["torch_threads"] >= 1
    assert set(res["single_target_pipeline"]) == KHOA_THONG_KE
    assert set(res["multi_target_mtt"]) == {name for name, *_ in EM.SCENARIOS}
    for s in [
        res["single_target_pipeline"],
        res["ten_targets_mtt"],
        *res["multi_target_mtt"].values(),
    ]:
        assert set(s) == KHOA_THONG_KE
        # bỏ 3 khung đầu mỗi lần chạy, còn lại là số đo thô của từng khung
        assert s["n"] > 0
        assert s["p50_ms"] <= s["p95_ms"] <= s["p99_ms"] <= s["max_ms"]
    assert res["single_target_pipeline"]["n"] == 7 * 1 * (24 - 3)
    assert res["ten_targets_mtt"]["n"] == 1 * (14 - 3)
