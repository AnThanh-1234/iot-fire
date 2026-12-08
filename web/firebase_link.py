# -*- coding: utf-8 -*-
"""
Nối fire_tracker.py với web app Firebase (xem camera, thông số, tự động / điều khiển tay, báo cháy).

fire_tracker.py chỉ gọi vài hàm ở vòng lặp chính, mọi việc mạng chạy ở luồng riêng:

    link = TrackerLink.create(args, hw, home=(PAN_HOME, TILT_HOME))
    ...
    link.poll(hw, now)                 # áp lệnh từ web (đổi chế độ, xoay tay, giữ để phun)
    link.observe(now, present)         # bộ đếm 5 s báo cháy + chống gửi trùng
    link.publish(info)                 # thông số cho web
    link.set_view(view)                # ảnh đã vẽ khung lửa (chỉ khi want_view() = True)

Chế độ (đổi từ web):
    auto   - y như fire_tracker gốc: radar -> bám lửa -> khoá -> (tự phun nếu bật "tự phun")
    manual - người dùng xoay servo và GIỮ ĐỂ PHUN trên web; AI vẫn chạy và vẫn báo cháy
    stop   - servo đứng yên, bơm tắt (DỪNG KHẨN); AI vẫn chạy và vẫn báo cháy

Cần thư mục fireturret/ (alarm.py, cloud.py, config.py, __init__.py) đặt cạnh file này
hoặc ở thư mục cha. tools/deploy-tracker.sh chép đủ.
"""

import base64
import collections
import json
import os
import queue
import sys
import threading
import time

# Điểm phát iPhone cấp IPv6 nhưng IPv6 KHÔNG thông -> requests/urllib3 thử IPv6 trước và treo
# vô hạn khi lấy token Google (oauth2.googleapis.com). Ép dùng IPv4 cho mọi kết nối Firebase.
try:
    import urllib3.util.connection as _u3conn
    _u3conn.HAS_IPV6 = False
except Exception:  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE)):
    if os.path.isdir(os.path.join(_p, "fireturret")):
        if _p not in sys.path:
            sys.path.insert(0, _p)
        break

from fireturret.alarm import IDLE  # noqa: E402
from fireturret.cloud import SV_TS, CloudBridge  # noqa: E402
from fireturret.config import CloudCfg, _merge  # noqa: E402

EMU_PROJECT = "demo-fireturret"
REMOTE_CMDS = {"auto", "manual", "estop", "jog", "goto", "home", "spray_hold", "spray_stop", "buzzer_off"}

PULSE_PERIOD = 2.0   # relay không băm xung nhanh được -> "nhẹ" = phun ngắt quãng theo chu kỳ 2 s
PULSE_MIN_ON = 0.3   # mỗi nhịp mở relay ít nhất 0,3 s
LEVEL_MIN = 10

STATUS_KEYS = (
    "kind", "state", "label", "mode", "phase", "servo_mode", "pan", "tilt", "pan_target", "tilt_target",
    "pan_limits", "tilt_limits", "home", "present", "locked", "lock_count", "lock_frames",
    "fire_name", "fire_conf", "fire_pan", "fire_tilt", "hotspots",
    "pump_on", "relay_on", "pump_s", "pump_max", "cooldown_s", "level", "auto_pump", "pump_hw",
    "buzzer", "buzzer_hw",
    "cam_fps", "ai_fps", "servo_backend", "model_backend", "conf_th", "imgsz", "sim", "cpu_temp", "uptime_s",
)

LABEL = {
    "STOP": "Đã dừng", "MANUAL": "Điều khiển tay", "PUMP": "ĐANG PHUN", "LOCKED": "Đã khoá mục tiêu",
    "TRACK": "Đang bám lửa", "RECALL": "Quay lại chỗ lửa cũ", "SEARCH": "Quét hẹp", "RADAR": "Quét radar",
    "HOLD": "Đứng chờ",
}


class LogTail:
    """Bọc sys.stdout: vẫn in / ghi file như cũ, giữ thêm 60 dòng cuối để gửi lên web."""

    def __init__(self, stream, n=60):
        self.stream = stream
        self.lines = collections.deque(maxlen=n)
        self.version = 0
        self._buf = ""
        self._lock = threading.Lock()

    def write(self, s):
        r = self.stream.write(s)
        with self._lock:
            self._buf += s
            while "\n" in self._buf:
                line, self._buf = self._buf.split("\n", 1)
                line = line.rstrip()
                # bỏ dòng trạng thái 1 lần/giây ("[RADAR SCANNING...] CAM 23 FPS | ...") - web đã có bảng thông số
                if line and not (line.startswith("[") and "] CAM " in line and " FPS |" in line):
                    self.lines.append(time.strftime("%H:%M:%S ") + line[:200])
                    self.version += 1
        return r

    def flush(self):
        self.stream.flush()

    def __getattr__(self, name):
        return getattr(self.stream, name)


def _cpu_temp():
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            return int(f.read()) / 1000.0
    except (OSError, ValueError):
        return None


