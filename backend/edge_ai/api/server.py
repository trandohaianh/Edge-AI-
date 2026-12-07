"""Dashboard cho chuyên viên trực ca: phần HTTP (đường dẫn, xác thực, header).

Vòng xử lý và nhật ký quyết định nằm ở ``engine.py``; bảng kịch bản ở
``demo_scenarios.py``.

Hệ thống chỉ GIÁM SÁT: nó phát hiện, nhận dạng, bám quỹ đạo, đưa ra điểm
tin cậy kèm bằng chứng từ từng cảm biến, rồi chờ người quyết định. Không có
bất kỳ chức năng chọn mục tiêu tác chiến hay điều khiển khí tài nào, và cũng
không có chỗ nào trong mã nguồn để cắm thêm vào.

Mọi thao tác xác nhận / bỏ qua của chuyên viên đều được ghi vào nhật ký
kèm thời điểm và ảnh chụp bằng chứng tại thời điểm đó — trong RAM để hiện
lên màn hình, và nối thêm vào tệp JSONL trên đĩa để không mất khi khởi động
lại.

Cấu hình qua biến môi trường (không có giá trị bí mật nào nằm trong mã):

  EDGE_API_TOKEN        nếu đặt: mọi lệnh POST phải gửi header X-API-Token;
                        nếu không đặt: lệnh POST chỉ nhận từ chính máy chủ
  EDGE_AUDIT_LOG        tệp nhật ký quyết định (mặc định logs/audit.jsonl)
  EDGE_ALLOW_UNTRAINED  =1 cho phép chạy khi thiếu trọng số (chỉ để thử luồng)
"""

from __future__ import annotations

import hmac
import json
import logging
import os
import time
from contextlib import asynccontextmanager
from typing import Literal
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from edge_ai.api.auth import FailureLimiter
from edge_ai.api.demo_scenarios import SCENARIOS
from edge_ai.api.engine import Engine
from edge_ai.config import RESULTS_DIR, STATIC_DIR
from edge_ai.tracking.pipeline import load_models

log = logging.getLogger("edge.server")


ENGINE: Engine | None = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global ENGINE
    allow = os.environ.get("EDGE_ALLOW_UNTRAINED") == "1"
    ENGINE = Engine(models=load_models(allow_untrained=allow))
    try:
        yield
    finally:
        ENGINE.stop()
        ENGINE = None


app = FastAPI(title="Edge AI Surveillance", lifespan=lifespan)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    resp.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "connect-src 'self'; frame-ancestors 'none'",
    )
    if request.url.path.startswith("/api/"):
        resp.headers.setdefault("Cache-Control", "no-store")
    elif request.url.path == "/" or request.url.path.startswith("/static/"):
        # Trang dashboard và app.js phải luôn hỏi lại máy chủ: nếu không, sau khi cập
        # nhật, trình duyệt có thể dùng bản giao diện cũ đã lưu đệm (lỗi tìm
        # thấy khi kiểm thử đầu-cuối, bước 8).
        resp.headers.setdefault("Cache-Control", "no-cache")
    return resp


def engine() -> Engine:
    if ENGINE is None:
        raise HTTPException(503, "hệ thống đang khởi động")
    return ENGINE


LOOPBACK = {"127.0.0.1", "::1", "localhost"}
TOKEN_LIMITER = FailureLimiter()


