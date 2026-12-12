# Thể loại video, khung hình, chữ và âm thanh

## 5 trang có sẵn (`studio/video`)

| Trang | Thể loại | Lời đọc | Độ dài mẫu |
|---|---|---|---|
| `l1` | Phim dựng hình: tòa nhà dựng trắng đen, mỗi ngày thi công một hệ mọc lên đúng màu, rồi vào trong, cắt từng phần, ra ngoài | có, phụ đề | 2 phút 16 giây |
| `l2` | Teaser theo nhịp nhạc: cắt cảnh theo phách, chữ lớn | không | 1 phút 12 giây |
| `l3` | Chữ chạy theo giọng: chữ động trên nền cảnh mờ | có | 1 phút 15 giây |
| `l4` | Tiến độ 9 ngày: hàng ngày thi công, thẻ ngày, ống của ngày đó mọc | có | 1 phút 51 giây |
| `l5` | Phim trình diễn 60 giây, chỉ nhạc (dscons-video-mep-threejs) | không | 60 giây |

Mỗi trang có bản `-wide` (16:9, 1920×1080) và `-tall` (9:16, 1080×1920), do `long_pages.py` ghi. Lời đọc và mốc
thời gian lấy từ `long_scripts.py` → `voice_layout.py` → `l*-timeline.js`; đổi nội dung thì sửa kịch bản rồi chạy lại.

## Nội dung

- Tên, chữ cảnh kết, logo và nhãn góc nằm trong `studio/video/brand.js`; mặc định không có logo. Thêm logo riêng
  thì đặt file ảnh cạnh các trang và ghi tên file vào `logo`.
- Lời đọc mẫu kể 9 ngày dựng một tầng công trình; đổi nội dung trong `long_scripts.py` cho đúng video của bạn.
- Không đọc thông số kỹ thuật (số đoạn ống, kích thước); nói người xem thấy được gì, làm được gì.

## Hình

- Bên trong: trần ẩn, kiến trúc và kết cấu một màu xám, ống giữ màu Revit. Bên ngoài: bật màu kiến trúc.
- Mỗi hệ zoom vào vùng nhiều phần tử nhất (`focus(g)` đọc `dense.js`), góc máy di chuyển chậm, không xoay vòng.
- Chữ trong vùng an toàn; khung dọc chừa trên và dưới cho giao diện TikTok/Reels. `window.LAYOUT` rỗng nghĩa là
  không có chữ ra ngoài vùng an toàn hay chồng nhau; render in cảnh báo khi có.
- Dòng chữ tiếng Việt cần `line-height` ≥ 1,3 để dấu không chạm dòng trên; chữ cuối dòng dùng khoảng trắng không
  ngắt (`&nbsp;`) để không còn một chữ đứng lẻ.

## Âm thanh

- Giọng: VieNeu "Hải Đăng"; câu cách câu khoảng 1 giây; phụ đề Arial nền tối.
- Nhạc nền dưới giọng, tự hạ khi có lời; phim chỉ nhạc thì nhạc to hơn.
- Tiếng động chọn theo kho-am-thanh: chỉ ở mở chủ đề, khúc chuyển, câu chốt; một kiểu vút, một kiểu ding mỗi video.
  Đo từng mốc sau khi xuất; mốc không tăng ít nhất 1 dB là chưa nghe thấy.
- Xuất -14 LUFS, đỉnh ≤ -1 dBTP.
