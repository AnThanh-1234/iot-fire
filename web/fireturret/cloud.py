"""Cau noi Pi <-> Firebase (Realtime Database + Cloud Messaging). Goi mien phi (Spark) la du.

Cay du lieu (moi thiet bi mot nhanh, DEV = devices/<device_id>):

  DEV/status            Pi ghi moi giay: trang thai, bom, muc nuoc, dem nguoc bao chay...
  DEV/live              Pi ghi anh JPEG (base64) ~2 khung/s, CHI KHI co nguoi dang xem
  DEV/control/viewers   web dang ky "dang xem" (tu xoa khi dong tab: onDisconnect)
  DEV/control/commands  web day lenh; Pi thuc thi roi XOA
  DEV/control/settings  web dat do manh bom (pump_level 0..100)
  DEV/alertLock         KHOA chong gui trung: su co dang mo (id, lastSeen)
  DEV/alerts/<id>       lich su su co + anh luc phat hien + trang thai gui thong bao
  fcmTokens/<uid>/<h>   token thong bao cua tung trinh duyet (web tu ghi)

Chong gui trung (4 lop):
  1. alarm.FireAlarm: lua phai lien tuc >= 5 s; trong 1 su co chi phat 1 lan "fire".
  2. alertLock (transaction): khoi dong lai giua dam chay -> nhan lai su co cu, khong bao moi.
  3. alerts/<id>/push (transaction "claim"): chi mot lan gui thanh cong cho moi su co,
     mat mang thi thu lai voi CUNG ma su co.
  4. Thong bao web co tag = ma su co -> trinh duyet thay the, khong chong len nhau;
     token luu theo bam cua token -> mot trinh duyet chi nhan 1 ban.
"""

from __future__ import annotations

import base64
import hashlib
import logging
import os
import queue
import secrets
import threading
import time
from typing import Any, Callable, Optional

from .alarm import ALERTED, Action, FireAlarm

log = logging.getLogger(__name__)

SV_TS = {".sv": "timestamp"}       # gio may chu Firebase
REMOTE_CMDS = {"arm", "disarm", "estop", "reset", "manual", "jog", "goto", "spray_hold", "spray_stop"}


def _now_ms() -> int:
    return int(time.time() * 1000)


# ======================================================================
# Backend: Firebase that + ban gia trong bo nho (kiem thu)
# ======================================================================
class FakeBackend:
    """RTDB gia: cay dict, duong dan 'a/b/c'. Du de kiem thu logic, ke ca listen."""

    def __init__(self) -> None:
        self.root: dict = {}
        self._lock = threading.RLock()
        self._listeners: list[tuple[str, Callable]] = []
        self.offline = False   # True -> moi thao tac nem loi (gia lap mat mang)

    @staticmethod
    def _parts(path: str) -> list[str]:
        return [p for p in path.strip("/").split("/") if p]

    def _check(self) -> None:
        if self.offline:
            raise ConnectionError("mat mang (gia lap)")

    @staticmethod
    def _resolve(v):
        if isinstance(v, dict):
            if v == SV_TS:
                return _now_ms()
            return {k: FakeBackend._resolve(x) for k, x in v.items() if x is not None}
        return v

    def get(self, path: str):
        self._check()
        with self._lock:
            cur = self.root
            for p in self._parts(path):
                if not isinstance(cur, dict) or p not in cur:
                    return None
                cur = cur[p]
            import copy

            return copy.deepcopy(cur)

    def set(self, path: str, value) -> None:
        self._check()
        with self._lock:
            parts = self._parts(path)
            cur = self.root
            for p in parts[:-1]:
                cur = cur.setdefault(p, {})
            if value is None:
                cur.pop(parts[-1], None)
            else:
                cur[parts[-1]] = self._resolve(value)
        self._notify(path)

    def update(self, path: str, values: dict) -> None:
        for k, v in values.items():
            self.set(f"{path}/{k}", v)

    def delete(self, path: str) -> None:
        self.set(path, None)

    def transaction(self, path: str, fn):
        self._check()
        with self._lock:
            new = fn(self.get(path))
            self.set(path, new)
            return self.get(path)

    def listen(self, path: str, cb: Callable[[Any], None]):
        self._listeners.append((path.strip("/"), cb))
        cb(self.get(path))
        return lambda: self._listeners.remove((path.strip("/"), cb))

    def _notify(self, changed: str) -> None:
        changed = changed.strip("/")
        for path, cb in list(self._listeners):
            if changed.startswith(path) or path.startswith(changed):
                cb(self.get(path))


