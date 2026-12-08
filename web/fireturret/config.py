"""Cau hinh: mac dinh hop ly + ghi de bang config.json. Ghi nguoc duoc (sau hieu chuan)."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field, fields, is_dataclass
from pathlib import Path
from typing import Optional

from .alarm import AlarmCfg

log = logging.getLogger(__name__)


@dataclass
class CameraCfg:
    source: str = "0"             # "0" = /dev/video0 ; hoac duong dan video de thu
    width: int = 640
    height: int = 480
    fps: int = 30
    hfov_deg: float = 60.0        # goc nhin ngang cua webcam (xem README cach do)
    pitch_offset_deg: float = -8.0  # truc camera chuc xuong so voi truc vong (bu do rot cua tia)
    latency_s: float = 0.08       # tre tu luc chup den luc xu ly
    rotate: int = 0
    flip: bool = False
    loop_file: bool = True
    v4l2: dict = field(default_factory=dict)  # vd {"auto_exposure": 1, "exposure_time_absolute": 80}


@dataclass
class ServoCfg:
    channel: int = 0              # kenh PWM phan cung: 0 = GPIO18, 1 = GPIO19
    center_us: float = 1500.0     # xung tai goc 0 (sau "Dat goc 0")
    us_per_deg: float = 11.1      # MG996R: ~500..2500 us cho ~180 do -> do lai (README)
    direction: int = 1            # -1 neu servo quay nguoc chieu quy uoc
    min_deg: float = -80.0
    max_deg: float = 80.0


@dataclass
class GimbalCfg:
    pwm_chip: Optional[int] = None  # None = tu tim /sys/class/pwm/pwmchip*
    period_ns: int = 20_000_000     # 50 Hz
    max_speed_dps: float = 120.0    # gioi han toc do quay -> do giat, do sut ap
    deadband_deg: float = 0.25
    home_pan: float = 0.0
    home_tilt: float = -20.0
    pan: ServoCfg = field(default_factory=lambda: ServoCfg(channel=0, min_deg=-80, max_deg=80))
    tilt: ServoCfg = field(default_factory=lambda: ServoCfg(channel=1, min_deg=-60, max_deg=35))


@dataclass
class PumpCfg:
    gpio: int = 17                # BCM17 = chan 11 -> cong MOSFET
    active_high: bool = True
    enabled: bool = True          # False = CHAY KHO: khong bat bom that (thu tren ban)
    max_burst_s: float = 8.0      # phun lien tuc toi da roi nghi de nhin lai
    pause_s: float = 1.0
    max_incident_s: float = 60.0  # tong thoi gian phun 1 su co -> qua thi KHOA AN TOAN
    test_max_s: float = 2.0       # nut "bom thu" toi da
    pwm_hz: float = 500.0         # 0 = chi bat/tat (khong chinh manh nhe); >0 = bam xung MOSFET
    min_duty: float = 0.35        # duoi muc nay bom 12 V khong quay noi -> muc 1% van = 35%
    manual_level: int = 70        # do manh khi phun tay tu web (0..100), web chinh duoc
    auto_level: int = 100         # do manh khi tu dong phun: GIU 100 vi v tia da hieu chuan o 100%


@dataclass
class InputsCfg:
    flame_gpio: Optional[int] = None    # cam bien lua hong ngoai (DO), vd 27
    flame_active_low: bool = True       # module LM393: co lua -> keo xuong 0
    water_gpio: Optional[int] = None    # phao muc nuoc, vd 22 (noi GND khi dong)
    water_ok_when_closed: bool = True
    require_flame_sensor: bool = False  # True = BAT BUOC cam bien IR cung bao moi phun


@dataclass
class DetectCfg:
    proc_width: int = 320
    r_min: int = 150
    crcb_min: int = 25
    y_min: int = 110
    core_y: int = 230
    use_means: bool = True
    min_area_px: int = 20           # o do phan giai xu ly (320 px ngang)
    base_lift: float = 0.08         # nham cao hon day blob 8% chieu cao
    flicker_delta: int = 12
    flicker_alpha: float = 0.25
    flicker_dilate: int = 5
    flicker_min_frames: int = 6
    flicker_min: float = 0.05       # lua that thuong 0.1-0.4; vat tinh ~0
    max_blobs: int = 5


@dataclass
class AimCfg:
    mount_h: Optional[float] = 1.5  # m, do cao vong so voi san; None = khong dung mo hinh san
    default_dist: float = 3.0       # m, khi khong suy ra duoc khoang cach
    jet_speed: float = 9.0          # m/s HIEU DUNG -> hieu chuan bang phat ban thu
    pan_trim: float = 0.0
    tilt_trim: float = 0.0
    max_launch_deg: float = 30.0    # ngoai tam -> phong o goc nay
    aim_tol_deg: float = 2.0
    aim_settle_s: float = 0.25
    gate_deg: float = 8.0           # cua so bam dam lua
    sweep_amp_deg: float = 2.0      # bien do quet quat TOI THIEU khi phun
    sweep_max_deg: float = 8.0
    sweep_v_unc: float = 0.10       # gia dinh v hieu chuan sai +-10% -> quet du phu
    sweep_extra_deg: float = 1.0    # + sai so lap rap / servo
    sweep_hz: float = 0.8


@dataclass
class ScanCfg:
    tilt_levels: list = field(default_factory=lambda: [-12.0, -32.0])  # goc VONG khi quet
    pan_step_deg: Optional[float] = None  # None = 0.8 x HFOV
    settle_s: float = 0.35
    look_s: float = 0.8
    confirm_s: float = 1.5
    confirm_ratio: float = 0.6
    ignore_s: float = 60.0          # vat bi loai (khong nhap nhay) -> bo qua 60 s
    lost_grace_s: float = 1.5
    out_s: float = 2.0              # khong thay lua 2 s khi dang phun -> coi nhu tat
    extra_after_out_s: float = 2.0  # phun them de chac
    verify_s: float = 3.0


@dataclass
class WebCfg:
    host: str = "0.0.0.0"
    port: int = 8080
    token: str = ""                 # dat chuoi bat ky -> phai mo ?k=<token>


@dataclass
class CloudCfg:
    enabled: bool = False
    credentials: str = "firebase-key.json"   # khoa service account (Firebase console > Project settings)
    database_url: str = ""                   # https://<du-an>-default-rtdb.<vung>.firebasedatabase.app
    project_id: str = ""
    device_id: str = "turret1"
    app_url: str = ""                        # https://<du-an>.web.app -> bam thong bao mo trang nay
    fcm: bool = True                         # False = khong gui thong bao that (chi ghi log)
    live_fps: float = 2.0                    # anh truc tiep qua Firebase (chi khi co nguoi xem)
    live_width: int = 400
    live_quality: int = 60
    status_s: float = 1.0
    stale_cmd_s: float = 15.0                # lenh den muon hon muc nay -> bo (tru dung khan)
    alarm: AlarmCfg = field(default_factory=AlarmCfg)


@dataclass
class Config:
    camera: CameraCfg = field(default_factory=CameraCfg)
    gimbal: GimbalCfg = field(default_factory=GimbalCfg)
    pump: PumpCfg = field(default_factory=PumpCfg)
    inputs: InputsCfg = field(default_factory=InputsCfg)
    detect: DetectCfg = field(default_factory=DetectCfg)
    aim: AimCfg = field(default_factory=AimCfg)
    scan: ScanCfg = field(default_factory=ScanCfg)
    web: WebCfg = field(default_factory=WebCfg)
    cloud: CloudCfg = field(default_factory=CloudCfg)
    arm_on_start: bool = False      # True SAU khi da hieu chuan xong
    data_dir: str = "data"
    loop_hz: float = 50.0
    path: Optional[str] = field(default=None, repr=False)


def _merge(obj, data: dict, prefix: str = "") -> None:
    names = {f.name for f in fields(obj)}
    for key, val in data.items():
        if key.startswith("_"):
            continue  # cho phep "_ghi_chu"
        if key not in names or key == "path":
            log.warning("Bo qua khoa la trong config: %s%s", prefix, key)
            continue
        cur = getattr(obj, key)
        if is_dataclass(cur) and isinstance(val, dict):
            _merge(cur, val, f"{prefix}{key}.")
        else:
            setattr(obj, key, val)


def load(path: Optional[str]) -> Config:
    cfg = Config()
    if path and Path(path).exists():
        with open(path, encoding="utf-8") as f:
            _merge(cfg, json.load(f))
        cfg.path = str(path)
    elif path:
        log.warning("Khong thay %s -> dung mac dinh", path)
        cfg.path = str(path)
    return cfg


def save(cfg: Config, path: Optional[str] = None) -> str:
    out = path or cfg.path or "config.json"
    data = asdict(cfg)
    data.pop("path", None)
    tmp = Path(str(out) + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(out)
    return str(out)
