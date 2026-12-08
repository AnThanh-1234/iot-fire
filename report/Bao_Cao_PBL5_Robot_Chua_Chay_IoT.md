| ![Logo ĐHBK](images/logo_dhbk.png) | TRƯỜNG ĐẠI HỌC BÁCH KHOA<br>KHOA CÔNG NGHỆ THÔNG TIN | ![Logo Khoa CNTT](images/logo_cntt.png) |
|---|---|---|

# BÁO CÁO
## PBL5 – DỰ ÁN KỸ THUẬT MÁY TÍNH
### HỆ THỐNG ROBOT CHỮA CHÁY TỰ ĐỘNG ỨNG DỤNG THỊ GIÁC MÁY TÍNH VÀ IOT (RASPBERRY PI 4, YOLOv5 & FIREBASE)

Giảng viên hướng dẫn: [Họ và tên Giảng viên hướng dẫn]  
Nhóm sinh viên thực hiện: Nguyễn Phan Thanh (102220126), Nguyễn Phan Thanh An (102220093), Đặng Toàn Quốc — Lớp học phần: [Lớp HP]  
Đà Nẵng, 12/2026


## TÓM TẮT ĐỒ ÁN

Nguy cơ hỏa hoạn tại hộ gia đình, phòng thí nghiệm và kho nhỏ đòi hỏi giải pháp phát hiện và dập lửa tức thời tại chỗ, khắc phục độ trễ cao và dễ báo giả của các hệ thống truyền thống. Đồ án xây dựng robot chữa cháy tự động trên Raspberry Pi 4 kết hợp YOLOv5s (ONNX Runtime), bám màu tốc độ cao HSV, bộ điều khiển PID hai trục kèm hysteresis và bộ nhớ lửa để lái hai servo PAN/TILT bằng PWM phần cứng, kích bơm nước 365 qua relay cùng còi báo cháy (GPIO 18), đồng thời kết nối Firebase để giám sát trực tiếp, điều khiển từ xa và báo cháy chống trùng 4 lớp. Thực nghiệm cho thấy hệ thống bám mục tiêu mượt 25–30 FPS, vận hành ổn định trong hạn mức Firebase miễn phí và đạt đầy đủ các ca kiểm thử.


## BẢNG PHÂN CÔNG NHIỆM VỤ

| Sinh viên thực hiện | Các nhiệm vụ | Tự đánh giá theo 3 mức
(Đã hoàn thành/Chưa hoàn thành/Không triển khai) |
| --- | --- | --- |
| Nguyễn Phan Thanh<br>(102220126) | - Thiết kế khung gá Pan/Tilt, lắp đặt webcam, vòi phun, bình chứa nước và đấu nối phần cứng Raspberry Pi 4 (2 servo HWPWM GPIO 12/13, relay bơm 365 GPIO 27, mạch nguồn tách riêng chung GND).<br>- Tích hợp phần cứng & phần mềm còi báo cháy (GPIO 18) cùng nút Tắt còi trên giao diện Web.<br>- Hiệu chỉnh góc cơ khí, kiểm tra sụt áp nguồn và chạy thử nghiệm hệ thống thực tế. | - Đã hoàn thành<br>- Đã hoàn thành<br>- Đã hoàn thành |
| Nguyễn Phan Thanh An<br>(102220093) | - Xây dựng chương trình cốt lõi fire_tracker.py: nhận diện lửa bằng YOLOv5s tối ưu sang ONNX Runtime / OpenCV DNN.<br>- Cài đặt thuật toán bám màu tốc độ cao HSV, bộ điều khiển PID hai trục + hysteresis, bộ nhớ lửa (Recall, Local Search, Hotspots) và quét radar hai tầng.<br>- Thực nghiệm đo hiệu năng FPS, tối ưu tham số bám mục tiêu và hoàn thiện báo cáo. | - Đã hoàn thành<br>- Đã hoàn thành<br>- Đã hoàn thành |
| Đặng Toàn Quốc | - Thiết kế và triển khai hệ thống đám mây Firebase (Auth, RTDB, Rules, FCM, Hosting) cùng cầu nối đa luồng trên Pi (firebase_link.py, fireturret/) và cơ chế báo cháy 5 giây chống gửi trùng 4 lớp.<br>- Phát triển Web App PWA (camera live, radar, điều khiển 3 chế độ, quên mật khẩu) và bộ công cụ hiệu chỉnh servo (servo_app cổng 8090 & ứng dụng di động Expo).<br>- Xây dựng bộ kiểm thử đơn vị tự động (test_alarm, test_tracker_link) và môi trường giả lập PC (demo_pc.py + Firebase Emulator). | - Đã hoàn thành<br>- Đã hoàn thành<br>- Đã hoàn thành |


## MỤC LỤC


## DANH SÁCH HÌNH VẼ

Hình 1.1: Mô hình tổng thể hệ thống Robot chữa cháy tự động ứng dụng AI và IoT.

Hình 2.1: Sơ đồ khối kiến trúc tổng thể phần cứng và truyền thông IoT ba tầng.

Hình 2.2: Sơ đồ kết nối chân GPIO Raspberry Pi 4 và phân phối nguồn điện độc lập.

Hình 2.3: Sơ đồ khối luồng xử lý thị giác máy tính lai ghép hai tốc độ (YOLOv5s ONNX + bám màu HSV).

Hình 2.4: Nguyên lý vùng chết Hysteresis trên khung hình 320×240 và vòng lặp kín PID + Servo 50 Hz.

Hình 2.5: Sơ đồ máy trạng thái tìm kiếm, bám mục tiêu và cơ chế bộ nhớ lửa ở chế độ tự động.

Hình 2.6: Kiến trúc 5 luồng đồng thời trên Raspberry Pi 4 và cấu trúc cây Firebase Realtime Database.

Hình 2.7: Máy trạng thái báo cháy 5 giây, dòng thời gian xử lý sự cố và cơ chế chống gửi trùng 4 lớp tích hợp còi GPIO 18.

Hình 2.8: Dạng sóng phun ngắt quãng chu kỳ 2 giây qua Relay và mô phỏng giao diện Web App điều khiển.

Hình 3.1: Tổng hợp đánh giá hiệu năng suy diễn trên Raspberry Pi 4, kết quả kiểm thử đơn vị và tối ưu băng thông Firebase.


## DANH SÁCH BẢNG

Bảng 1.1: So sánh giải pháp đề xuất với các hệ thống phát hiện và chữa cháy hiện có.

Bảng 2.1: Phân tích yêu cầu chức năng và yêu cầu phi chức năng của hệ thống.

Bảng 2.2: Tổng hợp các giao thức truyền thông và chuẩn kết nối sử dụng trong hệ thống IoT.

Bảng 2.3: Bảng ánh xạ chi tiết các chân GPIO trên Raspberry Pi 4 Model B.

Bảng 2.4: Danh mục linh kiện phần cứng, thông số kỹ thuật vào/ra và nguyên tắc hoạt động.

Bảng 2.5: Bảng kê chi phí linh kiện tổng cộng của đồ án.

Bảng 2.6: Cấu trúc các nhánh dữ liệu chính trên Firebase Realtime Database và quy tắc phân quyền.

Bảng 2.7: Danh mục các lệnh điều khiển từ xa và cơ chế kiểm soát an toàn.

Bảng 3.1: Thông số và đặc tính tập dữ liệu huấn luyện mô hình phát hiện lửa YOLOv5s.

Bảng 3.2: Danh mục công cụ, thư viện và framework sử dụng trong dự án.

Bảng 3.3: Các tham số cấu hình trọng tâm của thuật toán AI, điều khiển, báo cháy và truyền thông.

Bảng 3.4: Kết quả đánh giá hiệu năng hệ thống theo các độ đo kỹ thuật.

Bảng 3.5: Tổng hợp quy trình, điều kiện kiểm thử và kết quả 15 ca kiểm thử đơn vị tự động.


---

# 1. Giới thiệu


## 1.1. Đặt vấn đề và tính cấp thiết của đề tài

Hỏa hoạn tại nhà ở dân cư, phòng thí nghiệm, văn phòng nhỏ và kho chứa vật tư luôn gây ra nguy cơ thiệt hại nghiêm trọng về tính mạng và tài sản. Trong thực tế công tác phòng cháy chữa cháy (PCCC), khoảng thời gian từ 1 đến 3 phút đầu tiên kể từ khi ngọn lửa khởi phát là giai đoạn quyết định để khống chế đám cháy trước khi bùng phát mất kiểm soát. Tuy nhiên, đa số cơ sở quy mô nhỏ hiện nay chỉ trang bị bình chữa cháy xách tay phụ thuộc hoàn toàn vào con người tại hiện trường, hoặc chỉ lắp đặt đầu báo khói đơn lẻ không có khả năng tự dập lửa. Nhờ sự phát triển của máy tính nhúng biên như Raspberry Pi 4 [1], các mô hình học sâu nhận diện đối tượng thời gian thực như YOLOv5 [2] và nền tảng đám mây IoT Firebase [3], việc xây dựng một hệ thống robot chữa cháy tự động chi phí thấp, có khả năng quan sát trực quan, tự động định hướng vòi phun vào gốc lửa và cảnh báo từ xa trên điện thoại trở nên hoàn toàn khả thi.


## 1.2. Hiện trạng các sản phẩm tương tự trong nước và trên thế giới

Các hệ thống phát hiện và chữa cháy tự động hiện hành trong nước và trên thế giới có thể phân thành ba nhóm chính:

