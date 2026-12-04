# Đồng thuận v0 và v1 trên hai clip overlap (c01, c05)

Phụ trách đo: Phí Minh Quân (2A202603081). ann1 là bản của Thắng, ann2 là bản của Quân; hai người gán độc lập trên cùng 20 frame mỗi clip, tổng 40 frame. v0 là Round 1 (`cvat_export/teamA_*_ann{1,2}.xml`), v1 là Round 2 sau khi áp guideline v1 (`cvat_export/round2/teamA_*_ann{1,2}_r2.xml`). Mọi số dưới đây do `code/measure_report.py` tính, dùng lại hàm của `code/measure_agreement.py` (ghép IoU ≥ 0,5 cho box và polygon, lệch ≤ 5 px cho polyline).

**Team-gold do Đinh Tuấn Thành chốt** (`cvat_export/teamA_c01_gold.xml`, `teamA_c05_gold.xml`), dựa trên ảnh và hai bản Round 2. Gold là một lựa chọn của nhóm, chưa được coach duyệt, nên F1 so với gold là chỉ số chất lượng nhãn tương đối, không phải sự thật tuyệt đối. Các ca để mở trong gold: đèn đếm ngược c01; tấm xanh nhỏ cạnh biển cấm rẽ c01 (JPG 1); EC-08 vùng đường quanh SUV c01 (gold chỉ phủ phần phía trước đuôi xe); ranh trái drivable c05 (tâm đường chưa xác nhận); ranh phải drivable c05 ở JPG 012–016 (xe đỏ); EC-07 biển xanh c05; occluded của vạch L1 c01 quanh frame XML 9/10. Phần ghi nhận F1 theo drivable bên dưới chịu ảnh hưởng trực tiếp của các ca để mở này.

## Kết quả chính

- Micro F1 ann1 so với ann2 trên 40 frame: v0 = 0,594; v1 = 0,536 (giảm). Cặp khớp 95 → 98; ann1 từ 120 lên 166 hình vì Round 2 thêm hai đèn xa và vạch phải.
- F1 so với gold (micro, 40 frame): ann1 0,471 → 0,669; ann2 0,428 → 0,539. Cả hai cùng tăng; đây là chỉ số chất lượng nhãn.
- ID switch: 0 ở cả hai hướng, cả v0 và v1 (và 0 so với gold). Flicker so với gold: 0 ở cả bốn bản.
- Kappa: hầu hết thuộc tính không xác định vì chỉ một giá trị (khớp thô 100 %); chỉ có cờ occluded của drivable thay đổi: kappa 0,000 (khớp thô 90,0 %, v0) → 1,000 (100 %, v1).
- Lệch vạch ghép theo position: L1 trung bình 55,55 px ở cả v0 và v1 (ann1 bám mép bó vỉa, ann2 bám vệt sơn); R1 (chỉ có ở v1) trung bình 6,27 px, 3 trên 6 cặp ≤ 5 px.

## Giải thích từng chỉ số

- **F1** = 2 × cặp khớp / (hình ann1 + hình ann2), tính theo lớp và micro (cộng mọi lớp). Cặp khớp là cặp cùng lớp, cùng loại hình, IoU ≥ 0,5 (box, polygon) hoặc cách nhau trung bình ≤ 5 px (vạch). Precision và recall lấy ann1 làm bên quan sát.
- **Kappa** đo độ giống về thuộc tính trên các cặp đã khớp, đã trừ phần giống do ngẫu nhiên. Nếu một thuộc tính chỉ có một giá trị ở cả hai bản thì kappa không xác định (mẫu số bằng 0); khi đó chỉ báo % khớp thô. Cờ `occluded` được tính như một thuộc tính (XML đặt nó ở shape, không ở `<attribute>`).
- **ID switch** là số lần trong hai frame liền nhau một track của bên này gắn với hai track khác nhau của bên kia, đếm hai chiều.
- **Độ lệch vạch** ghép lane theo `position` (L1 với L1, R1 với R1) rồi lấy trung bình px, tách khỏi tiêu chí ghép ≤ 5 px của F1; vì vậy lệch 55 px vẫn được báo dù F1 lane tính 0 cặp khớp.
- **Flicker** là số lần thuộc tính của một track đổi giữa hai frame liền nhau trong khi team-gold không đổi ở cặp frame đó (shape khớp gold ở cả hai frame). Đếm cả `occluded`. Kèm số lần đổi thô trong XML để thấy không có đổi nào bị bỏ sót vì không ghép được.

