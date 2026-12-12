# Render và hoàn thiện video (chạy trên máy, không cần tài khoản trả phí)

Bản này dùng skill `edit-video` (cài cùng bộ): trình duyệt chạy ẩn vẽ từng khung, ffmpeg ghép, giọng
VieNeu offline. Trong các lệnh dưới, `$E` là thư mục `scripts` của skill `edit-video`; gán một lần ở thư mục dự án (dự án do
`new_project.py` tạo biết chỗ cài skill): Git Bash `E="$(python studio/tools/skills_dir.py)"`; PowerShell
`[Console]::OutputEncoding = [Text.Encoding]::UTF8; $E = python studio/tools/skills_dir.py` (vế đầu giữ đúng dấu
tiếng Việt trong đường dẫn). Đường dẫn có thể có dấu cách: luôn viết `"$E/..."` trong ngoặc kép. Cài một lần theo SKILL.md của skill đó.

## Render trang

```bash
cd studio/video
python "$E/render_page.py" l1-wide.html --out ../renders/l1-wide.mp4 --workers 3            # phim câm
python "$E/render_page.py" l5-lines.html --transparent --out ../renders/l5-lines.mov       # lớp trong suốt (ProRes 4444)
python "$E/render_page.py" l5-wide.html --stills 3,17,40 --out-dir ../review/l5            # xem trước
python "$E/render_page.py" l5-wide.html --data TRACK --out ../renders/l5-track.json        # camera cho Blender
```

Đang dùng Revit hoặc đang dạy thì `--workers 1`. Hàng đợi render rồi hoàn thiện liền nhau:
`python studio/tools/run_sh.py studio/tools/render_queue.sh l1-wide.html:20-phim-dai.spec.json l1-tall.html:20-phim-dai-9x16.spec.json`.

## Giọng đọc, phụ đề, nhạc

- Kịch bản có lời: sửa `studio/tools/long_scripts.py`, chạy nó rồi `python voice_layout.py ../specs/<ten>.json`.
  Script đọc mọi câu bằng VieNeu trong một lần nạp model (lần đầu 1–2 phút), xếp câu nối tiếp, ghi timeline cho
  trang và spec hoàn thiện. Đổi lời thì chạy lại, không sửa tay file timeline. Xem giọng: `python "$E/voice.py" --list`.
- Nhạc nền tự tạo, không bản quyền: `python "$E/music_bed.py" --duration 60 --out ../audio/bed.wav --style calm`
  (`drive` có nhịp trống nhẹ, hợp teaser). Có file nhạc riêng thì ghi thẳng vào `bed` của spec.
- Tiếng động: chọn theo skill `kho-am-thanh` (3–4 tiếng cho 30 giây, 5–7 cho 1–2 phút), ghi vào `sfx` của spec.

## Hoàn thiện và kiểm tra

```bash
cd studio/tools
python -X utf8 finish_video.py ../specs/<ten>.spec.json                       # giọng + phụ đề + tiếng động + nhạc, -14 LUFS
python "$E/check_video.py" ../final/<ten>.mp4 --size 1920x1080 --sfx mixed      # dọc: --size 1080x1920
```

`--sfx mixed` đo đúng các mốc tiếng động finish_video đã trộn vào phim (nó in dòng `sound effects mixed at …` và ghi
vào `../final/<ten>.work/timing.json`); tiếng không có trong kho đã bị bỏ thì không đo, không có tiếng nào thì không
đo gì. Đừng gõ tay các mốc của spec. Mốc nào tăng dưới 1 dB thì tăng `vol` của mốc đó (tiếng vút 0,6–0,7 khi có nhạc)
rồi chạy lại finish_video. Video giao khi dòng cuối là `✓ Ready`.
