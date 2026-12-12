# Cảnh three.js: ánh sáng, vật liệu, góc máy

## Hai kiểu nhìn

| Trang | `data-look` | Khác biệt |
|---|---|---|
| `l5-wide.html` | thường | ánh sáng bán cầu, mặt trời nhẹ, không bóng; nền xám nhạt |
| `l5-real.html` | `real` | nắng có bóng mềm (PCF, khung bóng ±17 m, bản đồ 4096), bầu trời PMREM để kính và ống phản chiếu, mặt đất nhận bóng, sàn và dầm đặc, NeutralToneMapping phơi sáng 0,95 |

Vật liệu kiểu thật trong `scene-color.js` (`REAL_SURFACE`): kính bóng (roughness 0,05), ống hơi kim loại (0,4/0,35),
tường mờ (0,8). Ống chỉ đổ bóng khi đã mọc xong, để bóng không nhảy theo phần đang mọc.

## Trạng thái cảnh mỗi thời điểm (`state(t)`)

| Khóa | Ý nghĩa |
|---|---|
| `grow: {nhóm: 0..1}` | phần đã mọc của từng nhóm (`air`, `chw`, `water`, `fire`, `elec`, `context_*`) |
| `sat: 0..1` hoặc theo nhóm | 0 là trắng đen; kiến trúc trắng đen khi ống mọc, màu lại khi ra ngoài |
| `grey: 0..1` | kiến trúc, kết cấu về một màu xám (cảnh bên trong) |
| `ceil: 0` | ẩn trần |
| `cutZ` | cắt kiến trúc, kết cấu ở cao độ cảnh (lấy `CUT_Z` trong `project.js`) |
| `box: [x0, y0, x1, y1]` | hộp cắt một phần sàn, cắt cả MEP |
| `edges`, `ghost` | độ đậm nét viền; làm mờ kiến trúc |

## Góc máy (`shots.js`)

- Ba loại: `INSIDE` (đứng trong phòng, trần ẩn, nhìn lên ống), `PARTS` (hộp cắt nhìn từ trên, cung ngắn), `OUT`
  (quanh công trình, cung ngắn kèm nâng/hạ).
- `focus(g)`: zoom vào vùng nhiều phần tử nhất của hệ `g` (từ `dense.js`, cửa sổ 9 × 6 m), hộp cắt rộng thêm 2,5 m.
- `calm()` giữ tốc độ: xoay tối đa 5°/s, đi bộ tối đa 1,2 m/s; cảnh ngắn thì chỉ chạy phần giữa của chuyển động.
- Mô hình mới: sửa tọa độ `INSIDE` và `PARTS` theo mặt bằng (mm theo hệ cảnh); `OUT` tính quanh `CENTRE` tự động.
  Kiểm bằng ảnh tĩnh từng cảnh trước khi render.

## Độ nét

Trang vẽ gấp đôi (`ss` 2) rồi thu nhỏ: ống mảnh và nét viền không răng cưa. Xuất CRF 15. Đừng hạ `ss` để tăng tốc.

## Dữ liệu cho engine khác

`l5.js` bật `track: true`: `window.TRACK = {fps, size, frames: [{t, eye, target, fov, grow, sat, grey, ghost, cutZ, box}]}`.
Blender dựng cảnh theo đúng dữ liệu này, nên hai engine cùng góc máy, cùng lúc mọc. Đổi góc máy ở `l5.js`/`shots.js`
thì xuất lại `TRACK` và dựng lại cảnh Blender.
