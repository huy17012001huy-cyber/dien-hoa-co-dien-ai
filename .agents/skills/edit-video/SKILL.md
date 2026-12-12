---
name: edit-video
description: "Dựng và hoàn thiện video không cần tài khoản trả phí: render trang HTML/three.js ra video, ảnh tĩnh, lớp trong suốt hoặc dữ liệu camera; giọng đọc tiếng Việt offline (VieNeu); phụ đề; tiếng động; nhạc nền tự tạo; chuẩn âm lượng -14 LUFS và kiểm tra trước khi đăng. Dùng khi cần render, lồng tiếng, ghép nhạc, kiểm tra hoặc xuất video trong bộ skill video MEP. Không dùng để viết kịch bản hay dựng cảnh 3D (các skill dscons-video-mep-* lo phần đó). Use when rendering an HTML scene page to video, adding Vietnamese voice, captions, sound effects or music, or checking a video before posting, with no paid tool."
---

# Edit Video

Bộ công cụ hoàn thiện video chạy hoàn toàn trên máy: trình duyệt Edge/Chrome chạy ẩn (Playwright) vẽ từng khung,
ffmpeg ghép hình và tiếng, VieNeu đọc lời tiếng Việt không cần mạng. Dùng cho các skill `dscons-video-mep-*` và mọi trang HTML theo hợp đồng render. Chuẩn đầu ra: 1920×1080 hoặc 1080×1920, 30 fps, âm lượng -14 LUFS, đỉnh ≤ -1 dBTP.

## Khi nào dùng (when to use)

- Render một trang HTML (cảnh three.js, chữ động, lớp phủ) ra MP4, MOV trong suốt, ảnh tĩnh hoặc file JSON.
- Lồng giọng đọc, phụ đề, tiếng động, nhạc nền vào video câm rồi xuất bản cuối.
- Kiểm tra video trước khi đăng: kích thước, độ dài, âm lượng, tiếng động có nghe rõ không.
- Không dùng cho: dựng mô hình và cảnh (dscons-video-mep-filter / -threejs / -blender / -ket-hop), chọn tiếng động
  (kho-am-thanh).

## Cài một lần

Trước lần chạy đầu, và mỗi khi một bước báo thiếu công cụ: `python scripts/check_machine.py` (thêm `--blender`
khi làm Blender). Mỗi dòng ✗ ghi mã mục và dung lượng: hỏi người dùng từng mục, chờ đồng ý rồi mới cài đúng mục đó
bằng `--install <mục>` (`--install all` khi họ đồng ý cài hết); chỉ render khi dòng cuối là `✓ Machine ready`.
Từng thứ cần có:

- Python 3.10+, ffmpeg trong PATH, Edge hoặc Chrome. Gói Python (playwright, numpy, soundfile, scipy) cài đúng bản đã
  thử vào môi trường riêng `~/.video-mep/venv`, không đụng Python của máy; dòng `Python for the skills` cho biết Python
  nào chạy script của các skill (script `.sh`: đặt thư mục của Python đó lên đầu `PATH`).
- Giọng đọc VieNeu: người dùng tự cài theo hướng dẫn trên trang GitHub của VieNeu (https://github.com/pnnbao97/VieNeu-TTS; người dạy
  hướng dẫn trong video khóa học) và chạy thử một lần ở đó để VieNeu tự lấy mô hình giọng. Bộ skill không cài, không
  tải giọng, kể cả khi được nhờ: `check_machine.py` chỉ báo đã có hay chưa. Chưa có thì báo người dùng là thiếu giọng,
  chỉ trang GitHub đó và dừng bước giọng; các bước khác vẫn làm được: render, nhạc nền, tiếng động, chuẩn âm lượng,
  kiểm video (bỏ mục `voice` khỏi spec; phụ đề đi theo câu đọc nên chờ có giọng). Đã thử với vieneu 3.8.3.
- ffmpeg, Blender cài qua winget (Windows) hoặc brew (macOS); điều khoản do người dùng tự đồng ý trong cửa sổ lệnh của họ.
  Làm Blender trên Windows cần Git Bash (Git for Windows, mục `git`): bash của WSL không thấy Python của Windows.