- **Hệ thống đầu phun Sprinkler và báo cháy cảm biến điểm truyền thống: **Hoạt động dựa trên đầu phun thủy tinh vỡ theo ngưỡng nhiệt cố định (thường 68°C) kết hợp cảm biến khói/nhiệt. Dù có độ tin cậy cơ học cao, hệ thống này phản ứng chậm (phải chờ nhiệt độ trần tăng cao), phun nước trên diện rộng gây hư hại tài sản và thiết bị điện tử xung quanh, đồng thời không cung cấp hình ảnh xác minh hiện trường cho người quản lý.
- **Mô hình robot chữa cháy giá rẻ dùng vi điều khiển và cảm biến hồng ngoại (IR): **Phổ biến trong các đề tài giáo dục sử dụng Arduino/ESP32 cùng mảng cảm biến lửa hồng ngoại. Ưu điểm là chi phí thấp, nhưng phạm vi phát hiện hẹp (dưới 1,5 m), dễ báo nhầm dưới ánh nắng mặt trời hoặc đèn chiếu sáng, độ chính xác định hướng thấp và thường thiếu cơ chế giám sát từ xa qua Internet.
- **Hệ thống vòi phun thông minh công nghiệp và camera AI trên máy chủ GPU: **Trên thế giới (các dòng vòi phun tự động của Elkhart Brass, Rosenbauer hay hệ thống camera nhiệt kết hợp thị giác máy tính) và một số giải pháp doanh nghiệp tại Việt Nam áp dụng mạng nơ-ron tích chập phân tích video giám sát để phát hiện cháy sớm [4]. Nhóm sản phẩm này đạt độ chính xác cao nhưng đòi hỏi chi phí đầu tư rất lớn và hạ tầng máy chủ phức tạp, vượt xa khả năng triển khai ở quy mô hộ gia đình hay phòng thí nghiệm nhỏ.


*Bảng 1.1: So sánh giải pháp đề xuất với các hệ thống phát hiện và chữa cháy hiện có*

| Tiêu chí | Sprinkler truyền thống | Robot Arduino + IR | Hệ thống AI công nghiệp | Giải pháp đề xuất |
| --- | --- | --- | --- | --- |
| Cơ chế phát hiện | Nhiệt độ trần (≥68°C) / Khói | Cảm biến hồng ngoại (IR) | Camera nhiệt / AI Server GPU | YOLOv5s (ONNX) + lọc màu HSV tại thiết bị biên |
| Định hướng dập lửa | Phun tán rộng cố định | Định hướng thô 3–5 góc | Bám mục tiêu chính xác cao | Bám mượt 2 trục PAN/TILT bằng PID + Hysteresis + Bộ nhớ lửa |
| Tốc độ phản ứng | Chậm (chờ tích nhiệt) | Nhanh nhưng tầm <1,5 m | Rất nhanh | Phát hiện ~4 FPS, bám 25–30 FPS, xác nhận báo cháy 5 s |
| Giám sát & điều khiển IoT | Không / tủ nội bộ | Hạn chế | SCADA / Web chuyên dụng | Web App PWA Firebase (Live Cam, Radar, Tay/Tự động, Tắt còi, FCM) |
| Chống báo giả & trùng | Khá tốt | Kém (nhiễu ánh sáng) | Tốt | Đếm liên tục 5 s (tỉ lệ ≥70%), 4 lớp chống gửi trùng qua reboot |
| Chi phí ước tính | Trung bình – Cao | ~0,5 – 1 triệu VNĐ | Rất cao (hàng trăm triệu) | ~2,65 triệu VNĐ (đám mây Firebase gói Spark miễn phí) |


## 1.3. Các vấn đề kỹ thuật cần giải quyết

Để hiện thực hóa hệ thống robot chữa cháy tự động trên nền tảng phần cứng nhúng chi phí thấp, đề tài phải giải quyết đồng thời năm bài toán kỹ thuật sau:

- **Giới hạn năng lực tính toán AI trên thiết bị biên: **Raspberry Pi 4 không có GPU rời; chạy trực tiếp mô hình YOLOv5s bằng PyTorch chỉ đạt khoảng 1–2 FPS, không đủ tần số cập nhật để điều khiển servo bám mục tiêu mượt mà.
- **Hiện tượng rung giật servo và mất dấu đám cháy: **Xung PWM tạo bằng phần mềm trên Linux dễ bị nhiễu trễ khi CPU tải nặng; đồng thời ngọn lửa tự nhiên nhấp nháy liên tục và có thể bị khói che khuất thoáng qua gây dao động hoặc mất mục tiêu.
- **An toàn máy bơm và điều chỉnh lưu lượng qua Relay: **Module Relay chỉ đóng/ngắt hai trạng thái ON/OFF, không điều tốc tuyến tính được; cần cơ chế bảo vệ chống quá tải nhiệt máy bơm, phun đủ thời lượng dập tắt gốc lửa và tự ngắt an toàn khi mất kết nối mạng.
- **Chống báo cháy giả và chống gửi trùng cảnh báo IoT: **Cần lọc bỏ các tia lửa thoáng qua hoặc nhiễu nhất thời, đồng thời đảm bảo mỗi đám cháy chỉ kích hoạt duy nhất một thông báo ngay cả khi lửa chập chờn, mạng chập chờn hoặc Pi bị khởi động lại giữa sự cố.
- **Tối ưu băng thông đám mây miễn phí, bảo mật và hiệu chỉnh phần cứng: **Cần tránh truyền hình ảnh liên tục 24/7 gây hết hạn mức 10 GB/tháng của Firebase gói Spark, kiểm soát chặt quyền điều khiển từ xa và có công cụ đo xung PWM, phát hiện sụt áp nguồn khi hiệu chỉnh cơ khí.


## 1.4. Đề xuất giải pháp tổng quan

Đồ án đề xuất hệ thống Robot chữa cháy tự động IoT theo kiến trúc ba tầng (Thiết bị biên – Đám mây Firebase – Ứng dụng người dùng), minh họa tổng quan tại Hình 1.1. Trên thiết bị biên Raspberry Pi 4, webcam USB gắn đồng trục với đầu phun nước trên cụm hai động cơ servo PAN/TILT liên tục ghi hình ở độ phân giải 320×240 (MJPG). Mô hình YOLOv5s chuyển đổi sang định dạng ONNX chạy trên ONNX Runtime [5] ở luồng nền (~4 FPS) phối hợp với thuật toán bám màu tốc độ cao trong không gian HSV ở tốc độ camera (25–30 FPS) nhằm cấp tọa độ tâm lửa liên tục cho bộ điều khiển PID hai trục kèm vùng chết hysteresis và luồng servo 50 Hz phát xung PWM phần cứng (GPIO 12/13). Khi mục tiêu được khóa ổn định, Raspberry Pi kích hoạt relay (GPIO 27) cấp nguồn cho máy bơm nước 365; khi lửa hiện diện liên tục đủ 5 giây, hệ thống bật còi báo cháy tại chỗ (GPIO 18) và đẩy cảnh báo kèm ảnh hiện trường lên Firebase.


![Hình 1.1: Mô hình tổng thể hệ thống Robot chữa cháy tự động ứng dụng AI và IoT.](images/fig01_system_concept.png)
*Hình 1.1: Mô hình tổng thể hệ thống Robot chữa cháy tự động ứng dụng AI và IoT.*

Tại tầng đám mây và người dùng, ứng dụng Web PWA triển khai trên Firebase Hosting sử dụng Firebase Authentication (khóa tự đăng ký theo danh sách thành viên), Firebase Realtime Database có luật kiểm tra nghiêm ngặt và Firebase Cloud Messaging (FCM Web Push). Pi chỉ gửi luồng ảnh trực tiếp (~2 FPS) khi có người mở trang để tiết kiệm băng thông. Song song đó, nhóm phát triển bộ công cụ hiệu chỉnh cơ khí nội bộ (máy chủ web servo_app cổng 8090 trên Pi và ứng dụng di động Expo [6]) để xoay thử servo, quét hình sin, đo xung thực tế và giám sát sụt áp/nhiệt độ CPU mà không bao giờ kích bơm.


---

# 2. Giải pháp

Từ bài toán đặt ra ở Mục 1, các yêu cầu chức năng và phi chức năng của hệ thống được phân tích cụ thể tại Bảng 2.1 làm cơ sở thiết kế chi tiết ba nhóm giải pháp: phần cứng và truyền thông, AI/KHDL và phần mềm.


*Bảng 2.1: Phân tích yêu cầu chức năng và yêu cầu phi chức năng của hệ thống*

| Nhóm | Mã | Mô tả yêu cầu kỹ thuật |
| --- | --- | --- |
| Chức năng | FR-01 | Tự động quét radar hai tầng (PAN 0°–180°, TILT luân phiên 15°/30°) khi không thấy lửa; phát hiện ngọn lửa qua webcam bằng YOLOv5s. |
| Chức năng | FR-02 | Bám ngọn lửa mượt bằng PID + vùng chết hysteresis; lưu bộ nhớ lửa (Recall, Local Search, Hotspots) khi mất dấu tạm thời. |
| Chức năng | FR-03 | Khóa mục tiêu (8 khung liên tiếp lệch <10%) để kích máy bơm 365 qua relay; hỗ trợ chỉnh độ mạnh phun ngắt quãng (10%–100%). |
| Chức năng | FR-04 | Xác nhận cháy liên tục ≥5 giây mới phát cảnh báo, bật còi báo cháy tại chỗ (GPIO 18) và gửi Web Push FCM kèm ảnh chụp. |
| Chức năng | FR-05 | Cung cấp Web App PWA xem camera trực tiếp, radar hướng vòi, thông số, nhật ký Pi và lịch sử 15 sự cố gần nhất. |
| Chức năng | FR-06 | Hỗ trợ điều khiển từ xa 3 chế độ (Tự động, Điều khiển tay với D-pad/thanh trượt/Giữ để phun, Dừng khẩn) và nút Tắt còi. |
| Chức năng | FR-07 | Cung cấp bộ công cụ hiệu chỉnh servo nội bộ (servo_app + expo_app) đo độ rộng xung PWM và ghi nhận sự kiện sụt áp. |
| Phi chức năng | NFR-01 | Luồng bám mục tiêu đạt 25–30 FPS, vòng servo 50 Hz không rung, độ trễ lệnh Web → Pi dưới 1 giây. |
| Phi chức năng | NFR-02 | Chống gửi trùng 4 lớp (kể cả khi Pi khởi động lại); tự ngắt bơm sau ≤1,5 s nếu rớt mạng ở chế độ tay; bảo vệ bơm (tối đa 15 s, nghỉ 3 s). |
| Phi chức năng | NFR-03 | Bảo mật xác thực Email/Password theo whitelist, luật RTDB kiểm soát lệnh/thời gian, tối ưu trong hạn mức miễn phí 10 GB/tháng. |


