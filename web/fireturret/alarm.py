"""Bo bao chay: chi bao khi camera THAY LUA LIEN TUC >= 5 s, va moi su co CHI BAO MOT LAN.

Logic thuan (khong mang, khong dong ho he thong) -> kiem thu duoc bang dong ho gia.

  IDLE --thay lua--> PENDING --thay du confirm_s (khong ho qua gap_s, ti le >= min_ratio)--> ALERTED
    ^                   | ho > gap_s (lua thoang qua, phan chieu...)                            |
    +-------------------+                                                                       |
    +------------------------- khong thay lua lien tuc clear_s ---------------------------------+

Chong gui trung o tang nay:
  * Dang ALERTED thi lua chap chon, mat roi hien lai bao nhieu lan cung KHONG bao lai
    (cung mot su co) - chi khi het lua du clear_s moi dong su co.
  * Moi su co phat dung 1 hanh dong "fire" va 1 hanh dong "clear".
Tang mang (cloud.py) chong trung them khi khoi dong lai / mat mang / nhieu tab.
"""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

IDLE, PENDING, ALERTED = "IDLE", "PENDING", "ALERTED"


@dataclass
class AlarmCfg:
    confirm_s: float = 5.0     # phai thay lua lien tuc chung nay moi bao
    gap_s: float = 1.0         # mat lua ngan hon muc nay (khoi che, camera quay) van tinh la lien tuc
    min_ratio: float = 0.7     # ti le thoi gian thay lua trong cua so xac nhan
    clear_s: float = 30.0      # khong thay lua chung nay -> dong su co (lan sau moi bao tiep)
    adopt_s: float = 300.0     # Pi khoi dong lai ma su co cu chua dong va moi thay lua < 5 phut truoc
                               # -> van la dam chay cu, KHONG bao lai (khoi dong + nap model mat 40-60 s)


@dataclass
class Action:
    kind: str                  # "fire" | "clear"
    incident: str
    info: dict = field(default_factory=dict)


def new_incident_id(wall: Optional[float] = None) -> str:
    t = time.localtime(time.time() if wall is None else wall)
    return time.strftime("%Y%m%d-%H%M%S", t) + "-" + secrets.token_hex(2)


class FireAlarm:
    def __init__(self, cfg: AlarmCfg, id_factory: Callable[[], str] = new_incident_id) -> None:
        self.cfg = cfg
        self.new_id = id_factory
        self.state = IDLE
        self.incident: Optional[str] = None
        self.t_first: Optional[float] = None   # lan dau thay (PENDING) / luc bao (ALERTED)
        self.t_seen: Optional[float] = None    # lan cuoi thay lua
        self.t_prev: Optional[float] = None
        self.seen_s = 0.0
        self.total_s = 0.0

    # ------------------------------------------------------------------
    def update(self, now: float, seen: bool) -> list[Action]:
        """Goi moi khung (hoac dinh ky). Tra ve cac hanh dong can lam (thuong la rong)."""
        dt = 0.0 if self.t_prev is None else max(0.0, min(0.5, now - self.t_prev))
        self.t_prev = now
        out: list[Action] = []
        c = self.cfg

        if self.state == IDLE:
            if seen:
                self.state, self.t_first, self.t_seen = PENDING, now, now
                self.seen_s = self.total_s = 0.0
        elif self.state == PENDING:
            self.total_s += dt
            if seen:
                self.seen_s += dt
                self.t_seen = now
            if now - self.t_seen > c.gap_s:          # dut qua lau -> bo, bat dau lai tu dau
                self._reset()
            elif now - self.t_first >= c.confirm_s and self.seen_s >= c.min_ratio * self.total_s:
                self.state = ALERTED
                self.incident = self.new_id()
                out.append(Action("fire", self.incident, {
                    "seen_s": round(now - self.t_first, 1),
                    "ratio": round(self.seen_s / max(1e-6, self.total_s), 2)}))
                self.t_first = now
        elif self.state == ALERTED:
            if seen:
                self.t_seen = now
            elif now - self.t_seen >= c.clear_s:
                out.append(Action("clear", self.incident, {
                    "duration_s": round(self.t_seen - self.t_first + c.confirm_s, 1)}))
                self._reset()
        return out

    def adopt(self, incident: str) -> None:
        """Tang mang phat hien su co cu van mo (vd vua khoi dong lai) -> dung chung ma do."""
        self.incident = incident

    def seconds_seen(self, now: float) -> float:
        """Cho giao dien: da thay lua lien tuc bao lau (dem nguoc toi luc bao)."""
        if self.state == PENDING:
            return now - self.t_first
        if self.state == ALERTED:
            return self.cfg.confirm_s
        return 0.0

    def _reset(self) -> None:
        self.state, self.incident = IDLE, None
        self.t_first = self.t_seen = None
        self.seen_s = self.total_s = 0.0
