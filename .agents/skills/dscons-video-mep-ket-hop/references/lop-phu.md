# Lớp phủ three.js trên khung Blender

## Lớp phủ vẽ gì (`<html data-layer="lines">`)

| Phần | Cách làm | Vì sao |
|---|---|---|
| Nét viền | cạnh gấp > 25° của từng phần tử (có sẵn trong model-color.glb), xám đậm, mảnh | giống Shading with Edges của Revit |
| Che khuất | mặt đặc chỉ ghi chiều sâu, không ghi màu; kính không ghi chiều sâu | nét sau tường bị che như trong khung Blender, nhìn xuyên kính |
| Viền sáng | mặt nạ của hệ đang dựng (nửa độ phân giải) → làm mờ 2 lần → giữ phần ngoài mặt nạ → tô màu nhấn trong `brand.js` | quầng màu nhấn quanh hệ, thân ống giữ màu Blender |
| Nhãn | chấm trên phần tử + đường dẫn + ô tên, Arial đậm, màu chữ chính trên nền trắng | gọi tên hệ, thiết bị; không ghi thông số |
| Chữ phim | tiêu đề góc, logo, cảnh kết (như `l5-overlay`) | một lớp duy nhất nên kiểm bố cục được cùng lúc |

Viền sáng theo lịch `GLOW` trong `l5.js` (hệ nào trong đoạn nào), mờ vào 0,6 giây và mờ ra 0,4 giây.

## Chọn nhãn

- `label_points.py` lấy tên từ System Type (ống, ống gió) và tên family (FCU, quạt hút, bình nóng lạnh, sprinkler,
  tủ chữa cháy, máng cáp), tâm phần tử theo mesh thật và thứ tự mọc như `build_scene_color.py`.
- `TAGS` trong `l5.js`: mỗi đoạn tối đa 3 tên. Trang tự chọn phần tử cho từng tên: nằm trong hộp cắt của cảnh, đã
  mọc xong, ở trong vùng an toàn suốt thời gian hiện (tối thiểu 1,6 giây), cách nhãn khác ít nhất 380 px, gần vị trí
  mong muốn nhất (trải đều ngang khung).
- Xem danh sách nhãn đã chọn: xuất dữ liệu `TAGS` của trang (`--data TAGS`). Nhãn nào chỉ vào chỗ trống thì bỏ tên
  đó khỏi `TAGS`.

## Kiểm tra trước khi chạy cả phim

1. Xuất `LAYOUT` của `l5-lines.html`: phải là `[]`.
2. Render 0,04 giây trong suốt ở các mốc có nhãn (ví dụ 11, 17, 23, 29, 45), chồng lên khung EEVEE tương ứng bằng
   `ffmpeg -i f_XXXX.png -i lop.mov -filter_complex "[0][1]overlay=format=auto" -frames:v 1 anh.jpg`, ghép thành
   một tấm để xem cùng lúc.
3. Ảnh tĩnh `--stills` của trang lines ra nền trắng (không có alpha): dùng để xem nhanh nét và nhãn, không dùng để
   kiểm khớp với Blender.

## Chạy khi máy đang dùng

`python tools/run_sh.py WORKERS=1 tools/blender/combined.sh` (từ `studio/`) và song song
`powershell -File tools/blender/yield-to-revit.ps1 -log "<đường dẫn đầy đủ>/renders/blender/combined.log"`:
render chạy dưới mức ưu tiên của Revit, xong tự dừng. Trên máy thử mất khoảng 20 phút cho 60 giây.
