# Gợi ý làm ảnh (không bắt buộc)

## Góc nhìn

- Ảnh tổng quan: `goc-3-4` hoặc `goc-3-4-b` (nhìn chéo từ trên xuống, thấy cả hệ). Ảnh mặt bằng: `tren`.
- Ảnh một khu vực: chạy `--goc quay` đổi `--huong`, `--cao`, `--zoom` vài lần ở chế độ `--thu`, chọn góc đẹp, rồi lấy
  `eye_mm`, `target_mm` trong tệp `.json` của ảnh đó làm `--mat`, `--nhin` cho bản cỡ thật.
- Ảnh từng hệ: `--chi air`, `--chi water`... cùng một góc, đặt `--ten` khác nhau để so cạnh nhau.

## Ánh sáng, nền

- Ánh sáng mặc định: trời và mặt trời đĩa rộng (bóng mềm), giống ảnh diễn họa nhẹ nhàng. `--anh-sang nang` cho bóng rõ.
- Nền trắng (`--nen trang`) hợp tài liệu in; nền trong suốt (`--nen trong`) để ghép lên slide, poster.
- Poster đẹp hơn: `--engine CYCLES --samples 128`, cỡ lớn. Đo thử bằng `--thu` trước: Cycles có thể mất nhiều phút một ảnh.

## Chú thích

Script không vẽ chữ để chữ luôn đúng font Arial và đúng màu thương hiệu. Hai cách:

1. Ghép chữ sau: làm một trang HTML có ảnh làm nền, chữ Arial, màu `#005082`, rồi chụp trang thành PNG bằng trình duyệt
   chạy ẩn (skill `edit-video` có `render_page.py --stills`, cần trang theo hợp đồng trang của skill đó, tệp `hop-dong-trang.md`
   trong thư mục tài liệu của nó).
2. Đặt chữ ngay trong cảnh Blender (đối tượng Text, phông `C:\Windows\Fonts\arial.ttf`): chữ có bóng, theo góc máy, nhưng
   màu bị chế độ màu của cảnh làm lệch; chỉ dùng cho nhãn chỉ vào thiết bị, không dùng cho tiêu đề thương hiệu.

Vị trí một điểm trong ảnh: điểm (mm) đổi ra pixel bằng `bpy_extras.object_utils.world_to_camera_view` sau khi đặt camera.

## Thời gian đo được

Máy thử Quadro P1000 4 GB, Blender 5.3, `--gpu-backend opengl`, mô hình một tầng khoảng 960.000 điểm (63 MB):

| Việc | Giây |
|---|---|
| Mở Blender, đọc mô hình, dựng cảnh | khoảng 6 |
| Ảnh 960×540, EEVEE 16 mẫu | khoảng 5 |
| Ảnh thử `--thu` 960×540, EEVEE 8 mẫu | khoảng 8 (lần đầu dịch shader) |

Ảnh lớn hơn và Cycles lâu hơn nhiều: đo bằng một ảnh `--thu` rồi mới hứa thời gian.