### Bảng 1. Đồng thuận ann1 so với ann2 (micro F1 và các chỉ số, 40 frame)

| Phạm vi | Chỉ số | v0 | v1 |
| --- | --- | --- | --- |
| c01 | micro F1 | 0.577 | 0.510 |
| c01 | cặp khớp / nhãn ann1 / nhãn ann2 | 75 / 100 / 160 | 78 / 146 / 160 |
| c01 | precision / recall (ann1 làm quan sát) | 0.750 / 0.469 | 0.534 / 0.487 |
| c01 | ID switch (ann1 theo ann2 / ann2 theo ann1) | 0 / 0 | 0 / 0 |
| c01 | lệch vạch theo position, trung bình px (số cặp; ≤5 px) | 55.55 (20; 0) | 44.18 (26; 3) |
| c05 | micro F1 | 0.667 | 0.667 |
| c05 | cặp khớp / nhãn ann1 / nhãn ann2 | 20 / 20 / 40 | 20 / 20 / 40 |
| c05 | precision / recall (ann1 làm quan sát) | 1.000 / 0.500 | 1.000 / 0.500 |
| c05 | ID switch (ann1 theo ann2 / ann2 theo ann1) | 0 / 0 | 0 / 0 |
| c05 | lệch vạch theo position, trung bình px (số cặp; ≤5 px) |  (0; 0) |  (0; 0) |
| 40 frame | micro F1 | 0.594 | 0.536 |
| 40 frame | cặp khớp / nhãn ann1 / nhãn ann2 | 95 / 120 / 200 | 98 / 166 / 200 |
| 40 frame | precision / recall (ann1 làm quan sát) | 0.792 / 0.475 | 0.590 / 0.490 |
| 40 frame | ID switch (ann1 theo ann2 / ann2 theo ann1) | 0 / 0 | 0 / 0 |
| 40 frame | lệch vạch theo position, trung bình px (số cặp; ≤5 px) | 55.55 (20; 0) | 44.18 (26; 3) |

### Bảng 2. F1 theo lớp, ann1 so với ann2 (cặp khớp / ann1 / ann2)

| Phạm vi | Lớp | v0 | v1 |
| --- | --- | --- | --- |
| c01 | drivable | 1.000 (20/20/20) | 1.000 (20/20/20) |
| c01 | lane | 0.000 (0/20/40) | 0.091 (3/26/40) |
| c01 | traffic_light | 0.583 (35/40/80) | 0.438 (35/80/80) |
| c01 | traffic_sign | 1.000 (20/20/20) | 1.000 (20/20/20) |
| c05 | drivable | 1.000 (20/20/20) | 1.000 (20/20/20) |
| c05 | traffic_sign | 0.000 (0/0/20) | 0.000 (0/0/20) |
| 40 frame | drivable | 1.000 (40/40/40) | 1.000 (40/40/40) |
| 40 frame | lane | 0.000 (0/20/40) | 0.091 (3/26/40) |
| 40 frame | traffic_light | 0.583 (35/40/80) | 0.438 (35/80/80) |
| 40 frame | traffic_sign | 0.667 (20/20/40) | 0.667 (20/20/40) |

### Bảng 3. Cohen's kappa theo thuộc tính, ann1 so với ann2 (40 frame; % khớp thô; số cặp)