class _Ctrl:
    def __init__(self, link):
        self.link = link

    @property
    def state(self):
        return self.link.info.get("state", "?")

    def command(self, name, **kw):
        self.link.cmds.put((name, kw))


class _Events:
    def add(self, _event, **kw):
        if _event in ("alarm_fire", "alarm_clear", "alarm_dedupe", "notify", "cmd_ignored"):
            kw.pop("image", None)
            print(f"[WEB] {_event} " + " ".join(f"{k}={v}" for k, v in kw.items()))


class TrackerLink:
    remote_cmds = REMOTE_CMDS
    status_keys = STATUS_KEYS

    def __init__(self, cfg, home, auto_pump=False, backend=None, notifier=None, sim=False):
        self.cfg = cfg
        self.home = (float(home[0]), float(home[1]))
        self.sim = sim
        self.mode = "auto"
        self.auto_pump = bool(auto_pump)
        self.level = 100
        self.buzzer = False            # còi (GPIO 18): bật khi báo cháy, tắt bằng nút web / DỪNG / hết lửa
        self.cmds = queue.Queue()
        self.ctrl = _Ctrl(self)
        self.events = _Events()
        self.info = {}
        self.target = None             # góc đích khi điều khiển tay
        self.hold_until = 0.0
        self._view = None
        self._view_t = 0.0
        self._lock = threading.Lock()
        self._settings_seen = {}
        self._log_ver = -1
        self._log_t = 0.0
        self._temp_t, self._temp = 0.0, None
        self.t0 = time.time()
        self.log = None
        if isinstance(sys.stdout, LogTail):
            self.log = sys.stdout
        else:
            self.log = sys.stdout = LogTail(sys.stdout)
        self.bridge = CloudBridge(cfg, self, backend=backend, notifier=notifier)

    # ------------------------------------------------------------ tạo từ dòng lệnh
    @classmethod
    def create(cls, args, hw, home):
        cfg = CloudCfg()
        path = args.firebase if isinstance(args.firebase, str) else None
        if path:
            if not os.path.isabs(path) and not os.path.exists(path):
                path = os.path.join(HERE, path)
            with open(path, encoding="utf-8") as f:
                _merge(cfg, json.load(f))
            if not os.path.isabs(cfg.credentials):
                cfg.credentials = os.path.join(os.path.dirname(os.path.abspath(path)), cfg.credentials)
        if getattr(args, "emulator", False):
            os.environ.setdefault("FIREBASE_DATABASE_EMULATOR_HOST", "127.0.0.1:9000")
            cfg.fcm, cfg.project_id = False, EMU_PROJECT
            cfg.database_url = f"https://{EMU_PROJECT}-default-rtdb.firebaseio.com"
        elif not cfg.database_url:
            raise SystemExit("[WEB] Thiếu database_url trong firebase_config.json (xem webapp/README.md)")
        cfg.enabled = True
        link = cls(cfg, home, auto_pump=args.pump, sim=hw.sim)
        link.start()
        return link

    def start(self):
        try:
            # --pump lúc chạy là giá trị ban đầu của nút "tự phun"; sau đó web đổi được
            self.bridge.db.set(f"{self.bridge.dev}/control/settings/auto_pump", self.auto_pump)
        except Exception as e:  # noqa: BLE001
            print(f"[WEB] Chưa ghi được cài đặt ({e})")
        self.bridge.start()
        where = "EMULATOR" if os.environ.get("FIREBASE_DATABASE_EMULATOR_HOST") else self.cfg.database_url
        print(f"[WEB] Đã nối Firebase ({where}) | thiết bị '{self.cfg.device_id}' | "
              f"báo cháy sau {self.cfg.alarm.confirm_s:.0f} s thấy lửa liên tục")
        return self

    def close(self):
        self.bridge.close()

    # ------------------------------------------------------------ từ web (luồng mạng)
    def on_settings(self, s):
        lvl = s.get("pump_level")
        if isinstance(lvl, (int, float)) and lvl != self._settings_seen.get("pump_level"):
            self._settings_seen["pump_level"] = lvl
            self.level = int(max(LEVEL_MIN, min(100, lvl)))
            print(f"[WEB] Độ mạnh vòi: {self.level}%" + ("" if self.level >= 100 else
                  f" (relay phun ngắt quãng {self.on_time():.1f}/{PULSE_PERIOD:.0f} s)"))
        ap = s.get("auto_pump")
        if isinstance(ap, bool) and ap != self._settings_seen.get("auto_pump"):
            self._settings_seen["auto_pump"] = ap
            if ap != self.auto_pump:
                print(f"[WEB] Tự phun khi khoá mục tiêu: {'BẬT' if ap else 'TẮT'}")
            self.auto_pump = ap

    # ------------------------------------------------------------ vòng lặp chính
    def poll(self, hw, now):
        """Áp lệnh web. Trả về True nếu vừa đổi chế độ."""
        changed = False
        while True:
            try:
                name, kw = self.cmds.get_nowait()
            except queue.Empty:
                return changed
            if name == "buzzer_off":           # dùng được ở mọi chế độ
                if self.buzzer:
                    print("[WEB] Tắt còi theo yêu cầu từ web")
                self.buzzer = False
                continue
            if name in ("auto", "manual", "estop"):
                new = {"auto": "auto", "manual": "manual", "estop": "stop"}[name]
                self.hold_until = 0.0
                if new != "auto":
                    hw.hold()
                    self.target = list(hw.get_angles())
                if name == "estop":
                    hw.pump(False)
                    self.buzzer = False
                if new != self.mode or name == "estop":
                    print({"auto": "[WEB] Chuyển sang TỰ ĐỘNG (radar + bám lửa)",
                           "manual": "[WEB] Chuyển sang ĐIỀU KHIỂN TAY",
                           "stop": "[WEB] DỪNG KHẨN: servo đứng yên, bơm tắt, còi tắt"}[new])
                changed |= new != self.mode
                self.mode = new
                continue
            if self.mode != "manual":
                if name not in ("spray_stop",):
                    print(f"[WEB] Bỏ lệnh '{name}': chỉ dùng được ở chế độ điều khiển tay")
                continue
            if name == "spray_hold":
                self.hold_until = now + float(kw.get("s", 1.5))
            elif name == "spray_stop":
                self.hold_until = 0.0
            elif name in ("jog", "goto", "home"):
                if self.target is None:
                    self.target = list(hw.get_angles())
                if name == "jog":
                    self.target[0] += kw.get("dpan", 0.0)
                    self.target[1] += kw.get("dtilt", 0.0)
                elif name == "goto":
                    self.target = [kw["pan"], kw["tilt"]]
                else:
                    self.target = list(self.home)
                for i, axis in enumerate(("pan", "tilt")):
                    lo, hi = hw.limits[axis]
                    self.target[i] = float(min(max(self.target[i], lo), hi))
                hw.track(self.target[0], self.target[1], reason="WEB TAY")

    def manual_spray(self, now):
        return self.mode == "manual" and now < self.hold_until

    def on_time(self):
        return max(PULSE_MIN_ON, self.level / 100.0 * PULSE_PERIOD)

    def relay_output(self, spraying, now, pump_start):
        """Độ mạnh < 100%: mở relay on_time() giây trong mỗi chu kỳ PULSE_PERIOD."""
        if not spraying or self.level >= 100:
            return spraying
        return ((now - pump_start) % PULSE_PERIOD) < self.on_time()

    def observe(self, now, present):
        self.bridge.observe(now, present)

    def on_alarm(self, action):
        """CloudBridge gọi (trong observe, luồng chính) đúng lúc phát báo cháy / hết cháy."""
        if action.kind == "fire":
            self.buzzer = True
            print(f"[CÒI] BẬT: báo cháy sự cố {action.incident} (tắt bằng nút “Tắt còi” hoặc DỪNG trên web)")
        elif action.kind == "clear" and self.buzzer:
            self.buzzer = False
            print("[CÒI] TẮT: đã hết lửa, sự cố đã đóng")

    def publish(self, info):
        now = time.time()
        if now - self._temp_t > 5:
            self._temp_t, self._temp = now, _cpu_temp()
        info = dict(info, kind="tracker", mode=self.mode, auto_pump=self.auto_pump, level=self.level,
                    buzzer=self.buzzer,
                    sim=self.sim, cpu_temp=self._temp, uptime_s=round(now - self.t0),
                    label=LABEL.get(info.get("state"), info.get("state")))
        self.info = info

    def want_view(self, now, present):
        """Chỉ vẽ ảnh khi có người xem hoặc đang thấy lửa (cần ảnh lúc báo cháy) - tối đa 5 lần/s."""
        if now - self._view_t < 0.2:
            return False
        return present or self.bridge.alarm.state != IDLE or self.bridge._viewer_count() > 0

    def set_view(self, view, now):
        with self._lock:
            self._view, self._view_t = view, now

    # ------------------------------------------------------------ CloudBridge gọi (luồng mạng)
    def state(self):
        return self.info

    def encode_jpeg(self, quality=75):
        import cv2

        with self._lock:
            v = self._view
        if v is None:
            return None
        ok, buf = cv2.imencode(".jpg", v, [cv2.IMWRITE_JPEG_QUALITY, quality])
        return buf.tobytes() if ok else None

    def on_alarm_snapshot(self):
        jpg = self.encode_jpeg(70)
        return base64.b64encode(jpg).decode() if jpg else ""

    def cloud_tick(self, db, dev, t, viewers):
        """Gửi 40 dòng log cuối khi có người xem (2 s/lần, chỉ khi có dòng mới)."""
        if not viewers or t - self._log_t < 2.0 or self.log.version == self._log_ver:
            return
        self._log_t, self._log_ver = t, self.log.version
        db.set(f"{dev}/log", {"lines": list(self.log.lines)[-40:], "ts": SV_TS})
