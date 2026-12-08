#!/bin/bash
# Bật / tắt app điện thoại "Thử servo vòi phun" trên Pi (cổng 8090).
#   bash ~/cuoiky/servo_app/chay_app.sh start|stop|restart|status
cd "$(dirname "$0")"
PIDF=app.pid
PY="${PY:-$HOME/fire-env/bin/python}"   # doi duoc: PY=python3 APP_ARGS=--mock (thu tren may tinh)
alive() { [ -f $PIDF ] && kill -0 "$(cat $PIDF)" 2>/dev/null; }
start() {
  alive && { echo "App đang chạy (PID $(cat $PIDF))"; return; }
  setsid nohup "$PY" -u server.py $APP_ARGS > ../logs/servo_app.out 2>&1 < /dev/null &
  echo $! > $PIDF; sleep 1.5
  alive && echo "Đã bật app (PID $(cat $PIDF)) -> http://$(hostname -I | awk '{print $1}'):8090" \
        || { echo "App không chạy được, xem log:"; tail -5 ../logs/servo_app.out; }
}
stop() {
  alive && { kill -TERM "$(cat $PIDF)"; for i in 1 2 3 4 5; do alive || break; sleep 1; done; echo "Đã tắt app"; } || echo "App không chạy"
  rm -f $PIDF
}
case "$1" in
  stop) stop ;;
  restart) stop; start ;;
  status) alive && echo "App đang chạy (PID $(cat $PIDF))" || echo "App không chạy"; tail -3 ../logs/servo_app.out 2>/dev/null ;;
  *) start ;;
esac
