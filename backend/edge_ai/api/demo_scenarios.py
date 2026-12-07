"""Các kịch bản của dashboard: tên, nhãn tiếng Việt, thời tiết và mục tiêu.

Tách khỏi ``server.py`` để máy chủ và ``engine.py`` cùng đọc một bảng, và để
thêm kịch bản chỉ sửa một chỗ. Kịch bản nhiều mục tiêu dựng bằng
``sim/scenarios.py`` (dùng chung với bộ đánh giá).
"""

from __future__ import annotations

from edge_ai.sim.scenarios import fan_targets
from edge_ai.sim.scene import Weather

# "start_m" ép mục tiêu bắt đầu ở cự ly nào. Cần cho các kịch bản liên quan
# tới camera: EO/IR chỉ nhận dạng được trong khoảng 1,2 km khi trời quang, nên
# nếu để mục tiêu sinh ngẫu nhiên ở 2,6 km thì camera không bao giờ vào cuộc
# và kịch bản "đánh lừa camera" chẳng chứng minh được gì.
SCENARIOS = {
    "clear": dict(
        label="Trời quang · drone đa cánh quạt",
        kind="multirotor",
        w=Weather(),
        patch=False,
        drop=None,
        pattern="approach",
        start_m=900,
    ),
    "fog_night": dict(
        label="Đêm + sương mù dày",
        kind="multirotor",
        w=Weather(fog=0.85, night=True),
        patch=False,
        drop=None,
        pattern="approach",
        start_m=900,
    ),
    "jamming": dict(
        label="Bị nhiễu dải RF",
        kind="multirotor",
        w=Weather(jamming=0.9),
        patch=False,
        drop=None,
        pattern="approach",
        start_m=900,
    ),
    "bird": dict(
        label="Chim — phải loại, không báo động",
        kind="bird",
        w=Weather(),
        patch=False,
        drop=None,
        pattern="approach",
        start_m=800,
    ),
    "patch": dict(
        label="Dán nhãn ngụy trang đánh lừa camera",
        kind="multirotor",
        w=Weather(),
        patch=True,
        drop=None,
        pattern="approach",
        start_m=900,
    ),
    "dropout": dict(
        label="Mất dấu 4 giây giữa chừng",
        kind="multirotor",
        w=Weather(),
        patch=False,
        drop=(110, 150),
        pattern="approach",
        start_m=1000,
    ),
    # Nhiều mục tiêu: bộ bám không được biết trước có bao nhiêu mục tiêu,
    # radar trả về số đo trộn lẫn cùng báo động giả (mtt.py).
    "swarm": dict(
        label="Nhiều mục tiêu · 3 drone + 1 chim + báo động giả",
        targets=fan_targets(["multirotor", "fixed_wing", "multirotor", "bird"], spread=60.0),
        w=Weather(),
        clutter=1.5,
    ),
}