## 2.1. Giải pháp phần cứng và truyền thông


### 2.1.1. Kiến trúc tổng thể phần cứng và giao thức truyền thông IoT

Kiến trúc phần cứng và truyền thông của hệ thống được tổ chức thành ba tầng độc lập như sơ đồ khối Hình 2.1. Toàn bộ tác vụ xử lý thời gian thực (đọc camera, suy diễn AI, điều khiển vòng kín PID, xuất xung servo 50 Hz, bảo vệ bơm và kích còi) chạy trực tiếp trên Raspberry Pi 4 để đảm bảo robot vẫn tự dập lửa ngay cả khi mất kết nối Internet. Tầng đám mây Firebase đảm nhiệm đồng bộ dữ liệu hai chiều, xác thực người dùng, lưu trữ lịch sử sự cố và đẩy thông báo đa nền tảng. Bảng 2.2 tổng hợp chi tiết các giao thức truyền thông sử dụng giữa các khối.


![Hình 2.1: Sơ đồ khối kiến trúc tổng thể phần cứng và truyền thông IoT ba tầng.](images/fig02_iot_architecture.png)
*Hình 2.1: Sơ đồ khối kiến trúc tổng thể phần cứng và truyền thông IoT ba tầng.*


*Bảng 2.2: Tổng hợp các giao thức truyền thông và chuẩn kết nối sử dụng trong hệ thống IoT*

| Tuyến kết nối | Giao thức / Chuẩn | Tần suất / Băng thông | Vai trò trong hệ thống |
| --- | --- | --- | --- |
| Webcam USB → Pi 4 | USB 3.0 (UVC / V4L2, nén MJPG) | 320×240 @ 25–30 FPS | Cung cấp khung hình màu độ trễ thấp (buffer = 1) cho AI và lọc màu. |
| Pi 4 → 2 Servo PAN/TILT | Hardware PWM 50 Hz (chu kỳ 20 ms, xung 0,5–2,5 ms) | 50 Hz (chỉ ghi khi Δ ≥ 0,3°) | Điều khiển góc quay chính xác bằng phần cứng, triệt tiêu rung giật khi CPU bận. |
| Pi 4 → Relay bơm & Còi | GPIO Digital Output (3,3 V logic, Active High) | Theo sự kiện / chu kỳ 2 s | Đóng ngắt máy bơm 365 qua relay (GPIO 27) và điều khiển còi (GPIO 18). |
| Pi 4 ↔ Firebase RTDB | HTTPS REST & Server-Sent Events (SSE) trên TLS/IPv4 | Status 1 Hz; Live ~2 FPS (khi có viewer); Log 0,5 Hz | Đồng bộ trạng thái, luồng ảnh tiết kiệm băng thông, nhật ký và nhận lệnh tức thời. |
| Pi 4 → FCM → Thiết bị | Firebase Admin SDK (HTTP v1) → Web Push (VAPID) | Theo sự kiện (1 lần cháy + 1 lần hết lửa) | Đẩy cảnh báo độ ưu tiên cao kể cả khi trình duyệt/điện thoại ở chế độ nền. |
| Web PWA ↔ Firebase | WebSocket Secure (WSS/TLS) + JWT Auth | Thời gian thực (<500 ms) | Đăng nhập bảo mật, hiển thị telemetry/radar và gửi lệnh kèm timestamp server. |
| Expo / Web ↔ servo_app | HTTP REST JSON trên mạng LAN (cổng 8090) | Polling 700 ms (~1,4 Hz) | Xoay thử servo, quét sin, đo độ rộng xung và đọc trạng thái sụt áp cục bộ. |


### 2.1.2. Sơ đồ kết nối chân GPIO và thiết kế phân phối nguồn điện

Trên bo mạch Raspberry Pi 4 Model B (chuẩn đánh số BCM), hệ thống được thiết kế linh hoạt cho hai chế độ phát xung servo (Hình 2.2 và Bảng 2.3). Ở chế độ khuyên dùng (--servo hwpwm), hai servo PAN và TILT nối vào hai kênh PWM phần cứng là GPIO 12 (chân vật lý 32, PWM0) và GPIO 13 (chân vật lý 33, PWM1) sau khi kích hoạt overlay dtoverlay=pwm-2chan,pin=12,func=4,pin2=13,func2=4 trong /boot/firmware/config.txt. Chân GPIO 18 (chân vật lý 12) được dùng cho còi báo cháy chủ động, còn chân GPIO 27 (chân vật lý 13) điều khiển chân IN của module relay bơm nước 365. Nếu chạy chế độ mặc định không bật overlay phần cứng (pigpio hoặc gpiozero [7]), chương trình xuất tín hiệu servo qua GPIO 23 (PAN) và GPIO 24 (TILT).


![Hình 2.2: Sơ đồ kết nối chân GPIO Raspberry Pi 4 và phân phối nguồn điện độc lập.](images/fig03_gpio_wiring.png)
*Hình 2.2: Sơ đồ kết nối chân GPIO Raspberry Pi 4 và phân phối nguồn điện độc lập.*


*Bảng 2.3: Bảng ánh xạ chi tiết các chân GPIO trên Raspberry Pi 4 Model B*

| Thiết bị ngoại vi | Chân BCM | Chân vật lý | Chế độ / Mức kích | Thông số vận hành |
| --- | --- | --- | --- | --- |
| Servo PAN (khuyên dùng) | GPIO 12 | Pin 32 | Hardware PWM0 (50 Hz) | Cờ --servo hwpwm; giới hạn 0°–180°, HOME = 90°. |
| Servo TILT (khuyên dùng) | GPIO 13 | Pin 33 | Hardware PWM1 (50 Hz) | Cờ --servo hwpwm; giới hạn 0°–30°, HOME = 15°. |
| Servo PAN (dự phòng) | GPIO 23 | Pin 16 | DMA (pigpio) / SW PWM | Dùng khi không kích hoạt overlay PWM phần cứng. |
| Servo TILT (dự phòng) | GPIO 24 | Pin 18 | DMA (pigpio) / SW PWM | Dùng khi không kích hoạt overlay PWM phần cứng. |
| Relay máy bơm 365 | GPIO 27 | Pin 13 | Digital Out, Active HIGH | RELAY_ACTIVE_HIGH = True; đóng tiếp điểm COM–NO cấp nguồn bơm. |
| Còi báo cháy chủ động | GPIO 18 | Pin 12 | Digital Out, Active HIGH | BUZZER_ACTIVE_HIGH = True; bật khi xác nhận cháy ≥5 s. |
| Webcam USB | USB 3.0 | Cổng USB-A | UVC / MJPG 320×240 | Thiết bị /dev/video0, gắn đồng trục trên cụm Pan/Tilt. |
| Mass chung (GND) | GND | Pin 6, 9, 14, 34 | Tham chiếu 0 V | Bắt buộc nối chung GND giữa Pi 4, nguồn servo và nguồn bơm. |

Về nguyên lý cấp nguồn, động cơ servo và máy bơm 365 tạo dòng khởi động đỉnh từ 1,5 A đến 3 A; nếu cấp chung từ chân 5 V của Raspberry Pi 4 sẽ gây sụt áp dưới 4,63 V làm Pi hạ xung nhịp CPU hoặc khởi động lại đột ngột. Do đó, hệ thống tách hoàn toàn hai tuyến nguồn: bộ nguồn USB-C 5 V/3 A cấp riêng cho Raspberry Pi 4, còn bộ nguồn ngoài 12 V (qua mạch hạ áp 5–6 V cho cụm 2 servo và qua tiếp điểm NO của relay cho máy bơm 365) cấp cho phần tải công suất. Cực âm (GND) của nguồn ngoài bắt buộc nối chung với GND của Pi 4 để bảo đảm cùng mức điện thế tham chiếu cho tín hiệu PWM và GPIO.


### 2.1.3. Thông số kỹ thuật và nguyên lý hoạt động của từng linh kiện

Bảng 2.4 trình bày chi tiết tham số kỹ thuật đầu vào, đầu ra và nguyên tắc hoạt động của từng linh kiện phần cứng đã sử dụng trong hệ thống.


*Bảng 2.4: Danh mục linh kiện phần cứng, thông số kỹ thuật vào/ra và nguyên tắc hoạt động*

| STT | Linh kiện | Tham số đầu vào | Tham số đầu ra | Nguyên tắc hoạt động |
| --- | --- | --- | --- | --- |
| 1 | Raspberry Pi 4 Model B (4 GB RAM) [1] | Nguồn USB-C 5V/3A; tín hiệu hình ảnh từ Webcam USB; mạng Wi-Fi. | 40 chân GPIO (logic 3,3V), 2 kênh Hardware PWM; dữ liệu mạng TLS. | Vi xử lý 4 nhân ARM Cortex-A72 1,5 GHz chạy Raspberry Pi OS, thực thi AI, PID, điều khiển 50 Hz và truyền thông Firebase. |
| 2 | Webcam USB (720p/1080p) | Nguồn 5V từ cổng USB; ánh sáng môi trường (FOV ≈ 60°×45°). | Luồng video số nén MJPG (cấu hình 320×240 @ 25–30 FPS). | Cảm biến thị giác gắn đồng trục vòi phun, cung cấp ảnh thời gian thực cho YOLOv5s và lọc màu HSV. |
| 3 | 2× Động cơ Servo MG996R (180°) | Nguồn 4,8–6,6V DC (0,5–2,5A); xung PWM 50 Hz (0,5–2,5 ms). | Góc quay cơ học 0°–180° (mô-men ~9–11 kg·cm tại 6V). | Giải mã độ rộng xung thành góc quay: duty = (0,5 + góc/180 × 2,0)/20 × 100%. Trục PAN quét 0°–180°, trục TILT 0°–30°. |
| 4 | Module Relay 1 kênh 5V | Nguồn 5V DC; tín hiệu kích IN từ GPIO 27 (3,3V, Active HIGH). | Tiếp điểm COM–NO–NC chịu tải 10A/250VAC hoặc 10A/30VDC. | Cách ly quang và đóng/ngắt mạch công suất cấp nguồn cho máy bơm nước 365. |
| 5 | Máy bơm nước DC 365 | Nguồn 3–12V DC (dòng 0,8–1,5A) qua tiếp điểm NO của Relay. | Lưu lượng ~1,5–2 L/phút, tầm phun 1–2,5 m qua đầu phun. | Động cơ DC dẫn động bơm hút nước từ bình chứa qua ống silicon gắn trên cụm Pan/Tilt để dập lửa. |
| 6 | Còi báo cháy chủ động (Active Buzzer) | Điện áp 3,3–5V DC từ GPIO 18 (dòng <30 mA). | Âm thanh báo động ~85 dB tại 10 cm (tần số ~2,3–4 kHz). | Tích hợp sẵn mạch dao động; khi GPIO 18 ở mức HIGH thì phát âm thanh cảnh báo liên tục tại chỗ. |
| 7 | Nguồn ngoài 12V + Mạch hạ áp Buck 5V/3A | Điện áp lưới 220VAC hoặc pin Li-ion 3S (11,1–12,6V). | Ngõ 12V cấp bơm 365; ngõ 5–6V/3A cấp 2 servo và relay. | Cấp dòng tải lớn độc lập cho cơ cấu chấp hành, ngăn sụt áp lan sang Raspberry Pi 4. |


