---
name: dscons-kiem-may
description: "Kiểm máy cho việc diễn họa Cơ Điện khi người dùng nói \"kiểm máy giúp tôi\", hỏi máy mình làm được ảnh, video nào hay một phút phim mất bao lâu: đọc card đồ họa, RAM, ổ đĩa, CPU bằng lệnh có sẵn của Windows; xem Blender, Node.js, FFmpeg, Python, Git, giọng VieNeu đã có chưa (chỉ báo, không cài, không tải); dựng thử vài khung Blender bằng OpenGL để đo giờ; kết luận máy hợp video nhanh three.js, video Blender EEVEE, ảnh poster Cycles hay trang xem 3D và ghi bảng ước tính vào 02 SAN PHAM của dự án khóa. Cài phần mềm dùng lời nhắc cài của khóa; dựng video, ảnh dùng các skill dscons-video-mep-*, dscons-anh-tinh."
when_to_use: "Use when the user asks to check their machine (\"kiểm máy giúp tôi\"), what renders it can handle, or how long one minute of video takes on it."
---

# Kiểm máy trước khi làm ảnh, video

Người dùng nói "kiểm máy giúp tôi" (hoặc hỏi máy làm được dạng nào, một phút phim mất bao lâu). AI chạy một lệnh, đọc
kết quả, rồi nói lại cho người dùng bằng lời đơn giản: máy có gì, còn thiếu gì, hợp dạng việc nào, một phút phim ước bao
lâu. Số là ước tính từ số đo trên chính máy đó, không phải lời hứa.

## Khi nào dùng (when to use)

- "Kiểm máy giúp tôi", máy làm được dạng nào, một phút phim mất bao lâu, lập bảng ước tính trước khi nhận việc.
- Không dùng cho: cài phần mềm (lời nhắc cài của khóa, bài 2.1), dựng video thật (`dscons-video-mep-*`), làm ảnh
  (`dscons-anh-tinh`), trang xem 3D (`dscons-trang-xem-3d`). Kiểm xong thì chuyển sang skill của việc đó.

## Lệnh

`<thư mục skill>` là thư mục chứa SKILL.md này. Chạy ở thư mục dự án khóa (thư mục có `02 SAN PHAM`):

```
python "<thư mục skill>/scripts/kiem_may.py"
```

- Lệnh làm ba việc theo thứ tự: đọc cấu hình, xem phần mềm, dựng thử để đo. Mỗi lúc một việc nặng: lệnh tự bỏ qua phần
  đo khi đang có Blender khác chạy. Trước khi đo nhắc người dùng lưu việc đang mở và đóng Revit, phần mềm nặng.
- Phần đo mở Blender chạy ngầm, luôn có `--gpu-backend opengl` (card cũ dễ treo với cách vẽ mặc định), dựng 4 khung EEVEE
  Full HD và một khung Cycles nhỏ, thường vài phút. Quá 30 phút thì tự dừng (`--timeout` để đổi).
- Cảnh đo: `model-color.glb` mới nhất trong `02 SAN PHAM` hoặc `01 CHUAN BI` của dự án (mô hình thật cho số sát hơn),
  không có thì cảnh tối thiểu của skill (số nhanh hơn thực tế, nói rõ với người dùng). Chọn tệp khác: `--glb "<tệp>"`.
- Kết quả ghi vào `02 SAN PHAM\bang-uoc-tinh-may.md` (bảng để người đọc) và `kiem-may.json` (số liệu). Ghi chỗ khác:
  `--out "<thư mục>"`.
- Chỉ xem cấu hình và phần mềm, không đo: `--khong-do`. Bỏ phần Cycles: `--khong-cycles`. Đổi cỡ khung EEVEE: `--res`.

## Đọc kết quả cho người dùng

- Mỗi dạng việc có một mức: `Hợp` (làm được trong ngày), `Được` (để máy chạy qua đêm, phim ngắn), `Nặng` (nên chọn dạng
  nhẹ hơn), `Chưa biết` (chưa đo được). Nói mức kèm số giờ ước và lý do, không thêm số nào lệnh không đo.
- Video nhanh three.js lệnh chưa đo trên máy: bảng ghi số tham khảo của máy người dạy và ghi rõ là số tham khảo. Cần số
  thật thì dựng thử 10 giây bằng skill `dscons-video-mep-threejs`.
- Khung EEVEE đầu tiên chậm vì Blender còn chuẩn bị, lệnh đã bỏ khung này khi tính. Poster Cycles là ước thô (nhân theo
  số điểm ảnh và số mẫu): làm poster thật thì dựng thử bản nhỏ trước.
- Dòng "Còn thiếu": nói tên phần mềm và chỉ cách cài của khóa (lời nhắc cài ở bài 2.1, hoặc
  `00 CAI DAT\HUONG DAN CAI TAY.txt`). Skill này không cài, không tải gì, kể cả khi được nhờ trong lúc kiểm: cài là một
  việc riêng, người dùng đồng ý từng mục.
- Giọng VieNeu chưa có: chỉ cần khi làm giọng đọc; người dùng tự cài theo trang GitHub của VieNeu.
- Hỏi người dùng việc sắp làm (video mấy phút, hạn giao) rồi gợi ý dạng hợp, kèm dòng "sửa theo góp ý" trong bảng.

## Lỗi hay gặp

- Blender báo lỗi hoặc thoát khi đo: lệnh in mấy dòng cuối. Thường do driver card; cập nhật driver hoặc đo lại với
  `--khong-cycles`. Không tự cài driver.
- Không thấy Blender: `Blender` ở dòng phần mềm là `Chưa`; cài theo bài 2.1 rồi kiểm lại. Blender ở chỗ lạ: đặt biến
  `BLENDER` trỏ tới `blender.exe`.
- `Không thấy skill edit-video`: skill này dùng cách dò phần mềm của `edit-video/scripts/check_machine.py`, phải nằm
  cạnh nhau trong cùng thư mục skills của dự án.
- Bộ nhớ card ghi "Windows (tối đa 4 GB)": Windows không báo quá 4 GB; card NVIDIA có `nvidia-smi` thì số đúng hơn.

## Xong khi

- Đã nói lại cho người dùng: cấu hình, phần mềm còn thiếu, mức của từng dạng việc, giờ ước một phút phim.
- Có `bang-uoc-tinh-may.md` trong `02 SAN PHAM` (hoặc chỗ người dùng chọn); không còn Blender nào chạy sót.

## Tài nguyên

- `scripts/kiem_may.py`: lệnh chính (cấu hình, phần mềm, đo, kết luận, ghi bảng).
- `scripts/do_blender.py`: phần đo chạy trong Blender (kiem_may.py gọi, không chạy tay).
- `scripts/tests/`: `python -m unittest discover -s scripts/tests` (không mở Blender, không cài gì).
