---
name: dscons-video-robot-giai-thich
description: Video 3D có robot dẫn chuyện "Gió" của DSCons (đội mũ bảo hộ, dựng bằng code) đứng cạnh các thẻ sơ đồ, so sánh hai hệ hay hai phương án Cơ Điện, 16:9, giọng Hải Đăng, logo DSCons. Dùng khi cần một video ngắn khoảng 50 giây kiểu "nên chọn A hay B" - VRF hay Chiller, hệ ướt hay hệ khô, ống PPR hay thép - có câu hỏi mở đầu, hai sơ đồ, bốn điều cần cân nhắc, thẻ tóm tắt và câu hỏi lại người xem. Xây trên look mascot-3d của gói character-animation (công cụ làm video đi kèm bộ skill).
---

# Video robot giải thích kiểu DSCons (dscons-video-robot-giai-thich)

Làm ra: video 16:9 khoảng 50 giây trên nền xanh DSCons đậm. Robot "Gió" (nhân vật tự tạo bằng code, không lấy từ
hình nào, không giống nhân vật hay người thật) đứng cạnh các thẻ vẽ trên canvas: câu hỏi của chủ đầu tư → Gió chào
và biểu trưng DSCons → sơ đồ phương án A → sơ đồ phương án B → bốn điều cần cân nhắc → thẻ tóm tắt hai cột → logo,
câu hỏi lại người xem, nút "Kể mình nghe nhé". Mẫu đã duyệt: D8 "VRF hay Chiller" (`example/`).

Cần có: công cụ làm video đi kèm bộ skill (lệnh `reelcrew`) đã cài và đăng nhập; tài khoản sở hữu gói **character-animation** (gói trả phí của công cụ, anh chị tự mua, có
look mascot-3d).

## Luật của DSCons (giữ cho mọi video)

- **Giọng:** VieNeu "Hải Đăng", chạy trên máy, miễn phí; không dùng ElevenLabs (mặc định của look) trừ khi người dùng
  tự chọn và đã biết giá. Chỉ 1 bản đọc mỗi câu (`--takes 1`): máy yếu so nhiều bản thì bộ nghe (Whisper) treo.
  Giọng miền Bắc làm máy nghe lẫn tr/ch, d/r/gi, s/x, nên `voice.py` hay báo câu dưới 90%: nghe lại các câu đó bằng
  tai, đọc đúng thì chạy lại với `--no-check` để giữ bản đọc; không sửa câu chỉ để lấy điểm.
- **Từ điển:** chép `{{SKILL_ROOT}}/dscons/dictionary.json` vào thư mục làm việc (cạnh `BRAND.md`); đã có tệp thì gộp
  mục `say` và `hear.terms`. Thuật ngữ trong lời đọc còn được viết lại cách đọc ở `say` của từng câu `script.json`.
- **Nhạc:** `music.py --synth` (miễn phí). Không `--make` (ElevenLabs, có phí) trừ khi người dùng tự chọn và biết giá.
- **Thương hiệu:** màu #005082, #64C8DC (chỉ mảng lớn, điểm nhấn), #EBF5FA, chữ Arial, logo chính thức là ảnh trong
  `assets/logo/` (không gõ lại chữ DSCons, không vẽ lại). Biểu trưng hiện khi Gió chào; logo ngang ở thẻ cuối.
- **Bản thử:** dòng "Bản thử – nội dung chờ kiểm" góc dưới phải mọi khung (`brand.js` › `draftNote`) cho tới khi kỹ
  sư kiểm xong; dòng "Nhân vật hoạt hình và sơ đồ do AI dựng, chỉ để minh họa" góc dưới trái (`aiNote`) luôn giữ.
- **Dữ kiện:** mỗi câu kỹ thuật (lời đọc, chữ trên thẻ, chi tiết sơ đồ) là một dòng `- [ ]` trong `data/facts.md` để
  kỹ sư đánh dấu. Sơ đồ chỉ minh họa, không theo tỷ lệ: ghi rõ trong facts.md.
- **Không tên hãng:** không tên, logo, sản phẩm của hãng thiết bị thật; dùng tên chung (VRF, không VRV).
- **Nhân vật:** chỉ Gió hoặc nhân vật tự tạo khác bằng code; không dựng lại nhân vật có bản quyền, không giả mặt hay
  giọng người thật.
- **Máy:** việc nặng (giọng, render) chạy lần lượt, không chạy chồng.
- **Giao:** `finalize.py` phải báo `check: ready`; còn cảnh báo (ví dụ câu nghe lại dưới 90% vì giọng miền Bắc) thì
  nói rõ từng cái.

## Các bước

Chạy `reelcrew skill character-animation`, chọn look `mascot-3d`, làm theo `$E/mascot-3d/references/steps.md` của nó
(`E` là thư mục `scripts` của skill đó) phần promo (bước 1-6), với những khác biệt dưới đây. `OWN={{SKILL_ROOT}}`.

