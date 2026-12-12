# Thư viện hiệu ứng three.js và cách sáng tạo thêm

Mã nằm trong dự án (mẫu của skill dscons-video-mep-filter): `studio/video/fx.js` (hiệu ứng), khóa trạng thái mới trong
`scene-color.js`, dữ liệu `flow.js` (do `flow_paths.py` ghi, chạy sẵn trong `prepare_scene.py`). Trang mẫu nối đủ mọi
hiệu ứng: `fxdemo.js` (`fxdemo-real.html`, `fxdemo-wide.html`, `fxdemo-lines.html`), 44 giây, mỗi đoạn tối đa hai hiệu
ứng, tên ở góc. Xem trước bằng ảnh tĩnh ở các giây 3, 10, 18, 25, 28.5, 34.5, 40.

## Hiệu ứng đã có

| Hiệu ứng | Người xem thấy | Cách gọi | Dữ liệu | Trên nền EEVEE |
|---|---|---|---|---|
| Nét viền | nét mảnh kiểu Shading with Edges | trang `-lines`; `edges`, `edgeColor` | cạnh gấp trong model-color.glb | được |
| Viền sáng | quầng màu nhấn quanh hệ đang dựng | `cfg.glow(t)` (trang `-lines`) | mặt của nhóm hệ | được |
| Nhãn bám ống | chấm + đường dẫn + tên | `TAGS` trong `l5.js` | `labels.js` | được |
| Thẻ chú thích | thẻ tên + dòng phụ bám một thiết bị | `callouts(LABELS, [{name, sub, t0, t1, goal}])` | `labels.js` | được |
| Dòng chảy | vệt sáng mảnh, thưa, chạy chậm trên thân ống theo màu filter từng đường, theo chiều chảy | `flow(FLOW)`; `state.flow = {groups, k}` | `flow.js` (đường tâm từ mạng đầu nối) | được |
| Chú giải hệ | bảng 5 hệ màu filter, hệ đang nói sáng lên và liệt kê loại ống | `legend(SYSTEMS)`; `state.legend = {k, active}` | `flow.js` SYSTEMS | được |
| Bản đồ nhỏ | mặt bằng cả tầng ở góc, mũi tên chỗ đứng, khung vùng cắt | `miniMap()`; `state.minimap` | hộp bao mô hình | được |
| Vẽ dần | nét (rồi mặt) hiện dần từ dưới lên, như bản vẽ dựng thành mô hình | `state.drawZ` (mm), `faces` 0..1, `edgeColor`, `edges` | mô hình | chỉ three.js thuần |
| Lật trần | trần quét đi dọc công trình, lộ hệ phía trên | `state.ceil: 1`, `ceilReveal` 0..1, `ceilLift` mm | nhóm `context_ceil` | chỉ three.js thuần |
| Tách lớp | các hệ tách thành tầng theo chiều cao, kèm tên mỗi lớp | `state.explode` 0..1 (`explodeGap`); `layerLabels(NAMES, SYSTEMS)` | nhóm hệ | chỉ three.js thuần |
| Nâng lớp theo ngày | hệ của ngày thi công nổi lên trên tầng thành lớp riêng, mọc dần, rồi hạ vào chỗ; hệ ngày trước mờ trong tầng | `state.lift = { <nhóm>: mm }`, `state.labels = { <nhóm>: 0..1 }` (xem `tl9.js`, kịch bản `tach-lop-script.json`) | nhóm hệ | được (Blender đặt khóa vị trí z theo `lift` trong TRACK) |
| Isometric | góc nhìn song song, hộp cắt một vùng | `camera(t)` trả `{ ..., ortho: nửa chiều cao mm }` | mô hình | chỉ three.js thuần |
| Tia quét | mặt phẳng sáng quét ngang mô hình khi chuyển chương | `scan()`; `state.scan` 0..1 | hộp bao mô hình | được |

"Chỉ three.js thuần": khung EEVEE không có trạng thái đó, nên đoạn phim ấy vẽ bằng trang `-real` (có nắng, bóng)
thay cho nền Blender, chuyển cảnh bằng mờ dần. Trang nối hiệu ứng: `mount({ fx: [flow(FLOW), legend(SYSTEMS), …] })`,
rồi `state(t)` trả các khóa ở bảng trên (xem `fxdemo.js`).

