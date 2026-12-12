---
name: dscons-video-bang-trang
description: Video vẽ tay bảng trắng theo mẫu DSCons (16:9, giọng Hải Đăng, nhãn "Bản thử" và "Hình minh họa do AI dựng", không tiếng bút chì, chỉ 3-5 tiếng động ở chỗ quan trọng). Dùng khi cần giải thích một khái niệm hay so sánh hai phương án Cơ Điện bằng hình nét vẽ hiện dần theo lời đọc - hệ chữa cháy ướt và khô, sơ đồ cấp thoát nước, nguyên lý điều hòa, các bước thi công. Xây trên look whiteboard của gói animated-explainer (công cụ làm video đi kèm bộ skill).
---

# Video bảng trắng kiểu DSCons (dscons-video-bang-trang)

Làm ra: video 16:9, mỗi cảnh 25-35 giây; một bàn tay vẽ hình nét lên giấy theo lời đọc, rồi tô màu nhẹ. Hai nhãn
xanh DSCons ở dải trên: "Bản thử – nội dung chờ kiểm" (trái) và "Hình minh họa do AI dựng" (phải). Không logo (đúng
bản đã duyệt). Mẫu đã duyệt: D3 "Hệ chữa cháy ướt và hệ khô" (`example/`).

Cần có: công cụ làm video đi kèm bộ skill (lệnh `reelcrew`) đã cài và đăng nhập; tài khoản sở hữu gói **animated-explainer** (gói trả phí của công cụ, anh chị tự mua).

## Luật của DSCons (giữ cho mọi video)

- **Giọng:** VieNeu "Hải Đăng", chạy trên máy, miễn phí (mặc định của look khi `--lang vi`). Chỉ 1 bản đọc mỗi câu
  (`--takes 1`, mặc định): máy yếu so nhiều bản thì bộ nghe (Whisper) treo. Giọng miền Bắc làm máy nghe lẫn tr/ch,
  d/r/gi, s/x: câu bị chấm thấp vì các chữ này thì nghe lại bằng tai, đọc đúng thì giữ; không sửa câu chỉ để lấy điểm.
- **Từ điển:** chép `{{SKILL_ROOT}}/dscons/dictionary.json` vào thư mục làm việc (cạnh `BRAND.md`); đã có tệp thì gộp
  mục `say` và `hear.terms`, không chép đè.
- **Nhạc:** nền synth miễn phí của look (`music.py` không có `--from`). Không dùng dịch vụ trả phí (ElevenLabs...) trừ
  khi người dùng tự chọn và đã biết giá.
- **Thương hiệu:** chữ Arial, màu #005082 (chính), #64C8DC (chỉ viền, mảng lớn), #EBF5FA (nền nhãn). Hình nét giữ
  trống dải trên khoảng 90 px cho hai nhãn.
- **Bản thử:** nhãn "Bản thử – nội dung chờ kiểm" ở trên mọi khung cho tới khi kỹ sư kiểm xong; kiểm xong thì xóa dòng
  `<div class="tag left">` trong `video/index.html` của dự án.
- **Dữ kiện:** mỗi câu kỹ thuật là một dòng `- [ ]` trong `data/facts.md` để kỹ sư đánh dấu. Lời ý chung, không số
  liệu thì ghi rõ ở đầu facts.md.
- **Không tên hãng:** không tên, logo, sản phẩm của hãng thiết bị thật; dùng tên chung (VRF, không VRV).
- **Hình:** hình nét do AI hay code vẽ luôn giữ nhãn "Hình minh họa do AI dựng". Không vẽ mặt người thật, không giả
  giọng người thật.
- **Máy:** việc nặng (giọng, hình, render) chạy lần lượt, không chạy chồng.
- **Giao:** `finalize.py` phải báo `check: ready`; còn cảnh báo thì nói rõ từng cái.

## Tiếng động: bỏ tiếng bút chì, chỉ 3-5 tiếng ở chỗ quan trọng

Bản gốc của look gõ tiếng bút chì cắt vụn suốt lúc vẽ (D3 bản 1 có 41 lần); DSCons bỏ hẳn. Thay vào đó 3-5 tiếng
ở đúng chỗ chuyển ý: mở bài, chỗ báo rủi ro, chuyển sang phần mới, câu tóm lại.

1. Tạo dự án với `--no-pencil` (ghi `"pencil": false` vào `whiteboard.json`).
2. Chọn tiếng theo luật của skill `kho-am-thanh` nếu máy có (bài giảng nghề: whoosh ngắn khi chuyển cảnh, một tiếng
   căng thẳng ở chỗ rủi ro, một tiếng ding ở câu chốt; một kiểu whoosh, một kiểu ding cho cả video). Tệp tiếng
   **không kèm trong skill này**: dùng tiếng miễn phí của anh chị (kho Pixabay hay Mixkit tải về theo giấy phép của
   họ), hoặc bộ miễn phí của công cụ (`reelcrew sfx defaults --type <type> --sheet sheet.png`, tiếng CC0
   `reelcrew sfx find "<chất liệu hành động>"`). Tiếng tạo riêng (`reelcrew sfx make`) có phí: hỏi trước.