def require_token(request: Request, x_api_token: str | None = Header(default=None)):
    """Bảo vệ các lệnh làm thay đổi trạng thái.

    * Có EDGE_API_TOKEN: mọi lệnh POST phải gửi đúng mã.
    * Không có: chỉ chấp nhận lệnh từ chính máy đó (loopback). Demo trên
      laptop vẫn bấm được ngay, nhưng đem lên trạm mà quên đặt mã thì máy
      khác trong mạng KHÔNG thể ghi quyết định hay đổi kịch bản.
    """
    # Chống CSRF: trình duyệt luôn gửi Origin với POST từ trang web. Trang
    # khác (vd. một trang lạ mở trên chính máy trạm) gửi lệnh tới dashboard
    # thì Origin khác Host: từ chối. Công cụ dòng lệnh không gửi Origin.
    origin = request.headers.get("origin")
    if origin and urlsplit(origin).netloc != request.headers.get("host", ""):
        raise HTTPException(403, "lệnh đến từ trang web khác, bị từ chối")
    want = os.environ.get("EDGE_API_TOKEN")
    host = request.client.host if request.client else ""
    if not want:
        if host not in LOOPBACK:
            raise HTTPException(403, "điều khiển từ máy khác cần đặt EDGE_API_TOKEN trên máy chủ")
        return
    # Chống dò mã: bị khoá thì từ chối cả mã đúng (auth.py).
    wait = TOKEN_LIMITER.retry_after(host)
    if wait:
        raise HTTPException(
            429,
            f"sai mã quá nhiều lần, thử lại sau {wait} giây",
            headers={"Retry-After": str(wait)},
        )
    if not x_api_token or not hmac.compare_digest(x_api_token.encode(), want.encode()):
        # Không gửi mã (lần đầu mở trang) không tính là sai; gửi mã sai mới tính.
        if x_api_token and TOKEN_LIMITER.failure(host):
            log.warning("khoá %s vì sai mã truy cập nhiều lần", host)
        raise HTTPException(401, "thiếu hoặc sai mã truy cập (X-API-Token)")
    TOKEN_LIMITER.success(host)


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    """Cho bộ giám sát tiến trình (systemd, Docker healthcheck) biết hệ còn sống."""
    e = ENGINE
    if e is None:
        return JSONResponse({"ok": False, "reason": "đang khởi động"}, status_code=503)
    age = time.time() - e.last_step if e.last_step else None
    alive = age is not None and age < 2.0
    # Nhật ký kiểm toán hỏng: vòng giám sát vẫn chạy, nhưng quyết định của người trực
    # không ghi được. Trả 503 để Docker/systemd đánh dấu "unhealthy" và kỹ thuật viên
    # được báo, thay vì im lặng 200.
    audit_ok = e.audit_error is None
    body = {
        "ok": alive and e.trained and audit_ok,
        "loop_alive": alive,
        "seconds_since_last_frame": None if age is None else round(age, 3),
        "models_trained": e.trained,
        "scenario": e.name,
        "auth_required": bool(os.environ.get("EDGE_API_TOKEN")),
        "audit_chain_head": e._last_hash[:16],
        "audit_ok": audit_ok,
        "uptime_s": round(time.time() - e.started_at, 1),
    }
    if not audit_ok:
        body["reason"] = "nhật ký kiểm toán hỏng: không ghi được quyết định (xem log dịch vụ)"
    return JSONResponse(body, status_code=200 if alive and audit_ok else 503)


@app.get("/api/state")
def state(e: Engine = Depends(engine)):
    return JSONResponse(e.state())


class Act(BaseModel):
    action: Literal["xac_nhan", "bo_qua"]
    tid: int | None = Field(default=None, ge=0, le=10_000_000)
    # Tên ca trực ghi vào nhật ký: giới hạn độ dài và ký tự để không ai nhét
    # được ký tự xuống dòng hay chuỗi dài vô hạn vào tệp nhật ký.
    operator: str = Field(default="truc-ca-1", min_length=1, max_length=32, pattern=r"^[\w.\-]+$")


@app.post("/api/act", dependencies=[Depends(require_token)])
def act(a: Act, e: Engine = Depends(engine)):
    n, persisted = e.act(a.action, a.operator, a.tid)
    return {"ok": True, "audit_entries": n, "persisted": persisted}


@app.post("/api/scenario/{name}", dependencies=[Depends(require_token)])
def scenario(name: str, e: Engine = Depends(engine)):
    if name not in SCENARIOS:
        return JSONResponse({"error": "không có kịch bản này"}, status_code=404)
    with e.lock:
        e.reset(name)
    return {"ok": True, "scenario": name}


@app.get("/api/metrics")
def metrics():
    # Phải ghi rõ encoding: các tệp JSON có tiếng Việt, còn open() mặc định
    # trên Windows là cp1252 — bản cũ trả lỗi 500 ở đây khi chạy trên Windows.
    out = {}
    for f in (
        "rf_metrics.json",
        "md_metrics.json",
        "traj_metrics.json",
        "scenario_results.json",
        "adversarial.json",
    ):
        p = RESULTS_DIR / f
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            if f == "scenario_results.json":
                d.pop("scenarios", None)
            out[f.replace(".json", "")] = d
    return out


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
