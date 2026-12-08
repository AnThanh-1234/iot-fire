# -*- coding: utf-8 -*-
"""
Chạy fire_tracker.py THẬT trên Mac/PC không có webcam, model hay GPIO, để thử web app.

  python tools/demo_pc.py              # nối Firebase Emulator (bash webapp/run-emulator.sh trước)
  python tools/demo_pc.py --firebase   # nối dự án Firebase thật (firebase_config.json)

Thay đúng 2 thứ bằng bản giả, còn lại (radar, PID, bộ nhớ lửa, bơm, cầu nối web) là code gốc:
  - Camera: vẽ "căn phòng" theo góc servo hiện tại; ngọn lửa là đốm cam nhấp nháy ở một hướng cố định
  - AI: tìm đốm sáng màu lửa, chậm cố ý ~4 khung/s như YOLO trên Pi

Kịch bản lặp lại mỗi 120 s:
   10-45 s : lửa ở PAN 50°         -> phải báo 1 lần (sau 5 s thấy lửa liên tục)
   47-50 s : lửa tắt 3 s rồi bùng lại -> vẫn là sự cố cũ, không báo lại
   50-60 s : lửa tiếp tục
   85-88 s : lửa thoáng qua 3 s ở PAN 140° -> KHÔNG báo
"""

import os
import sys
import threading
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import fire_tracker as ft  # noqa: E402

T0 = time.time()
HW = {}


def fire_world(t):
    """(pan, tilt) của ngọn lửa trong thế giới giả, hoặc None nếu không cháy."""
    k = (t - T0) % 120
    if 10 <= k < 47 or 50 <= k < 60:
        return 50.0 + 4 * np.sin(k / 3), 86.0
    if 85 <= k < 88:
        return 140.0, 84.0
    return None


class FakeHardware(ft.Hardware):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        HW["hw"] = self


class FakeCamera:
    def __init__(self, index, width, height):
        self.w, self.h = width, height
        rng = np.random.default_rng(1)
        # "tường" 360° có hoạ tiết để thấy rõ servo đang quay
        self.px = width / ft.CAM_HFOV                       # điểm ảnh / độ
        self.W = int((180 + ft.CAM_HFOV) * self.px) + 2     # tường đủ cho PAN 0..180 ± nửa góc nhìn
        self.wall = cv2.GaussianBlur((rng.random((height, self.W)) * 90 + 20).astype(np.uint8), (0, 0), 6)
        for x in range(0, self.W, int(15 * self.px)):     # vạch mỗi 15°
            cv2.line(self.wall, (x, 0), (x, height), 70, 1)
        self.frame, self.frame_id = None, 0
        self.cond = threading.Condition()
        self.running = True
        threading.Thread(target=self._loop, daemon=True).start()

    def _render(self):
        hw = HW.get("hw")
        pan, tilt = hw.get_angles() if hw else (ft.PAN_HOME, ft.TILT_HOME)
        x0 = int(min(max(pan * self.px, 0), self.W - self.w))
        g = self.wall[:, x0:x0 + self.w]
        img = cv2.merge([g, (g * 0.95).astype(np.uint8), (g * 0.9).astype(np.uint8)])
        f = fire_world(time.time())
        if f:
            ex = (f[0] - pan) / (ft.PAN_DIR * ft.CAM_HFOV)
            ey = (f[1] - tilt) / (ft.TILT_DIR * ft.CAM_VFOV)
            cx, cy = int(self.w / 2 + ex * self.w), int(self.h / 2 + ey * self.h)
            r = int(14 + 4 * np.sin(time.time() * 13))
            cv2.ellipse(img, (cx, cy), (r, int(r * 1.6)), 0, 0, 360, (0, 90, 255), -1)
            cv2.ellipse(img, (cx, cy + 4), (r // 2, r), 0, 0, 360, (80, 230, 255), -1)
        cv2.putText(img, "DEMO MAC (camera gia)", (5, self.h - 28), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150, 150, 150), 1)
        return img

    def _loop(self):
        while self.running:
            img = self._render()
            with self.cond:
                self.frame, self.frame_id = img, self.frame_id + 1
                self.cond.notify_all()
            time.sleep(1 / 25)

    def read(self, last_id, timeout=2.0):
        with self.cond:
            self.cond.wait_for(lambda: self.frame_id != last_id, timeout)
            if self.frame_id == last_id:
                return last_id, None
            return self.frame_id, self.frame

    def release(self):
        self.running = False


class FakeDetector:
    class_names = ["fire"]
    backend = "demo (lọc màu thay YOLO)"

    def __init__(self, conf):
        self.conf = conf

    def detect(self, frame):
        time.sleep(0.22)                                  # ~4 khung/s như YOLO trên Pi
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        m = cv2.inRange(hsv, (0, 120, 200), (35, 255, 255))
        n, _, stats, _ = cv2.connectedComponentsWithStats(m)
        out = []
        for i in range(1, n):
            x, y, w, h, area = stats[i]
            if area > 40:
                out.append((int(x), int(y), int(x + w), int(y + h), float(min(0.95, 0.55 + area / 2000)), "fire"))
        return out


def main():
    ft.Hardware = FakeHardware
    ft.Camera = FakeCamera
    ft.load_detector = lambda pt, conf, imgsz, force_torch=False: FakeDetector(conf)
    argv = sys.argv[1:]
    if "--firebase" not in argv and "--emulator" not in argv:
        argv.append("--emulator")
    sys.argv = [os.path.join(HERE, "fire_tracker.py"), "--no-display", "--no-log-file", *argv]
    print("[DEMO] Lửa giả: 10-45 s và 50-60 s ở PAN 50°, thoáng qua 85-88 s ở PAN 140° (lặp mỗi 120 s)")
    ft.main()


if __name__ == "__main__":
    main()
