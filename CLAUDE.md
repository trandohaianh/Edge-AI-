# Edge AI — hướng dẫn cho trợ lý AI

Cập nhật 07/12/2026

Edge AI (đề tài "Giám sát và bám quỹ đạo mục tiêu bay bằng AI đa cảm biến tại thiết bị biên", Dự án 2) phát hiện, nhận dạng và bám quỹ đạo drone bay thấp từ bốn loại cảm biến (radar, RF, EO/IR, LiDAR), mỗi khung phải xong trong 50 ms. Backend Python (gói `edge_ai`, FastAPI + PyTorch CPU), frontend tĩnh, **toàn bộ dữ liệu cảm biến là mô phỏng**. Giai đoạn hiện tại: cả 10 bước quy trình đã có tài liệu, phần lớn đã kiểm thử đạt trên máy phát triển (x86); chưa triển khai lên máy trạm thật, chưa đo trên Jetson, chưa có người dùng thật nghiệm thu ([docs/STATUS.md](docs/STATUS.md)). Đợt đo lại E1–E4 theo quyết định của chủ dự án: E1, E2 xong; E3 chưa tải dữ liệu; E4 đo lại 07/12 nhưng chưa kết luận (xem "Việc đang dở").

## Chính sách repo

- Repo **công khai**: <https://github.com/trandohaianh/Edge-AI-> (remote `origin`). Không đưa vào repo mật khẩu, token, khoá, dữ liệu cá nhân, nhật ký chạy.
- Push bình thường khi chủ dự án yêu cầu; **không force-push**.
- Đã có trong `.gitignore`: `.env`, `logs/`, `*.jsonl`, `data/cache/`, `data/**/*.npz`, `data/models/onnx/`, `.claude/`. Trọng số `.pt` trong `data/models/` được commit có chủ đích (tổng < 1 MB); tệp lớn hơn 1 MB dùng Git LFS.
- Nhánh: `main` và nhánh làm việc `audit/danh-gia-phat-trien` (đã đẩy lên origin). Nhánh mới đặt theo `<loại>/<mô-tả-ngắn>`.
- Lúc viết (07/12/2026) nhánh làm việc hơn `origin/main` 15 commit và kém 1 (merge PR #2, `eb5bbbb`; kiểm bằng `git rev-list --left-right --count origin/main...HEAD`). Trong đó 7 commit **chưa push** vì chủ dự án chưa bảo: CLAUDE.md (06/12) và sáu commit 07/12 (test soak/frame_latency, tách `server.py`, tách `figures.py`, sửa tài liệu, ghi E2/E4, cập nhật CLAUDE.md). Chưa thấy PR (chưa kiểm trên GitHub). `main` cục bộ cũ 24 commit: `git pull` trước khi dùng.
- **Ranh giới cứng** (PRD A-12): hệ thống chỉ giám sát và hỗ trợ quyết định. Không thêm đường nào từ hệ thống ra khí tài, không tự chọn mục tiêu tác chiến. Mọi xác nhận/bỏ qua của người trực ghi vào nhật ký chuỗi băm.
- Không có cơ sở dữ liệu, theo thiết kế ([docs/DATA.md](docs/DATA.md)). Chỉ đổi sang PostgreSQL khi chủ dự án chốt tài khoản riêng cho từng chuyên viên (L-3).
- `.pre-commit-config.yaml` có, nhưng máy này chưa cài hook vào `.git/hooks` (kiểm 06/12/2026): không có gì chặn trước commit, nên tự chạy ruff trước khi commit.

## Kiến trúc

Mọi thứ chạy trên một máy, một tiến trình (Engine giữ trạng thái trong RAM), không cloud.

```
sim/ (4 cảm biến + báo động giả)
   │  số đo mỗi khung 100 ms
   ▼
tracking/mtt.py: GNN + cổng χ² 99,9%, vết M-of-N ──► tracking/ekf.py: EKF theo từng vết
   │                                                      (mất dấu: Transformer sửa dự đoán)
   ▼
ml/: CNN micro-Doppler + CNN RF (STFT), logit chia nhiệt độ T; tối đa 2 ảnh phổ + 1 đoạn I/Q mỗi khung
   ▼
tracking/fusion.py: hợp nhất theo độ tin cậy, phát hiện mâu thuẫn (nhãn ngụy trang đánh lừa camera)
   ▼
api/engine.py: Engine 10 Hz ──► api/server.py: /api/* ──► frontend/ (thăm dò /api/state ~180 ms)
   ▼
người trực bấm Xác nhận / Bỏ qua ──► nhật ký JSONL chuỗi băm (api/audit_log.py)
                                       └─► sao lưu hằng ngày (api/audit_backup.py)
```

Thư mục và module (`backend/edge_ai/`):
- `config.py`: hằng số vật lý, ngưỡng, đường dẫn (một nguồn duy nhất). `io_utils.py`: đọc/ghi JSON luôn UTF-8.
- `sim/rf_sim.py`: I/Q gồm nhiễu nền, WiFi, Bluetooth, link điều khiển drone.
- `sim/radar_sim.py`: chữ ký micro-Doppler từ f_d = 2v/λ.
- `sim/scene.py`: quỹ đạo 3D, thời tiết, mô hình đo của 4 cảm biến.
- `sim/sensors.py`: lịch chạy cảm biến, báo động giả, bệ quay camera. `sim/scenarios.py`: dựng kịch bản nhiều mục tiêu.
- `ml/nets.py`: MicroDopplerNet, TrajTransformer, RFNet (CNN 1D, để so sánh). `ml/rf_stft.py`: tầng STFT cố định + CNN 2D.
- `ml/calibration.py`: nạp T từ `data/models/calibration.json` (thiếu tệp thì T = 1).
- `tracking/ekf.py`: EKF đa cảm biến, Jacobian giải tích, dự đoán theo lô; `SIGMA_A = 10`, cổng χ² 99,99% theo số chiều.
- `tracking/fusion.py`: hợp nhất nhận dạng (trần `PER_SENSOR_CAP` 4 nats mỗi cảm biến).
- `tracking/pipeline.py`: vòng xử lý một mục tiêu, nạp mô hình. `tracking/mtt.py`: bám nhiều mục tiêu, trần mạng nặng mỗi khung.
- `api/server.py` (217 dòng): FastAPI chỉ lo HTTP, xác thực, header bảo mật; giữ `ENGINE`, `TOKEN_LIMITER`, `load_models` (test patch theo các tên này). `api/engine.py`: lớp Engine 10 Hz và ghi quyết định. `api/demo_scenarios.py`: bảng 7 kịch bản. `api/auth.py`: chặn dò mã (khoá IP 5 phút).
- `api/audit_log.py`: nhật ký chuỗi băm SHA-256 chia theo tháng, kèm lệnh kiểm tra. `api/audit_backup.py`: sao lưu, khôi phục, dọn 12 tháng.
- `experiments/` (không chạy trên trạm): `evaluate`, `evaluate_mtt`, `adversarial`, `bench_edge`, `frame_latency` (p50/p95/p99), `calibrate`, `export_onnx`, `soak` (chạy dài), `figures` (+ `figure_style`, `figures_diagrams`, `figures_results`; `FIG` và `L` nằm ở `figure_style`).
- `training/` (offline): `train_detect`, `train_rf2`, `ablation_rf`, `train_traj_ekf` (Transformer đang dùng); `train_traj` là bản cũ trên quỹ đạo tổng hợp (cần kiểm).
- Ngoài `backend/`: `frontend/index.html` + `frontend/app.js` (không build), `data/models/` (trọng số), `data/results/` (số đo `.json` mà dashboard và báo cáo đọc), `deploy/` (Dockerfile, compose gồm app, backup, caddy), `reports/` (báo cáo 01–03), `docs/`.

Các mốc E1–E4 (chi tiết: [docs/TEST_PLAN.md](docs/TEST_PLAN.md) mục 7; mọi số đo trên dữ liệu mô phỏng):
- **E1** hiệu chỉnh xác suất: xong phương án A (`c7cfe9e`), temperature scaling. T = 0,615 (RF) và 0,690 (micro-Doppler); ECE 0,0437 → 0,0098 và 0,0345 → 0,0125; độ chính xác không đổi.
- **E2** cổng χ² của EKF (đã đủ ba việc): lần đo đầu (`004069b`, cổng 99%) làm bám một mục tiêu xấu đi nên không đổi mã. Ngày 25/11 chọn hướng chỉnh nhiễu theo NIS (`c1d0aeb`): cổng `chi2.ppf(0.9999, d)`, `sigma_a` 6 → 10 m/s². Một mục tiêu: RMSE giảm 6–14% ở 6/7 kịch bản. Nhiều mục tiêu: OSPA tăng 0,2–0,4 m ở 3/4 kịch bản, vẫn 0 đổi ID. 07/12: huấn luyện lại Transformer với `sigma_a = 10` hai lần, cả hệ thống không tốt hơn nên **giữ trọng số cũ**.
- **E3** dữ liệu thật: mới có danh sách 6 bộ ứng viên ([docs/DATASETS_CANDIDATES.md](docs/DATASETS_CANDIDATES.md), `74d3b6e`), **chưa tải**, giấy phép chưa xác nhận.
- **E4** runtime: giữ PyTorch eager, đo p50/p95/p99 trên máy phát triển (`e322d9d`). ONNX Runtime là hướng dự phòng. 07/12 đo lại trên Windows: E2 không thêm việc đáng kể, nhưng p95 tuyệt đối phụ thuộc tải máy.

## Lệnh thường dùng (Windows)

Python của máy là `E:\python.exe` (3.12.4, numpy 2.4.0 hỏng). Venv của dự án: `D:\_t\edge_ai_venv` (tạo 07/12/2026 bằng đúng các lệnh dưới, `--system-site-packages`, numpy 2.5.5, torch 2.11.0+cpu lấy từ `E:\`). Mất thì tạo lại:

```powershell
$env:TMP = "D:\_t\tmp"; $env:TEMP = "D:\_t\tmp"; $env:PYTHONUTF8 = "1"
E:\python.exe -m venv --system-site-packages D:\_t\edge_ai_venv
$py = "D:\_t\edge_ai_venv\Scripts\python.exe"
& $py -m pip install --no-cache-dir numpy==2.5.5
```

Chạy test và lint, từ gốc repo (`--basetemp` ngắn, ngoài ổ C). ruff 0.17.6 (đúng bản CI ghim) đã cài sẵn ở `D:\_t\ruff176`:

```powershell
& $py -m pytest --basetemp=D:/_t/pt/edge_ai
$env:EDGE_E2E = "1"; & $py -m pytest backend/tests/e2e --basetemp=D:/_t/pt/edge_ai_e2e
D:\_t\ruff176\bin\ruff.exe check .
D:\_t\ruff176\bin\ruff.exe format --check .
```

Chạy dashboard, rồi mở <http://localhost:8099>; các script đánh giá chạy trong `backend/`:

```powershell
& $py -m uvicorn edge_ai.api.server:app --app-dir backend --port 8099
cd backend; & $py -m edge_ai.experiments.evaluate_mtt      # cũng: calibrate, frame_latency, adversarial
cd backend; & $py -m edge_ai.experiments.soak --minutes 40 # cần psutil; export_onnx cần extra "tools"
```

- CI (`.github/workflows/ci.yml`) có 6 job: `lint` (`ruff check .`, `ruff format --check .`, ruff 0.17.6), `audit` (`bash deploy/audit-deps.sh`), `test` (`python -m pytest`), `e2e` (`EDGE_E2E=1`, playwright 1.65.2), `onnx` (`export_onnx --no-save --n 30`), `docker` (build, gọi `/api/health`). Cài bằng `requirements.lock` kèm kiểm SHA-256.
- Số test (kiểm 07/12/2026 trong venv trên, sau khi tách file): 124 thu thập được, **123 đạt, 1 bỏ qua** (quyền tệp POSIX) trong khoảng 1 phút; 6 bài đầu-cuối đạt; `ruff check` và `ruff format --check` sạch. Thêm hoặc bớt test thì cập nhật số trong README và TEST_PLAN.
- Docker: `docker compose -f deploy/docker-compose.yml --env-file .env up -d --build`; cần `EDGE_API_TOKEN` trong `.env`. Hỏi chủ dự án trước khi build hoặc triển khai (đĩa của Docker Desktop có thể nằm ổ C, cần kiểm).
- Sinh lại toàn bộ số liệu: README mục "Sinh lại toàn bộ số liệu", đúng thứ tự, huấn luyện mất khoảng 17 + 13 phút. Báo cáo DOCX/PDF/slide (`docs/build/*.js`, cần node + `docx`, `pptxgenjs`, không có `package.json`) là việc của chủ dự án.
- Thêm hoặc nâng thư viện: sửa `requirements.txt` và `pyproject.toml`, rồi `bash deploy/lock-deps.sh` (cần Docker). Không sửa tay `requirements.lock`.

## Quy tắc code

- Python ≥ 3.10. ruff lint + format (cấu hình ở `pyproject.toml`): dòng 100 ký tự, luật E, W, F, I, N, B, UP, SIM. Xuống dòng LF, UTF-8.
- Chú thích và docstring viết tiếng Việt, giải thích **vì sao**; tên trong mã viết tiếng Anh. Giữ các chú thích dạng "Bản cũ …": chúng là hồ sơ phương pháp.
- Biến toán học giữ ký hiệu `H, P, R, Q, F, S, K`. Test đặt tên `test_<điều được bảo đảm>`, tiếng Việt không dấu. Biến môi trường `EDGE_*`. Số đo ghi vào `data/results/<thí_nghiệm>.json`.
- Hằng số vật lý, ngưỡng và đường dẫn đặt ở `config.py` (đường dẫn đọc từ biến môi trường `EDGE_*`); hằng số cục bộ của một module đặt ở đầu module.
- Quy tắc phụ thuộc (có test `test_quy_tac_phu_thuoc_giua_cac_goi`): `api`, `tracking`, `sim`, `ml` không import `experiments` hay `training`; `sim` và `ml` không biết `tracking`. Bộ bám không bao giờ đọc `meta["truth_id"]`.
- Tệp mã nên dưới ~500 dòng, quá 800 dòng phải tách. Hiện lớn nhất `tracking/pipeline.py` 454 dòng; tệp test lớn nhất `test_pipeline_server.py` 549 dòng. Tách tệp thì chứng minh không đổi hành vi (toàn bộ test + đầu-cuối; với hình, so SHA-256 của PNG trước và sau).
- Mỗi lỗi đã sửa có một test nhắm đúng lỗi đó; docstring nói bản cũ sai thế nào. Test không assert độ trễ tuyệt đối.
- Dòng nhật ký chỉ được **thêm** trường, không đổi tên hay xoá, để chuỗi băm cũ vẫn hợp lệ (MAINTENANCE mục 3).
- Đổi hành vi bám hoặc hợp nhất thì chạy lại `evaluate` và `evaluate_mtt`, so với PRD mục 9, rồi cập nhật số trong docs.
- Frontend là HTML/CSS/JS thuần, không build. JS nằm ở `frontend/app.js` vì CSP không cho script nội tuyến. Thông báo lỗi cho người trực viết tiếng Việt.

## Cách làm việc

- Trao đổi và báo cáo bằng tiếng Việt dễ hiểu, ít thuật ngữ; nói rõ việc đang ở giai đoạn nào trong quy trình 10 bước: yêu cầu → kiến trúc → CSDL → UI/UX → dựng dự án → tính năng → bảo mật → kiểm thử → triển khai → bảo trì.
- Chưa rõ yêu cầu hoặc chưa được chủ dự án xác nhận thì chưa viết code. Hỏi trước khi đổi kiến trúc, xoá/ghi đè dữ liệu, đổi CSDL có rủi ro, dùng dịch vụ trả phí hoặc triển khai production.
- TDD: viết test trước, chạy thấy FAIL, rồi mới sửa code tới khi PASS. Xong chạy typecheck + lint. Việc giao diện: chạy app thật, chụp màn hình và tự kiểm (bố cục, chữ, trạng thái lỗi/rỗng).
- Báo cáo tách rõ: đã viết / đã chạy / test đạt / đã triển khai / chủ dự án đã nghiệm thu.
- Chỉ commit khi được yêu cầu; commit message tiếng Việt, ngắn, nói thay đổi gì. Không force-push. Không in token, mật khẩu, khoá ra màn hình hay vào file.
- Máy phát triển Windows: không ghi thêm gì vào ổ C. Phần mềm/model cài ở E:\ (Ollama: E:\Ollama), tệp tạm và script thử để ở D:\_t (đặt TMP/TEMP=D:\_t\tmp). Tránh gọi npm/npx trực tiếp (ghi log vào ổ C): gọi `node node_modules/...`, hoặc đặt npm_config_cache và npm_config_logs_dir về D:\_t.

## Bẫy đã biết

- **numpy 2.4.0 rò bộ nhớ** (khoảng 550 MB/giờ ở `np.eye`, L-7). `E:\python.exe` đang cài đúng bản này (kiểm 06/12/2026), nên `test_numpy_khong_ro_bo_nho_o_ma_tran_don_vi` (`backend/tests/test_core.py:297`) **FAIL có chủ đích** với nó. Không xoá hay nới test: dùng venv `D:\_t\edge_ai_venv` (numpy 2.5.5, đúng bản trong `requirements.lock`). Từ 07/12 `requirements.txt` và `pyproject.toml` cùng chặn `numpy!=2.4.0`; nâng numpy của `E:\` vẫn là việc của chủ máy (MAINTENANCE P1).
- Python `E:\` còn lệch lock ở chỗ khác: torch 2.11.0+cpu (lock: 2.15.0+cpu); không có ruff, pre-commit, onnx. Số độ trễ chính thức đo trong container hoặc WSL, không đo ở đây.
- Test quyền tệp `600` bị bỏ qua trên Windows (`backend/tests/test_audit_backup.py:152`) và hỏng trên ổ D: khi chạy qua WSL (ổ đó bỏ qua chmod). CI trên Linux đạt cả hai.
- Bài đầu-cuối chỉ chạy khi `EDGE_E2E=1`, nếu không `conftest.py` bỏ qua cả thư mục. Playwright mặc định tải trình duyệt vào ổ C: đặt `PLAYWRIGHT_BROWSERS_PATH` nếu cài mới (cần kiểm).
- Số đo độ trễ dao động rất mạnh theo tải máy: cùng mã, bầy 6 drone có p95 từ 23 đến 72 ms qua 4 lần chạy trên Windows (07/12), và vài khung tới 700–900 ms do hệ điều hành. Bảng E4-A gốc đo trên WSL2 **trước** E2. Đừng kết luận "vượt 50 ms" từ một lần đo; muốn so hai bản mã thì chạy xen kẽ nhiều cặp lúc máy yên, và đếm khối lượng việc (số lần EKF cập nhật, số lần chạy mạng) vì số đếm không phụ thuộc tải.
- `training/train_traj_ekf.py` **ghi đè** `data/models/traj_model.pt` và `data/results/traj_metrics.json`, và không đặt hạt giống cho torch (hai lần chạy ra hai bộ trọng số khác nhau). Muốn thử thì đặt `EDGE_MODELS_DIR` và `EDGE_RESULTS_DIR` trỏ ra thư mục tạm.
- Số liệu mô phỏng, không viết "đã kiểm chứng trên dữ liệu thật". DOCX/PDF/slide trong `docs/` chưa sinh lại theo số mới (C-6).
- Nhật ký kiểm toán: không xoá hay sửa tay. Khôi phục phải DỪNG `app` trước, nếu không chuỗi băm đứt. Sao lưu báo "nhật ký KHÔNG hợp lệ" thì giữ nguyên làm bằng chứng. Trên Git Bash đặt `MSYS_NO_PATHCONV=1` khi gõ đường dẫn kiểu `/var/lib/...`.
- **Tài liệu đã sửa cho khớp mã ngày 07/12/2026** (`d0a6266`, `d652736`): số test, CI 6 job, cây thư mục, tách `engine.py` và `figures_*.py`, E1–E4, PR #2. Các câu "CI đạt cả 4 / cả 5 job" trong TEST_PLAN, DEPLOY, STATUS là kết quả lịch sử ngày 22/11 của các bản workflow cũ, không phải lỗi. Kết quả CI của commit sau 22/11 **chưa kiểm** (máy này không có `gh`). Khi đổi mã, đối chiếu lại các tài liệu đó.

## Việc đang dở / bước tiếp theo

- Chờ chủ dự án ([docs/STATUS.md](docs/STATUS.md) mục 3): C-1 hạn nộp/bảo vệ (Q-1, còn mở); C-2 đo trên Jetson Orin (A-13); C-3 triển khai lên máy trạm thật; C-4 chạy liên tục 7 ngày (`soak --minutes 10080`); C-5 nghiệm thu với chuyên viên trực; C-6 sinh lại DOCX/PDF/slide; C-7 có làm tài khoản riêng (L-3) không; C-8 phím tắt, âm báo.
- E2: Transformer quỹ đạo đang dùng vẫn là bản huấn luyện với `sigma_a = 6`; số 19,8% trong `data/results/traj_metrics.json` là của bản đó. Huấn luyện lại với `sigma_a = 10` hai lần (07/12) không tốt hơn ở cả hệ thống (S7 dự đoán 16,9 → 19,4 và 18,1 m), nên không thay. Hai lần là ít: nếu làm tiếp, đặt `torch.manual_seed` và chạy nhiều hạt giống (TEST_PLAN mục 7).
- E4: đã đo lại sau E2 (07/12): E2 không thêm việc đáng kể (nhiều nhất +1,9% số lần chạy mạng ở bầy 6 drone) và so xen kẽ lúc máy yên không thấy chậm hơn, p95 bộ bám khoảng 24–30 ms. Nhưng bốn lần chạy đầy đủ cho p95 từ 23 đến 72 ms, nên **chưa kết luận** có vượt 50 ms hay không. Việc tiếp: chạy `frame_latency.py` nhiều lần lúc máy yên, hoặc trên Jetson; chỉ khi vẫn vượt mới làm E4-B (ONNX Runtime; nhớ chia logit cho T sau mạng). `data/results/frame_latency.json` vẫn là số 23/11 trên WSL.
- E3: chờ chủ dự án duyệt giấy phép và dung lượng trước khi tải (đề xuất DroneRF trước). Không commit dữ liệu thô vào git.
- Nhánh: 15 commit chưa vào `main`, 7 trong đó chưa push, chưa thấy PR (cần kiểm trên GitHub). Chỉ push hoặc mở PR khi chủ dự án bảo; `origin/main` có merge PR #2 mà nhánh chưa có, nên gộp `main` vào nhánh, không rebase rồi force-push.
- Còn mở theo MAINTENANCE: nâng numpy của `E:\python.exe` lên 2.5.5 (chủ máy làm; đã có venv thay thế), P3 tài khoản riêng, JPDA/MHT cho quỹ đạo cắt nhau, dữ liệu thật, phím tắt.

## Tài liệu nên đọc

Theo thứ tự:
- [docs/STATUS.md](docs/STATUS.md): tình trạng 10 bước, E1–E4, việc chờ chủ dự án (cập nhật 07/12/2026).
- [docs/TEST_PLAN.md](docs/TEST_PLAN.md): số test, lỗi đã sửa, soak, ONNX, đo E1–E4 ở mục 7. Cập nhật mới nhất của dự án.
- [README.md](README.md): chạy nhanh, cấu hình, API, sao lưu, sinh lại số liệu.
- [docs/CONVENTIONS.md](docs/CONVENTIONS.md): quy ước đầy đủ; [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): lý do chọn công nghệ.
- [docs/PRD.md](docs/PRD.md): yêu cầu, tiêu chí A-1..A-17, câu hỏi Q-1..Q-7. [docs/DATA.md](docs/DATA.md): định dạng nhật ký, sao lưu.
- [docs/SECURITY.md](docs/SECURITY.md): S-1..S-21, rủi ro còn lại R-1..R-11. [docs/UI.md](docs/UI.md): màn hình và trạng thái lỗi.
- [docs/DEPLOY.md](docs/DEPLOY.md), [docs/MAINTENANCE.md](docs/MAINTENANCE.md): vận hành, rollback, danh sách cải tiến P1–P3.
- [docs/DATASETS_CANDIDATES.md](docs/DATASETS_CANDIDATES.md), `reports/01–03`: dữ liệu thật ứng viên; báo cáo rà soát và phát triển.