3. Cắt khoảng lặng đầu mỗi tiếng rồi lưu vào `audio/sfx/` của dự án (`FF` là `bin` của `reelcrew ffmpeg path --json`):
   ```bash
   "$FF" -y -i <tiếng gốc> -af "silenceremove=start_periods=1:start_threshold=-50dB" -ar 48000 $P/audio/sfx/<tên>.wav
   ```
4. Đặt tiếng vào khoảng lặng giữa hai câu (`audio/vo.srt`: chỗ câu trước hết, câu sau chưa bắt đầu, dài từ 0,6 giây).
   Đo chắc chỗ đó im: `"$FF" -ss <t> -t 0.8 -i $P/audio/vo.wav -af volumedetect -f null -` cho `mean_volume` dưới
   khoảng -40 dB. Tiếng mở bài đặt ở 0.0.
5. Chạy `music.py` như skill gốc, rồi viết `$P/mix.json` theo `example/mix.json` (giọng `audio/vo.wav`, nền
   `audio/music/bed.wav` volume 0.16, duck, fade 1.5/3; mỗi tiếng `{"sound": "audio/sfx/<tên>.wav", "t": <giây>,
   "db": -20}`; tiếng chuông như ding `-22`, ting `-26`), và trộn thay cho `mix-audio.py`. Tiếng hiệu ứng phải nhỏ,
   thấp hơn đỉnh giọng đọc khoảng 18-24 dB: người làm nghề nghe tiếng chuông cao là thấy chói dù số đo thấp. Đo lại
   từng mốc so với bản trộn không có tiếng: tăng 1-5 dB là vừa, không tăng là chìm, tăng hơn 8 dB là to quá:
   ```bash
   cd "$P" && reelcrew mix mix.json --out audio/final-mix.wav --force
   ```
   `duration` trong mix.json lấy từ `reelcrew render $P/video/index.html --data DURATION`.
6. `finalize.py $P`, rồi `reelcrew check $P/renders/<slug>.mp4 --cues $P/mix.json`. Báo người dùng các mốc giờ của
   từng tiếng để nghe lại bằng tai.

## Các bước

Chạy `reelcrew skill animated-explainer`, chọn look `whiteboard`, làm theo `$E/whiteboard/references/steps.md` của nó
(`E` là thư mục `scripts` của skill đó), với những khác biệt dưới đây. `OWN={{SKILL_ROOT}}` là thư mục skill này.

1. **Tạo dự án rồi chép tệp DSCons đè lên** (init không ghi đè, nên chép sau init):
   ```bash
   reelcrew python $E/whiteboard/init-project.py $P --aspect 16:9 --lang vi --no-pencil
   cp -R "$OWN/scripts/whiteboard/templates/video/." "$P/video/"
   ```
   PowerShell: `Copy-Item -Recurse -Force "$OWN\scripts\whiteboard\templates\video\*" "$P\video\"`.
2. **Lời:** `script.txt` một câu mỗi dòng (8-16 chữ), câu ngắn, lời thường, gọi người xem "anh chị", câu cuối hỏi
   lại người xem. `voice.py $P` (mặc định 1 bản mỗi câu).
3. **Hình nét mỗi cảnh:** `line-art.py` tạo ảnh qua `reelcrew image create` (có phí: hỏi trước), hoặc vẽ bằng code
   miễn phí như `example/draw-line-art.py` của D3 (Pillow, nét xám đều run nhẹ, điểm nhấn xanh, đỏ, cam; mỗi vật
   một ô riêng cách xa nhau; không chữ trong hình). Dải trên khoảng 90 px để trống cho hai nhãn.
4. **Vùng, ảnh tĩnh, render:** như skill gốc. Ở ảnh tĩnh xem hai nhãn không đè lên hình.
5. **Âm thanh và giao:** theo mục Tiếng động ở trên.

## Tệp trong skill này

| Tệp | Vì sao |
|---|---|
| `scripts/whiteboard/templates/video/index.html` | Bản gốc thêm hai nhãn DSCons ở dải trên (Bản thử, Hình minh họa do AI dựng), Arial |
| `dscons/dictionary.json` | Cách đọc thuật ngữ Cơ Điện |
| `example/` | Lời D3 (`script.txt`), cảnh (`scenes.json`), `facts.md`, `mix.json` 4 tiếng (tệp tiếng không kèm), `draw-line-art.py` vẽ hình bằng code, 2 ảnh tĩnh |