## Liều lượng (rule: at most two effects per view)

Mỗi khung hình tối đa **hai** hiệu ứng (chữ tiêu đề, phụ đề không tính). Hiệu ứng thứ ba phải chờ một cảnh khác. Đổi
hiệu ứng giữa các cảnh cho đa dạng, đừng để dòng chảy hay bản đồ nhỏ chạy suốt phim. Khi lập bảng cảnh, ghi cột "hiệu
ứng" cho từng cảnh và đếm: cảnh nào ba cái trở lên thì tách cảnh hoặc bỏ bớt trước khi gửi duyệt.

## Chiều dòng chảy (flow direction)

Người xem là kỹ sư Cơ Điện: chảy sai chiều là sai kiến thức, không phải lỗi đẹp xấu. `flow_paths.py` suy chiều từ thiết
bị cuối mà hệ phục vụ, đo khoảng cách dọc mạng đầu nối (Dijkstra), không đoán đầu tuyến:

| Hệ | Chiều |
|---|---|
| Nước lạnh cấp (xanh lá) | chảy **vào** FCU |
| Nước lạnh hồi (tím) | chảy **ra** khỏi FCU |
| Thoát nước, xí, mưa, nước ngưng | tự chảy về điểm thấp nhất của mỗi tuyến liền (đầu ra) |
| Nước nóng | ra từ bình nóng lạnh |
| Nước lạnh sinh hoạt | tới thiết bị vệ sinh, bình nóng |
| Chữa cháy | tới đầu phun, hộp chữa cháy |
| Gió cấp, gió tươi | tới miệng gió (gió tươi cả tới FCU) |
| Gió hồi, gió thải, hút bếp | đi ra từ miệng gió, chụp hút |
| Thông hơi, hệ không nối tới thiết bị cuối | **không vẽ** (chưa biết chiều) |

Phụ kiện không có hệ ("Undefined") cho phép đi qua nhưng không có vệt. Script in số phần tử có dòng chảy mỗi hệ; hệ nào
"direction unknown" thì không được nói chiều chảy của hệ đó trong lời đọc. Trước khi gửi duyệt, xem một đoạn 3–4 giây
quanh một FCU: xanh lá phải chạy vào, tím chạy ra.

## Lưu ý đã gặp

Bản dòng chảy đầu tiên là vòng chấm dày đặc, người xem thấy như côn trùng bò, "sợ quá": giữ vệt sáng thưa (3,2 m một
vệt), mềm, chậm, không viền tròn; vệt đặt nhô ra trước thân ống 26 cm vì đường tâm nằm trong ống. Bản thứ hai đoán đầu
tuyến là phần tử lớn nhất nên ống hồi chảy ngược: đã thay bằng luật thiết bị cuối ở trên. Render nhiều luồng trên card
4 GB có thể hết bộ nhớ khi nạp mô hình: dùng 1 luồng.

## Sáng tạo thêm hiệu ứng

Mỗi video, khi lập 5 ý tưởng và bảng cảnh, đề xuất cả hiệu ứng three.js hợp nội dung, không chỉ dùng bảng trên:

1. Chọn hướng, nhịp, cách mở và kết theo nội dung video: chữ đủ lớn, mỗi phim một hệ phong cách, không bịa dữ liệu.
2. Xem các hiệu ứng có sẵn trong trang trình diễn (`fxdemo.js` của mẫu dự án) và bảng trên; ý nào hợp thì làm phiên
   bản bám mô hình (ví dụ thẻ trên chữ nói → thẻ bám thiết bị Revit; đẩy chậm trước khi lộ → máy đẩy vào vùng nhiều ống).
3. Viết mỗi đề xuất hiệu ứng mới thành một dòng như bảng trên: tên, người xem thấy gì, dữ liệu từ đâu (chỉ dữ liệu
   Revit có thật: phần tử, hệ, đầu nối, màu filter, cao độ), chạy được trên nền EEVEE hay chỉ three.js thuần, công sức.
4. Chỉ viết code sau khi người dùng duyệt. Hiệu ứng dùng lại được thì viết vào `fx.js` của mẫu dự án (skill
   dscons-video-mep-filter), thêm một đoạn vào `fxdemo.js` và một dòng vào bảng "Hiệu ứng đã có"; hiệu ứng riêng của
   một video thì để trong trang của video đó.