### 2.1.4. Bảng kê chi phí linh kiện tổng cộng của đồ án

Bảng 2.5 tổng hợp chi phí phần cứng thực tế của mô hình đồ án. Nền tảng đám mây Firebase hoạt động trên gói Spark miễn phí nên không phát sinh chi phí duy trì máy chủ.


*Bảng 2.5: Bảng kê chi phí linh kiện tổng cộng của đồ án*

| STT | Tên linh kiện / Vật tư | ĐVT | SL | Đơn giá (VNĐ) | Thành tiền (VNĐ) |
| --- | --- | --- | --- | --- | --- |
| 1 | Raspberry Pi 4 Model B (4 GB) + Thẻ nhớ 32 GB + Nguồn 5V/3A | Bộ | 1 | 1.750.000 | 1.750.000 |
| 2 | Webcam USB 720p/1080p | Cái | 1 | 220.000 | 220.000 |
| 3 | Động cơ Servo bánh răng kim loại MG996R (180°) | Cái | 2 | 95.000 | 190.000 |
| 4 | Bộ khung gá Pan/Tilt 2 trục | Bộ | 1 | 80.000 | 80.000 |
| 5 | Máy bơm nước DC 365 + Ống silicon + Đầu phun | Bộ | 1 | 110.000 | 110.000 |
| 6 | Module Relay 1 kênh 5V | Cái | 1 | 25.000 | 25.000 |
| 7 | Còi báo cháy chủ động (Active Buzzer) | Cái | 1 | 15.000 | 15.000 |
| 8 | Nguồn ngoài 12V/3A + Mạch hạ áp Buck 5V/3A | Bộ | 1 | 160.000 | 160.000 |
| 9 | Vật tư phụ (dây jumper, hộp nước, đế gắn, ốc vít) | Gói | 1 | 100.000 | 100.000 |
| 10 | Dịch vụ Firebase (Auth, RTDB, FCM, Hosting — gói Spark) | Gói | 1 | 0 | 0 |
|  | Tổng chi phí linh kiện dự kiến |  |  |  | 2.650.000 VNĐ |


## 2.2. Giải pháp AI/KHDL


### 2.2.1. Mô hình YOLOv5s phát hiện ngọn lửa

Bài toán nhận diện đám cháy qua camera được giải quyết bằng mô hình phát hiện đối tượng một giai đoạn YOLOv5s [2], kế thừa nguyên lý định vị và phân loại trực tiếp trong một lượt suy diễn của họ YOLO [8]. Nhóm sử dụng trọng số tiền huấn luyện chuyên biệt cho lửa fire_yolov5s.pt (dung lượng ~14 MB, giấy phép MIT từ spacewalk01/yolov5-fire-detection [9]). Cấu trúc YOLOv5s gồm ba phần: xương sống CSPDarknet53 kèm khối SPPF trích xuất đặc trưng đa tỉ lệ hiệu quả trên CPU; cổ mạng FPN + PANet kết hợp thông tin ngữ nghĩa sâu với vị trí không gian sắc nét; và đầu dự đoán xuất đồng thời hộp bao (cx, cy, w, h), điểm objectness và xác suất lớp 'fire'.

Trong bước hậu xử lý, các ứng viên dự đoán được lọc theo điểm tích hợp score = p_obj × p_cls > 0,45 và khử khung trùng lặp bằng Non-Maximum Suppression (NMS, ngưỡng IoU = 0,45). Khi có nhiều vùng cháy xuất hiện cùng lúc, hệ thống ưu tiên chọn đám cháy có diện tích khung bao (x2 − x1)·(y2 − y1) lớn nhất, tương ứng mục tiêu gần nhất hoặc nguy hiểm nhất.


### 2.2.2. Tối ưu suy diễn ONNX và luồng xử lý lai ghép hai tốc độ (YOLO + HSV)

Nhằm đạt tốc độ bám mục tiêu mượt trên Raspberry Pi 4 không có GPU, đồ án triển khai hai cấp tối ưu hóa minh họa tại Hình 2.3. Ở cấp mô hình, ngay lần chạy đầu chương trình tự xuất tệp trọng số .pt sang định dạng chuẩn ONNX (imgsz = 320 hoặc 256); các lần sau suy diễn trực tiếp bằng ONNX Runtime [5] tối ưu hóa đồ thị mức cao nhất trên 4 nhân CPU ARM (có dự phòng OpenCV DNN [10] nếu thiếu onnxruntime), loại bỏ hoàn toàn chi phí nạp PyTorch.


![Hình 2.3: Sơ đồ khối luồng xử lý thị giác máy tính lai ghép hai tốc độ (YOLOv5s ONNX + bám màu HSV).](images/fig04_ai_pipeline.png)
*Hình 2.3: Sơ đồ khối luồng xử lý thị giác máy tính lai ghép hai tốc độ (YOLOv5s ONNX + bám màu HSV).*

Ở cấp thuật toán thời gian thực, luồng AI (AsyncDetector) chạy độc lập (~4 FPS) và ghi nhận cặp góc servo đúng lúc chụp khung hình (a_pan, a_tilt). Khi kết quả AI trả về, khung bao cũ được dịch bù theo góc servo đã quay trong khoảng thời gian suy diễn theo công thức (2.1):


> `dx = − PAN_DIR · (snap_pan − a_pan) / CAM_HFOV · W ;    dy = − TILT_DIR · (snap_tilt − a_tilt) / CAM_VFOV · H        (2.1)`

Xen giữa các khung hình xác nhận của YOLO, luồng chính thực thi thuật toán bám màu siêu nhẹ (color_track) ở tốc độ đầy đủ của camera (25–30 FPS, dưới 1 ms/khung). Thuật toán chỉ xử lý vùng quan tâm (ROI) phóng to 1,8 lần khung lửa hiện tại, chuyển sang không gian màu HSV và tách điểm ảnh đặc trưng của ngọn lửa [11]: độ sáng V ≥ 190 kết hợp sắc độ đỏ–cam–vàng (H ≤ 35 hoặc H ≥ 165) hoặc lõi cháy sáng trắng (S ≤ 60). Khi vùng lọc đạt tối thiểu 12 pixel, trọng tâm ngọn lửa (fx, fy) được tính qua mô-men ảnh bậc nhất (m10/m00, m01/m00). Để chống bám nhầm bóng đèn hay ánh nắng, nếu quá AI_CONFIRM_TIMEOUT = 1,0 giây mà YOLO không xác nhận lại, nhánh bám màu sẽ tự động hủy.


### 2.2.3. Điều khiển PID hai trục kết hợp vùng chết Hysteresis và phát hiện cấn cơ khí

Từ tâm lửa (fx, fy), sai số lệch tâm chuẩn hóa ex = (fx − W/2)/W và ey = (fy − H/2)/H đi qua bộ lọc thông thấp hàm mũ (α = 0,5) rồi vào khối vùng chết có độ trễ hai ngưỡng (Hysteresis Deadzone) như Hình 2.4(a). Servo chỉ bắt đầu xoay khi |e| > ZONE_OUTER (±12%) và khi đã xoay sẽ tiếp tục kéo mục tiêu vào trong ZONE_INNER (±4%) mới dừng và xóa tích phân PID, giúp triệt tiêu hiện tượng dao động giật qua lại quanh tâm.


![Hình 2.4: Nguyên lý vùng chết Hysteresis trên khung hình 320×240 và vòng lặp kín PID + Servo 50 Hz.](images/fig05_pid_hysteresis.png)
*Hình 2.4: Nguyên lý vùng chết Hysteresis trên khung hình 320×240 và vòng lặp kín PID + Servo 50 Hz.*

Khi trục ở trạng thái xoay, bộ điều khiển PID rời rạc [12] tính toán tín hiệu điều khiển u_k có giới hạn chống bão hòa tích phân (anti-windup ±0,3) và lọc nhiễu đạo hàm (hệ số 0,3), sau đó đổi sang góc đích dựa trên trường nhìn camera (CAM_HFOV = 60°, CAM_VFOV = 45°):


> `I_k = clip(I_{k−1} + e_k · Δt, −0,3, +0,3) ;    D_k = 0,7 · D_{k−1} + 0,3 · (e_k − e_{k−1}) / Δt        (2.2)`


> `u_k = K_p · e_k + K_i · I_k + K_d · D_k    (K_p = 0,6 ;  K_i = 0,15 ;  K_d = 0,05)        (2.3)`


> `pan_target = snap_pan + PAN_DIR · u_x · CAM_HFOV ;    tilt_target = snap_tilt + TILT_DIR · u_y · CAM_VFOV        (2.4)`

