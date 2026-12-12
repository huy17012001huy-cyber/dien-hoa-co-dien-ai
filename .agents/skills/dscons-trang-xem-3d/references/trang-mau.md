# Trang mẫu: cấu trúc và cách thêm tính năng

## Thư mục trang sau khi chuẩn bị

```
<TEN TRANG>/
  index.html, xem.js, xem.css, 07_DSCons_XepNgang_DuongBan_KhongNen.svg   (chép từ trang mẫu, sửa thoải mái)
  lib/three.module.js                                                      (three.js r170, không sửa)
  du-lieu/mo-hinh.glb      mô hình nhẹ: mỗi nhóm một mesh, POSITION (mm), COLOR_0 (byte), tam giác
  du-lieu/mo-hinh.json     tieu_de, nhom, khung và ca_mo_hinh ([min], [max] mm), tang [{ten, z}], goc_nhin [{ten, mat, nhin}], co_thong_so
  du-lieu/thiet-bi.json    [{id, loai, ho, kieu, he, tang, mau, hop: [x0,y0,z0,x1,y1,z1] mm, thong_so: [[tên Revit, giá trị]]}]
```

`du-lieu/` do `chuan_bi.py` ghi lại mỗi lần chạy; đừng sửa tay trừ `goc_nhin` (hoặc sửa script).
Cao độ tầng (`tang`) là ước lượng từ phần tử của tầng đó, không phải cao độ Level trong Revit.

## Các phần của xem.js

| Phần | Làm gì |
|---|---|
| Hằng đầu tệp | Tên hệ, tên thông số tiếng Việt, hệ tắt sẵn |
| tải | Tải glb có thanh tiến độ, đọc glb (không cần GLTFLoader) |
| `dungCanh` | Mỗi nhóm một mesh, màu theo đỉnh, kính trong suốt theo alpha của Revit |
| điều khiển | Xoay (kéo), thu phóng (lăn chuột, chụm hai ngón), kéo ngang (chuột phải, Shift, hai ngón) |
| `chon` | Chạm: tìm điểm trúng, chọn phần tử có hộp bao nhỏ nhất chứa điểm đó, hiện thẻ thông số, vẽ khung |
| nhãn | Nhãn bám thiết bị (ghim từ thẻ thông số), lưu trong trình duyệt |
| bảng chọn | Bật tắt hệ, tường sàn mờ, cắt theo tầng và thanh cao độ cắt, góc nhìn, lưu và chép góc |
| `window.XEM` | `ready`, `batNhom(nhom, bat)`, `nhomDangHien()`, `denGoc(goc)`, `hienTin(phanTu)`: dùng khi kiểm bằng trình duyệt chạy ẩn |

Tọa độ: tệp tính mm, Z lên; cảnh tính mét (nhóm `model` thu 0,001). Mặt cắt dùng hai mặt phẳng `catTren`, `catDuoi`
gắn vào mọi vật liệu.

## Thêm tính năng thường gặp

- Nhãn có sẵn cho thiết bị lớn (máy lạnh, tủ điện): lọc `thietBi` theo `loai` (ví dụ `Mechanical Equipment`,
  `Electrical Equipment`) rồi đẩy vào mảng `nhan` lúc tải.
- Tìm theo tên hệ: ô nhập, lọc `thietBi` theo `he`, gọi `hienTin` và `denGoc` tới hộp bao của phần tử.
- Đo khoảng cách: hai lần chạm lấy hai điểm trúng, vẽ `THREE.Line`, hiện số mét.
- Ẩn hiện theo phân loại hệ trong một nhóm (cấp, thoát): cần tách mesh theo phần tử; làm thêm bước trong bản chép của
  `chuan_bi.py` (dùng hộp bao để gán tam giác cho phần tử) rồi mới làm trên trang.
- Chụp ảnh màn hình trang: `renderer.domElement.toDataURL()` sau một lần vẽ (đặt `preserveDrawingBuffer: true`).

## Kiểm bằng trình duyệt chạy ẩn

Mở trang bằng Playwright (Edge hoặc Chrome, có trong môi trường của bộ skill), chờ `window.XEM.ready`, bấm thật vào nhãn
"Ống gió" rồi đọc `window.XEM.nhomDangHien()`, chụp ảnh ở khung 1366×800 và 390×844, mở ảnh ra xem.
