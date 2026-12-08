# Robot chữa cháy: fire_tracker + web app Firebase (đồ án IoT)

Raspberry Pi + webcam + YOLOv5 dùng để phát hiện lửa. Hai servo PAN/TILT bám theo lửa, bơm 365 được bật qua relay.
Web app cho phép xem camera và thông số, chọn **tự động / điều khiển tay / dừng**, chỉnh độ mạnh vòi, và **nhận thông báo cháy**.
Thông báo chỉ gửi khi AI thấy lửa liên tục 5 giây, và mỗi đám cháy chỉ gửi 1 lần.

```
fire_tracker.py            chương trình chính (YOLO, radar, PID, bộ nhớ lửa, bơm); thêm --firebase để bật web
firebase_link.py           cầu nối Pi <-> Firebase (lệnh từ web, thông số, ảnh, báo cháy)
fireturret/                alarm.py (đếm 5 s) + cloud.py (chống gửi trùng) + config.py
firebase_config.example.json   mẫu cấu hình -> chép thành firebase_config.json
scripts/install-pi.sh      cài trên Pi (apt + .venv + firebase-admin [+ systemd])
scripts/run.sh             chạy
tools/add_member.py        cấp quyền dùng web cho một email
tools/demo_pc.py           chạy thử trên máy tính không cần camera/GPIO (camera + YOLO giả)
webapp/                    trang web (Firebase Hosting) + luật bảo mật Realtime Database
tests/                     python tests/run_tests.py
```

## 1. Đưa lên Pi

**Cách A, chép thẳng file zip:**
```bash
scp fire-tracker-web.zip ioteam@IoTeam.local:~
```
```bash
ssh ioteam@IoTeam.local
unzip fire-tracker-web.zip && cd fire-tracker-web
```

**Cách B, qua git:** giải nén trên máy tính, rồi `git init && git add . && git commit -m "fire tracker web"` và push lên GitHub, sau đó `git clone` trên Pi.
`.gitignore` đã chặn sẵn `firebase-key.json`, `firebase_config.json`, model `*.pt/*.onnx`, `logs/` và `.venv/`. Khoá bí mật không bao giờ bị đưa lên git.

Nếu đã có model từ trước (ví dụ ở `~/cuoiky`), chép sang để khỏi tải lại và khỏi phải chuyển đổi sang ONNX:
```bash
cp ~/cuoiky/fire_yolov5s.pt ~/cuoiky/fire_yolov5s_*.onnx ~/fire-tracker-web/ 2>/dev/null; cp ~/cuoiky/servo_limits.json ~/fire-tracker-web/ 2>/dev/null; true
```

## 2. Cài đặt (trên Pi, một lần)

```bash
bash scripts/install-pi.sh
```

Script cài OpenCV, numpy và gpiozero qua apt, tạo `.venv` dùng chung các thư viện đó, cài `firebase-admin` (và `onnxruntime` nếu có bản cho Pi), rồi chạy test.
Muốn Pi tự chạy chương trình mỗi lần bật thì chạy `bash scripts/install-pi.sh --service`.

## 3. Tạo dự án Firebase (một lần, trên máy tính)

1. Vào https://console.firebase.google.com, chọn **Add project**.
2. **Authentication → Sign-in method**: bật **Email/Password**. Sau đó vào *Settings → User actions* và bỏ tick *Enable create (sign-up)*.
3. **Realtime Database → Create database**: chọn vùng **Singapore**, chế độ *locked*.
4. **Project settings → General → Your apps → `</>`**: chép `firebaseConfig` vào `webapp/public/firebase-config.js`.
5. **Project settings → Cloud Messaging → Web Push certificates → Generate key pair**: dán khoá vào `vapidKey` trong file vừa sửa ở bước 4.
6. **Project settings → Service accounts → Generate new private key**: đổi tên tệp tải về thành `firebase-key.json` rồi chép vào thư mục này trên Pi.
   **Không** gửi tệp này cho ai và không đưa lên git.
7. Trên Pi, sửa `firebase_config.json`: điền `database_url` (lấy ở trang Realtime Database), `project_id` và `app_url` = `https://<id-dự-án>.web.app`.
8. Đẩy web và luật bảo mật lên Firebase (từ máy tính có Node 18+, chạy trong thư mục `webapp/`):
   ```bash
   npx firebase-tools login
   ```
   ```bash
   npx firebase-tools use --add
   ```
   ```bash
   npx firebase-tools deploy --only hosting,database
   ```
