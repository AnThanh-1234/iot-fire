#!/usr/bin/env bash
# Cài đặt trên Raspberry Pi (Raspberry Pi OS Bookworm/Bullseye). Chạy trong thư mục đã giải nén:
#   bash scripts/install-pi.sh            # cài thư viện + tạo .venv
#   bash scripts/install-pi.sh --service  # thêm: tự chạy khi khởi động (systemd, có --firebase)
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
DIR="$(pwd)"

echo "==> [1/4] Thư viện hệ thống (OpenCV, numpy, gpiozero) qua apt"
sudo apt-get update -qq
sudo apt-get install -y python3-venv python3-pip python3-opencv python3-numpy python3-gpiozero python3-lgpio || \
sudo apt-get install -y python3-venv python3-pip python3-opencv python3-numpy python3-gpiozero

echo "==> [2/4] Môi trường Python .venv (dùng chung OpenCV/gpiozero của hệ thống)"
[ -d .venv ] || python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r requirements.txt
# onnxruntime giúp YOLO nhanh hơn OpenCV DNN; không có bản cho máy thì fire_tracker tự dùng OpenCV DNN
.venv/bin/python -m pip install -q onnxruntime || echo "   (bỏ qua onnxruntime: không có bản cho máy này -> dùng OpenCV DNN)"
.venv/bin/python -m pip install -q rpi-hardware-pwm || true

echo "==> [3/4] Kiểm tra"
.venv/bin/python - <<'EOF'
import cv2, numpy, firebase_admin
print("   OpenCV", cv2.__version__, "| numpy", numpy.__version__, "| firebase-admin", firebase_admin.__version__)
try:
    import gpiozero; print("   gpiozero", gpiozero.__version__)
except Exception as e:
    print("   CHƯA có gpiozero:", e)
EOF
.venv/bin/python tests/run_tests.py >/dev/null && echo "   Test: TẤT CẢ ĐẠT" || echo "   Test: CÓ LỖI (chạy .venv/bin/python tests/run_tests.py để xem)"
[ -f firebase_config.json ] || { cp firebase_config.example.json firebase_config.json; echo "   Đã tạo firebase_config.json -> HÃY ĐIỀN (xem README)"; }
[ -f firebase-key.json ] || echo "   CHƯA có firebase-key.json (tải từ Firebase console, chép vào $DIR)"
ls *.pt *.onnx >/dev/null 2>&1 || echo "   Chưa có model: lần chạy đầu fire_tracker tự tải fire_yolov5s.pt (hoặc chép model cũ vào $DIR)"

if [ "${1:-}" = "--service" ]; then
  echo "==> [4/4] Dịch vụ systemd 'fire-tracker' (tự chạy khi bật Pi)"
  sudo tee /etc/systemd/system/fire-tracker.service >/dev/null <<EOF
[Unit]
Description=Fire tracker (YOLO + servo + bom) + web app Firebase
After=network-online.target
Wants=network-online.target

[Service]
User=$USER
WorkingDirectory=$DIR
ExecStart=$DIR/.venv/bin/python -u $DIR/fire_tracker.py --firebase --no-display \$EXTRA_ARGS
Environment=EXTRA_ARGS=
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
  sudo systemctl daemon-reload
  sudo systemctl enable fire-tracker
  echo "   Bật:   sudo systemctl start fire-tracker"
  echo "   Xem:   journalctl -u fire-tracker -f"
  echo "   Thêm cờ (vd --servo hwpwm --pump): sudo systemctl edit fire-tracker -> [Service] Environment=EXTRA_ARGS=--servo hwpwm"
else
  echo "==> [4/4] Bỏ qua systemd (thêm --service nếu muốn tự chạy khi bật Pi)"
fi
echo "==> Xong. Chạy thử: bash scripts/run.sh"
