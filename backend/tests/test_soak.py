"""Kiểm công cụ chạy dài (experiments/soak.py) mà không phải chạy thật 30 phút.

soak.py sinh ra ``data/results/soak.json``, bằng chứng của lỗi rò bộ nhớ L-7
(TEST_PLAN mục 6). Nếu độ dốc bộ nhớ tính sai thì kết luận "đạt/không đạt" sai
theo, nên phần tính toán và phần đổi kết quả thành mã thoát phải có test.
"""

import json

import pytest

from edge_ai.experiments import soak as SK
from edge_ai.io_utils import read_json


def _mau(n=360, buoc_s=10.0, rss=lambda t: 400.0):
    t = [i * buoc_s for i in range(n)]
    return t, [rss(x) for x in t]


def test_do_doc_bo_nho_bang_khong_khi_qua_it_mau():
    """Dưới 4 mẫu thì không đủ để nói gì: trả 0, không ném lỗi polyfit."""
    assert SK.slope_mb_per_h([0.0, 10.0, 20.0], [100.0, 200.0, 300.0]) == 0.0


def test_do_doc_bo_nho_bang_khong_khi_cac_mau_cung_thoi_diem():
    """Mọi mẫu cùng một giây thì không có trục thời gian để vẽ đường thẳng."""
    assert SK.slope_mb_per_h([5.0] * 6, [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]) == 0.0


def test_bo_nho_di_ngang_thi_do_doc_bang_khong():
    t, rss = _mau()
    assert abs(SK.slope_mb_per_h(t, rss)) < 1e-6


def test_phat_hien_ro_bo_nho_khoang_550mb_moi_gio():
    """Đúng tốc độ rò của numpy 2.4.0 (L-7): bản cũ của bài này phải bị bắt."""
    t, rss = _mau(rss=lambda s: 262.0 + 550.0 * s / 3600.0)
    slope = SK.slope_mb_per_h(t, rss)
    assert slope == pytest.approx(550.0, rel=1e-3)
    assert slope >= SK.MAX_GROWTH_MB_PER_H


def test_do_doc_chi_tinh_tren_nua_sau():
    """Lúc mới chạy bộ nhớ tăng vì nạp mô hình, không phải rò: nửa đầu bỏ qua.

    Nếu tính trên cả lần chạy thì đường thẳng bị kéo dốc và một máy chủ khoẻ
    bị kết luận nhầm là rò bộ nhớ.
    """
    n, buoc_s = 360, 10.0
    t = [i * buoc_s for i in range(n)]
    # nửa đầu: 100 -> 400 MB (nạp mô hình); nửa sau: đứng yên ở 400 MB
    rss = [100.0 + 300.0 * min(x / (n / 2 * buoc_s), 1.0) for x in t]
    assert abs(SK.slope_mb_per_h(t, rss)) < SK.MAX_GROWTH_MB_PER_H
    # đối chứng: nếu lấy cả đường thì độ dốc vượt xa ngưỡng, nên bài này có tác dụng
    import numpy as np

    assert np.polyfit(np.asarray(t) / 3600.0, rss, 1)[0] > 10 * SK.MAX_GROWTH_MB_PER_H


def _ket_qua_gia(passed: bool) -> dict:
    return {
        "duration_min": 1.0,
        "requests_state": 120,
        "decisions": {"sent": 3, "persisted": 3},
        "rss_mb": {"start": 400.0, "end": 401.0, "slope_second_half_mb_per_h": 0.5},
        "max_frame_age_s": 0.11,
        "errors": {},
        "audit_chain": "3 dòng hợp lệ",
        "checks": {"khong_loi_5xx": True, "nhat_ky_hop_le": passed},
        "passed": passed,
    }


@pytest.mark.parametrize("passed, ma_thoat, ket_luan", [(True, 0, "ĐẠT"), (False, 1, "KHÔNG ĐẠT")])
def test_main_doi_ket_luan_thanh_ma_thoat_va_in_duoc_tieng_viet(
    monkeypatch, capsys, tmp_path, passed, ma_thoat, ket_luan
):
    """Bộ lập lịch hay CI chỉ nhìn mã thoát: không đạt thì phải thoát khác 0."""
    monkeypatch.setattr(SK, "run", lambda *a, **k: _ket_qua_gia(passed))
    assert SK.main(["--minutes", "1", "--out", str(tmp_path / "soak.json")]) == ma_thoat
    assert f"KẾT LUẬN: {ket_luan}" in capsys.readouterr().out


def test_main_chuyen_tham_so_dong_lenh_cho_run(monkeypatch, tmp_path):
    thay = {}

    def gia(minutes, poll_s, act_every_s, switch_every_s, out):
        thay.update(minutes=minutes, poll=poll_s, act=act_every_s, sw=switch_every_s, out=out)
        return _ket_qua_gia(True)

    monkeypatch.setattr(SK, "run", gia)
    out = tmp_path / "x.json"
    SK.main(
        ["--minutes", "2.5", "--poll", "1", "--act-every", "7", "--switch-every", "30"]
        + ["--out", str(out)]
    )
    assert thay == dict(minutes=2.5, poll=1.0, act=7.0, sw=30.0, out=out)


def test_chay_that_rat_ngan_ghi_ra_ket_qua_dung_cau_truc(monkeypatch, tmp_path):
    """Bật máy chủ thật vài giây. Chỉ kiểm cái luôn đúng, không kiểm thời gian:
    cấu trúc kết quả, không có lỗi 5xx, quyết định đã gửi thì đều ghi được."""
    pytest.importorskip("psutil")
    thu_muc = tmp_path / "soak-tmp"

    def mkdtemp(prefix=""):
        thu_muc.mkdir()
        return str(thu_muc)

    monkeypatch.setattr(SK.tempfile, "mkdtemp", mkdtemp)
    out = tmp_path / "ket_qua" / "soak.json"
    res = SK.run(minutes=0.15, poll_s=0.5, act_every_s=1.0, switch_every_s=2.0, out=out)

    assert out.read_bytes().endswith(b"\n") and b"\r\n" not in out.read_bytes()
    assert read_json(out) == json.loads(json.dumps(res))
    assert set(res["checks"]) >= {
        "khong_dung_vong_qua_2s",
        "khong_loi_5xx",
        "moi_quyet_dinh_ghi_duoc",
        "nhat_ky_hop_le",
    }
    assert res["errors"] == {}
    assert res["decisions"]["persisted"] <= res["decisions"]["sent"]
    assert res["requests_state"] > 0 and res["rss_mb"]["start"] > 0
    assert res["audit_chain"]