| Thuộc tính | v0 kappa | v0 khớp thô | v0 cặp | v1 kappa | v1 khớp thô | v1 cặp |
| --- | --- | --- | --- | --- | --- | --- |
| drivable.area_type | không xác định vì chỉ một giá trị | 100.0% | 40 | không xác định vì chỉ một giá trị | 100.0% | 40 |
| drivable.occluded | 0.000 | 90.0% | 40 | 1.000 | 100.0% | 40 |
| lane.color |  |  |  | không xác định vì chỉ một giá trị | 100.0% | 3 |
| lane.kind |  |  |  | không xác định vì chỉ một giá trị | 100.0% | 3 |
| lane.occluded |  |  |  | 1.000 | 100.0% | 3 |
| lane.position |  |  |  | không xác định vì chỉ một giá trị | 100.0% | 3 |
| lane.style |  |  |  | không xác định vì chỉ một giá trị | 100.0% | 3 |
| traffic_light.color | không xác định vì chỉ một giá trị | 100.0% | 35 | không xác định vì chỉ một giá trị | 100.0% | 35 |
| traffic_light.edge_zone | không xác định vì chỉ một giá trị | 100.0% | 35 | không xác định vì chỉ một giá trị | 100.0% | 35 |
| traffic_light.facing | không xác định vì chỉ một giá trị | 100.0% | 35 | không xác định vì chỉ một giá trị | 100.0% | 35 |
| traffic_light.occluded | không xác định vì chỉ một giá trị | 100.0% | 35 | không xác định vì chỉ một giá trị | 100.0% | 35 |
| traffic_light.type | không xác định vì chỉ một giá trị | 100.0% | 35 | không xác định vì chỉ một giá trị | 100.0% | 35 |
| traffic_sign.edge_zone | không xác định vì chỉ một giá trị | 100.0% | 20 | không xác định vì chỉ một giá trị | 100.0% | 20 |
| traffic_sign.facing | không xác định vì chỉ một giá trị | 100.0% | 20 | không xác định vì chỉ một giá trị | 100.0% | 20 |
| traffic_sign.group | không xác định vì chỉ một giá trị | 100.0% | 20 | không xác định vì chỉ một giá trị | 100.0% | 20 |
| traffic_sign.occluded | không xác định vì chỉ một giá trị | 100.0% | 20 | không xác định vì chỉ một giá trị | 100.0% | 20 |

### Bảng 4. F1 từng người so với team-gold (micro, 40 frame) và theo lớp

| Người | Lớp | v0 F1 (khớp/nhãn/gold) | v1 F1 (khớp/nhãn/gold) |
| --- | --- | --- | --- |
| ann1 | drivable | 0.650 (26/40/40) | 0.650 (26/40/40) |
| ann1 | lane | 0.000 (0/20/40) | 0.091 (3/26/40) |
| ann1 | traffic_light | 0.400 (20/40/60) | 0.857 (60/80/60) |
| ann1 | traffic_sign | 1.000 (20/20/20) | 1.000 (20/20/20) |
| ann1 | micro | 0.471 (66/120/160) | 0.669 (109/166/160) |
| ann2 | drivable | 0.500 (20/40/40) | 0.500 (20/40/40) |
| ann2 | lane | 0.500 (20/40/40) | 1.000 (40/40/40) |
| ann2 | traffic_light | 0.243 (17/80/60) | 0.243 (17/80/60) |
| ann2 | traffic_sign | 0.667 (20/40/20) | 0.667 (20/40/20) |
| ann2 | micro | 0.428 (77/200/160) | 0.539 (97/200/160) |

### Bảng 5. Flicker so với team-gold, và số lần đổi thuộc tính thô trong XML (40 frame)

| Bản | v0 flicker (chuyển tiếp kiểm) | v0 đổi thô | v1 flicker (chuyển tiếp kiểm) | v1 đổi thô |
| --- | --- | --- | --- | --- |
| ann1 | 0 (218) | 1 | 0 (417) | 2 |
| ann2 | 0 (282) | 0 | 0 (376) | 2 |
| gold | | 3 | | |

