# Hợp đồng trang render

`render_page.py` mở trang qua `http://127.0.0.1:<port>/<trang>.html?render=1` (thư mục của trang được phục vụ
nguyên trạng), chờ trang sẵn sàng rồi gọi vẽ từng khung. Trang tự viết cần:

| Biến trên `window` | Bắt buộc | Ý nghĩa |
|---|---|---|
| `READY` | có | `false` khi bắt đầu, `true` khi đã nạp xong mô hình, phông chữ, ảnh |
| `renderFrame(t)` | có | vẽ đúng thời điểm `t` giây, chạy đồng bộ (không chờ animation) |
| `DURATION` | nên có | độ dài phim, giây; thiếu thì phải truyền `--duration` |
| `SIZE` | nên có | `"1920x1080"` hoặc `"1080x1920"`; thiếu thì dùng `--size` |
| `LAYOUT` | không | mảng lỗi bố cục (chữ ra ngoài vùng an toàn, chồng nhau); script in cảnh báo |
| tên bất kỳ | không | dữ liệu xuất bằng `--data TEN --out file.json`, ví dụ `TRACK` (camera từng khung cho Blender) |

Quy tắc để khung nào cũng giống nhau:

- Không dùng `Date.now()`, `requestAnimationFrame` hay CSS animation để chạy chuyển động; mọi thứ tính từ `t`.
- WebGL tạo với `preserveDrawingBuffer: true` để ảnh chụp lấy đúng khung vừa vẽ.
- Lớp trong suốt (`--transparent`): nền `html, body` trong suốt, renderer có `alpha: true` và màu xóa alpha 0.
- Chữ dùng phông có sẵn trên máy (Arial có trên mọi máy Windows); chờ `document.fonts.ready` trước khi đặt `READY`.
- Ảnh và file mô hình nằm trong cùng thư mục với trang hoặc thư mục con, đường dẫn tương đối.

Kiểm tra nhanh một trang mới: `--stills 0,<giữa>,<cuối>` rồi xem ảnh trước khi render cả phim.
