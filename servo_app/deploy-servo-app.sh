#!/usr/bin/env bash
# Nạp app điện thoại "Thử servo vòi phun" lên Pi và bật nó.
#   bash servo_app/deploy-servo-app.sh [user@host] [--autostart]
# Mặc định ioteam@172.20.10.6. Chép servo_app/ vào ~/cuoiky/servo_app (thư mục MỚI, không đụng code của bạn),
# chạy nền bằng ~/fire-env/bin/python, cổng 8090. Mở trên điện thoại: http://<ip-pi>:8090
# --autostart: thêm 1 dòng @reboot vào crontab của user ioteam (không cần sudo) để app tự chạy khi bật Pi.
set -euo pipefail
TARGET="ioteam@172.20.10.6"; AUTO=0
for a in "$@"; do case "$a" in --autostart) AUTO=1 ;; *) TARGET="$a" ;; esac; done
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "==> $TARGET:~/cuoiky/servo_app"
ssh "$TARGET" "mkdir -p ~/cuoiky/servo_app ~/cuoiky/logs"
scp -q "$SRC/servo_app/server.py" "$SRC/servo_app/index.html" "$SRC/servo_app/chay_app.sh" "$TARGET:cuoiky/servo_app/"
ssh "$TARGET" "~/fire-env/bin/python -m py_compile ~/cuoiky/servo_app/server.py && bash ~/cuoiky/servo_app/chay_app.sh restart"
if [ "$AUTO" = 1 ]; then
  ssh "$TARGET" '( crontab -l 2>/dev/null | grep -v "servo_app/chay_app.sh" ; echo "@reboot sleep 20 && bash \$HOME/cuoiky/servo_app/chay_app.sh start" ) | crontab - && echo "   Tự chạy khi bật Pi: BẬT (crontab @reboot)"'
fi
IP=$(ssh "$TARGET" "hostname -I | awk '{print \$1}'")
echo "==> Xong. Mở trên điện thoại: http://$IP:8090"