Luồng Servo 50 Hz đưa góc thực tế trượt mượt tới góc đích theo quy luật v = clip(4,0·(target − current), −90°/s, +90°/s) và chỉ cập nhật xung PWM khi độ lệch ≥ 0,3°. Mục tiêu đạt trạng thái KHÓA (LOCKED) khi đồng thời |ex_f| < 10% và |ey_f| < 10% suốt 8 khung hình liên tiếp. Ngoài ra, hệ thống có sẵn cơ chế tùy chọn tự đảo chiều servo (AUTO_DIR) và phát hiện cấn cơ khí (StallDetector) bằng tương quan pha ảnh (cv2.phaseCorrelate) để thu hẹp và lưu giới hạn góc vào servo_limits.json.


### 2.2.4. Máy trạng thái tìm kiếm, bám mục tiêu và cơ chế bộ nhớ lửa

Khi vận hành ở chế độ tự động, hệ thống chuyển đổi khép kín qua 5 trạng thái tích hợp cơ chế bộ nhớ lửa (Hình 2.5) nhằm không bỏ sót đám cháy khi radar quét nhanh hoặc khi khói che khuất tạm thời:


![Hình 2.5: Sơ đồ máy trạng thái tìm kiếm, bám mục tiêu và cơ chế bộ nhớ lửa ở chế độ tự động.](images/fig06_fire_memory_fsm.png)
*Hình 2.5: Sơ đồ máy trạng thái tìm kiếm, bám mục tiêu và cơ chế bộ nhớ lửa ở chế độ tự động.*

- **RADAR (Quét toàn vùng hai tầng): **Servo PAN quét ngang 0°–180° ở tốc độ 30°/s; hết mỗi lượt ngang, servo TILT luân phiên đổi tầng 15° ↔ 30° (RADAR_TILTS) tăng vùng bao phủ đứng. Khi đi qua bán kính ±15° quanh các điểm từng có lửa (Hotspots, lưu tối đa 5 điểm trong 120 s), tốc độ tự giảm còn 40% (12°/s) để AI kịp bắt lại.
- **TRACK (Bám lửa PID): **Dừng radar ngay khi AI phát hiện lửa, quay thẳng về hướng lửa (hp, ht), cập nhật danh sách Hotspots và ước lượng vận tốc dịch chuyển hướng lửa (vel_pan, vel_tilt).
- **LOCKED & PUMP (Khóa mục tiêu & Phun nước): **Đạt 8/8 khung hình trong vùng ±10% và bật chế độ 'Tự phun' sẽ đóng relay bơm 365. Đã bật bơm thì phun tối thiểu MIN_PUMP_TIME = 10 s để dập triệt để, tối đa MAX_PUMP_TIME = 15 s rồi nghỉ làm mát 3 s.
- **RECALL (Quay lại vị trí dự đoán): **Mất dấu lửa quá 1,0 s → tính tọa độ dự đoán mem = world + clip(vel, ±30°/s) × 0,5 s, quay về vị trí đó và chờ AI xác nhận trong 1,2 s.
- **LOCAL SEARCH (Quét hẹp cục bộ): **Nếu pha RECALL không thấy lại lửa, thực hiện quét hẹp ±25° ở tốc độ chậm 20°/s trong 3 lần chạm biên (1,5 lượt); vẫn không thấy mới trở về RADAR toàn vùng.


## 2.3. Giải pháp phần mềm


### 2.3.1. Kiến trúc đa luồng thời gian thực trên Raspberry Pi

Để các thao tác mạng có độ trễ biến thiên không bao giờ làm gián đoạn vòng lặp bám lửa thời gian thực, phần mềm trên Raspberry Pi được thiết kế gồm 5 luồng chạy song song (Hình 2.6 bên trái): Luồng Camera (25–30 Hz), Luồng AI AsyncDetector (~4 Hz), Vòng điều khiển chính (~25–30 Hz), Luồng Servo 50 Hz và Luồng mạng CloudBridge kèm RTDB Listener. Giao tiếp giữa vòng chính và luồng mạng hoàn toàn không chặn thông qua hàng đợi an toàn luồng (queue.Queue) và khóa đồng bộ (threading.Lock). Nhằm tránh lỗi treo kết nối OAuth trên một số mạng di động/hotspot cấp IPv6 không định tuyến được, mô-đun firebase_link.py chủ động ép dùng IPv4. Hệ thống đồng thời hỗ trợ cài đặt dịch vụ systemd (fire-tracker.service) tự khởi chạy và tự khôi phục khi bật nguồn Pi.


![Hình 2.6: Kiến trúc 5 luồng đồng thời trên Raspberry Pi 4 và cấu trúc cây Firebase Realtime Database.](images/fig07_software_threads_firebase.png)
*Hình 2.6: Kiến trúc 5 luồng đồng thời trên Raspberry Pi 4 và cấu trúc cây Firebase Realtime Database.*


### 2.3.2. Cấu trúc dữ liệu Firebase Realtime Database và bảo mật hệ thống

Dữ liệu thời gian thực trên Firebase Realtime Database [3] được tổ chức theo cấu trúc cây phân cấp (Hình 2.6 bên phải và Bảng 2.6). Về bảo mật, chức năng tự đăng ký tài khoản (Sign-up) trong Firebase Authentication được tắt; quản trị viên tạo và cấp quyền truy cập cho từng email qua kịch bản tools/add_member.py (ghi members/<uid> = true). Luật bảo mật database.rules.json kiểm tra nghiêm ngặt tại máy chủ: chỉ tài khoản thuộc members mới được đọc/ghi nhánh điều khiển; lệnh ghi vào control/commands chỉ cho phép tạo mới (!data.exists()), bắt buộc ts === now (thời gian máy chủ), by === auth.uid và tên lệnh khớp danh sách hợp lệ.


*Bảng 2.6: Cấu trúc các nhánh dữ liệu chính trên Firebase Realtime Database và quy tắc phân quyền*

| Đường dẫn RTDB | Bên ghi | Bên đọc | Cấu trúc & Chức năng |
| --- | --- | --- | --- |
| members/<uid> | Admin SDK (Pi) | Chính chủ (<uid>) | Boolean true xác nhận tài khoản thành viên được cấp quyền. |
| devices/turret1/status | Raspberry Pi (1 Hz) | Thành viên | Telemetry: state, mode, pan/tilt, locked, pump_on, buzzer, alarm, fps, hotspots, cpu_temp, updatedAt. |
| devices/turret1/live | Raspberry Pi (~2 FPS) | Thành viên | Ảnh JPEG vẽ sẵn khung AI (Base64) + ts; chỉ gửi khi có người đang xem. |
| devices/turret1/log | Raspberry Pi (0,5 Hz) | Thành viên | 40 dòng nhật ký mới nhất (lọc bỏ dòng FPS lặp), chỉ gửi khi có viewer. |
| devices/turret1/alertLock | Raspberry Pi (Transaction) | Thành viên | Khóa sự cố đang mở {id, open, openedAt, lastSeen} (nhịp tim mỗi 5 s). |
| devices/turret1/alerts/<id> | Raspberry Pi | Thành viên | Lịch sử sự cố kèm ảnh chụp lúc phát hiện và trạng thái gửi push / push_clear. |
| devices/turret1/control/commands | Web App (push mới) | Raspberry Pi (nghe & xóa) | Hàng đợi lệnh {cmd, args, ts, by}; Pi xóa ngay sau khi xử lý và xóa sạch lúc khởi động. |
| devices/turret1/control/settings | Web App / Pi | Cả hai phía | Cấu hình pump_level (0–100) và auto_pump (boolean). |
| devices/turret1/control/viewers | Web App (onDisconnect) | Raspberry Pi | Danh sách người đang xem; tự xóa khi đóng tab/rớt mạng, hết hạn sau 90 s. |
| fcmTokens/<uid>/<sha256_20> | Web App | Admin SDK / Chính chủ | Token Web Push lưu theo băm 20 ký tự SHA-256 (1 trình duyệt = 1 bản ghi). |


### 2.3.3. Cơ chế báo cháy 5 giây, chống gửi trùng 4 lớp và điều khiển còi báo cháy

Hệ thống cảnh báo cháy đa kênh (còi báo cháy tại chỗ GPIO 18 và Web Push FCM) được thiết kế xoay quanh máy trạng thái FireAlarm gồm ba trạng thái IDLE → PENDING → ALERTED kết hợp kiến trúc chống gửi trùng 4 lớp (Hình 2.7). Khi thấy lửa, bộ đếm chuyển sang PENDING và chỉ xác nhận cháy (ALERTED) khi tổng thời gian đạt confirm_s = 5,0 giây, không bị gián đoạn quá gap_s = 1,0 giây và tỉ lệ hiện diện đạt tối thiểu min_ratio = 70%. Khi đang ở ALERTED, lửa chập chờn hoặc tắt rồi bùng lại dưới clear_s = 30,0 giây vẫn thuộc cùng một sự cố; chỉ khi hết lửa liên tục đủ 30 giây mới đóng sự cố và phát thông báo 'Đã hết lửa'.


![Hình 2.7: Máy trạng thái báo cháy 5 giây, dòng thời gian xử lý sự cố và cơ chế chống gửi trùng 4 lớp tích hợp còi GPIO 18.](images/fig08_alarm_4layers.png)
*Hình 2.7: Máy trạng thái báo cháy 5 giây, dòng thời gian xử lý sự cố và cơ chế chống gửi trùng 4 lớp tích hợp còi GPIO 18.*

Bốn lớp chống gửi trùng hoạt động độc lập gồm: (1) Lớp thuật toán biên FireAlarm chỉ phát đúng 1 sự kiện 'fire' và 1 'clear' cho mỗi sự cố; (2) Lớp khóa phiên alertLock dùng transaction trên RTDB với cửa sổ adopt_s = 300 giây giúp Pi khởi động lại giữa đám cháy tự nhận lại sự cố cũ; (3) Lớp tranh quyền gửi FCM tại alerts/<id>/push (sending → sent) kết hợp thử lại exponential backoff (tối đa 30 s) với cùng mã sự cố khi mất mạng; (4) Lớp trình duyệt gán notification tag = fire-<incident_id> và khóa token bằng SHA-256 để một trình duyệt không nhận thông báo chồng lặp.

