# Nhật ký thay đổi guideline

## v0 → v1 · 04/12/2026

Guideline owner **Thạch Trung Đức (2A202603141)**. Nhóm chốt ba quy tắc để dùng ở Round 2. Ba phiếu đề xuất đã soạn theo mẫu (de_xuat_guideline.csv) thầy (coach) đã duyệt Approve cả ba phiếu ngày 04/12/2026. Nhóm áp dụng v1 nội bộ để chạy Round 2. Trạng thái CR-teamA-01..03: Approve. Mã EC và mã CR là mã nội bộ của nhóm; mã CR lấy từ de_xuat_guideline.csv.

| Mã ca | Đề xuất nội bộ | Bằng chứng và lý do | Quy tắc v1 | Nhãn cần rà |
| --- | --- | --- | --- | --- |
| EC-01 | CR-teamA-01 | c01 JPG 001, 015, 020. Hai đốm sáng xa có quầng chồng lên nhau. Ann1 không gán, ann2 tạo hai track. | Chỉ tạo hai track riêng khi tách được từng đầu đèn và lần được từng vị trí qua ít nhất hai frame kề nhau. Dùng unknown khi định vị được đầu đèn nhưng chưa đọc được màu. | Hai track đèn 5 và 6 của ann2. |
| EC-03 | CR-teamA-02 | c01 JPG 015–020. Ann2 gán vạch sát lề phải và bật occluded. Ann1 chỉ gán vạch trái. | Gán vệt sơn sát lề vào lane khi phân biệt được với mép lề. Giữ ID nếu phần thấy trước và sau khi bị che bám cùng mép lề. Chỉ bật occluded ở frame có vật che vạch. | Lane track 2 của ann2 và cờ che khuất ở sáu frame. |
| EC-05 | CR-teamA-03 | c05 JPG 012 và 017. Tại JPG 017, tọa độ x của đỉnh trái đáy khác nhau 110,35 px. Sau khi xe đỏ ra khỏi ảnh, hai bản giữ cờ occluded khác nhau. | Vẽ vùng direct theo phần mặt đường theo hướng xe quay có căn cứ trong ảnh. Bật occluded khi vật che vùng mục tiêu và tắt khi vùng đó lộ lại. | Track drivable 0 của cả hai bản và trạng thái che ở các frame kề nhau. |

Chưa rõ, để mở (không nằm trong CR-teamA-01..03): EC-07 (biển xanh nhỏ ở c05, chưa chốt nhóm biển) và EC-08 (vùng drivable bị SUV che ở c01, chưa chốt quy tắc dừng polygon).

Hệ thuộc tính của v1 dùng cấu hình v0. Bản Road v2.0 của lớp cần được đối chiếu khi có tài liệu.