1. **Tạo dự án rồi chép tệp DSCons đè lên** (init không ghi đè; các tệp mẫu nằm ở gốc dự án):
   ```bash
   reelcrew python $E/mascot-3d/init-project.py $P --aspect 16:9 --lang vi --slug <slug>
   cp -R "$OWN/scripts/mascot-3d/templates/." "$P/"
   ```
   PowerShell: `Copy-Item -Recurse -Force "$OWN\scripts\mascot-3d\templates\*" "$P\"`. Sửa `mascot.json`:
   `"voice": { "engine": "vieneu", "promo": "Hải Đăng", "speakers": {} }`. Trang chỉ làm 16:9.
2. **Thương hiệu và nhân vật:** `brand.js` và `character.js` đã là DSCons và Gió; bỏ qua bước dựng nhân vật mới (chỉ
   chạy `check-character.py` nếu sửa Gió). Câu hỏi ở thẻ cuối là `brand.js` › `tagline`: viết lại cho mỗi video.
3. **Lời:** `script.json` 9 câu `M01`-`M09` theo khung của `example/script.json`: câu hỏi của chủ đầu tư → Gió chào
   → phương án A (2 câu) → phương án B (2 câu) → bốn điều cần xem → tóm tắt → hỏi lại người xem. Mỗi câu từ 8 chữ
   trở lên (câu 2-3 chữ máy nghe sai), thuật ngữ viết lại cách đọc ở `say`.
4. **Giọng:** `voice.py $P --engine vieneu --takes 1`, rồi `build-vo.py $P`, rồi
   `reelcrew python $P/tools/place-lines.py $P` (đặt giờ từng câu theo bản đọc: M01 ở 0,9 giây, nhịp nhạc sau M01,
   0,45 giây giữa hai câu cùng cảnh, 0,9 giây trước câu mở cảnh mới, phim kết thúc 3 giây sau M09), rồi
   `make-vo-data.py $P`.
5. **Trang `film/index.html` và `story.js`:** là bản D8. Đổi đề tài thì viết lại chữ và mốc lời trong `story.js`
   (`word('M03', 'nhiều')` là lúc chữ đó được đọc), và vẽ lại hai sơ đồ trên canvas: `drawVRF` (khối `vrf` của
   story.js) và `drawChiller` (khối `chiller`) cho phương án A và B của đề tài mới (đổi tên hàm cho dễ đọc thì đổi cả
   hai tệp). Bốn thẻ cân nhắc có sẵn 4 hình: `size`, `zones`, `plant`, `team`. Sơ đồ là hình khối đơn giản, nhãn tiếng
   Việt, không logo hãng.
6. **Nhạc, tiếng động:** `music.py $P --synth`, `sfx.py $P --free`.
7. **Ảnh tĩnh (bắt buộc), render, trộn, giao:** như skill gốc (`reelcrew render $P/film/index.html --stills ...`,
   `mix-audio.py`, `finalize.py`). Ở ảnh tĩnh xem chữ tiếng Việt đủ dấu, thẻ không che Gió, hai dòng góc dưới đọc được.

Giới hạn đã biết: nền xanh đậm (quy chuẩn DSCons ưu tiên nền sáng); chỉ có khổ 16:9.

## Tệp trong skill này

| Tệp | Vì sao |
|---|---|
| `scripts/mascot-3d/templates/brand.js` | Màu, chữ Arial, logo ảnh, dòng bản thử và dòng "do AI dựng" của DSCons |
| `scripts/mascot-3d/templates/character.js` | Robot Gió: mũ bảo hộ xanh, áo xanh DSCons, ba lô dàn nóng |
| `scripts/mascot-3d/templates/film/index.html` | Trang promo của look viết lại thành video giải thích: thẻ câu hỏi, hai sơ đồ canvas, bốn thẻ cân nhắc, thẻ tóm tắt, thẻ cuối có logo |
| `scripts/mascot-3d/templates/story.js` | Chữ và mốc lời của từng cảnh (bản D8) |
| `scripts/mascot-3d/templates/film/character.html` | Nhãn tấm nhân vật: dấu tròn của mini bot không phải logo DSCons |
| `scripts/mascot-3d/templates/beds.json` | Nền nhạc synth miễn phí thay cho nhạc mẫu |
| `scripts/mascot-3d/templates/tools/place-lines.py` | Đặt giờ từng câu theo bản đọc thật |
| `scripts/mascot-3d/templates/assets/logo/` | 3 logo chính thức DSCons (02 biểu trưng, 07, 08 ngang) |
| `dscons/dictionary.json` | Cách đọc thuật ngữ Cơ Điện |
| `example/` | Lời D8 (`script.json`), `facts.md`, `mix.json`, 2 ảnh tĩnh |
