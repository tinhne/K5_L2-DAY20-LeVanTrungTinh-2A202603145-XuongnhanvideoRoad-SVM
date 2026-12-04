# Task 2 · Đánh giá pre-label

**Phụ trách** Đinh Quang Thắng · 2A202603152

## Lần chạy

Chạy YOLOv5n v7.0 học trên COCO với ONNX Runtime 1.32.0 trên CPU, trên 20/20 frame của clip giao lộ `c02` (`001–020`, 1280 × 720 px). Ảnh vào model có cạnh 640 px, ngưỡng confidence 0,25 và NMS IoU 0,45. Ghép hộp cùng lớp ở hai frame liền nhau khi IoU ≥ 0,30 để tạo track tạm. [Checkpoint ONNX chính thức](https://github.com/ultralytics/yolov5/releases/download/v7.0/yolov5n.onnx)

- `traffic_light`: 57 hộp trên 20 frame và 10 đoạn track, tương ứng 4 đèn vật lý khi đối chiếu bằng mắt.
- `traffic_sign`: 0 hộp từ lớp COCO `stop sign`. Các nhóm biển Việt Nam nằm ngoài phạm vi model này.
- Màu đèn cần điền theo guideline. Kết quả dưới đây được rà trên ảnh với hộp dự đoán. Bản 10 track thô đã nhập và xuất lại trong CVAT local ở task 13, vẫn đủ 57 hộp. Bản đã sửa của c02 ở task 5, gồm 4 track đèn và 3 track gán theo ảnh. CVAT dùng color=unknown làm giá trị chờ rà cho kết quả thô.

| Đánh giá 10 đoạn track đầu | Số | Tỷ lệ |
| --- | ---: | ---: |
| Giữ nguyên | 0 | 0% |
| Sửa màu, hộp hoặc nối ID | 10 | 100% |
| Xóa vì sai đối tượng | 0 | 0% |

Các ID `1→4→5` là cùng đèn treo bên trái, `3→7` là cùng đèn treo ở giữa và `2→6→8→9` là cùng đèn ở cột kế bên. Tổng cộng **6 lần đổi ID** trước khi sửa, tính cả trường hợp đèn vẫn thấy được nhưng mất hộp trong một hoặc hai frame. ID `10` thuộc đèn phía phải, chưa có đoạn ID thứ hai.

## Ba chỗ bỏ sót đã đối chiếu

| Clip, frame | Phần tử còn thấy trong ảnh | Hướng sửa |
| --- | --- | --- |
| c02, 003 | Đèn treo bên trái, gần x=150 px | Thêm hộp cho frame 003 và nối `4→5`; đối chiếu lại đoạn `1→4`. |
| c02, 004–005 | Đèn treo ở giữa, gần x=255 px | Thêm keyframe và nối `3→7`. |
| c02, 013–015 | Đèn phía phải, gần x=1120 px | Bổ sung đoạn trước ID `10`; kiểm tra riêng frame 020 khi xe che phần dưới. |

Ba dòng là ba vị trí đã kiểm chứng, chưa phải tổng số lần bỏ sót trên toàn clip.

## Quyết định Round 1

Dùng YOLOv5n làm gợi ý vị trí hộp đèn khi rà clip riêng vì model nhận được cả bốn đèn trong c02. Mỗi người cần kiểm màu, hộp và tính liên tục trước khi giữ track. Gán tay biển, vạch và vùng đường. Người gán overlap làm độc lập để đo đồng thuận theo guideline v0.

## Chạy lại

Cài `onnxruntime`, `numpy` và `Pillow` vào môi trường Python. Sau khi tải checkpoint ONNX, truyền đường dẫn model, thư mục ảnh clip và tệp JSON kết quả.

```powershell
py -3 -B .\code\prelabel_yolov5.py .\yolov5n.onnx .\youtube_downloads\frames\c02 "$env:TEMP\c02-prelabel.json"
```

JSON ghi tên ảnh, số frame bắt đầu từ 1, ID track tạm, lớp, tọa độ `xyxy` theo pixel gốc và confidence. JSON phục vụ đối chiếu. Kết quả và bản c02 đã sửa đã qua xuất lại theo CVAT for video 1.1.