Ghi chú bảng 4: gold dựng lại polygon drivable c01 (EC-08 để mở) nên F1 drivable của cả hai người ở c01 thấp (ann1 0,300, ann2 0,000 ở cả v0 và v1); đó là hệ quả của lựa chọn gold chưa chốt, không nên đọc như lỗi riêng của ai.

## Ba chỗ đồng thuận thấp nhất (v1, ann1 so với ann2)

1. **c01 lane** (F1 0,091; 3 cặp khớp trên 26 hình ann1 và 40 hình ann2). Vạch trái L1: ann1 vẽ theo mép bó vỉa, ann2 theo vệt sơn, lệch trung bình 55,55 px. Vạch phải R1 chỉ có ở ann1 từ frame XML 14 và lệch 6,27 px, chưa quá xa nhưng phần lớn vẫn trên ngưỡng 5 px. So với gold, ann2 v1 đạt F1 lane 1,000 còn ann1 0,091.
2. **c05 traffic_sign** (F1 0,000, 0 cặp trên 0 hình ann1 và 20 hình ann2). ann2 gán biển xanh nhỏ (EC-07), ann1 không gán; gold không gán và để mở, nên so với gold ann1 đúng, ann2 thêm 20 hình.
3. **c01 traffic_light** (F1 0,438; 35 cặp khớp trên 80 và 80 hình). v1 thấp hơn v0 (0,583) dù hai bên đã cùng có bốn track đèn với ID tương ứng: hộp đèn xa của ann1 nhỏ (12×12 px) còn ann2 cao hơn (11×24 px) nên IoU chỉ 0,26 đến 0,44, dưới ngưỡng 0,5. Frame kém nhất của c01 là frame XML 13 (micro F1 0,267).

## Lưu ý F1 > 0,95 và pre-label

F1 lớp bằng 1,000 ở drivable (c01, c05) và traffic_sign (c01). Với ngưỡng IoU 0,5, polygon drivable lớn dễ đạt F1 cao dù ranh trái khác nhau (ở c05 v0, EC-05 ghi ranh trái đáy chênh 110,35 px), nên F1 = 1,000 ở drivable không đồng nghĩa hai bản vẽ giống nhau. Các lớp drivable, biển và vạch được gán tay (theo `prelabel_report.md` model pre-label chỉ gợi ý đèn), nên F1 cao ở các lớp này không đến từ việc cùng giữ nguyên pre-label. Báo cáo này không đếm lại tỉ lệ giữ nguyên pre-label trên hai overlap; số liệu giữ, sửa, xóa nằm trong `prelabel_report.md`.

## Kiểm tay (3 frame)

Chạy `python3 code/measure_report.py --selftest 0 15 36` (frame c01/0, c01/15, c05/16). Với lớp box (đèn, biển) tự viết IoU và ghép tham lam độc lập, rồi so với `match_shapes`: c01/0 v0 đèn ann1 2, ann2 4, khớp 2 (F1 0,667); v1 đèn 4 và 4, khớp 2 (F1 0,500); c01/15 v0 khớp 1 (0,333), v1 khớp 1 (0,250); biển c01 khớp 1; c05/16 biển ann1 0, ann2 1, khớp 0 (F1 0). Số khớp tay và số của thư viện trùng ở mọi trường hợp. Độ lệch vạch ở c01/15 v1 tính lại bằng lấy mẫu 1 px độc lập: L1 42,22 px (hàm gốc 42,19), R1 3,56 px (hàm gốc 3,48). Micro F1 v0 0,594 với 95/120/200 trùng số trong bản báo cáo v0 trước đó.

## Chạy lại (bash, từ thư mục gốc lab)

```bash
python3 code/measure_report.py --csv iaa_metrics.csv --json iaa_metrics.json
python3 code/measure_report.py --selftest 0 15 36
python3 code/measure_agreement.py cvat_export/teamA_c01_ann1.xml cvat_export/teamA_c01_ann2.xml
python3 code/measure_agreement.py cvat_export/round2/teamA_c01_ann1_r2.xml cvat_export/round2/teamA_c01_ann2_r2.xml
```
