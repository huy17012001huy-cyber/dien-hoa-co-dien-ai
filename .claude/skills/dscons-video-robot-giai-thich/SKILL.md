---
name: dscons-video-robot-giai-thich
description: "Dùng robot Gió dẫn chuyện, đặt câu hỏi và chỉ vào nội dung bằng video robot giải thích của DSCons, xuất bản xem thử và phim MP4 ngay trên máy."
when_to_use: "Dùng khi cần robot giải thích từ nội dung, ảnh hoặc số liệu. Với mô hình Revit dùng nhóm dscons-video-mep, với phim đã dựng dùng edit-video."
metadata:
  version: "1.0.0"
---

# Robot giải thích

Mỗi cảnh có một câu hoặc một đáp án ngắn. Robot chỉ vào thẻ ngay lúc câu trả lời hiện lên. Dùng bảng so sánh khi cần hai cột ngang nhau.

## Cách làm

Đọc [kịch bản mẫu](mau.json) và hướng dẫn `../edit-video/references/video-doc-lap.md` trong skill edit-video đi kèm. Chép mẫu vào thư mục phim, thay nội dung bằng dữ liệu người dùng đã xác nhận. Giữ kiểu `robot-giai-thich`. Không suy diễn dữ kiện từ ví dụ. Đánh dấu điểm chưa kiểm tra trong phiếu đi kèm.

## Xong khi

Xem đầu, giữa và cuối cảnh, so lời và hình với dữ liệu gốc. Giao tệp xem thử hoặc phim theo yêu cầu kèm đường dẫn kịch bản và kết quả kiểm. Báo rõ nếu chưa có giọng.
