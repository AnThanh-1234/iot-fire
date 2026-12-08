"""Cau noi fire_tracker.py <-> web: doi che do, xoay tay, giu de phun, do manh relay, bao chay 1 lan."""

import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from firebase_link import TrackerLink  # noqa: E402
from fireturret.cloud import FakeBackend, LogNotifier, token_key  # noqa: E402
from fireturret.config import CloudCfg  # noqa: E402


class _Hw:
    def __init__(self):
        self.limits = {"pan": [0.0, 180.0], "tilt": [0.0, 10.0]}
        self.angles = [90.0, 5.0]
        self.tracked = []
        self.holds = 0
        self.pump_on = False

    def get_angles(self):
        return tuple(self.angles)

    def hold(self):
        self.holds += 1

    def track(self, pan=None, tilt=None, reason=""):
        self.tracked.append((pan, tilt, reason))

    def pump(self, on, quiet=False):
        self.pump_on = on


def _link(db=None):
    db = db or FakeBackend()
    cfg = CloudCfg(enabled=True, device_id="t1")
    link = TrackerLink(cfg, home=(90, 5), auto_pump=False, backend=db, notifier=LogNotifier())
    link.bridge.stop.set()           # khong chay luong mang nen: test tu goi bridge.step(t)
    link.start()
    return link, db


def _cmd(db, cid, cmd, **args):
    import time

    body = {"cmd": cmd, "ts": int(time.time() * 1000), "by": "u1"}
    if args:
        body["args"] = args
    db.set(f"devices/t1/control/commands/{cid}", body)


def test_doi_che_do_va_xoay_tay_trong_gioi_han():
    link, db = _link()
    hw = _Hw()
    _cmd(db, "c1", "jog", dpan=10)               # dang tu dong -> bo qua
    link.poll(hw, 0.0)
    assert link.mode == "auto" and not hw.tracked
    _cmd(db, "c2", "manual")
    _cmd(db, "c3", "jog", dpan=10, dtilt=1)
    _cmd(db, "c4", "jog", dpan=10, dtilt=9)       # tilt vuot 10 -> kep
    link.poll(hw, 0.1)
    assert link.mode == "manual" and hw.holds == 1
    assert hw.tracked[-1][:2] == (110.0, 10.0)
    _cmd(db, "c5", "goto", pan=500, tilt=-3)
    _cmd(db, "c6", "home")
    link.poll(hw, 0.2)
    assert hw.tracked[-2][:2] == (180.0, 0.0)
    assert hw.tracked[-1][:2] == (90.0, 5.0)
    _cmd(db, "c7", "arm")                          # lenh cua ban cu, khong co trong danh sach
    _cmd(db, "c8", "auto")
    link.poll(hw, 0.3)
    assert link.mode == "auto"


def test_giu_de_phun_het_han_va_dung_khan():
    link, db = _link()
    hw = _Hw()
    _cmd(db, "a", "manual")
    _cmd(db, "b", "spray_hold", s=1.5)
    link.poll(hw, 10.0)
    assert link.manual_spray(10.0) and link.manual_spray(11.4)
    assert not link.manual_spray(11.6)             # khong ai lam moi -> tat
    _cmd(db, "c", "spray_hold", s=99)              # s bi kep ve 2 s
    link.poll(hw, 20.0)
    assert link.manual_spray(21.9) and not link.manual_spray(22.1)
    hw.pump_on = True
    _cmd(db, "d", "estop")
    link.poll(hw, 21.0)
    assert link.mode == "stop" and not hw.pump_on and not link.manual_spray(21.0)


def test_do_manh_relay_phun_ngat_quang():
    link, db = _link()
    db.set("devices/t1/control/settings/pump_level", 30)
    assert link.level == 30 and abs(link.on_time() - 0.6) < 1e-9
    on = [link.relay_output(True, t / 10, 0.0) for t in range(40)]   # 4 s, buoc 0,1 s
    assert sum(on) == 12                           # 2 chu ky x 0,6 s
    assert not link.relay_output(False, 0.1, 0.0)
    db.set("devices/t1/control/settings/pump_level", 0)               # kep toi thieu 10% (0,3 s)
    assert link.level == 10 and abs(link.on_time() - 0.3) < 1e-9
    db.set("devices/t1/control/settings/pump_level", 100)
    assert all(link.relay_output(True, t / 10, 0.0) for t in range(40))


def test_tu_phun_tu_web_va_gia_tri_ban_dau():
    db = FakeBackend()
    cfg = CloudCfg(enabled=True, device_id="t1")
    link = TrackerLink(cfg, home=(90, 5), auto_pump=True, backend=db, notifier=LogNotifier())
    link.bridge.stop.set()
    link.start()
    assert db.get("devices/t1/control/settings/auto_pump") is True     # --pump ghi gia tri ban dau
    db.set("devices/t1/control/settings/auto_pump", False)
    assert link.auto_pump is False


def test_trang_thai_va_bao_chay_mot_lan():
    link, db = _link()
    db.set(f"fcmTokens/u1/{token_key('tok')}", {"token": "tok"})
    hw = _Hw()
    t = 0.0
    sent = link.bridge.notifier.sent
    for i in range(120):                           # 12 s thay lua lien tuc
        t += 0.1
        link.poll(hw, t)
        link.observe(t, True)
        link.publish({"state": "TRACK", "pan": 50.0, "present": True, "hotspots": [[50.0, 6.0, 1]]})
        link.bridge.step(t)
    st = db.get("devices/t1/status")
    assert st["kind"] == "tracker" and st["state"] == "TRACK" and st["label"] == "Đang bám lửa"
    assert st["mode"] == "auto" and st["hotspots"] == [[50.0, 6.0, 1]]
    assert st["alarm"] == "ALERTED"
    assert [m["data"]["kind"] for m in sent] == ["fire"]


def _bao_chay(link, hw, t, n=70):
    for _ in range(n):                             # 7 s thay lua lien tuc -> bao chay
        t += 0.1
        link.poll(hw, t)
        link.observe(t, True)
        link.publish({"state": "TRACK"})
        link.bridge.step(t)
    return t


def test_coi_bat_khi_bao_chay_tat_bang_nut_web():
    link, db = _link()
    hw = _Hw()
    assert link.buzzer is False
    t = _bao_chay(link, hw, 0.0)
    assert link.buzzer is True and db.get("devices/t1/status")["buzzer"] is True
    _cmd(db, "z1", "buzzer_off")                   # dung duoc ca o che do tu dong
    link.poll(hw, t)
    assert link.buzzer is False and link.mode == "auto"
    t = _bao_chay(link, hw, t)                     # cung su co, lua van chay -> KHONG keu lai
    assert link.buzzer is False


def test_coi_tat_khi_dung_khan_va_khi_het_lua():
    link, db = _link()
    hw = _Hw()
    t = _bao_chay(link, hw, 0.0)
    assert link.buzzer
    _cmd(db, "e1", "estop")
    link.poll(hw, t)
    assert link.mode == "stop" and link.buzzer is False
    # su co moi sau khi het lua -> keu lai; het lua du clear_s -> tu tat
    for _ in range(int(link.cfg.alarm.clear_s * 10) + 5):
        t += 0.1
        link.observe(t, False)
    _cmd(db, "e2", "auto")
    link.poll(hw, t)
    t = _bao_chay(link, hw, t)
    assert link.buzzer
    for _ in range(int(link.cfg.alarm.clear_s * 10) + 5):
        t += 0.1
        link.observe(t, False)
    assert link.buzzer is False
