# Blender EEVEE: lệnh, thời gian, chạy dài

Mọi lệnh chạy từ `studio/`. `B` là đường dẫn `blender.exe` (mặc định Blender 5.3 trong Program Files, hoặc `BLENDER`). Git Bash:
`B="<đường dẫn blender.exe>"` rồi `"$B" ...`; PowerShell: `$B = '<đường dẫn blender.exe>'` rồi `& $B ...`.

## Dựng cảnh

```bash
"$B" -b --factory-startup -P tools/blender/build_scene.py -- --track renders/l5-track.json --look revit --out renders/blender/l5-revit.blend
"$B" renders/blender/l5-revit.blend -P tools/blender/open_view.py      # xem trong giao diện, Space để chạy thử
```

Cảnh khớp trang phim từng khung: mọc dần, cắt, hộp cắt, kiến trúc mờ (`ghost` trong TRACK), lớp hệ nổi lên (`lift` trong
TRACK → vị trí z của đối tượng). Bóng: vật liệu bóng đặc, phần phải tắt bóng (hệ chưa mọc đủ, kính, tường bị hộp cắt
che, mái và kết cấu nằm trên mặt cắt) thì tắt theo khung trên đối tượng; phần nằm trên mặt cắt được tách thành đối tượng
`<nhóm>__up` để tắt cả khối khi cắt.

Kiểu nhìn duy nhất: `revit`, mọi phần tử đúng màu filter của view, mờ, không bóng kim loại; kiến trúc màu Revit.
Ánh sáng: bầu trời multiple scattering + mặt trời, view Khronos PBR Neutral, phơi sáng -0,4. Bản `real` (vật liệu thật)
và `hybrid` (lai, trộn màu tôn mạ) đã bỏ hẳn khỏi `build_scene.py`: bản lai làm ống gió mềm xám bạc, khó nhận hệ.
Hạng mục view để xám (ví dụ ống luồn dây không có filter) thì đặt màu riêng cho phim trong `mep-video.json`
`video_colours` (skill dscons-video-mep-filter), không sửa model.

## Render khung

```bash
"$B" -b renders/blender/l5-revit.blend -P tools/blender/render.py -- --engine EEVEE --samples 16 --out renders/blender/eevee-revit --frames 121,991,1351   # đo thử
"$B" -b renders/blender/l5-revit.blend -P tools/blender/render.py -- --engine EEVEE --samples 16 --out renders/blender/eevee-revit --frames 1-1800      # cả phim
```

`--frames` nhận khoảng, danh sách (`1,300,900`) hoặc `@tệp` cho danh sách dài; khung có sẵn được bỏ qua. Phim dài
hơn 60 giây: khung cuối = thời lượng × 30. `--raytracing off` tắt dò tia (không khác với màu mờ, không nhanh hơn rõ).

Thời gian đo trên máy thử (Quadro P1000 4 GB): 32 mẫu khoảng 4–6 giây mỗi khung (16 mẫu khoảng 3 giây; ngoài nhà
cũng vậy); 8.500 khung của phim 4 phút 43 giây khoảng 10 giờ. Đo thử đủ các kiểu khung (ngoài nhà, hành lang, trong
phòng, lớp nổi): có lần một kiểu khung chậm gấp 10–30 lần các kiểu khác và chỉ lộ ra khi đo đủ. Luôn đo 3 khung trước rồi mới hứa giờ xong; ước giờ còn lại theo
tốc độ 100 khung gần nhất, không theo khung đầu.

## Chạy dài giờ

- Giữ máy thức: chạy nền `powershell -File tools/blender/keep-awake.ps1`.
- Báo tiến độ: đếm số PNG trong thư mục khung là số đúng (log có thể trễ).
- Khởi động lại máy: dừng script `.sh` trước, Blender sau; kiểm khung mới nhất mở được; bật máy rồi chạy lại đúng
  lệnh cũ. Bước đã ghi `DONE <tên>` trong log thì script bỏ qua.
- Phim ra hai tốc độ (ví dụ nhanh 1,12 lần): dựng tốc độ gốc rồi `setpts=PTS/1.12,fps=30` (bỏ khung đều đặn, ít hơn
  1 khung trong 9); tiếng nói tăng tốc `atempo` giữ nguyên giọng, phụ đề chia thời gian cho 1,12 (`speed` trong spec
  của `finish_video.py`).
- Nhường máy: trước giờ người dùng cần máy (dạy học, họp) dừng hết Blender; việc nhẹ chạy với ưu tiên thấp
  (`yield-to-revit.ps1` của skill dscons-video-mep-ket-hop).