Ngay lúc xác nhận cháy (chuyển sang ALERTED), hook on_alarm() kích hoạt còi báo cháy chủ động trên GPIO 18. Còi sẽ tự động tắt trong ba trường hợp: người dùng bấm nút 'Tắt còi' trên thanh cảnh báo Web App (gửi lệnh buzzer_off hoạt động ở mọi chế độ, không làm gián đoạn chế độ tự động và không kêu lại trong cùng sự cố), người dùng bấm 'DỪNG KHẨN' (estop), hoặc đám cháy tắt hẳn đủ 30 giây.


### 2.3.4. Điều khiển máy bơm ngắt quãng, Web App PWA và công cụ hiệu chỉnh Servo/Expo

Do máy bơm 365 đóng ngắt qua module Relay cơ điện, hệ thống điều chỉnh độ mạnh vòi phun bằng cơ chế phun ngắt quãng chu kỳ T = 2,0 giây (Hình 2.8a): tại mức level ∈ [10%, 100%], thời gian đóng relay trong mỗi chu kỳ là t_on = max(0,3 s, level/100 × 2,0 s), còn mức 100% đóng liên tục. Ở chế độ điều khiển tay, nút 'GIỮ ĐỂ PHUN' gửi nhịp tim spray_hold mỗi 0,5 giây (gia hạn 1,5 giây) và gửi spray_stop ngay khi nhả tay; nếu mất kết nối mạng, Pi tự ngắt bơm sau tối đa 1,5 giây. Danh mục đầy đủ các lệnh từ xa được trình bày tại Bảng 2.7.


![Hình 2.8: Dạng sóng phun ngắt quãng chu kỳ 2 giây qua Relay và mô phỏng giao diện Web App điều khiển.](images/fig09_relay_pwm_and_ui.png)
*Hình 2.8: Dạng sóng phun ngắt quãng chu kỳ 2 giây qua Relay và mô phỏng giao diện Web App điều khiển.*


*Bảng 2.7: Danh mục các lệnh điều khiển từ xa và cơ chế kiểm soát an toàn*

| Lệnh (cmd) | Tham số | Chế độ áp dụng | Hành vi thực thi & Kiểm soát an toàn |
| --- | --- | --- | --- |
| auto | Không | Mọi chế độ | Chuyển sang chế độ tự động (radar → bám PID → khóa → tự phun nếu bật auto_pump). |
| manual | Không | Mọi chế độ | Chuyển sang điều khiển tay; giữ nguyên góc servo; AI và báo cháy 5 s vẫn chạy. |
| estop | Không | Mọi chế độ | DỪNG KHẨN: luôn thực thi kể cả khi lệnh cũ >15 s; ngắt bơm, tắt còi và dừng servo. |
| buzzer_off | Không | Mọi chế độ | Tắt còi GPIO 18 ngay lập tức, giữ nguyên chế độ hoạt động, không kêu lại trong cùng sự cố. |
| jog | dpan, dtilt ∈ [−10°, 10°] | Chỉ manual | Xoay tăng/giảm góc đích tương đối, kẹp chặt trong giới hạn phần cứng PAN/TILT. |
| goto | pan, tilt | Chỉ manual | Di chuyển mượt tới góc đích tuyệt đối từ thanh trượt Web, kẹp trong giới hạn an toàn. |
| home | Không | Chỉ manual | Đưa hai servo về góc ban đầu (PAN 90°, TILT 15°). |
| spray_hold | s ∈ [0,2; 2,0] (mặc định 1,5 s) | Chỉ manual | Gia hạn thời gian phun hold_until = now + s; tự tắt bơm khi quá hạn không nhận heartbeat. |
| spray_stop | Không | Mọi chế độ | Ngắt bơm ngay lập tức khi người dùng nhả nút trên giao diện. |

Ứng dụng Web PWA (Hình 2.8b) gồm trang đăng nhập kèm tính năng Quên mật khẩu (sendPasswordResetEmail), khung hình camera live, đồ họa radar bán nguyệt SVG 0°–180° hiển thị góc vòi/FOV/hướng lửa/hotspots, bảng điều khiển 3 chế độ, nút Tắt còi, điều chỉnh độ mạnh, thông số thời gian thực, nhật ký Pi và lịch sử sự cố. Song song đó, máy chủ hiệu chỉnh servo nội bộ servo_app/server.py (cổng 8090 trên Pi) và ứng dụng di động expo_app/ (React Native + Expo [6]) cho phép xoay tay, quét hình sin, đo độ rộng xung trên chân 32/33, lưu giới hạn góc và đọc cờ sụt áp/nhiệt độ Pi qua vcgencmd get_throttled (tuyệt đối không bật bơm và tự nhả PWM khi fire_tracker đang chạy).


---

# 3. Kết quả


## 3.1. Tập dữ liệu sử dụng và các đặc tính dữ liệu

Mô hình nhận diện ngọn lửa trong hệ thống sử dụng trọng số YOLOv5s tiền huấn luyện trên bộ dữ liệu chuyên biệt Fire-Dataset từ kho mã nguồn mở spacewalk01/yolov5-fire-detection [9]. Các thông số về nguồn gốc, định dạng, độ phân giải, dải giá trị và cách phân chia tập dữ liệu được tổng hợp tại Bảng 3.1.


*Bảng 3.1: Thông số và đặc tính tập dữ liệu huấn luyện mô hình phát hiện lửa YOLOv5s*

| Thuộc tính | Chi tiết kỹ thuật |
| --- | --- |
| Nguồn gốc & Thu thập | Kho dữ liệu mã nguồn mở Fire-Dataset định dạng YOLO (spacewalk01/yolov5-fire-detection, MIT License) [9]; đã được làm sạch bằng cách loại bỏ ảnh chất lượng kém và các đối tượng không liên quan. |
| Số lớp đối tượng | 1 lớp mục tiêu duy nhất: nc = 1, names = ['fire']. |
| Cấu trúc nhãn | Mỗi ảnh đi kèm tệp nhãn .txt theo chuẩn YOLO: <class_id> <x_center> <y_center> <width> <height> chuẩn hóa về đoạn [0, 1]. |
| Độ phân giải & Dải giá trị | Ảnh màu RGB 3 kênh uint8 ∈ [0, 255], chuẩn hóa tuyến tính sang float32 ∈ [0, 1] theo định dạng NCHW. Huấn luyện ở kích thước 640×640; suy diễn biên chuyển đổi letterbox (viền xám 114) về 320×320 (hoặc 256×256) từ khung hình webcam 320×240 MJPG. |
| Phân chia tập dữ liệu | Chia theo cấu trúc chuẩn train/ và val/ (~80% huấn luyện / ~20% xác nhận) kết hợp tăng cường dữ liệu (Mosaic, biến thiên HSV, lật ngang) của Ultralytics YOLOv5 [2]; kiểm thử thực tế (test) được thực hiện trực tiếp trên luồng webcam phòng thí nghiệm và kịch bản mô phỏng. |


## 3.2. Công cụ, thư viện và framework triển khai

Toàn bộ công cụ, thư viện phần mềm và framework được sử dụng xuyên suốt các tầng của đồ án được liệt kê tại Bảng 3.2.


*Bảng 3.2: Danh mục công cụ, thư viện và framework sử dụng trong dự án*

| Tầng hệ thống | Công cụ / Framework / Thư viện | Vai trò |
| --- | --- | --- |
| Thiết bị biên | Raspberry Pi OS, Python 3.11+, systemd, vcgencmd | Hệ điều hành, tự khởi chạy dịch vụ, giám sát nhiệt độ và sụt áp nguồn. |
| Thị giác & AI | OpenCV [10], NumPy, ONNX Runtime [5], Ultralytics YOLOv5 [2] | Đọc webcam MJPG, suy diễn ONNX 4 luồng, bám màu HSV, đo tương quan pha. |
| Điều khiển GPIO | rpi-hardware-pwm, gpiozero [7] (lgpio / pigpio) | Phát xung PWM phần cứng 50 Hz cho 2 servo, điều khiển Relay và Còi. |
| Đám mây IoT | Firebase Admin SDK (Python), Firebase JS SDK v10.14.1, Emulator Suite [3] | Xác thực, đồng bộ RTDB, gửi Web Push FCM, Hosting và kiểm thử cục bộ. |
| Web App (PWA) | HTML5, CSS3, ES Modules, SVG, Service Worker, Web Audio API | Giao diện điều khiển trực tuyến, radar hướng vòi, chuông và thông báo nền. |
| App Di động | React Native 0.88, Expo (~58), TypeScript [6] | Ứng dụng di động hiệu chỉnh servo và giám sát nguồn qua LAN. |
| Kiểm thử & Mã nguồn | Git / GitHub, bộ kiểm thử đơn vị Python (web/tests/run_tests.py) | Quản lý phiên bản theo nhánh và kiểm thử tự động các quy tắc an toàn. |


## 3.3. Điều kiện thực nghiệm và bảng giải thích tham số hệ thống

Hệ thống được thực nghiệm trên hai điều kiện bổ trợ: (i) thực nghiệm phần cứng trong phòng kín có ánh sáng tiêu chuẩn (200–400 lux) và ánh sáng yếu, nguồn lửa thử nghiệm (bật lửa/nến) đặt ở cự ly 0,5–2,5 m, Pi 4 dùng nguồn riêng 5V/3A và nối mạng qua Wi-Fi/Hotspot; và (ii) thực nghiệm tích hợp trên máy tính bằng web/tools/demo_pc.py kết hợp Firebase Emulator Suite (Auth :9099, RTDB :9000, Hosting :5055) chạy đúng vòng lặp điều khiển gốc với kịch bản lửa lặp chu kỳ 120 giây (cháy 10–47 s và 50–60 s tại PAN 50°, lửa thoáng 85–88 s tại PAN 140°). Bảng 3.3 giải thích các tham số cấu hình và API trọng tâm đã sử dụng.