class FirebaseBackend:
    """firebase-admin. Dat bien moi truong FIREBASE_DATABASE_EMULATOR_HOST=127.0.0.1:9000 de chay voi emulator."""

    def __init__(self, credentials: str, database_url: str, project_id: str = "") -> None:
        import firebase_admin
        from firebase_admin import credentials as fcred
        from firebase_admin import db

        self._db = db
        opts = {"databaseURL": database_url}
        if project_id:
            opts["projectId"] = project_id
        if os.environ.get("FIREBASE_DATABASE_EMULATOR_HOST"):
            cred = None  # emulator khong can khoa
        else:
            cred = fcred.Certificate(credentials)
        self.app = firebase_admin.initialize_app(cred, opts, name=f"fireturret-{secrets.token_hex(3)}")

    def _ref(self, path: str):
        return self._db.reference("/" + path.strip("/"), app=self.app)

    def get(self, path):
        return self._ref(path).get()

    def set(self, path, value):
        self._ref(path).set(value)

    def update(self, path, values):
        self._ref(path).update(values)

    def delete(self, path):
        self._ref(path).delete()

    def transaction(self, path, fn):
        return self._ref(path).transaction(fn)

    def listen(self, path: str, cb):
        """Giu ban sao cuc bo cua nhanh `path`, goi cb(toan_bo_nhanh) moi khi doi."""
        mirror: dict = {"v": None}

        def apply(ev):
            p = [x for x in ev.path.strip("/").split("/") if x]
            if ev.event_type == "put":
                if not p:
                    mirror["v"] = ev.data
                else:
                    cur = mirror["v"] if isinstance(mirror["v"], dict) else {}
                    mirror["v"] = cur
                    for k in p[:-1]:
                        cur = cur.setdefault(k, {})
                    if ev.data is None:
                        cur.pop(p[-1], None)
                    else:
                        cur[p[-1]] = ev.data
            elif ev.event_type == "patch":
                cur = mirror["v"] if isinstance(mirror["v"], dict) else {}
                mirror["v"] = cur
                for k in p:
                    cur = cur.setdefault(k, {})
                for k, v in (ev.data or {}).items():
                    if v is None:
                        cur.pop(k, None)
                    else:
                        cur[k] = v
            try:
                cb(mirror["v"])
            except Exception:  # noqa: BLE001
                log.exception("Loi xu ly su kien Firebase")

        reg = self._ref(path).listen(apply)
        return reg.close


# ======================================================================
# Gui thong bao
# ======================================================================
class FcmNotifier:
    def __init__(self, backend: FirebaseBackend) -> None:
        from firebase_admin import messaging

        self.m = messaging
        self.app = backend.app

    def send(self, tokens: list[str], title: str, body: str, tag: str, link: str, data: dict):
        m = self.m
        msg = m.MulticastMessage(
            tokens=tokens,
            data={k: str(v) for k, v in data.items()},
            webpush=m.WebpushConfig(
                headers={"Urgency": "high", "TTL": "3600"},
                notification=m.WebpushNotification(
                    title=title, body=body, tag=tag, renotify=False,
                    require_interaction=data.get("kind") == "fire",
                    icon="/icon.svg", badge="/icon.svg"),
                fcm_options=m.WebpushFCMOptions(link=link) if link.startswith("https://") else None),
            android=m.AndroidConfig(priority="high", collapse_key=tag))
        resp = m.send_each_for_multicast(msg, app=self.app)
        bad = []
        for tok, r in zip(tokens, resp.responses):
            if not r.success and isinstance(r.exception, (m.UnregisteredError, m.SenderIdMismatchError)):
                bad.append(tok)
        return resp.success_count, resp.failure_count, bad


