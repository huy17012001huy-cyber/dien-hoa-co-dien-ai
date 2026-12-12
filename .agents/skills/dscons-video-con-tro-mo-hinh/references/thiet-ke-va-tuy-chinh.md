# Thiết kế và tùy chỉnh

Đọc khi cần đổi hành vi của phim, tìm lỗi, hoặc giải thích cho học viên vì sao nó chạy như vậy.

## Ý chính: mỗi khung hình chỉ phụ thuộc thời điểm t

`assets/page/video.js` đặt `window.renderFrame(t)`. Không có trạng thái nối giữa các khung, nên có thể render một khung bất kỳ, một đoạn
(`render.mjs --from --to`), hoặc nhiều luồng cùng lúc. Bộ dựng hình chỉ làm ba việc cho mỗi khung: gọi `renderFrame(t)`, chụp màn hình trang,
ghi tệp. Trang phải đặt `window.READY = true` khi tải xong và `window.DURATION` (giây). `window.EV` (sự kiện tiếng), `window.TIMELINE` (mốc
thời gian) và `window.STATS` (số cú bấm) đọc bằng `render.mjs --data <tên>`.

## Dữ liệu cảnh (`page/scene/`)

| Tệp | Nội dung |
|---|---|
| `solid.bin` | tam giác: số đỉnh (uint32), xyz float32 (mét, Y hướng lên, gốc ở sàn giữa mô hình), chỉ số phần tử uint16 mỗi đỉnh |
| `edges.bin` | cùng dạng, cho các cạnh gấp trên 25 độ (nét viền kiểu Shading with Edges) |
| `elements.json` | mỗi phần tử: `g` và `sys` là nhóm theo quy tắc tên, `src` là host/ARC/STR, `link_instance_id` là mã link, `id` là mã phần tử, `col` là màu và `hide` là trạng thái ẩn |
| `view-graphics.json` | dữ liệu màu do add-in DSCons xuất trong thư mục `revit-readback` của cùng khung nhìn |

Mỗi phần tử có một trạng thái đọc trong shader từ một ảnh số thực: r = khối đặc hiện ra, g = khung dây, b = phát sáng, a = co giãn từ tâm.
Phim chỉ việc gọi `S.set(i, đặc, khungdây, sáng, cogiãn)` cho từng phần tử mỗi khung.

## Phần nào làm gì trong `video.js`

- `camAt(t)`: tổng quan, nghiêng về từng hệ trong chương của nó, rồi lùi ra; xoay quanh công trình chậm (0,55 độ mỗi giây).
- Gom cú bấm: mỗi phần tử lớn là một cú bấm, ống nhỏ gần nhau gộp tối đa 3 phần tử cùng hệ. Mỗi chương chia các cú bấm cho 28 chuột
  theo vùng (chọn điểm xa nhất rồi k-means), mỗi chuột đi theo đường gần nhất, bấm rải đều suốt chương.
- Thiết bị khớp `EQUIP` (đầu `video.js`) được chuột kéo khung chữ thập trước khi hiện; sửa biểu thức này khi nhãn thiết bị đổi.
- `ev` (cuối phần dữ liệu): tiếng click thưa tối thiểu 0,07 giây một cú để không thành tiếng ồn, tiếng vút đầu mỗi chương, tiếng quét laser,
  tiếng chuông ở cú bấm cuối.

## Tùy chỉnh thường gặp

| Muốn | Sửa |
|---|---|
| Đổi số chương, thứ tự hệ, tên chương, chữ thẻ kết | `assets/page/config.js` |
| Hệ không nhận ra đúng từ tên family | `scripts/rules.json`, chạy lại `build_scene.py` |
| Màu ống không có trong Revit | `COLOUR` trong `color-scene.js` |
| Tường thấp hơn hoặc cao hơn | `cutY` (mét) trong lời gọi `loadColourScene` ở `video.js` |
| Ánh nắng, bóng, độ phản chiếu | khối `sun`, `HemisphereLight`, `envMapIntensity` trong `color-scene.js` |
| Đổi hướng camera | `az`, `el` và `OVERVIEW` trong `camAt` |
| Có chữ cạnh chuột | `makeCursor(ov, 'Tên', màu)` trong `video.js` (mặc định bỏ chữ) |

## Số đo mẫu (mô hình tầng 5 của khóa, 3.168 phần tử, máy có card NVIDIA Quadro P1000)

Đo ngày 12/12/2026 bằng chính các script trong gói, Chrome chạy bằng card NVIDIA:

- Dựng cảnh từ FBX: 17 giây. Dữ liệu cảnh 90 MB (không nằm trong skill, mỗi dự án tự sinh).
- Render 1080p, 2 luồng: 1.800 khung trong khoảng 4 phút (7 đến 8 khung mỗi giây).
- Render 4K (`--size 3840x2160`), 2 luồng: 30 khung trong 11 giây, tức khoảng 11 phút cho phim 60 giây.
- `finish.py` ở 1080p, CRF 14: phim 60 giây nặng khoảng 143 MB. Ở 4K cùng CRF khoảng 370 MB (đo trên bản dựng bằng công cụ khác).
- Âm lượng: chỉ tiếng click thưa đạt khoảng -20 LUFS; thêm một bản nhạc nền (`make_audio.py --music`) thì đạt -14,0 LUFS, đỉnh -4,4 dBTP.
- Khung hình bị kẹt: mỗi lệnh gửi Chrome có hạn chờ 90 giây (`--timeout`) và khung lỗi được vẽ lại tối đa 3 lần; quá 3 lần thì dừng và báo khung nào.

## Khi chuyển sang mô hình khác

1. Xuất FBX đúng view 3D, bật hiện link kiến trúc và kết cấu.
2. Chạy `build_scene.py`, đọc số phần tử theo hệ, sửa `rules.json` đến khi mỗi hệ có số hợp lý.
3. Dùng dữ liệu add-in và FBX xuất từ cùng khung nhìn. Chạy `apply_filter_colours.py` như hướng dẫn trong SKILL.md.
4. Nếu tên link không nhận ra, sửa bản sao `rules.json`, dùng cùng bản đó với `--rules` cho cả hai lệnh dựng cảnh và áp dụng màu.
5. Sửa `config.js` cho khớp các hệ có thật.