9. Cấp quyền dùng web cho từng email (trên Pi):
   ```bash
   .venv/bin/python tools/add_member.py --email ban@gmail.com --create
   ```

## 4. Chạy

```bash
bash scripts/run.sh --servo hwpwm
```

- Các cờ của bản gốc vẫn dùng được như cũ: `--pump`, `--imgsz 256`, `--servo hwpwm|pigpio|gpiozero`, `--no-display` và các cờ khác.
- `--pump` là giá trị ban đầu của nút “Tự phun khi khoá mục tiêu”. Sau đó bật/tắt được trên web.
- Muốn chạy y như bản gốc, không có web: `bash scripts/run.sh --no-firebase`.
- Mở `https://<id-dự-án>.web.app`, đăng nhập, rồi bấm **Bật thông báo trên máy này**. Trên iPhone, trước tiên phải *Chia sẻ → Thêm vào MH chính* rồi mở trang từ biểu tượng đó (iOS 16.4 trở lên).
- Nếu đã cài `--service`: bật bằng `sudo systemctl start fire-tracker`, xem log bằng `journalctl -u fire-tracker -f`.

## Web app làm được gì

| | |
|---|---|
| **Tự động** | Như bản gốc: quét radar 0–180°, thấy lửa thì bám bằng PID, khoá mục tiêu, và phun nếu bật “tự phun” |
| **Điều khiển tay** | Xoay bằng nút ◀▶▲▼ hoặc thanh trượt PAN/TILT (TILT mặc định 80°–120°), ⌂ đưa vòi về PAN 90° / TILT 90° theo giới hạn đang dùng. **Giữ** nút để phun. Mất mạng thì bơm tự tắt sau 1,5 s |
| **Dừng / DỪNG KHẨN** | Servo đứng yên, bơm tắt. AI vẫn chạy và vẫn báo cháy |
| **Độ mạnh** | Relay chỉ có bật/tắt, nên dưới 100% là phun ngắt quãng theo chu kỳ 2 s (30% = phun 0,6 s rồi nghỉ 1,4 s) |
| **Thông số** | Trạng thái, độ tin cậy AI, khoá x/8, hướng lửa, góc servo hiện tại → đích, chỗ từng có lửa, thời gian bơm, FPS, nhiệt độ CPU, radar hướng vòi, nhật ký 40 dòng |

**Chống gửi trùng thông báo:**
- Phải thấy lửa ≥ 5 s mới báo. Mất hình dưới 1 s vẫn tính là liên tục.
- Lửa tắt rồi bùng lại trong 30 s vẫn tính là sự cố cũ.
- Pi khởi động lại giữa lúc đang cháy (trong vòng 5 phút) thì nhận lại sự cố cũ, không báo mới.
- Mất mạng thì gửi lại với cùng mã sự cố, nên chỉ một lần gửi thành công.
- Một trình duyệt chỉ nhận 1 bản.

Các ngưỡng nằm ở mục `alarm` trong `firebase_config.json`.

## Chạy thử trên máy tính (không cần Pi, không cần tài khoản Firebase)

Cần Node 18+ và Java 11+.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt opencv-python-headless numpy
```
```bash
cd webapp && bash run-emulator.sh
```
```bash
.venv/bin/python tools/add_member.py --emulator --email demo@fireturret.test --create --password demo1234
```
```bash
.venv/bin/python tools/demo_pc.py
```

Mở http://localhost:5055 rồi đăng nhập bằng `demo@fireturret.test` / `demo1234`. Demo chạy đúng vòng lặp của `fire_tracker.py`, chỉ thay camera và YOLO bằng bản giả: một ngọn lửa ở PAN 50° cháy trong giây 10–60 của mỗi vòng 120 s.

## Chân GPIO (như bản gốc)

PAN = GPIO 12 (chân 32), TILT = GPIO 13 (chân 33), cả khi chạy thường lẫn `--servo hwpwm`. Còi = GPIO 18 (chân 12). Relay bơm = GPIO 27.
Có web app thì relay luôn được khởi tạo (bơm vẫn tắt), để chế độ tay bật được bơm.

## Hạn mức miễn phí (gói Spark)

Ảnh 320×240 gửi khoảng 2 khung/giây, ≈ 75 MB cho mỗi giờ có một người xem. Hạn mức 10 GB/tháng đủ khoảng 130 giờ xem. Pi chỉ gửi ảnh khi có người đang mở trang.