class LogNotifier:
    """Khong gui that (emulator / kiem thu): chi ghi lai."""

    def __init__(self) -> None:
        self.sent: list[dict] = []

    def send(self, tokens, title, body, tag, link, data):
        self.sent.append({"tokens": list(tokens), "title": title, "body": body, "tag": tag, "data": dict(data)})
        log.warning("THONG BAO (gia) -> %d may: %s | %s", len(tokens), title, body)
        return len(tokens), 0, []


# ======================================================================
class CloudBridge:
    def __init__(self, cfg, app, backend=None, notifier=None, alarm: Optional[FireAlarm] = None) -> None:
        self.cfg = cfg                  # CloudCfg
        self.app = app                  # fireturret.app.App (can: ctrl, encode_jpeg, state)
        self.dev = f"devices/{cfg.device_id}"
        if backend is None:
            backend = FirebaseBackend(cfg.credentials, cfg.database_url, cfg.project_id)
        self.db = backend
        if notifier is None:
            emu = bool(os.environ.get("FIREBASE_DATABASE_EMULATOR_HOST"))
            notifier = FcmNotifier(backend) if cfg.fcm and not emu and isinstance(backend, FirebaseBackend) else LogNotifier()
        self.notifier = notifier
        self.alarm = alarm or FireAlarm(cfg.alarm)

        self._actions: "queue.Queue[Action]" = queue.Queue()
        self._retry: list[tuple[float, Action, int]] = []   # (thu lai luc, hanh dong, so lan)
        self._to_delete: "queue.Queue[str]" = queue.Queue()
        self._seen_cmds: set[str] = set()
        self._viewers: dict = {}
        self._viewer_seen: dict = {}    # id -> (ts web ghi, luc Pi NHAN theo dong ho may nay)
        self._level: Optional[int] = None
        self._alarm_lock = threading.Lock()
        self._seen_now = False
        self.stop = threading.Event()
        self.online = False
        self._last_status = self._last_frame = self._last_hb = 0.0
        self._last_jpg: Optional[bytes] = None
        self._unlisten = None
        self._threads: list[threading.Thread] = []

    # ------------------------------------------------------------------
    # goi tu vong lap chinh (moi tick) - KHONG cham mang
    def observe(self, now: float, seen: bool) -> None:
        with self._alarm_lock:
            self._seen_now = seen
            for a in self.alarm.update(now, seen):
                self.app.events.add("alarm_" + a.kind, incident=a.incident, **a.info)
                hook = getattr(self.app, "on_alarm", None)
                if hook:
                    hook(a)                          # vd fire_tracker: bat/tat coi tai cho
                if a.kind == "fire" and self.app.on_alarm_snapshot:
                    a.info["image"] = self.app.on_alarm_snapshot()
                self._actions.put(a)

    # ------------------------------------------------------------------
    def start(self) -> "CloudBridge":
        try:
            # lenh cu nam san tu luc Pi tat -> bo het, tranh "phat lai" lenh phun cu
            self.db.delete(f"{self.dev}/control/commands")
            self.db.update(f"{self.dev}/info", {"bootAt": SV_TS, "sim": bool(getattr(self.app, "sim", False))})
            self.online = True
        except Exception as e:  # noqa: BLE001
            log.error("Firebase chua ket noi duoc (%s) - van chay, se thu lai", e)
        t = threading.Thread(target=self._worker, name="cloud", daemon=True)
        t.start()
        self._threads.append(t)
        self._listen()
        return self

    def _listen(self) -> None:
        try:
            self._unlisten = self.db.listen(f"{self.dev}/control", self.on_control)
        except Exception as e:  # noqa: BLE001
            log.error("Khong nghe duoc control (%s) - thu lai sau 5 s", e)
            threading.Timer(5.0, self._listen).start()

    def close(self) -> None:
        self.stop.set()
        if self._unlisten:
            try:
                self._unlisten()
            except Exception:  # noqa: BLE001
                pass

    # ------------------------------------------------------------------
    # lenh tu web
    def on_control(self, data) -> None:
        data = data or {}
        self._viewers = data.get("viewers") or {}
        # Ghi lai LUC PI NHAN moi lan web lam moi "dang xem" (30 s/lan). Khong so ts cua web
        # (gio may chu) voi dong ho Pi: Pi khong co pin giu gio, mang chan NTP -> lech vai phut
        # -> truoc day Pi tuong 0 nguoi xem va KHONG gui anh.
        mono = time.monotonic()
        seen = {}
        for vid, v in self._viewers.items():
            ts = v.get("ts") if isinstance(v, dict) else v
            old = self._viewer_seen.get(vid)
            seen[vid] = old if old and old[0] == ts else (ts, mono)
        self._viewer_seen = seen
        settings = data.get("settings") or {}
        if hasattr(self.app, "on_settings"):
            self.app.on_settings(settings)       # chuong trinh khac (vd fire_tracker) tu xu ly
        else:
            lvl = settings.get("pump_level")
            if isinstance(lvl, (int, float)) and lvl != self._level:
                self._level = int(lvl)
                self.app.ctrl.command("level", level=int(lvl))
        cmds = data.get("commands") or {}
        for cid in sorted(cmds):                 # push-id tang dan theo thoi gian
            if cid in self._seen_cmds:
                continue
            self._seen_cmds.add(cid)
            self._to_delete.put(cid)
            self._dispatch(cid, cmds[cid])
        if len(self._seen_cmds) > 500:
            self._seen_cmds = set(sorted(self._seen_cmds)[-200:])

    def _dispatch(self, cid: str, c) -> None:
        if not isinstance(c, dict):
            return
        name = str(c.get("cmd", ""))
        args = c.get("args") if isinstance(c.get("args"), dict) else {}
        ts = c.get("ts")
        age = (_now_ms() - ts) / 1000 if isinstance(ts, (int, float)) else None
        if name not in getattr(self.app, "remote_cmds", REMOTE_CMDS):
            self.app.events.add("cmd_ignored", cmd=name, why="lệnh không cho phép từ xa")
            return
        # lenh qua cu (mang treo roi day ra mot lot) -> bo, tru DUNG KHAN luon thuc thi
        if name != "estop" and age is not None and abs(age) < 3600 and age > self.cfg.stale_cmd_s:
            self.app.events.add("cmd_ignored", cmd=name, why=f"lệnh cũ {age:.0f} s")
            return
        clean = {}
        for k in ("dpan", "dtilt", "pan", "tilt", "s"):
            if isinstance(args.get(k), (int, float)):
                clean[k] = float(args[k])
        clean["dpan"] = max(-10.0, min(10.0, clean.get("dpan", 0.0)))
        clean["dtilt"] = max(-10.0, min(10.0, clean.get("dtilt", 0.0)))
        if name == "goto" and ("pan" not in clean or "tilt" not in clean):
            return
        if name == "spray_hold":
            clean["s"] = max(0.2, min(2.0, clean.get("s", 1.5)))
        if name != "jog":
            clean.pop("dpan"), clean.pop("dtilt")
        log.info("Lenh tu web: %s %s (by %s)", name, clean, c.get("by"))
        self.app.ctrl.command(name, **clean)

    # ------------------------------------------------------------------
    def _viewer_count(self) -> int:
        """So tab dang xem: web lam moi 30 s/lan; khong thay lam moi trong 90 s -> coi nhu da dong."""
        now = time.monotonic()
        return sum(1 for _, t in self._viewer_seen.values() if now - t < 90.0)

    def _worker(self) -> None:
        while not self.stop.is_set():
            t = time.monotonic()
            try:
                self.step(t)
            except Exception as e:  # noqa: BLE001
                if self.online:
                    log.error("Firebase loi: %s", e)
                self.online = False
            time.sleep(0.05)

    def step(self, t: float) -> None:
        """Mot vong cua luong mang. Tach rieng de kiem thu goi tay."""
        while True:
            try:
                cid = self._to_delete.get_nowait()
            except queue.Empty:
                break
            try:
                self.db.delete(f"{self.dev}/control/commands/{cid}")
            except Exception:
                self._to_delete.put(cid)
                raise
        self._run_actions(t)
        if t - self._last_status >= self.cfg.status_s:
            self._last_status = t
            self.db.set(f"{self.dev}/status", self._status(t))
            self.online = True
        if self.alarm.state == ALERTED and self.alarm.incident and t - self._last_hb >= 5.0:
            self._last_hb = t
            self.db.update(f"{self.dev}/alertLock", {"lastSeen": SV_TS})
        if self._viewer_count() and t - self._last_frame >= 1.0 / max(0.2, self.cfg.live_fps):
            self._last_frame = t
            jpg = self.app.encode_jpeg()
            if jpg and jpg is not self._last_jpg:
                self._last_jpg = jpg
                small = shrink_jpeg(jpg, self.cfg.live_width, self.cfg.live_quality)
                self.db.set(f"{self.dev}/live", {"jpg": base64.b64encode(small).decode(), "ts": SV_TS})
        tick = getattr(self.app, "cloud_tick", None)
        if tick:
            tick(self.db, self.dev, t, self._viewer_count())

    def _status(self, t: float) -> dict:
        s = self.app.state()
        keep = getattr(self.app, "status_keys", None) or (
            "state", "label", "lock_reason", "pump_on", "dry_run", "level", "manual_level",
            "water_ok", "flame_ir", "pan", "tilt", "dist", "incident_spray_s", "fps", "sim", "cpu_temp")
        out = {k: s.get(k) for k in keep if s.get(k) is not None}
        a = self.alarm
        out.update({"alarm": a.state, "fire_seen_s": round(a.seconds_seen(t), 1),
                    "confirm_s": self.cfg.alarm.confirm_s, "incident": a.incident or "",
                    "viewers": self._viewer_count(), "updatedAt": SV_TS})
        return out

    # ------------------------------------------------------------------
    # su co: mo / gui / dong  (moi buoc idempotent -> thu lai an toan)
    def _run_actions(self, t: float) -> None:
        while True:
            try:
                self._retry.append((0.0, self._actions.get_nowait(), 0))
            except queue.Empty:
                break
        pending, self._retry = self._retry, []
        for i, (when, act, n) in enumerate(pending):
            if when > t:
                self._retry.append((when, act, n))
                continue
            try:
                self._handle(act)
            except Exception as e:  # noqa: BLE001
                delay = min(30.0, 2.0 * (2 ** n))
                log.error("Su co %s/%s chua xong (%s) - thu lai sau %.0f s", act.kind, act.incident, e, delay)
                self._retry.append((t + delay, act, n + 1))
                # giu thu tu: hanh dong sau cung phai cho
                self._retry.extend((t + delay, a2, n2) for _, a2, n2 in pending[i + 1:])
                raise

    def _handle(self, act: Action) -> None:
        if act.kind == "fire":
            self._open_incident(act)
        elif act.kind == "clear":
            self._close_incident(act)

    def _open_incident(self, act: Action) -> None:
        mine = act.incident
        # Cua so nhan lai su co cu phai dai hon thoi gian Pi khoi dong lai, khong chi clear_s:
        # trong luc Pi tat khong ai dong su co, nen lastSeen cu = lan cuoi con thay lua.
        clear_ms = max(self.cfg.alarm.clear_s, getattr(self.cfg.alarm, "adopt_s", 0.0)) * 1000

        def tx(cur):
            now = _now_ms()
            if isinstance(cur, dict) and cur.get("open") and now - (cur.get("lastSeen") or 0) < clear_ms:
                return cur                        # dang co su co mo (vd Pi vua khoi dong lai) -> dung chung
            return {"id": mine, "open": True, "openedAt": now, "lastSeen": now}

        lock = self.db.transaction(f"{self.dev}/alertLock", tx) or {}
        inc = lock.get("id", mine)
        if inc != mine:
            log.warning("Su co %s van dang mo -> khong tao su co moi %s", inc, mine)
            with self._alarm_lock:
                if self.alarm.incident == mine:
                    self.alarm.adopt(inc)
            act.incident = inc
            self.app.events.add("alarm_dedupe", incident=inc, why="sự cố cũ vẫn mở")
        rec = self.db.get(f"{self.dev}/alerts/{inc}") or {}
        if not rec:
            img = act.info.get("image")
            self.db.set(f"{self.dev}/alerts/{inc}", {
                "open": True, "confirmedAt": SV_TS, "seen_s": act.info.get("seen_s"),
                "ratio": act.info.get("ratio"), "image": img or "",
                "state": self.app.ctrl.state})
        when = time.strftime("%H:%M:%S")
        self._notify_once(inc, "push", "fire",
                          "🔥 PHÁT HIỆN CHÁY",
                          f"Camera thấy lửa liên tục {self.cfg.alarm.confirm_s:.0f} giây (lúc {when}). "
                          f"Vòi: {self.app.state().get('label', '?')}. Mở ứng dụng để xem trực tiếp.")

    def _close_incident(self, act: Action) -> None:
        inc = act.incident

        def tx(cur):
            if isinstance(cur, dict) and cur.get("id") == inc:
                return {**cur, "open": False, "closedAt": _now_ms()}
            return cur

        self.db.transaction(f"{self.dev}/alertLock", tx)
        self.db.update(f"{self.dev}/alerts/{inc}", {"open": False, "endedAt": SV_TS,
                                                     "duration_s": act.info.get("duration_s")})
        self._notify_once(inc, "push_clear", "clear", "✅ Đã hết lửa",
                          f"Không còn thấy lửa {self.cfg.alarm.clear_s:.0f} giây. Sự cố {inc} đã đóng.")

    def _notify_once(self, inc: str, key: str, kind: str, title: str, body: str) -> None:
        """Gui DUNG MOT LAN cho (su co, loai). An toan khi nhieu luong/nhieu lan khoi dong."""
        path = f"{self.dev}/alerts/{inc}/{key}"
        claim = secrets.token_hex(6)

        def tx(cur):
            now = _now_ms()
            if isinstance(cur, dict):
                if cur.get("state") == "sent":
                    return cur
                if cur.get("state") == "sending" and now - (cur.get("ts") or 0) < 60_000:
                    return cur                    # luong/lan chay khac dang gui
            return {"state": "sending", "claim": claim, "ts": now}

        got = self.db.transaction(path, tx) or {}
        if got.get("claim") != claim:
            log.info("Bo qua gui %s/%s: da gui hoac dang gui", inc, key)
            return
        try:
            tokens = self._tokens()
            ok = fail = 0
            if tokens:
                ok, fail, bad = self.notifier.send(
                    tokens, title, body, tag=f"fire-{inc}", link=self.cfg.app_url or "/",
                    data={"incident": inc, "kind": kind, "device": self.cfg.device_id})
                for tok in bad:
                    self._drop_token(tok)
            self.db.set(path, {"state": "sent", "ok": ok, "fail": fail, "ts": SV_TS})
            self.app.events.add("notify", incident=inc, kind=kind, ok=ok, fail=fail)
        except Exception:
            # nha "claim" de lan thu lai sau lay lai duoc (van cung ma su co -> khong trung)
            try:
                self.db.set(path, {"state": "error", "ts": SV_TS})
            except Exception:  # noqa: BLE001
                pass
            raise

    def _tokens(self) -> list[str]:
        all_ = self.db.get("fcmTokens") or {}
        toks = set()
        for per_user in all_.values():
            if isinstance(per_user, dict):
                for v in per_user.values():
                    if isinstance(v, dict) and isinstance(v.get("token"), str):
                        toks.add(v["token"])
        return sorted(toks)

    def _drop_token(self, tok: str) -> None:
        h = token_key(tok)
        for uid, per_user in (self.db.get("fcmTokens") or {}).items():
            if isinstance(per_user, dict) and h in per_user:
                self.db.delete(f"fcmTokens/{uid}/{h}")


def token_key(tok: str) -> str:
    """Khoa luu token = 20 ky tu dau cua SHA-256 (web dung cung cong thuc)."""
    return hashlib.sha256(tok.encode()).hexdigest()[:20]


def shrink_jpeg(jpg: bytes, width: int, quality: int) -> bytes:
    import cv2
    import numpy as np

    img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return jpg
    h, w = img.shape[:2]
    if w > width:
        img = cv2.resize(img, (width, int(h * width / w)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, int(quality)])
    return buf.tobytes() if ok else jpg
