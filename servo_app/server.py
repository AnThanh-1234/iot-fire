#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
App điện thoại để CHẠY THỬ và ĐO servo của vòi chữa cháy (chạy trên Pi, mở bằng Safari/Chrome).

  ~/fire-env/bin/python ~/cuoiky/servo_app/server.py          # trên Pi (servo thật, GPIO 12/13)
  python3 servo_app/server.py --mock                           # trên máy tính (servo giả)

Mở trên điện thoại (đang phát điểm truy cập cho Pi): http://172.20.10.6:8090

- Servo: PWM phần cứng như fire_tracker.py --servo hwpwm: PAN = GPIO 12 (chân 32), TILT = GPIO 13 (chân 33).
- KHÔNG điều khiển bơm/relay. Chương trình chính chỉ được bật ở chế độ KHÔNG BƠM (chay_nen.sh khongbom).
- Khi fire_tracker đang chạy, app nhả PWM và không ra lệnh servo (tránh hai chương trình giành nhau).
"""

import argparse
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
CUOIKY = os.path.dirname(HERE)                       # ~/cuoiky
CALIB_FILE = os.path.join(HERE, "hieu_chinh.json")
RUN_SCRIPT = os.path.join(CUOIKY, "chay_nen.sh")
TRACKER_PID = os.path.join(CUOIKY, "fire_tracker.pid")
TRACKER_OUT = os.path.join(CUOIKY, "logs", "chay_lien_tuc.out")

DT = 0.02                    # 50 Hz cập nhật góc
HOME = (90.0, 15.0)          # giống PAN_HOME / TILT_HOME trong fire_tracker.py (26/11: TILT 0..30, HOME 15)


def duty_pct(angle):
    """Góc 0..180 -> % chu kỳ 20 ms (xung 0.5..2.5 ms, giống fire_tracker.py)."""
    a = max(0.0, min(180.0, float(angle)))
    return (0.5 + a / 180.0 * 2.0) / 20.0 * 100.0


def pulse_to_angle(ms):
    return max(0.0, min(180.0, (ms - 0.5) / 2.0 * 180.0))


# ----------------------------------------------------------------- PWM ---------
class RealPWM:
    def __init__(self):
        from rpi_hardware_pwm import HardwarePWM
        self._cls = HardwarePWM
        self.ch = None

    def on(self, pan, tilt):
        if self.ch is None:
            self.ch = (self._cls(pwm_channel=0, hz=50, chip=0), self._cls(pwm_channel=1, hz=50, chip=0))
            self.ch[0].start(duty_pct(pan))
            self.ch[1].start(duty_pct(tilt))

    def set(self, pan, tilt):
        if self.ch:
            self.ch[0].change_duty_cycle(duty_pct(pan))
            self.ch[1].change_duty_cycle(duty_pct(tilt))

    def off(self):
        if self.ch:
            for c in self.ch:
                try:
                    c.stop()
                except Exception:
                    pass
        self.ch = None

    @property
    def active(self):
        return self.ch is not None


class MockPWM:
    def __init__(self):
        self.active = False
        self.last = HOME

    def on(self, pan, tilt):
        self.active = True
        self.last = (pan, tilt)

    def set(self, pan, tilt):
        self.last = (pan, tilt)

    def off(self):
        self.active = False


# --------------------------------------------------------------- Servo ---------
class Servos:
    """Một luồng 50 Hz giữ góc hiện tại; chế độ: idle (giữ) / goto (trượt êm) / sweep (dao động sin)."""

    def __init__(self, pwm, limits):
        self.pwm = pwm
        self.lock = threading.RLock()
        self.pan, self.tilt = HOME
        self.mode = "off"            # off | hold | goto | sweep
        self.target = HOME
        self.speed = 30.0            # độ/giây khi goto
        self.sweep = dict(pan_min=45, pan_max=135, tilt_min=0, tilt_max=20, pan_period=20, tilt_period=12)
        self.sweep_t0 = 0.0
        self.sweep_from = HOME
        self.limits = limits         # dict pan_min.. tilt_max (giới hạn an toàn)
        self.blocked_reason = ""
        threading.Thread(target=self._loop, daemon=True).start()

    # -- giới hạn
    def clamp(self, pan, tilt):
        L = self.limits
        return (max(L["pan_min"], min(L["pan_max"], pan)), max(L["tilt_min"], min(L["tilt_max"], tilt)))

    def _ensure_on(self):
        if not self.pwm.active:
            self.pwm.on(self.pan, self.tilt)

    # -- lệnh
    def goto(self, pan, tilt, speed=None):
        with self.lock:
            self._ensure_on()
            self.target = self.clamp(pan, tilt)
            if speed:
                self.speed = max(2.0, min(120.0, float(speed)))
            self.mode = "goto"

    def start_sweep(self, **kw):
        with self.lock:
            s = dict(self.sweep)
            for k in s:
                if k in kw and kw[k] is not None:
                    s[k] = float(kw[k])
            if s["pan_min"] > s["pan_max"]:
                s["pan_min"], s["pan_max"] = s["pan_max"], s["pan_min"]
            if s["tilt_min"] > s["tilt_max"]:
                s["tilt_min"], s["tilt_max"] = s["tilt_max"], s["tilt_min"]
            s["pan_min"], s["tilt_min"] = self.clamp(s["pan_min"], s["tilt_min"])
            s["pan_max"], s["tilt_max"] = self.clamp(s["pan_max"], s["tilt_max"])
            s["pan_period"] = max(4.0, min(120.0, s["pan_period"]))
            s["tilt_period"] = max(4.0, min(120.0, s["tilt_period"]))
            self.sweep = s
            self._ensure_on()
            # trượt êm tới tâm vùng quét trước, rồi mới dao động (không giật lúc bắt đầu)
            self.target = ((s["pan_min"] + s["pan_max"]) / 2, (s["tilt_min"] + s["tilt_max"]) / 2)
            self.mode = "sweep_enter"

    def hold(self):
        with self.lock:
            if self.mode != "off":
                self.mode = "hold"
            self.target = (self.pan, self.tilt)   # giữ tại chỗ: lệnh ◀▶ sau đó tính từ góc thật, không giật về đích cũ

    def release(self):
        with self.lock:
            self.mode = "off"
            self.target = (self.pan, self.tilt)
            self.pwm.off()

    # -- vòng lặp
    def _step_towards(self, tp, tt):
        dp, dt_ = tp - self.pan, tt - self.tilt
        dist = math.hypot(dp, dt_)
        if dist < 0.05:
            self.pan, self.tilt = tp, tt
            return True
        # chậm lại khi gần đích (êm), tối đa self.speed độ/giây
        v = min(self.speed, max(3.0, dist * 4.0))
        k = min(1.0, v * DT / dist)
        self.pan += dp * k
        self.tilt += dt_ * k
        return False

    def _loop(self):
        while True:
            with self.lock:
                m = self.mode
                if m == "goto":
                    if self._step_towards(*self.target):
                        self.mode = "hold"
                elif m == "sweep_enter":
                    if self._step_towards(*self.target):
                        self.mode = "sweep"
                        self.sweep_t0 = time.time()
                elif m == "sweep":
                    s, t = self.sweep, time.time() - self.sweep_t0
                    pc, pa = (s["pan_min"] + s["pan_max"]) / 2, (s["pan_max"] - s["pan_min"]) / 2
                    tc, ta = (s["tilt_min"] + s["tilt_max"]) / 2, (s["tilt_max"] - s["tilt_min"]) / 2
                    self.pan = pc + pa * math.sin(2 * math.pi * t / s["pan_period"])
                    self.tilt = tc + ta * math.sin(2 * math.pi * t / s["tilt_period"])
                if m != "off":
                    self.pwm.set(self.pan, self.tilt)
            time.sleep(DT)

    def snapshot(self):
        with self.lock:
            return dict(mode=self.mode, pan=round(self.pan, 1), tilt=round(self.tilt, 1),
                        target=[round(self.target[0], 1), round(self.target[1], 1)], speed=self.speed,
                        sweep=self.sweep, limits=self.limits, pwm_on=bool(self.pwm.active))


# -------------------------------------------------------------- Đo đạc ---------
THROTTLE_BITS = {0: "Đang sụt áp", 1: "Đang hạ xung", 2: "Đang bị giới hạn", 3: "Đang quá nhiệt mềm",
                 16: "Đã từng sụt áp", 17: "Đã từng hạ xung", 18: "Đã từng bị giới hạn", 19: "Đã từng quá nhiệt mềm"}


def _run(cmd, timeout=3):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except Exception:
        return ""


class Health:
    """Đọc sức khoẻ Pi mỗi giây; ghi lại mỗi lần sụt áp kèm việc servo đang làm lúc đó."""

    def __init__(self, servos, mock):
        self.servos, self.mock = servos, mock
        self.data = {}
        self.events = []
        self._was_uv = False
        self.t_start = time.time()
        threading.Thread(target=self._loop, daemon=True).start()

    def _read(self):
        if self.mock:
            t = time.time() - self.t_start
            sv = self.servos.snapshot()
            uv = sv["mode"] in ("sweep", "goto") and int(t) % 37 == 0    # giả lập thi thoảng sụt áp
            return dict(throttled=hex(0x50001 if uv else 0x50000), flags=[THROTTLE_BITS[0]] if uv else [],
                        undervolt_now=uv, undervolt_since_boot=True, temp_c=round(52 + 4 * math.sin(t / 30), 1),
                        core_v=1.2, arm_mhz=1500)
        thr = _run(["vcgencmd", "get_throttled"])
        val = int(thr.split("=")[1], 16) if "=" in thr else 0
        flags = [name for bit, name in THROTTLE_BITS.items() if val & (1 << bit)]
        try:
            temp = int(open("/sys/class/thermal/thermal_zone0/temp").read()) / 1000
        except Exception:
            temp = None
        volts = _run(["vcgencmd", "measure_volts", "core"])
        clk = _run(["vcgencmd", "measure_clock", "arm"])
        return dict(throttled=hex(val), flags=flags, undervolt_now=bool(val & 1),
                    undervolt_since_boot=bool(val & (1 << 16)), temp_c=round(temp, 1) if temp else None,
                    core_v=float(re.findall(r"[\d.]+", volts)[0]) if volts else None,
                    arm_mhz=int(int(clk.split("=")[1]) / 1e6) if "=" in clk else None)

    def _loop(self):
        while True:
            try:
                d = self._read()
                self.data = d
                if d["undervolt_now"] and not self._was_uv:
                    sv = self.servos.snapshot()
                    self.events.append(dict(t=time.strftime("%H:%M:%S"), mode=sv["mode"],
                                            pan=sv["pan"], tilt=sv["tilt"]))
                    self.events = self.events[-30:]
                self._was_uv = d["undervolt_now"]
            except Exception as e:
                self.data = dict(error=str(e))
            time.sleep(1.0)


def measure_pulses(servos, mock, n=500):
    """Đo xung THẬT trên chân bằng cách lấy mẫu mức logic GPIO 12/13 (pinctrl): % thời gian ở mức cao × 20 ms."""
    sv = servos.snapshot()
    if not sv["pwm_on"]:
        return dict(error="Servo đang tắt xung. Bấm một lệnh quay/giữ trước rồi đo.")
    if mock:
        import random
        res = {}
        for name, ang in (("pan", sv["pan"]), ("tilt", sv["tilt"])):
            ms = 0.5 + ang / 180 * 2 + random.uniform(-0.04, 0.04)
            res[name] = dict(high_pct=round(ms / 20 * 100, 2), pulse_ms=round(ms, 2),
                             angle_est=round(pulse_to_angle(ms), 1), angle_cmd=ang)
        return dict(samples=n, **res)
    hi = [0, 0]
    t0 = time.time()
    for _ in range(n):
        s = _run(["pinctrl", "lev", "12,13"], timeout=1).split()
        if len(s) >= 2:
            hi[0] += s[0] == "1"
            hi[1] += s[1] == "1"
    sv2 = servos.snapshot()
    res = {}
    for i, name in enumerate(("pan", "tilt")):
        pct = 100.0 * hi[i] / n
        ms = pct / 100 * 20
        res[name] = dict(high_pct=round(pct, 2), pulse_ms=round(ms, 2), angle_est=round(pulse_to_angle(ms), 1),
                         angle_cmd=round((sv[name] + sv2[name]) / 2, 1))
    return dict(samples=n, seconds=round(time.time() - t0, 1), **res)


def read_sysfs_pwm():
    out = {}
    for ch, name in ((0, "pan"), (1, "tilt")):
        d = f"/sys/class/pwm/pwmchip0/pwm{ch}"
        try:
            en = open(d + "/enable").read().strip()
            per = int(open(d + "/period").read())
            duty = int(open(d + "/duty_cycle").read())
            out[name] = dict(enable=en == "1", period_ms=round(per / 1e6, 2), pulse_ms=round(duty / 1e6, 3),
                             angle=round(pulse_to_angle(duty / 1e6), 1))
        except Exception:
            out[name] = None
    return out


# ------------------------------------------------------------ Hiệu chỉnh -------
CALIB_KEYS = {
    "tilt_ngang": "TILT: vòi nằm ngang",
    "tilt_len": "TILT: ngẩng cao nhất muốn dùng",
    "tilt_xuong": "TILT: chúc thấp nhất muốn dùng",
    "pan_giua": "PAN: chính giữa",
    "pan_trai": "PAN: biên trái",
    "pan_phai": "PAN: biên phải",
}


def load_calib():
    try:
        return json.load(open(CALIB_FILE))
    except Exception:
        return {}


def suggest(calib):
    """Từ các điểm đã lưu -> gợi ý hằng số cho fire_tracker.py (chỉ gợi ý, không tự sửa code)."""
    out, notes = {}, []
    t = {k: calib[k]["tilt"] for k in ("tilt_ngang", "tilt_len", "tilt_xuong") if k in calib}
    p = {k: calib[k]["pan"] for k in ("pan_giua", "pan_trai", "pan_phai") if k in calib}
    if "tilt_len" in t and "tilt_xuong" in t:
        lo, hi = sorted((t["tilt_len"], t["tilt_xuong"]))
        out["TILT_MIN"], out["TILT_MAX"] = round(lo), round(hi)
        up_is_bigger = t["tilt_len"] > t["tilt_xuong"]
        notes.append("Góc TILT TĂNG thì vòi " + ("NGẨNG LÊN" if up_is_bigger else "CHÚC XUỐNG") + ".")
    if "tilt_ngang" in t:
        out["TILT_HOME"] = round(t["tilt_ngang"])
        if "TILT_MIN" in out and not (out["TILT_MIN"] <= out["TILT_HOME"] <= out["TILT_MAX"]):
            notes.append("Góc nằm ngang đang NGOÀI khoảng lên/xuống, hãy lưu lại các điểm.")
        if t["tilt_ngang"] < 15 or t["tilt_ngang"] > 165:
            notes.append("Vòi nằm ngang ở sát đầu hành trình servo -> một phía gần như không còn chỗ quay. "
                         "Nên tháo cánh servo, lắp lại sao cho nằm ngang ở khoảng 90°.")
    if "pan_trai" in p and "pan_phai" in p:
        lo, hi = sorted((p["pan_trai"], p["pan_phai"]))
        out["PAN_MIN"], out["PAN_MAX"] = round(lo), round(hi)
    if "pan_giua" in p:
        out["PAN_HOME"] = round(p["pan_giua"])
    return dict(constants=out, notes=notes)


# ------------------------------------------------------- Chương trình chính ---
def tracker_status():
    pid = None
    try:
        pid = int(open(TRACKER_PID).read().strip())
        os.kill(pid, 0)
        running = True
    except Exception:
        running = False
    tail = []
    try:
        with open(TRACKER_OUT, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 6000))
            lines = f.read().decode("utf-8", "replace").replace("\x00", "").splitlines()
        tail = [ln for ln in lines if ln.strip() and "GStreamer" not in ln][-12:]
    except Exception:
        pass
    return dict(running=running, pid=pid if running else None, tail=tail)


def tracker_action(action, mock):
    if mock:
        return dict(ok=True, out=f"(giả lập) chay_nen.sh {action}")
    if action == "start":
        args = ["bash", RUN_SCRIPT, "khongbom"]       # LUÔN không bơm từ app này
    elif action == "stop":
        args = ["bash", RUN_SCRIPT, "stop"]
    else:
        return dict(ok=False, out="lệnh không hợp lệ")
    r = subprocess.run(args, capture_output=True, text=True, timeout=30)
    return dict(ok=r.returncode == 0, out=(r.stdout + r.stderr).strip())


# ---------------------------------------------------------------- HTTP ---------
class App:
    def __init__(self, mock):
        self.mock = mock
        limits = dict(pan_min=0, pan_max=180, tilt_min=0, tilt_max=60)
        saved = load_calib().get("_limits")
        if saved:
            limits.update({k: float(v) for k, v in saved.items() if k in limits})
        self.servos = Servos(MockPWM() if mock else RealPWM(), limits)
        self.health = Health(self.servos, mock)
        self.last_measure = None
        self.mock_tracker = False

    def tracker(self):
        if self.mock:
            return dict(running=self.mock_tracker, pid=4242 if self.mock_tracker else None,
                        tail=["[RADAR SCANNING...] CAM 26 FPS | AI 4.9 FPS | Pan 57 | Tilt 5"] if self.mock_tracker else [])
        return tracker_status()

    def state(self):
        calib = load_calib()
        return dict(mock=self.mock, servo=self.servos.snapshot(), health=self.health.data,
                    uv_events=self.health.events[-10:], sysfs=None if self.mock else read_sysfs_pwm(),
                    tracker=self.tracker(), calib={k: v for k, v in calib.items() if not k.startswith("_")},
                    calib_labels=CALIB_KEYS, suggest=suggest(calib), measure=self.last_measure,
                    server_time=time.strftime("%H:%M:%S"))

    def busy(self):
        return self.tracker()["running"]

    def handle(self, path, body):
        sv = self.servos
        if path == "/api/state":
            return self.state()
        servo_cmds = ("/api/goto", "/api/nudge", "/api/sweep", "/api/home", "/api/hold", "/api/measure")
        if path in servo_cmds and self.busy():
            return dict(error="Chương trình chính đang chạy và đang dùng servo. Dừng nó trước.")
        if path == "/api/goto":
            sv.goto(float(body.get("pan", sv.pan)), float(body.get("tilt", sv.tilt)), body.get("speed"))
        elif path == "/api/nudge":
            sv.goto(sv.target[0] + float(body.get("dpan", 0)), sv.target[1] + float(body.get("dtilt", 0)),
                    body.get("speed"))
        elif path == "/api/sweep":
            sv.start_sweep(**body)
        elif path == "/api/hold":
            sv.hold()
        elif path == "/api/home":
            sv.goto(*HOME, speed=body.get("speed", 20))
        elif path == "/api/release":
            sv.release()
        elif path == "/api/estop":
            sv.release()
            if self.busy():
                if self.mock:
                    self.mock_tracker = False
                else:
                    tracker_action("stop", False)
        elif path == "/api/measure":
            self.last_measure = dict(t=time.strftime("%H:%M:%S"), **measure_pulses(sv, self.mock))
        elif path == "/api/calib":
            key = body.get("key")
            calib = load_calib()
            if key == "_clear":
                calib = {k: v for k, v in calib.items() if k.startswith("_")}
            elif key in CALIB_KEYS:
                s = sv.snapshot()
                calib[key] = dict(pan=s["pan"], tilt=s["tilt"], t=time.strftime("%d/%m %H:%M"))
            else:
                return dict(error="khoá không hợp lệ")
            json.dump(calib, open(CALIB_FILE, "w"), ensure_ascii=False, indent=2)
        elif path == "/api/limits":
            L = dict(sv.limits)
            for k in L:
                if k in body:
                    L[k] = max(0.0, min(180.0, float(body[k])))
            if L["pan_min"] >= L["pan_max"] or L["tilt_min"] >= L["tilt_max"]:
                return dict(error="giới hạn không hợp lệ (min phải nhỏ hơn max)")
            sv.limits = L
            calib = load_calib()
            calib["_limits"] = L
            json.dump(calib, open(CALIB_FILE, "w"), ensure_ascii=False, indent=2)
        elif path == "/api/tracker":
            action = body.get("action")
            if action == "start":
                sv.release()                       # nhả PWM cho fire_tracker dùng
                time.sleep(0.3)
            if self.mock:
                self.mock_tracker = action == "start"
            return tracker_action(action, self.mock)
        else:
            return None
        return dict(ok=True)


def make_handler(app):
    index = os.path.join(HERE, "index.html")

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, data, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            if app.mock:                       # chỉ bản giả: cho Expo web (localhost:8081) gọi thử
                self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                return self._send(200, open(index, "rb").read(), "text/html; charset=utf-8")
            if self.path == "/manifest.webmanifest":
                m = dict(name="Thử servo vòi phun", short_name="Servo", display="standalone",
                         start_url="/", background_color="#0b1220", theme_color="#0b1220")
                return self._send(200, json.dumps(m).encode(), "application/manifest+json")
            if self.path == "/api/state":
                return self._send(200, json.dumps(app.state(), ensure_ascii=False).encode(),
                                  "application/json; charset=utf-8")
            self._send(404, b"not found", "text/plain")

        def do_OPTIONS(self):
            if not app.mock:
                return self._send(405, b"", "text/plain")
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if n > 10000:
                return self._send(413, b"too large", "text/plain")
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
                res = app.handle(self.path, body)
                if res is None:
                    return self._send(404, b"not found", "text/plain")
                code = 400 if "error" in res else 200
            except Exception as e:
                res, code = dict(error=str(e)), 500
            self._send(code, json.dumps(res, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true", help="servo giả (chạy thử trên máy tính)")
    ap.add_argument("--port", type=int, default=8090)
    a = ap.parse_args()
    import signal

    def _term(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _term)       # bị dừng (kill/systemd/cron) -> vẫn nhả xung servo
    signal.signal(signal.SIGINT, _term)        # chạy nền bằng & thì SIGINT bị bỏ qua -> bật lại
    app = App(a.mock)
    srv = ThreadingHTTPServer(("0.0.0.0", a.port), make_handler(app))
    print(f"App thử servo: http://0.0.0.0:{a.port}  ({'GIẢ LẬP' if a.mock else 'servo THẬT GPIO 12/13'})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.servos.release()
        print("Đã tắt app, nhả xung servo.", flush=True)


if __name__ == "__main__":
    sys.exit(main())
