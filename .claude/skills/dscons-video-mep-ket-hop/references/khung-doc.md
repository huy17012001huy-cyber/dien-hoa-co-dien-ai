# Bản 9:16 từ khung 16:9

Render EEVEE riêng cho khung dọc tốn thêm khoảng 8 giờ cho 2 phút phim. Phần lớn cảnh dùng lại được khung ngang:

| Cách | Làm thế nào | Khi nào |
|---|---|---|
| Cắt giữa, phóng nhẹ | phóng khung 16:9 lên 1,125 lần (2160×1215), cắt dải 1080 ở giữa, đặt ở nửa trên khung dọc; nửa dưới là bảng three.js (chú giải, nhãn, bản đồ nhỏ, phụ đề) | mặc định; hình còn nét vì chỉ phóng 1,125 lần |
| Khung ngang trong khung dọc | giữ nguyên khung 16:9 (1080×608) ở giữa, trên và dưới là chữ, chú giải | cảnh toàn công trình cần thấy hết bề ngang |
| Render EEVEE dọc riêng | camera riêng cho 1080×1920 (`frame()` trong `shots.js`) | chỉ những cảnh mà cắt giữa làm mất chủ thể |

Để cắt giữa dùng được: khi dựng góc máy 16:9, giữ chủ thể (tuyến ống đang học, FCU) trong 50% giữa khung. Lớp nét
viền render theo khung 16:9 rồi cắt cùng cách, nên vẫn khớp; nhãn, chú giải, bản đồ nhỏ của bản dọc vẽ trên trang
dọc riêng, vị trí nhãn tính lại theo vùng đã cắt.

Kiểm: ảnh mẫu của mỗi cảnh ở cả hai khung trong lần duyệt thứ hai; cảnh nào chủ thể bị cắt mất thì chuyển sang render dọc riêng.