- Tiếng động đọc từ skill `kho-am-thanh` (hoặc thư mục trong biến `VMEP_SFX_DIR`); tiếng nào spec gọi mà kho không có
  thì `finish_video.py` bỏ qua và báo ⚠, phim vẫn xong (không có tiếng động đó).

## Cách làm

Đường dẫn `scripts/`, `references/` tính từ `<thư mục skill>`, thư mục chứa SKILL.md này: viết đầy đủ trong ngoặc
kép, ví dụ `python "<thư mục skill>/scripts/render_page.py"` (PowerShell không hiểu `~`).

Trang cần render phải theo hợp đồng trong `references/hop-dong-trang.md` (READY, DURATION, SIZE, renderFrame).
Các skill dscons-video-mep-* tạo sẵn trang đúng hợp đồng.

1. Render: `python scripts/render_page.py <trang.html> --out renders/phim.mp4 --workers 3`. Lớp phủ trong suốt
   thêm `--transparent --out x.mov`; xem trước dùng `--stills 3,11,40 --out-dir stills`.
2. Nhạc nền nếu chưa có: `python scripts/music_bed.py --duration 60 --out audio/bed.wav --style calm|drive`.
3. Hoàn thiện theo file spec: `python scripts/finish_video.py specs/x.json` (định dạng spec ở đầu script).
4. Kiểm tra: `python scripts/check_video.py final/x.mp4 --size 1920x1080 --duration 60 --sfx mixed` (`--sfx mixed`
   đo đúng các mốc tiếng động bước 3 đã trộn, ghi trong `final/x.work/timing.json`; tiếng thiếu trong kho đã bị bỏ thì
   không đo).

Giọng đọc: `python scripts/voice.py --list` xem 25 giọng; mặc định "Hải Đăng". Lần đầu nạp model mất 1–2 phút,
sau đó khoảng 1 giây một câu; câu đã đọc được lưu trong `voice/cache` cạnh spec nên lần sau không đọc lại.

## Lỗi đã gặp và cách tránh

- Trang mở bằng `file://` không nạp được module và mô hình: script tự phục vụ thư mục trang qua localhost.
- Tiếng động trùng giọng hoặc nhạc thì không nghe thấy: luôn đo bằng `--sfx mixed`; mốc nào tăng dưới 1 dB thì
  tăng `vol` (tiếng vút cần khoảng 0,6–0,7 khi có nhạc).
- Đỉnh âm thanh trên -1 dBTP dễ rè khi tải lên mạng: finish_video đã giới hạn ở -1,5 dBTP; nếu ghép tay thì chạy
  check_video trước khi giao.
- Render nặng khi đang dùng Revit: giảm `--workers 1` để máy vẫn mượt.

## Xong khi (done)

- `check_video.py` in `✓ Ready` cho từng video giao, kèm số đo âm lượng và từng mốc tiếng động.
- Đã xem ít nhất vài khung (ảnh tĩnh hoặc trích từ video) để thấy chữ không đè nhau, không lệch khung.
- Nếu bước nào không chạy được (thiếu trình duyệt, chưa cài VieNeu), báo rõ phần thiếu; không giao video chưa kiểm.

## Tài nguyên

- `references/hop-dong-trang.md`: trang HTML cần cung cấp gì để render được, khi tự viết trang mới.
- `scripts/render_page.py`: trang → video / MOV trong suốt / ảnh tĩnh / JSON.
- `scripts/voice.py`: giọng đọc VieNeu offline, có bộ nhớ đệm.
- `scripts/music_bed.py`: nhạc nền tự tạo, không bản quyền.
- `scripts/finish_video.py`: giọng + phụ đề + tiếng động + nhạc + chuẩn âm lượng.
- `scripts/check_video.py`, `scripts/measure_sfx.py`: kiểm tra trước khi giao.
- `scripts/check_machine.py`: máy thiếu gì (Python, gói, ffmpeg, trình duyệt, VieNeu, kho âm thanh, Blender), `--install <mục>` để cài.
- Script chạy trên Windows, macOS và Linux; đã thử trên Windows 10. Test: `python -m unittest discover -s scripts/tests`.