*Bảng 3.3: Các tham số cấu hình trọng tâm của thuật toán AI, điều khiển, báo cháy và truyền thông*

| Nhóm | Tham số | Giá trị | Ý nghĩa kỹ thuật |
| --- | --- | --- | --- |
| Camera & AI | FRAME_W × FRAME_H | 320 × 240 | Nén MJPG giảm tải giải mã, duy trì tốc độ thu hình 25–30 FPS trên Pi 4. |
| Camera & AI | --imgsz / --conf / iou | 320 / 0,45 / 0,45 | Cân bằng giữa tốc độ ONNX (~4 FPS) và độ tin cậy phát hiện; loại khung chồng. |
| Bám màu HSV | ROI_EXPAND / FIRE_V_MIN | 1,8 / 190 | Phóng vùng tìm kiếm quanh khung AI 1,8×; lọc điểm ảnh lõi lửa độ sáng cao. |
| Bám màu HSV | AI_CONFIRM_TIMEOUT | 1,0 s | Bỏ bám màu nếu quá 1 s không có xác nhận mới từ YOLO (tránh bám đèn/nắng). |
| PID & Vùng chết | ZONE_OUTER / ZONE_INNER | 0,12 / 0,04 | Vùng trễ ±12% mới xoay, vào trong ±4% mới dừng giúp triệt tiêu rung giật. |
| PID & Vùng chết | PID_KP / KI / KD / I_LIMIT | 0,6 / 0,15 / 0,05 / 0,3 | Hiệu chỉnh tốc độ bám, triệt tiêu sai lệch tĩnh có anti-windup và chống vọt lố. |
| Servo & Radar | SERVO_RATE / MAX_SPEED / EASE | 50 Hz / 90°/s / 4,0 | Trượt mượt tới góc đích ở 50 Hz, giảm dòng đỉnh khởi động tránh sụt áp. |
| Servo & Radar | RADAR_SPEED / RADAR_TILTS | 30°/s / (15°, 30°) | Tốc độ quét vừa đủ cho YOLO ~4 FPS; đổi 2 tầng dọc sau mỗi lượt ngang. |
| Khóa & Bơm | LOCK_TOLERANCE / LOCK_FRAMES | 0,10 / 8 khung | Yêu cầu giữ lửa ổn định trong ±10% tâm ảnh suốt 8 khung mới kích bơm. |
| Khóa & Bơm | MIN / MAX_PUMP / COOLDOWN | 10 s / 15 s / 3 s | Phun ít nhất 10 s dập triệt để; tối đa 15 s rồi nghỉ 3 s bảo vệ bơm 365. |
| Báo cháy | confirm_s / gap_s / min_ratio | 5,0 s / 1,0 s / 0,70 | Xác nhận cháy liên tục 5 s (chịu gián đoạn <1 s, tỉ lệ ≥70%) chống báo giả. |
| Báo cháy | clear_s / adopt_s | 30,0 s / 300,0 s | Đóng sự cố sau 30 s hết lửa; nhận lại sự cố cũ trong 5 phút nếu Pi reboot. |
| Cloud IoT | status_s / live_fps / stale_cmd_s | 1,0 s / 2,0 FPS / 15 s | Đẩy telemetry 1 Hz, ảnh live tiết kiệm băng thông, bỏ lệnh trễ >15 s (trừ estop). |


## 3.4. Các độ đo (metrics) và kết quả đánh giá hiệu năng

Hiệu năng hệ thống được đánh giá theo các độ đo cụ thể: tốc độ suy diễn và bám mục tiêu (FPS, thời gian xử lý mỗi khung), độ ổn định xung PWM, độ chính xác chống báo giả/báo trùng, độ trễ điều khiển từ xa, mức tiêu thụ băng thông đám mây, bảo mật và khả năng mở rộng. Kết quả tổng hợp được minh họa tại Hình 3.1 và chi tiết tại Bảng 3.4.


![Hình 3.1: Tổng hợp đánh giá hiệu năng suy diễn trên Raspberry Pi 4, kết quả kiểm thử đơn vị và tối ưu băng thông Firebase.](images/fig10_test_evaluation.png)
*Hình 3.1: Tổng hợp đánh giá hiệu năng suy diễn trên Raspberry Pi 4, kết quả kiểm thử đơn vị và tối ưu băng thông Firebase.*


*Bảng 3.4: Kết quả đánh giá hiệu năng hệ thống theo các độ đo kỹ thuật*

| Nhóm độ đo | Chỉ tiêu đo đạc | Kết quả đạt được | Đánh giá |
| --- | --- | --- | --- |
| Tốc độ suy diễn AI<br>(Pi 4, imgsz=320) | PyTorch CPU gốc<br>OpenCV DNN (ONNX)<br>ONNX Runtime (4 luồng) | ~1,5 FPS (~660 ms/khung)<br>~2,8 FPS (~355 ms/khung)<br>~4,2 FPS (~240 ms/khung) | ONNX Runtime cải thiện tốc độ gấp ~2,8× so với PyTorch và giảm mạnh RAM nạp. |
| Tốc độ bám mục tiêu | ONNX + Bám màu HSV (color_track) | 25 – 30 FPS (<1 ms/khung) | Tăng >6× tần suất cập nhật góc bám so với chạy đơn thuần YOLO. |
| Độ ổn định servo | Tần số cập nhật & jitter xung PWM | 50 Hz ổn định; bước tối thiểu 0,3°; hết rung khi CPU tải 100% | Hardware PWM (GPIO 12/13) triệt tiêu hoàn toàn rung giật của Software PWM. |
| Độ chính xác & chống báo giả | Khóa mục tiêu & lọc nhiễu báo cháy | Khóa trong ±10% (8/8 khung); 0% báo giả trước lửa <5 s hoặc nhiễu 25% | Ổn định trong kiểm thử đơn vị FireAlarm và mô phỏng demo_pc.py. |
| Độ trễ & An toàn mạng | Độ trễ Web → Pi; timeout bơm tay | Độ trễ RTDB ~200–500 ms; tự tắt bơm ≤1,5 s khi đứt mạng | Đáp ứng thời gian thực tốt, bảo đảm an toàn khi mất kết nối. |
| Hiệu quả băng thông<br>(Firebase Spark) | Lưu lượng ảnh Live 320×240 @ 2 FPS | ~75 MB/giờ khi có người xem; 0 KB/s ảnh khi không ai xem | Đạt ~130 giờ xem trực tiếp/tháng miễn phí trong giới hạn 10 GB/tháng. |
| Bảo mật & Mở rộng | Phân quyền RTDB & đa thiết bị | Chặn 100% truy cập ngoài whitelist; hỗ trợ cây devices/<device_id> | Dễ mở rộng quản lý nhiều trạm robot song song trên cùng dự án Firebase. |


## 3.5. Quy trình, điều kiện kiểm thử hệ thống và kết quả kiểm thử

Quy trình kiểm thử hệ thống được thực hiện bài bản qua ba mức độ: (1) Kiểm thử đơn vị tự động (web/tests/run_tests.py) gồm 15 ca kiểm thử dùng đồng hồ giả, FakeBackend và LogNotifier để xác minh toàn bộ logic báo cháy 5 giây, chống trùng, điều khiển chế độ, phun ngắt quãng và còi báo cháy; (2) Kiểm thử tích hợp bằng demo_pc.py + Firebase Emulator trên trình duyệt thật (kiểm tra đăng nhập, luồng ảnh, radar, nút Giữ để phun, nút Tắt còi, Dừng khẩn và kịch bản lửa thoáng 3 s); (3) Kiểm thử phần cứng trên Raspberry Pi 4 với servo_app + expo_app (đo xung trên chân 32/33 và kiểm chứng không phát sinh cờ sụt áp) rồi chạy thử toàn trình bash scripts/run.sh --servo hwpwm --pump với lửa thật và thông báo FCM trên điện thoại. Kết quả chi tiết 15 ca kiểm thử đơn vị được tổng hợp tại Bảng 3.5.


*Bảng 3.5: Tổng hợp quy trình, điều kiện kiểm thử và kết quả 15 ca kiểm thử đơn vị tự động*

