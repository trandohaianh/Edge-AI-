# Kế hoạch và kết quả kiểm thử (bước 8)

> Cập nhật: 23/11/2026; chạy lại đêm 08→09/12/2026 (mục 8); số test cập nhật 26/11/2026 và 07/12/2026 (124 test; thêm mục 7 phần "E2 sau cùng" và "E4-A đo lại"). Trạng thái dùng đúng các mức của dự án: **đã viết**,
> **đã chạy**, **đã kiểm thử đạt**, **đã triển khai**, **người dùng đã nghiệm
> thu**. Chưa mục nào ở mức "người dùng đã nghiệm thu".

## 1. Tổng quan

| Loại | Cách chạy | Số lượng | Kết quả 22/11/2026 |
|---|---|---|---|
| Đơn vị + tích hợp (pytest) | `python -m pytest` | **124** | **123 đạt, 1 bỏ qua (quyền tệp POSIX, chỉ chạy trên Linux/macOS), 0 hỏng** ngày 07/12/2026 trên Windows (venv `--system-site-packages`, numpy 2.5.5, torch 2.11.0+cpu, khoảng 1 phút; sau đợt tách file, xem mục 7 "Tách file, thêm test"). Cùng ngày: 6 bài đầu-cuối đạt, `ruff check` và `ruff format --check` sạch. Gồm thêm 9 test `test_soak.py` và 5 test `test_frame_latency.py` viết ngày 07/12. Ngày 26/11/2026: **110 đạt, 0 hỏng** (WSL, môi trường cài đúng `requirements.lock`: torch 2.15.0+cpu, numpy 2.5.5; gồm 14 test sửa lỗi `test_loi_ro_rang.py`, 8 test hiệu chỉnh `test_calibration.py` và 6 test cổng χ² của E2 trong `test_mtt.py`). Lần trước: 104 đạt ngày 23/11 (WSL, ổ Linux); khi đó chạy trên ổ D: qua WSL thì bài quyền tệp 600 hỏng vì ổ đó bỏ qua chmod. CI (82 test) đạt 22/11. Trên Python `E:\` của máy dev: 1 bỏ qua (quyền tệp POSIX), 1 **hỏng có chủ đích** vì máy đó cài numpy 2.4.0 (L-7) |
| Lint + định dạng | `pre-commit run --all-files` | ruff, ruff-format, 7 hook | Sạch |
| CI | GitHub Actions: lint → quét lỗ hổng → test → đầu-cuối → ONNX → build Docker + gọi `/api/health` | 6 job | **Đạt cả 4** trên GitHub ngày 22/11/2026, commit `7155efb` ([run](https://github.com/trandohaianh/Edge-AI-/actions/runs/45011499960)); test chạy trên Linux nên bài quyền tệp cũng đạt. Lần chạy trước: `89e7bf5` (20/11) đạt |
| Đầu-cuối trên trình duyệt | **Tự động** bằng Playwright + Chromium (`backend/tests/e2e`), mục 3 | 6 bài, phủ E-1..E-8 + mã truy cập + CSP | 6 đạt trên Windows, 3 lần liên tiếp (~45 s). Trước đó làm tay, tìm ra 4 lỗi |
| Triển khai thật (Docker) | compose với project và cổng riêng | sao lưu → mất → khôi phục | Đạt (A-16) |
| Hiệu năng | `experiments/evaluate*.py`, `bench_edge.py` | p99 / khung xấu nhất | Đạt trên x86 (A-1, A-2); **chưa đo trên Jetson** |
| Chạy dài (soak) | `experiments/soak.py`, mục 6 | 40 phút, như một ca trực | **Tìm ra L-7** trên máy dev; với bản khoá: đạt |
| ONNX | `experiments/export_onnx.py`, mục 6 | 3 mạng | Cùng kết quả với PyTorch (sai khác ≤ 6e-6) |

## 2. Test tự động theo nhóm

| Nhóm | Tệp | Kiểm cái gì |
|---|---|---|
| Lõi thuật toán | `test_core.py` (21) | Mô phỏng vật lý, EKF, hợp nhất, mâu thuẫn cảm biến |
| Bám nhiều mục tiêu | `test_mtt.py` (19) | GNN, cổng χ² (gồm cổng chuẩn 99,99 % theo số chiều của E2), M-of-N, không đổi ID, vết giả, trần mạng nặng |
| Lỗi rõ ràng 23/11 | `test_loi_ro_rang.py` (14) | Số đo NaN/Inf không làm EKF hỏng, không khoá vết khi quyết định chưa ghi được, nhật ký ghi dở / mốc dọn hỏng / đồng hồ chạy lùi |
| Xuất ONNX | `test_onnx_export.py` (2) | Tầng STFT số thực dùng khi xuất ONNX cho cùng kết quả với tầng gốc |
| Pipeline + máy chủ | `test_pipeline_server.py` (33) | Nạp mô hình an toàn, mất dấu, API, xác thực, chống dò mã, CSRF, CSP, header, nhật ký, quy tắc phụ thuộc |
| Hiệu chỉnh xác suất | `test_calibration.py` (8) | T > 0, ECE không tệ hơn, argmax không đổi, thiếu tệp thì T = 1, pipeline áp T vào logit |
| Nhật ký + sao lưu | `test_audit_backup.py` (13) | Chia tháng, sao lưu/khôi phục, dọn 12 tháng, quyền 600, dòng lệnh tiếng Việt |
| Chạy dài (soak) | `test_soak.py` (9) | Hàm đo độ dốc bộ nhớ (ít hơn 4 mẫu, cùng mốc thời gian, đường phẳng, rò 550 MB/giờ thì bắt được, chỉ dùng nửa sau), mã thoát và đầu ra tiếng Việt của `main`, chuyển tham số dòng lệnh, một lượt chạy thật 0,15 phút với máy chủ thật |
| Độ trễ khung | `test_frame_latency.py` (5) | `stats` (p50/p95/p99, ngưỡng "vượt" là `> 50 ms` nghiêm ngặt, ghi được JSON), tên CPU khi có và khi thiếu `/proc/cpuinfo`, một lượt `main` thu nhỏ đúng cấu trúc (không assert độ trễ tuyệt đối) |

**Đối chiếu với các loại kiểm thử của quy trình:**

| Loại | Có chưa | Ghi chú |
|---|---|---|
| Unit | ✅ | `test_core`, `test_mtt` |
| Integration | ✅ | `TestClient` gọi API thật với Engine thật |
| E2E | ✅ tự động | Mục 3. Playwright, chạy trong CI (job `e2e`) |
| Phân quyền | ✅ | Có mã / không mã / sai mã / bị khoá / khác trang / máy khác |
| Responsive | ⚠️ | Chỉ màn hình máy tính (Q-6); có một điểm gãy 980 px, chưa thử nhiều cỡ |
| Xử lý lỗi | ✅ | 401/403/404/409/422/429/503, mất kết nối, đĩa không ghi được (máy chủ) |
| Hiệu năng | ✅ x86 / ❌ Jetson | A-1, A-2, A-13 |
| Sao lưu / khôi phục | ✅ | Test + Docker thật |

## 3. Kịch bản kiểm thử đầu-cuối trên trình duyệt

Lần đầu (22/11) làm tay trên Chromium. Nay các bước được tự động hoá trong
`backend/tests/e2e/test_dashboard_e2e.py`: mỗi bài bật **máy chủ thật**
(uvicorn, nhật ký ở thư mục tạm) và **Chromium thật**, rồi bấm như người trực.
Cột "Bài tự động" ghi bài nào kiểm bước đó.

Đã thử độ nhạy: cố ý bỏ dòng làm mờ khi mất kết nối thì bài `e6_e8` báo lỗi
ngay; trả lại thì đạt.

| # | Bước | Mong đợi | Kết quả | Bài tự động |
|---|---|---|---|---|
| E-1 | Mở dashboard | `● đang chạy`, có vết bám, bản đồ vẽ | Đạt | `e1` |
| E-2 | Bấm **Xác nhận** | "Đã ghi quyết định vào nhật ký."; hàng đổi thành `ĐÃ XÁC NHẬN`; nút khoá | Đạt | `e2_e5` |
| E-3 | Chuyển kịch bản **Nhiều mục tiêu** | 3 drone `CHỜ QUYẾT ĐỊNH`, chim chỉ "đang bám" (không làm phiền người) | Đạt | `e3_e4` |
| E-4 | Chọn vết #7, bấm **Bỏ qua** | Chỉ #7 thành `ĐÃ BỎ QUA` | Đạt | `e3_e4` (vết chờ thứ hai) |
| E-5 | Kiểm nhật ký bằng dòng lệnh | 2 dòng hợp lệ, đúng `tid` và kịch bản | **Lỗi → đã sửa** (L-1) | `e2_e5` |
| E-6 | Tắt máy chủ | Báo mất kết nối, làm mờ số liệu cũ, khoá nút | **Lỗi → đã sửa** (L-2) | `e6_e8` |
| E-7 | Bấm Xác nhận khi mất kết nối | Báo tiếng Việt, nói rõ chưa ghi | **Lỗi → đã sửa** (L-2) | `e6_e8` |
| E-8 | Kết nối lại | Tự trở lại bình thường, không cần tải lại trang | Đạt | `e6_e8` |
| E-9 | Cập nhật giao diện rồi mở lại trang | Trình duyệt lấy bản mới | **Lỗi → đã sửa** (L-3) | test API `test_trang_dashboard_khong_bi_luu_dem_ban_cu` |
| E-10 | Bấm thật trên trình duyệt sau khi thêm chống CSRF | Vẫn ghi được (200) | Đạt | mọi bài bấm nút (Origin do trình duyệt gửi) |
| E-11 | Máy chủ có mã: nhập sai rồi nhập đúng | Mã sai bị từ chối, không ghi gì; mã đúng ghi được; lần sau không hỏi lại; mã không lên URL | Đạt (mới) | `ma_truy_cap…` |
| E-12 | Chèn thử script vào trang | Không chạy (CSP) | Đạt | `csp_chan_script…` |

### Lỗi tìm được và đã sửa (commit `4544bb5`, `4266f4e`)

| # | Lỗi | Hậu quả | Sửa | Test chống tái phát |
|---|---|---|---|---|
| L-1 | Lệnh kiểm tra/sao lưu nhật ký **crash** trên Windows khi đầu ra bị chuyển hướng (cp1252 không in được tiếng Việt) | Kỹ thuật viên không kiểm được nhật ký; sao lưu chạy bằng bộ lập lịch Windows sẽ hỏng | Ép UTF-8 cho đầu ra (`io_utils.utf8_stdio`) | `test_lenh_kiem_tra_in_duoc_tieng_viet_khi_chuyen_huong` |
| L-2 | Mất kết nối nhưng màn hình vẫn như đang chạy, vẫn cho bấm, lỗi tiếng Anh "Failed to fetch" | Người trực có thể quyết dựa trên số liệu cũ | Làm mờ, băng đỏ, khoá nút, báo tiếng Việt | Kiểm thử trình duyệt E-6..E-8 |
| L-3 | Trang `/` không có `Cache-Control`, trình duyệt dùng bản cũ đã lưu đệm | Sau khi cập nhật, người trực vẫn thấy giao diện cũ | `Cache-Control: no-cache` cho `/` | `test_trang_dashboard_khong_bi_luu_dem_ban_cu` |
| L-4 | Rà bảo mật: không đặt mã thì trang lạ trên máy trạm đổi được kịch bản (CSRF) | Kịch bản bị đổi ngoài ý muốn | Từ chối POST có Origin khác Host | `test_lenh_tu_trang_web_khac_bi_tu_choi` |

**Lưu ý vận hành từ L-3:** trình duyệt nào đã lưu bản cũ trước bản sửa thì
cần nhấn **Ctrl+F5** một lần.

### Chạy thật trong Docker sau khi siết (22/11/2026)

Ảnh dựng từ `requirements.lock` (pip kiểm SHA-256 từng gói), chạy compose
với project `edge-ai-test`, cổng 18080/18443, rồi dọn sạch bằng `down -v`.

| # | Kiểm | Kết quả |
|---|---|---|
| K-1 | `/api/health` qua HTTPS | `ok: true`, đủ trọng số, `auth_required: true` |
| K-2 | Header qua Caddy | CSP không có `'unsafe-inline'` cho script; HSTS; `no-cache` cho trang |
| K-3 | POST có mã, Origin đúng trang / trang lạ | 200 / **403** |
| K-4 | Sai mã 5 lần rồi gửi mã đúng; thử giả `X-Forwarded-For` | 401×5 rồi **429**; giả IP vẫn **429** |
| K-5 | Siết container | 3 dịch vụ `ReadonlyRootfs=true`, `CapDrop=ALL`, `no-new-privileges`; trong `app`: ghi `/app` bị từ chối, `CapEff=0` |
| K-6 | Sao lưu và quyền | "đã sao lưu" mỗi 15 s; tệp `600`; thư mục bản sao lưu `700` (**lỗi L-5 → đã sửa**) |
| K-7 | Log | Caddy báo lỗi cài CA vào hệ thống (**L-6 → đã sửa** bằng `skip_install_trust`); sau sửa: 0 lỗi |

| # | Lỗi | Sửa | Test |
|---|---|---|---|
| L-5 | Thư mục của từng bản sao lưu có quyền `755` (tệp bên trong vẫn `600`) | `chmod 700` khi tạo | `test_quyen_tep_nhat_ky_va_sao_luu_la_600` (thêm kiểm thư mục) |
| L-6 | Caddy cố cài chứng chỉ gốc vào hệ điều hành của container, ghi lỗi mỗi lần chạy | `skip_install_trust` trong `Caddyfile` | Chạy thật: 0 lỗi |

## 4. Chưa kiểm thử (nói rõ để không hiểu nhầm)

- Đo thời gian trên Jetson Orin (A-13, đã chấp nhận là giới hạn).
- `bash deploy/lock-deps.sh` ở chế độ sinh lại: tệp khoá hiện có được sinh
  bằng đúng các lệnh đó, nhưng chạy thẳng script này mới thử ở chế độ `audit`.
- Trình duyệt ngoài Chromium (Firefox, Safari).
- Giao diện khi thiếu trọng số, khi đĩa đầy (mới kiểm ở phía máy chủ).
- Chạy liên tục **7 ngày** (mới chạy 40 phút, mục 6) và sao lưu qua đêm thật
  với chu kỳ 24 h. Docker mới thử với chu kỳ 15 s.
- TensorRT FP16 trên Jetson (bản ONNX đã sẵn, mục 6).
- Kiểm thử chấp nhận với người dùng thật (chuyên viên trực).

## 5. Cách chạy lại

```bash
python -m pytest                              # 124 test, ~1–4 phút tuỳ máy
python -m edge_ai.experiments.calibrate       # trong backend/: học T, ghi ECE trước/sau
python -m edge_ai.experiments.soak --minutes 40   # trong backend/: chạy dài, cần psutil
python -m edge_ai.experiments.export_onnx         # trong backend/: cần extra tools
# đầu-cuối (một lần: pip install -e ".[e2e]" && python -m playwright install chromium)
EDGE_E2E=1 python -m pytest backend/tests/e2e  # 6 bài, ~45 s
pre-commit run --all-files                    # lint
python -m edge_ai.experiments.evaluate_mtt    # trong backend/: hiệu năng nhiều mục tiêu
```

## 6. Chạy dài và xuất ONNX (22–23/11/2026)

### Chạy dài (soak test)

`experiments/soak.py` bật máy chủ thật rồi dùng nó như một ca trực:
- hỏi trạng thái mỗi 0,5 s (như dashboard);
- bấm Xác nhận / Bỏ qua mỗi 20 s;
- đổi kịch bản mỗi 2 phút, vòng qua cả 7 kịch bản, có "Nhiều mục tiêu".

Nhật ký ghi ở thư mục tạm. Kết quả lưu vào `data/results/soak.json`.

| Lần | Môi trường | Bộ nhớ | Quyết định | Lỗi 5xx | Khung đứng lâu nhất | Kết luận |
|---|---|---|---|---|---|---|
| 1 | Windows, Python `E:\` của máy dev (**numpy 2.4.0**) | 262 → 722 MB, tăng đều khoảng **550 MB/giờ** | 87/87 | 0 | 0,15 s | **Không đạt → lỗi L-7** |
| 2 | WSL, cài đúng `requirements.lock` (numpy 2.5.5, torch 2.15.0+cpu, giống Docker) | 409 → 409 MB, đứng yên (max 415) | 102/102 | 0 | 0,11 s | **Đạt** cả 5 tiêu chí |

Ghi chú lần 2: thời gian trả lời `/api/state` có p50 6 ms, p99 54 ms, nhưng có
một lần lên tới 1,8 s. Vòng xử lý không bị ảnh hưởng (khung đứng lâu nhất
0,11 s), nên đó là độ trễ phía HTTP. Chưa rõ nguyên nhân: có thể do WSL hoặc
do lúc đổi kịch bản. Cần theo dõi khi chạy 7 ngày.

| # | Lỗi | Hậu quả | Sửa | Test chống tái phát |
|---|---|---|---|---|
| L-7 | numpy **2.4.0** rò bộ nhớ ở mỗi lần gọi `np.eye` / gán qua `.flat` (EKF gọi mỗi khung). Đã tách riêng: 300.000 lần `np.eye(6)` giữ lại 818 MB trên 2.4.0, 0 MB trên 2.5.5. Mã dự án không có lỗi | Chạy vài ngày là hết RAM. Docker và CI dùng tệp khoá (2.5.5) nên không bị, nhưng ai cài tay numpy 2.4.0 thì bị | `pyproject.toml`: `numpy>=1.26,!=2.4.0` | `test_numpy_khong_ro_bo_nho_o_ma_tran_don_vi` (hỏng trên 2.4.0, đạt trên 2.5.5) |

**Bài học:** phải chạy và đo bằng **đúng các phiên bản trong tệp khoá**. Python
`E:\` của máy dev đang lệch tệp khoá (numpy 2.4.0). Nên nâng lên 2.5.5 hoặc
dùng một venv cài từ `requirements.lock`.

### Xuất ONNX (hướng dự phòng cho Jetson, A-2)

`experiments/export_onnx.py` xuất cả 3 mạng sang ONNX, rồi so đầu ra với
PyTorch trên 15 lô ngẫu nhiên (batch 1, 2 và 4). Với 2 bộ phân loại, kiểm thêm
là lớp thắng phải trùng. Tầng STFT số phức của mạng RF được thay bằng bản số
thực tương đương; có test `test_onnx_export.py` cho phần này. Job `onnx` trong
CI chạy lại mỗi lần push.

| Mạng | Tệp ONNX | Sai khác lớn nhất | PyTorch p50 | ONNX Runtime p50 |
|---|---|---|---|---|
| RF (STFT + CNN) | 554 KB | 6,2e-6 | 3,6 ms | 1,6 ms |
| Micro-Doppler CNN | 284 KB | 3,8e-6 | 2,9 ms | 0,75 ms |
| Transformer quỹ đạo | 317 KB | 2,7e-7 | 0,54 ms | 0,16 ms |

Đo trên CPU x86 trong WSL, 2 luồng, batch 1, 23/11/2026
(`data/results/onnx_export.json`). Số tuyệt đối dao động theo tải máy; tỉ lệ
ONNX Runtime nhanh hơn khoảng 2–4 lần thì ổn định qua 3 lần đo. **Chưa** có
số trên Jetson. Ở đó bước tiếp theo là `trtexec --onnx=... --fp16`.

## 7. Đo lại theo quyết định của chủ dự án (E1–E4, 23/11/2026)

Mọi số ở mục này đo trên **dữ liệu mô phỏng** của chính dự án
(`backend/edge_ai/sim/`), không phải dữ liệu thật. Danh sách bộ dữ liệu thật
ứng viên: [DATASETS_CANDIDATES.md](DATASETS_CANDIDATES.md) (E3, chưa tải).

### E1-A. Temperature scaling cho hai bộ phân loại

`experiments/calibrate.py` sinh lại đúng tập kiểm định và tập test của lúc huấn
luyện (cùng hạt giống). T học bằng cực tiểu NLL trên **tập kiểm định**
(2 000 mẫu), số đo dưới đây trên **tập test** tách riêng (2 800 mẫu). ECE dùng
15 khoảng đều. T lưu ở `data/models/calibration.json`, cạnh trọng số;
`load_models` đọc và `md_logp_batch` / `rf_logp_batch` dùng
`softmax(logit / T)`. Thiếu tệp thì T = 1, tức là đúng hành vi cũ.

| Bộ phân loại | T | ECE trước → sau | NLL trước → sau | Độ chính xác |
|---|---|---|---|---|
| RF (STFT + CNN) | 0,615 | 0,0437 → **0,0098** | 0,132 → 0,107 | 0,9643 → 0,9643 |
| Micro-Doppler CNN | 0,690 | 0,0345 → **0,0125** | 0,124 → 0,102 | 0,9536 → 0,9536 |

T < 1: hai mạng đang **rụt rè** chứ không tự tin quá mức. Nguyên nhân hợp lý
là `label_smoothing=0.05` lúc huấn luyện kéo xác suất lớn nhất xuống. Sau hiệu
chỉnh, xác suất đưa vào bộ hợp nhất nhọn hơn; trần 4 nats mỗi cảm biến
(`fusion.PER_SENSOR_CAP`) vẫn giữ nguyên. Số liệu: `data/results/calibration.json`.
Bản ONNX (mục 6) xuất logit, nên nếu sau này chạy bằng ONNX Runtime thì vẫn
phải chia cho T sau mạng.

### E2-A. Cổng χ² của EKF: lần đo đầu (23/11), cổng 99% với `sigma_a = 6`

Thay đổi đã thử: trong `EKF.update`, ngưỡng `gate * len(z)` (gate = 16, tức
16 / 32 / 48 / 64 cho d = 1..4) đổi thành phân vị χ² 99% theo d = len(z)
(`scipy.stats.chi2.ppf(0.99, d)`: 6,63 / 9,21 / 11,34 / 13,28), ngưỡng cứu vết
của `mtt.py` giữ nguyên giá trị tuyệt đối. Đo trước/sau bằng đúng kịch bản và
hạt giống của `evaluate_mtt.main` (5 lần × 200 khung) và `evaluate.main`
(8 lần × 220 khung). "Vết đứt" = số lần một mục tiêu đang được bám (trong
50 m) ở khung k−1 mà không được bám ở khung k. Số liệu đầy đủ:
`data/results/ekf_gate_compare.json`.

**Nhiều mục tiêu (OSPA, c = 100 m):**

| Kịch bản | OSPA trước → sau | Độ phủ | Đổi ID | Vết đứt | Vết giả/khung | EKF loại số đo |
|---|---|---|---|---|---|---|
| M1 · 3 drone + 1 chim | 1,115 → 1,180 m (+5,8%) | 1,0 → 1,0 | 0 → 0 | 0 → 0 | 0 → 0 | 0% → 1,3% |
| M2 · 2 drone sát nhau | 1,677 → 1,567 m (−6,6%) | 1,0 → 1,0 | 0 → 0 | 0 → 0 | 0,007 → 0 | 0% → 1,6% |
| M3 · bầy 6 drone, mưa | 1,405 → 1,456 m (+3,6%) | 1,0 → 1,0 | 0 → 0 | 0 → 0 | 0 → 0 | 0% → 2,0% |
| M4 · 2 drone + 2 chim, sương đêm | 3,540 → 3,768 m (+6,4%) | 1,0 → 1,0 | 0 → 0 | 0 → 0 | 0 → 0 | 0% → 2,2% |

**Một mục tiêu (RMSE vị trí, bỏ 20 khung đầu):**

| Kịch bản | RMSE trước → sau | EKF loại số đo |
|---|---|---|
| S1 · trời quang | 9,07 → 16,14 m (**+78%**) | 0,2% → 5,1% |
| S2 · đêm + sương mù | 9,09 → 9,87 m (+8,5%) | 0% → 3,1% |
| S3 · nhiễu RF | 8,18 → 9,49 m (+16%) | 0,1% → 5,3% |
| S4 · mưa to | 5,81 → 8,91 m (**+53%**) | 0,7% → 8,4% |
| S5 · chim | 13,70 → 31,96 m (**+133%**) | 0% → 9,9% |
| S6 · dán nhãn ngụy trang | 0,91 → 2,50 m (**+173%**) | 0% → 3,9% |
| S7 · mất dấu 4 s | 13,58 → 15,62 m (+15%) | 0% → 3,7% |

Nhận dạng (độ chính xác phân loại) không đổi ở mọi kịch bản.

**Kết luận:** bám nhiều mục tiêu gần như không đổi (OSPA trong ±7%, không vết
đứt, không đổi ID), nhưng bám một mục tiêu **xấu đi rõ rệt** (RMSE +8% đến
+173%). Theo điều kiện của quyết định E2-A, thay đổi hành vi **không được
commit**; mã vẫn dùng `gate * len(z)`.

Chẩn đoán: nếu bộ lọc nhất quán (sai số đúng như P và R khai báo) thì cổng
99% chỉ loại khoảng 1% số đo đúng. Đo được 3–10% trong bài một mục tiêu,
nghĩa là bộ lọc **tự tin quá mức** (P hoặc R nhỏ hơn sai số thật; mục tiêu
cơ động mạnh hơn `sigma_a = 6 m/s²`, hoặc nhiễu mô phỏng có đuôi dày). Cổng
cũ rộng đã che vấn đề đó. Bài nhiều mục tiêu ít bị vì `mtt.py` đã lọc liên kết
bằng cổng 99,9% riêng và có cơ chế cứu vết. Transformer quỹ đạo cũng được huấn
luyện trên trạng thái EKF với cổng cũ (`training/train_traj_ekf.py`).

Hướng cho chủ dự án chọn: (1) giữ cổng cũ và ghi rõ lý do (E2-B); (2) đổi cổng
**kèm** chỉnh nhất quán bộ lọc (kiểm NIS, tăng `sigma_a` hoặc R), rồi đo lại;
(3) dùng phân vị cao hơn, ví dụ 99,9% hoặc 99,99%, rồi đo lại.

### E2 (25/11). Đã chọn hướng (2): chỉnh `sigma_a` theo NIS, cổng χ² chuẩn 99,99%

**Mã đã đổi:** `EKF.update` dùng ngưỡng tuyệt đối `chi2.ppf(0.9999, d)` với
d = len(z) (15,14 / 18,42 / 21,11 / 23,51 cho d = 1..4) thay cho `16 · d`;
`sigma_a` mặc định 6 → **10 m/s²** (`ekf.SIGMA_A`). Ngưỡng cứu vết của `mtt.py`
giữ nguyên giá trị tuyệt đối. Số đo quét đầy đủ: `data/results/ekf_nis_sweep.json`.

**NIS** là d²/d trung bình (d² = khoảng cách Mahalanobis bình phương của số
đo so với dự đoán). Bộ lọc nhất quán thì NIS ≈ 1. R của cả bốn cảm biến khớp
nhiễu mô phỏng (RF và EO đã có NIS ≈ 1,0 ngay với `sigma_a = 6`). Chỉ radar
lệch: NIS 1,2–1,4 ở bài một mục tiêu, 1,2–1,25 ở bài nhiều mục tiêu. Nguyên
nhân là mục tiêu cơ động mạnh hơn mức mô hình giả định, không phải R sai.

| Cấu hình (8 lần × 220 khung) | NIS radar | EKF loại | RMSE S1…S7 (m) |
|---|---|---|---|
| `sigma_a` 6, cổng cũ (bản trước) | 1,19–1,40 | 0–0,7% | 9,07 / 9,09 / 8,18 / 5,81 / 13,70 / 0,91 / 13,58 |
| `sigma_a` 10, cổng 99% | 0,92–1,34 | 0,5–4,9% | 8,96 / 8,53 / 7,82 / 6,38 / 19,99 / 1,93 / 12,46 |
| `sigma_a` 8, cổng 99,99% | 1,02–1,17 | 0–1,0% | 8,56 / 8,62 / 7,86 / 5,56 / 13,10 / 0,91 / 12,57 |
| **`sigma_a` 10, cổng 99,99% (chọn)** | **0,92–1,03** | **0–0,8%** | **7,79 / 8,38 / 7,60 / 5,35 / 12,35 / 0,92 / 12,25** |
| `sigma_a` 12, cổng 99,99% | 0,86–0,94 | 0–0,5% | 7,50 / 8,27 / 7,48 / 5,20 / 11,25 / 0,94 / 12,09 |

Cổng 99% vẫn hỏng ở kịch bản chim (S5) kể cả khi NIS đã ≈ 1: loại nhầm vài
số đo đúng, vết lệch dần, NIS tăng và bị loại tiếp (S5: 19,99 m ở
`sigma_a` 10). Ở bài một mục tiêu không có liên kết nhiều số đo, cổng chỉ cần
chặn số đo hỏng, nên 99,99% là đủ.

**Nhiều mục tiêu (5 lần × 200 khung, `evaluate_mtt.main`):**

| Kịch bản | OSPA trước → sau | NIS radar trước → sau | Độ phủ / đổi ID / vết giả |
|---|---|---|---|
| M1 · 3 drone + 1 chim | 1,14 → 1,38 m (+21%) | 1,19 → 0,92 | 100% / 0 / 0 (không đổi) |
| M2 · 2 drone sát nhau | 1,68 → 1,24 m (−26%) | 1,25 → 0,94 | 100% / 0 / 0,007 (không đổi) |
| M3 · bầy 6 drone, mưa | 1,41 → 1,60 m (+13%) | 1,25 → 1,00 | 100% / 0 / 0 (không đổi) |
| M4 · 2 drone + 2 chim, sương đêm | 3,54 → 3,93 m (+11%) | 1,17 → 0,90 | 100% / 0 / 0 (không đổi) |

**Đánh đổi đã chấp nhận:** bài một mục tiêu tốt hơn ở 6/7 kịch bản (−7% đến
−14%; S6 0,91 → 0,92 m, trong khoảng nhiễu), dự đoán quỹ đạo khi mất dấu
(S7) 18,3 → 16,9 m. Bài nhiều mục tiêu có OSPA tăng 0,2–0,4 m ở 3/4 kịch bản
vì `sigma_a` lớn hơn thì bộ lọc làm mượt ít hơn với mục tiêu bay đều, nhưng
không vết đứt, không đổi ID, độ phủ vẫn 100%. Chọn 10 chứ không 12 vì ở 10
NIS ≈ 1 ở **cả hai** bài; 12 làm bài một mục tiêu tốt thêm chút nhưng bài
nhiều mục tiêu kém thêm (M1 1,44 m, M3 1,65 m, M4 4,11 m) và NIS < 1 (bộ lọc
bắt đầu thiếu tự tin). `data/results/scenario_results.json` và
`mtt_results.json` đã chạy lại bằng mã mới (độ trễ trong `mtt_results.json`
đo trên WSL2 lúc chạy lại, không phải số độ trễ chính thức; xem
`frame_latency.json`).

**Đã làm sau đó (07/12/2026):** huấn luyện lại Transformer quỹ đạo với
`sigma_a = 10`, **không thay trọng số**; xem "E2, huấn luyện lại Transformer"
bên dưới. Trọng số đang dùng (`data/models/traj_model.pt`) vẫn là bản huấn luyện
trên trạng thái EKF với `sigma_a = 6`, và số 19,8% trong `traj_metrics.json`
là của bản đó.

### E4-A. Giữ PyTorch eager: p50/p95/p99 thời gian một khung

**Chưa đo trên thiết bị biên đích (Jetson / SoC 10–25 W).** Số dưới đây đo
trên máy phát triển, ngày 23/11/2026, bằng `experiments/frame_latency.py`
(ghi `data/results/frame_latency.json`). Runtime không đổi: PyTorch eager,
không ONNX.

Cấu hình máy: Intel Core i7-6700HQ 2,6 GHz (4 nhân / 8 luồng), RAM 8 GB,
WSL2 (Linux 6.18) trên Windows 11, Python 3.12.3, numpy 2.5.5, torch
2.15.0+cpu, **2 luồng torch** (`torch.set_num_threads(2)`, như khi chạy
thật). Đây là số **thô của từng khung** (không lấy min qua nhiều lần phát lại
như `evaluate_mtt.replay_latency`), nên gồm cả nhiễu do hệ điều hành; thời
gian sinh dữ liệu mô phỏng đã trừ ra. Cổng EKF là cổng hiện hành (`gate*len(z)`),
T của E1 đã áp dụng.

| Tải | Số khung | p50 | p95 | p99 | Lớn nhất | Khung > 50 ms |
|---|---|---|---|---|---|---|
| 1 mục tiêu, 7 kịch bản S1–S7 (8 lần × 220 khung) | 12 152 | 0,54 ms | **7,7 ms** | 10,2 ms | 92 ms | 3 (0,02%) |
| M1 · 3 drone + 1 chim, 1 báo động giả/khung | 985 | 12,2 ms | **23,5 ms** | 29,8 ms | 41 ms | 0 |
| M2 · 2 drone sát nhau | 985 | 7,9 ms | **18,2 ms** | 24,8 ms | 48 ms | 0 |
| M3 · bầy 6 drone, mưa, 3 báo động giả/khung | 985 | 22,1 ms | **58,2 ms** | 77,0 ms | 110 ms | 67 (6,8%) |
| M4 · 2 drone + 2 chim, sương đêm | 985 | 12,2 ms | **24,6 ms** | 33,2 ms | 61 ms | 1 |
| 10 drone, 1 báo động giả/khung (5 lần × 120 khung) | 585 | 25,6 ms | **45,0 ms** | 69,7 ms | 145 ms | 20 (3,4%) |

So với ngân sách 50 ms: **đạt** với 1 mục tiêu và với 2–4 mục tiêu (phần
bắt buộc của A-2 là 3 mục tiêu; p95 dưới 25 ms). **Không đạt ở p95** với bầy
6 drone có 3 báo động giả/khung (58 ms), và p99 vượt với 10 drone. Phần 6–10
mục tiêu theo PRD chỉ là theo dõi, không bắt buộc. Trên Jetson số có thể khác
nhiều theo cả hai chiều (CPU ARM chậm hơn, nhưng có GPU); nếu đo trên máy đích
mà p95 vượt 50 ms thì hướng E4-B (ONNX Runtime, mục 6: nhanh hơn 2–4 lần trên
x86) là bước tiếp theo.

### E2, huấn luyện lại Transformer quỹ đạo với `sigma_a = 10` (07/12/2026)

Việc còn dở của E2: Transformer đang dùng được huấn luyện trên chuỗi trạng thái
EKF với `sigma_a = 6`, trong khi EKF hiện hành dùng `sigma_a = 10`. Đã huấn
luyện lại bằng đúng `training/train_traj_ekf.py` hiện hành, **hai lần**, ghi
ra thư mục tạm (`EDGE_MODELS_DIR`, `EDGE_RESULTS_DIR`) để không đè trọng số và
số đo đã công bố. Rồi chạy `experiments/evaluate` với từng bộ trọng số. Máy:
Windows 11, i7-6700HQ, torch 2.11.0+cpu, numpy 2.5.5. Với trọng số đang dùng,
`evaluate` trên máy này cho ra đúng các số của `scenario_results.json` đã
công bố (cùng mã, cùng hạt giống), nên các lần so sánh dưới đây cùng điều kiện.

| | Đang dùng (`sigma_a = 6`) | Huấn luyện lại, lần 1 | Huấn luyện lại, lần 2 |
|---|---|---|---|
| Sai số dự đoán trung bình 1 s của Transformer (tập kiểm tra riêng của lần huấn luyện) | 12,93 m | 12,96 m | 12,80 m |
| Mốc ngoại suy vận tốc EKF trên cùng tập | 16,12 m | 15,31 m | 15,31 m |
| Hơn mốc | 19,8% | 15,4% | 16,4% |
| S7, sai số dự đoán khi mất dấu 4 s (mốc vận tốc không đổi: 22,0 m) | **16,9 m** | 19,4 m | 18,1 m |
| S5 (chim), RMSE vị trí | **12,35 m** | 20,94 m | 12,98 m |
| S7, RMSE vị trí | **12,25 m** | 12,91 m | 12,50 m |
| S1, S2, S4, S6 | 7,79 / 8,38 / 5,35 / 0,92 m | giống hệt | giống hệt |
| S3 | 7,60 m | 7,52 m | 7,57 m |

Đọc kết quả:

- Sai số tuyệt đối của Transformer trên tập kiểm tra riêng gần như không đổi
  (12,93 → 12,96 và 12,80 m). Tỉ lệ "hơn mốc" giảm từ 19,8% xuống 15–16% **vì
  mốc tốt lên** (16,12 → 15,31 m, tức EKF với `sigma_a = 10` ngoại suy tốt hơn
  rồi), không phải vì Transformer kém đi.
- Đưa vào cả hệ thống thì bản huấn luyện lại **không tốt hơn bản đang dùng ở
  kịch bản nào có chênh lệch**: S7 (đúng chỗ Transformer được dùng) xấu hơn ở
  cả hai lần, S5 xấu hơn nhiều ở lần 1. Không có hạt giống cho khởi tạo mạng
  và thứ tự trộn dữ liệu (chỉ dữ liệu sinh ra có hạt giống), nên hai lần chạy
  khác nhau (S5: 20,9 so với 13,0 m; S7: 19,4 so với 18,1 m). **Hai lần là quá
  ít** để nói bản huấn luyện lại tệ hơn bao nhiêu; chỉ đủ để nói không có bằng
  chứng nên thay.
- **Quyết định: giữ trọng số đang dùng**, `data/models/traj_model.pt`,
  `data/results/traj_metrics.json` và `scenario_results.json` không đổi. Số
  19,8% là của bản `sigma_a = 6` đo ở thời điểm đó, và mốc so sánh của nó là
  EKF `sigma_a = 6`, cần đọc với chú thích này.
- Chưa làm: huấn luyện nhiều lần có hạt giống cố định (`torch.manual_seed`)
  rồi lấy trung bình để biết hiệu ứng thật; chưa thử số vòng huấn luyện hay
  kích thước mô hình khác. Lưu ý khi chạy `train_traj_ekf` ở nhánh làm việc
  mà không đặt `EDGE_MODELS_DIR`: nó **ghi đè** `traj_model.pt` đang dùng.

### E4-A, đo lại độ trễ sau E2 (07/12/2026)

Bảng E4-A ở trên đo **trước** khi E2 đổi cổng χ² và `sigma_a`. Việc cần trả lời:
sau E2 có chậm hơn không, và p95 của bầy 6 drone có thực sự vượt 50 ms không.
**Chưa kết luận được về con số tuyệt đối**; phần dưới ghi cái đo được và cái
không.

**Máy và cách làm.** Windows 11 (không phải WSL như lần 23/11), i7-6700HQ, 8
luồng logic, Python 3.12.4, numpy 2.5.5, torch 2.11.0+cpu, 2 luồng torch.
Đây là máy dùng chung với chương trình khác, không phải máy đích. Cây trước E2
là `e322d9d` (trích bằng `git archive` ra thư mục riêng: cổng `16·d`,
`sigma_a = 6`); cây sau E2 là mã hiện hành. Mỗi cây chạy `frame_latency.py`
đầy đủ **hai lần**, kèm "probe" đo độ ồn của máy trước và sau (tải CPU toàn hệ
thống trong 6 s, và thời gian một phép nhân ma trận 400×400 cố định).

**1) Bốn lần chạy đầy đủ, p95 (ms).** "#1" và "#2" là hai lần chạy cho mỗi cây.

| Tải | Trước E2 #1 | Sau E2 #1 | Sau E2 #2 | Trước E2 #2 |
|---|---|---|---|---|
| 1 mục tiêu (S1–S7) | 13,6 | 9,1 | 10,1 | 6,9 |
| M1 · 3 drone + 1 chim | 30,1 | 41,6 | 33,8 | 19,8 |
| M2 · 2 drone sát nhau | 20,7 | 37,6 | 16,6 | 15,1 |
| M3 · bầy 6 drone, mưa, 3 báo động giả/khung | 33,9 | 72,4 | 49,8 | 23,5 |
| M4 · 2 drone + 2 chim, sương đêm | 23,5 | 40,2 | 24,9 | 16,8 |
| 10 drone, 1 báo động giả/khung | 54,4 | 52,8 | 36,1 | 31,1 |

Cột xếp theo thứ tự chạy thật (trước #1 → sau #1 → sau #2 → trước #2, chạy liền
một mạch, không nghỉ). p95 của M3 dao động **23,5 → 72,4 ms** giữa các lần
chạy, và thời gian `matmul` trung vị của probe dao động 45–67 ms, `max_ms` có lúc
tới 700–900 ms ở cả hai cây (hệ điều hành chen vào, không do mã). Ở M1, M3, M4 mỗi lần "sau E2" cao hơn
cả hai lần "trước E2", nhưng hai lần "sau" lại chạy **liền nhau ở
giữa**, nên lệch này có thể do nóng máy hay tải nền chứ không do mã: không tách
được từ bốn lần chạy này. Vì vậy chỉ coi bảng này là bằng chứng độ nhiễu, không
phải bằng chứng E2 làm chậm hay không.

**2) Đếm khối lượng việc (không phụ thuộc tải máy).** Cùng kịch bản, cùng hạt
giống, 2 × 200 khung:

| Kịch bản | Số lần gọi cập nhật EKF, trước → sau | Số số đo EKF nhận | Vết·khung | Số ảnh phổ/IQ qua mạng, trước → sau |
|---|---|---|---|---|
| M1 | 3452 → 3455 | 3452 → 3455 | 3855 → 3822 | không đo riêng |
| M2 | 2094 → 2138 | 2094 → 2137 | 3098 → 3098 | không đo riêng |
| M3 | 5368 → 5472 (+1,9%) | 5368 → 5472 | 9334 → 9403 (+0,7%) | 5368 → 5472 (+1,9%) |
| M4 | 2035 → 2035 | 2035 → 2035 | 3961 → 3961 | 2008 → 2008 |

E2 gần như **không thêm việc**: nhiều nhất +1,9% ở M3, M4 không đổi; số đo EKF
nhận bằng số lần gọi cập nhật (trừ 1 số đo ở M2), tức cổng loại rất ít ở cả hai cây.

**3) So sánh xen kẽ có kiểm soát (ba cặp sau–trước, mỗi lần chạy ngắn, máy yên
hơn: probe 9–26% CPU).** Thời gian mỗi khung của riêng bộ bám (`mt.timing`,
không tính mô phỏng), 2 × 200 khung, M3 và M4:

| | Trung bình M3 (ms) | p95 M3 (ms) | Trung bình M4 (ms) | p95 M4 (ms) |
|---|---|---|---|---|
| Sau E2 (3 lần) | 20,3 / 17,0 / 16,6 | 30,0 / 24,7 / 23,2 | 10,3 / 9,4 / 9,3 | 18,5 / 16,7 / 17,2 |
| Trước E2 (3 lần) | 17,4 / 16,6 / 17,3 | 25,7 / 24,2 / 25,3 | 9,4 / 9,2 / 9,8 | 16,5 / 16,1 / 18,4 |

Lần đầu của "sau E2" (20,3 ms) rơi vào lúc probe báo máy bận (26% CPU, matmul
86 ms); hai lần còn lại trùng với "trước E2" trong nhiễu (17,0 và 16,6 so với
17,4, 16,6 và 17,3). Nghĩa là khi máy yên, **không thấy E2 làm bộ bám chậm
hơn**; mạng nặng mỗi lần gọi chạy ở 10,8–11,3 ms (trừ lần nhiễu đó), như nhau ở hai cây.

**Kết luận và còn thiếu.**

- Kết luận cho E2: cổng χ² mới và `sigma_a = 10` không thêm việc đáng kể (mục
  2) và không làm chậm khi đo xen kẽ lúc máy yên (mục 3). Không có lý do để
  quay lại cổng cũ vì độ trễ.
- Với bầy 6 drone: khi máy yên p95 của bộ bám khoảng **24–30 ms**, dưới 50 ms;
  số 58 ms (23/11, WSL) và 72 ms (lần chạy đầy đủ nhiễu) đều đo lúc máy ồn.
  Vì vậy câu "không đạt p95 với bầy 6 drone" ở bảng E4-A gốc **không lặp lại
  được trên máy yên** và cũng chưa bị bác bỏ cho máy đích. **Cần đo lại trên
  máy yên hoặc trên Jetson, nhiều lần liên tiếp, trước khi quyết định chuyển
  sang E4-B (ONNX Runtime).**
- Số đo trên Windows và WSL không so trực tiếp được với nhau (khác hệ điều hành,
  torch 2.11 so với 2.15). Bốn lần chạy đầy đủ chưa ghi vào
  `data/results/frame_latency.json`: tệp đó vẫn là số đo 23/11 trên WSL.

### Tách file, thêm test (07/12/2026)

Hai việc dọn mã, **không đổi hành vi**; mỗi việc là một commit riêng.

| Việc | Trước → sau | Bằng chứng không đổi hành vi |
|---|---|---|
| Tách `api/server.py` (573 dòng): lớp `Engine` sang `api/engine.py` (313 dòng), bảng kịch bản sang `api/demo_scenarios.py` (80 dòng); `server.py` còn 217 dòng, chỉ lo HTTP | `server.py` vẫn giữ `ENGINE`, `TOKEN_LIMITER`, `load_models` để các test hiện có (patch theo tên trong `server`) không phải đổi | Toàn bộ pytest và 6 bài đầu-cuối đạt, không sửa test nào của máy chủ |
| Tách `experiments/figures.py` (631 dòng): kiểu vẽ, đường dẫn và ngôn ngữ sang `figure_style.py`, hình minh hoạ sang `figures_diagrams.py`, hình số liệu sang `figures_results.py`; `figures.py` còn đủ `main` và vẫn xuất lại các hàm `fig_*` | `FIG` và `L` là trạng thái module nên chuyển sang `figure_style`; `test_figures_ve_duoc_tu_ket_qua_json` đổi đích patch từ `figures` sang `figure_style` (lỗi `AttributeError` khi chưa đổi là đúng như mong đợi) | Sinh 16 ảnh PNG (8 hình × 2 ngôn ngữ) trước và sau khi tách: băm SHA-256 của từng ảnh **giống hệt** |

Test mới: `test_soak.py` (9) và `test_frame_latency.py` (5), mục 2. Để test
được `frame_latency.main` trong vài giây, hàm nhận thêm hai tham số `runs` và
`frames`; giá trị mặc định giữ đúng số đã công bố (8×220, 5×200, 5×120).
Các test này kiểm cấu trúc kết quả, không assert độ trễ tuyệt đối.

## 8. Chạy lại đêm 08→09/12/2026

Mã tại commit `325f2ce`. Máy phát triển: i7-6700HQ, Windows 11, Python 3.12.4,
numpy 2.5.5, torch 2.11.0+cpu (tệp khoá dùng 2.15.0+cpu). Máy dùng chung, có
tiến trình khác đang chạy. Kết quả ghi ra thư mục tạm (`EDGE_RESULTS_DIR`,
`EDGE_MODELS_DIR`), **không đè** `data/results/`.

| Việc | Kết quả |
|---|---|
| `pytest` | 124 thu thập: 123 đạt, 1 bỏ qua (quyền tệp POSIX) |
| Đầu-cuối (`EDGE_E2E=1`) | 6 đạt |
| `ruff check`, `ruff format --check` | sạch |
| `evaluate`, `evaluate_mtt` | RMSE, độ đúng loại, OSPA, độ phủ, đổi ID, vết giả **giống hệt** số công bố |
| `calibrate` | T và ECE giống số công bố |
| `adversarial` | có phòng vệ 100%, chỉ camera 0% (như cũ); hợp nhất cộng đều **42,3%** (công bố 10,9%) |
| `soak --minutes 10` | 25/25 quyết định ghi được, 0 lỗi, khung đứng lâu nhất 0,123 s. **Phần bộ nhớ không dùng được**, xem dưới |

**Số "hợp nhất cộng đều" đổi vì đâu.** `data/results/adversarial.json` được ghi
ngày 20/11, trước E1. Chạy lại cùng mã nhưng bỏ `calibration.json` (T = 1) cho
đúng 10,9%; có T thì 42,3%. Vậy chênh lệch là do hiệu chỉnh xác suất. Kết quả
của hệ có phòng vệ không đổi. Tệp kết quả, hình và báo cáo DOCX/PDF/slide
**chưa** sinh lại.

**Lỗi của công cụ chạy dài trên Windows (chưa sửa).** Trong venv, `python.exe`
chỉ là tiến trình khởi chạy; máy chủ thật là tiến trình con. `soak.py` đo
`psutil.Process(proc.pid)` nên đo nhầm: lần này báo 4,3 MB. Kiểm riêng: tiến
trình được đo 4,2 MB trong khi tiến trình con giữ 177 MB. Vì vậy tiêu chí
"bộ nhớ tăng dưới 5 MB/giờ" luôn đạt một cách vô nghĩa trong venv Windows. Lần
đạt 40 phút ở mục 6 chạy trên WSL, không bị ảnh hưởng. Cần sửa: cộng bộ nhớ cả
các tiến trình con, kèm một test.

**Độ trễ (`frame_latency`, hai lần liên tiếp).** Mỗi ô: p50 / p95 / p99 ms (số
khung vượt 50 ms).

| Tải | Lần 1 | Lần 2 |
|---|---|---|
| 1 mục tiêu (S1–S7) | 0,6 / 10,5 / 18,7 (26) | 0,5 / 7,4 / 8,6 (0) |
| M1 · 3 drone + 1 chim | 14,6 / 31,2 / 55,5 (12) | 11,5 / 20,3 / 23,1 (0) |
| M2 · 2 drone bay sát nhau (cách 2°) | 7,7 / 18,2 / 25,7 (2) | 7,0 / 15,9 / 19,1 (0) |
| M3 · bầy 6 drone trong mưa | 17,6 / 26,6 / 29,7 (0) | 17,2 / 25,4 / 28,3 (0) |
| M4 · 2 drone + 2 chim | 9,7 / 18,1 / 22,0 (0) | 9,8 / 17,7 / 21,4 (0) |
| 10 drone | 18,6 / 27,5 / 31,3 (0) | 19,2 / 28,5 / 33,3 (1) |

p95 dưới 50 ms ở mọi tải trong cả hai lần, trên máy phát triển. Lần 1 có vài
khung rất chậm (lớn nhất 365 ms). Đây vẫn **không** phải số của thiết bị đích,
và hai lần đo không thay được kết luận E4. `data/results/frame_latency.json`
giữ nguyên số 23/11.

**Chưa chạy lần này:** `export_onnx` (venv không có gói `onnx`), huấn luyện lại
mô hình, build Docker, `audit-deps.sh`, CI trên GitHub, Jetson, soak 7 ngày.