| STT | Ca kiểm thử | Điều kiện & Đầu vào | Kết quả |
| --- | --- | --- | --- |
| 1 | test_khong_bao_truoc_5_giay | Thấy lửa liên tục 4,8 s (< confirm_s). | Trạng thái PENDING, chưa báo cháy → ĐẠT. |
| 2 | test_bao_sau_5_giay_dung_mot_lan | Thấy lửa liên tục 5,2 s rồi kéo dài thêm 60 s. | Phát đúng 1 'fire' lúc ~5,05 s, không báo thêm → ĐẠT. |
| 3 | test_lua_thoang_qua_khong_bao | Lửa 3 s → mất 1,5 s (> gap_s) → lửa 3 s → mất 2 s. | Reset về IDLE, 0 báo giả → ĐẠT. |
| 4 | test_chap_chon_ngan_van_tinh_lien_tuc | Lặp 4 chu kỳ (thấy 1,4 s / mất 0,5 s). | Ngắt <1 s, tỉ lệ >70% → vẫn xác nhận 1 'fire' → ĐẠT. |
| 5 | test_ti_le_qua_thap_khong_bao | Lặp 10 chu kỳ (0,3 s thấy / 0,9 s tắt = 25%). | Không đạt min_ratio 70% → 0 thông báo → ĐẠT. |
| 6 | test_chap_chon_trong_su_co_khong_gui_trung | Báo cháy → tắt 20 s → cháy 6 s → tắt 25 s → cháy 3 s. | Đều dưới clear_s (30 s) → vẫn 1 sự cố duy nhất → ĐẠT. |
| 7 | test_het_lua_dong_su_co_roi_bao_su_co_moi | Cháy 6 s → tắt 31 s (> clear_s) → cháy lại 6 s. | Phát ('fire', inc0) → ('clear', inc0) → ('fire', inc1) → ĐẠT. |
| 8 | test_dem_nguoc_cho_giao_dien | Thấy lửa 2,0 s ở trạng thái PENDING. | seconds_seen() trả về 1,9–2,0 s cho thanh tiến trình → ĐẠT. |
| 9 | test_doi_che_do_va_xoay_tay_trong_gioi_han | Gửi jog lúc auto; chuyển manual gửi jog/goto vượt biên & home; gửi lệnh lạ. | Bỏ jog khi auto; kẹp góc trong limits; bỏ lệnh lạ → ĐẠT. |
| 10 | test_giu_de_phun_het_han_va_dung_khan | Gửi spray_hold (1,5 s và 99 s), kiểm tra hết hạn; gửi estop. | Kẹp tối đa 2 s; hết hạn tự tắt bơm; estop dừng ngay → ĐẠT. |
| 11 | test_do_manh_relay_phun_ngat_quang | Đặt pump_level = 30%, 0%, 100%, đo trong 4 s (bước 0,1 s). | 30% đóng 12/40 bước; 0% kẹp 10% (0,3 s); 100% liên tục → ĐẠT. |
| 12 | test_tu_phun_tu_web_va_gia_tri_ban_dau | Khởi tạo --pump (True) rồi đổi settings/auto_pump = False. | Ghi giá trị đầu True lên RTDB và đồng bộ về False → ĐẠT. |
| 13 | test_trang_thai_va_bao_chay_mot_lan | Thấy lửa 12 s có token FCM, đẩy status lên FakeBackend. | Ghi đủ status ('Đang bám lửa', ALERTED), gửi 1 FCM → ĐẠT*. |
| 14 | test_coi_bat_khi_bao_chay_tat_bang_nut_web | Báo cháy 7 s → gửi buzzer_off khi đang auto → cháy tiếp 7 s. | Còi bật khi cháy, tắt sau buzzer_off (giữ auto), không kêu lại → ĐẠT*. |
| 15 | test_coi_tat_khi_dung_khan_va_khi_het_lua | Báo cháy → estop; hết lửa 30 s → sự cố mới → hết lửa 30 s. | estop tắt còi; sự cố mới bật lại; hết lửa tự tắt còi → ĐẠT*. |

*Ghi chú: Trên môi trường Raspberry Pi cài đủ OpenCV theo scripts/install-pi.sh, cả 15/15 ca đều đạt; trên máy tính không cài opencv-python-headless, 3 ca có thao tác mã hóa ảnh snapshot (STT 13–15) cần cài thêm gói này theo hướng dẫn trong web/README.md.


---

# 4. Kết luận


## 4.1. Đánh giá sản phẩm so với yêu cầu đặt ra

Đối chiếu với các yêu cầu đặt ra tại Mục 1 và Bảng 2.1, đồ án đã hoàn thiện trọn vẹn một hệ thống robot chữa cháy tự động ứng dụng AI và IoT từ phần cứng, thuật toán đến phần mềm giám sát và công cụ hiệu chỉnh. Robot vận hành tự chủ trên Raspberry Pi 4: tự quét radar hai tầng, phát hiện ngọn lửa bằng YOLOv5s ONNX, bám mục tiêu mượt ở 25–30 FPS nhờ kết hợp lọc màu HSV và PID có vùng chết hysteresis, lưu bộ nhớ lửa khi mất dấu tạm thời, khóa mục tiêu để kích bơm nước 365 qua relay, bật còi báo cháy tại chỗ (GPIO 18) và gửi cảnh báo Web Push chống gửi trùng 4 lớp qua Firebase.

Các yêu cầu quan trọng về an toàn và thực tiễn (chống rung giật servo bằng Hardware PWM 50 Hz, phân tách nguồn chung GND tránh sụt áp Pi, bảo vệ thời gian chạy bơm, tự ngắt bơm sau 1,5 s khi rớt mạng ở chế độ tay, nút Tắt còi từ xa, bảo mật truy cập theo whitelist và tối ưu băng thông trong hạn mức gói Spark miễn phí) đều đã được triển khai và kiểm chứng thông qua bộ kiểm thử tự động, mô phỏng Emulator và thử nghiệm phần cứng.


## 4.2. Ưu điểm và hạn chế

Ưu điểm nổi bật của hệ thống:

- **Chi phí hợp lý và hoạt động độc lập tại biên: **Tổng chi phí linh kiện khoảng 2,65 triệu VNĐ, không tốn phí máy chủ đám mây, đồng thời vẫn tự động phát hiện và dập lửa bình thường khi mất kết nối Internet.
- **Giám sát trực quan và kiểm soát an toàn nhiều lớp: **Web App PWA hỗ trợ cả máy tính lẫn điện thoại với đầy đủ camera trực tiếp, radar, 3 chế độ điều khiển, nút Tắt còi, lịch sử sự cố kèm ảnh và cơ chế chống gửi trùng 4 lớp.
- **Dễ bảo trì, kiểm thử và tái lập: **Cấu trúc phần mềm phân tách rõ ràng, đi kèm tập lệnh cài đặt tự động, bộ 15 ca kiểm thử đơn vị, kịch bản mô phỏng PC và cặp công cụ hiệu chỉnh servo nội bộ (servo_app + expo_app).

Hạn chế còn tồn tại:

- **Giới hạn cảm biến quang học đơn kênh: **Camera RGB thông thường có thể suy giảm độ chính xác khi khói dày đặc che khuất hoàn toàn ánh sáng ngọn lửa hoặc có vật cản che chắn.
- **Trạm cố định và tầm phun giới hạn: **Cụm vòi phun lắp cố định sử dụng bơm 365 công suất nhỏ (tầm phun 1–2,5 m, góc TILT 0°–30°), mới phù hợp quy mô phòng nhỏ hoặc mô hình thử nghiệm.
- **Chưa có điều tốc tuyến tính bơm và cảm biến mức nước vật lý: **Độ mạnh vòi hiện điều chỉnh bằng phun ngắt quãng qua Relay chu kỳ 2 s và chưa lắp phao báo cạn nước thực tế.


## 4.3. Hướng phát triển

Nếu có thêm thời gian và kinh phí để nâng cấp sản phẩm hướng tới triển khai thực tế, nhóm đề xuất các hướng mở rộng sau:

- **Hợp nhất đa cảm biến (Sensor Fusion): **Kết hợp thêm cảm biến ảnh nhiệt (MLX90640), cảm biến khói/khí gas (MQ-2) và cảm biến lửa hồng ngoại để phát hiện sớm cháy âm ỉ ngay cả trong điều kiện khói mù.
- **Nâng cấp mô hình AI và phần cứng biên: **Ứng dụng mô hình thế hệ mới hơn (YOLOv8n/YOLOv11n lượng tử hóa INT8) hoặc bộ tăng tốc AI chuyên dụng trên Raspberry Pi 5 để đạt 20–30 FPS suy diễn và nhận diện đồng thời cả lửa lẫn khói.
- **Hoàn thiện cơ cấu phun và tự hành di động: **Chuyển sang mạch công suất MOSFET PWM (500 Hz) để điều áp bơm tuyến tính, bổ sung cảm biến phao chống chạy khô, cảm biến khoảng cách bù quỹ đạo tia nước và tích hợp lên khung xe tự hành tránh vật cản.
- **Mở rộng mạng lưới đa trạm và cảnh báo đa kênh: **Khai thác cấu trúc devices/<device_id> trên Firebase để quản lý đồng thời nhiều trạm chữa cháy trên một giao diện, bổ sung cảnh báo qua cuộc gọi/SMS/Telegram và thiết kế vỏ bảo vệ chống nước chuẩn IP54.


---

# 5. Danh mục tài liệu tham khảo

[1] Raspberry Pi Ltd., "Raspberry Pi 4 Model B Datasheet & BCM2711 ARM Peripherals," Raspberry Pi Documentation. Available: https://www.raspberrypi.com/documentation/computers/raspberry-pi.html

[2] G. Jocher et al., "Ultralytics YOLOv5," Zenodo, Version 7.0, Dec. 2022, doi: 10.5281/zenodo.3908559. Available: https://github.com/ultralytics/yolov5

[3] Google Firebase, "Firebase Realtime Database, Authentication, Cloud Messaging and Hosting Documentation," Google Developers. Available: https://firebase.google.com/docs

[4] K. Muhammad, J. Ahmad, I. Mehmood, S. Rho, and S. W. Baik, "Convolutional Neural Networks Based Fire Detection in Surveillance Videos," IEEE Access, vol. 6, pp. 18174–18183, 2018, doi: 10.1109/ACCESS.2018.2812835.

[5] Microsoft, "ONNX Runtime: Cross-platform, high performance ML inferencing and training accelerator," ONNX Runtime Documentation. Available: https://onnxruntime.ai/docs/

[6] Expo and Meta Platforms, "Expo and React Native Documentation for Cross-Platform Mobile Applications." Available: https://docs.expo.dev/

[7] B. Nuttall and D. Jones, "gpiozero: A simple interface to GPIO devices with Raspberry Pi," Python Package Documentation. Available: https://gpiozero.readthedocs.io/

[8] J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, "You Only Look Once: Unified, Real-Time Object Detection," in Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR), Las Vegas, NV, USA, Jun. 2016, pp. 779–788, doi: 10.1109/CVPR.2016.91.

[9] spacewalk01, "yolov5-fire-detection: Fire Detection using YOLOv5," GitHub Repository, MIT License. Available: https://github.com/spacewalk01/yolov5-fire-detection

[10] G. Bradski, "The OpenCV Library," Dr. Dobb's Journal of Software Tools, vol. 25, no. 11, pp. 120–123, Nov. 2000. Available: https://docs.opencv.org/

[11] T. Celik and H. Demirel, "Fire detection in video sequences using a generic color model," Fire Safety Journal, vol. 44, no. 2, pp. 147–158, Feb. 2009, doi: 10.1016/j.firesaf.2008.05.005.

[12] K. J. Åström and T. Hägglund, PID Controllers: Theory, Design, and Tuning, 2nd ed. Research Triangle Park, NC, USA: Instrument Society of America, 1995.
