---
name: dscons-video-bai-giang-so-do
description: Video bài giảng 16:9 kiểu 3Blue1Brown trên nền giấy kỹ thuật sáng của DSCons, sơ đồ nét vẽ dần theo lời đọc (bơm, van chặn, van một chiều, van giảm áp, đồng hồ áp, dòng nước chạy), phụ đề, giọng Hải Đăng, logo DSCons. Dùng khi cần một bài giảng 2-5 phút đọc hiểu sơ đồ nguyên lý Cơ Điện - sơ đồ cấp nước tòa nhà, chia vùng áp lực, sơ đồ điều hòa, sơ đồ PCCC - đi từng bước một theo một mạch chính. Xây trên look paper-3b1b của gói article-to-video (công cụ làm video đi kèm bộ skill).
---

# Video bài giảng sơ đồ kiểu DSCons (dscons-video-bai-giang-so-do)

Làm ra: video 16:9 dài 2-5 phút. Nền giấy kỹ thuật #EBF5FA có lưới mờ, nét sơ đồ xanh #005082, nước và dòng chảy
#64C8DC, chữ Arial, mỗi cảnh một ý, hình vẽ dần đúng lúc lời đọc nhắc tới; phụ đề trong khung trắng ở dưới, nhãn
"Bản thử – nội dung chờ kiểm" góc trên trái, logo DSCons góc trên phải, cảnh cuối hỏi lại người xem có logo. Mẫu đã
duyệt: D9 "Đọc nhanh sơ đồ nguyên lý cấp nước tòa nhà" (`example/`).

Cần có: công cụ làm video đi kèm bộ skill (lệnh `reelcrew`) đã cài và đăng nhập; tài khoản sở hữu gói **article-to-video** (gói trả phí của công cụ, anh chị tự mua, có look
paper-3b1b).

## Luật của DSCons (giữ cho mọi video)

- **Giọng:** VieNeu "Hải Đăng", chạy trên máy, miễn phí (`walkthrough.json` › `narration`). Chỉ 1 bản đọc mỗi câu
  (`voice.py $P --takes 1`; look mặc định 3 bản cho VieNeu): máy yếu so nhiều bản thì bộ nghe (Whisper) treo. Giọng
  miền Bắc làm máy nghe lẫn tr/ch, d/r/gi, s/x (D9: "trạm" nghe thành "chạm"): câu bị chấm thấp vì các chữ này thì
  nghe lại bằng tai, đọc đúng thì giữ; không sửa câu chỉ để lấy điểm.
- **Từ điển:** chép `{{SKILL_ROOT}}/dscons/dictionary.json` vào thư mục làm việc (cạnh `BRAND.md`); đã có tệp thì gộp
  mục `say` và `hear.terms`.
- **Nhạc:** chỉ nền synth miễn phí (mục Nhạc dưới đây). **Không chạy `music.py` của look**: nó gọi dịch vụ nhạc trả
  phí. Dịch vụ trả phí khác (ElevenLabs...) chỉ khi người dùng tự chọn và đã biết giá. Look này mặc định không có
  tiếng động; giữ như vậy.
- **Thương hiệu:** nền giấy sáng, màu #005082 (nét, chữ nhấn), #64C8DC (chỉ mảng lớn: nước, dòng chảy), #EBF5FA
  (nền), đỏ #b3261e chỉ cho cảnh báo, chữ Arial, logo ảnh chính thức (không gõ lại chữ DSCons).
- **Bản thử:** nhãn "Bản thử – nội dung chờ kiểm" trên mọi khung (cảnh phủ cuối `scenes.js`) cho tới khi kỹ sư kiểm
  xong.
- **Dữ kiện:** mỗi câu kỹ thuật là một dòng `- [ ]` trong `data/facts.md` để kỹ sư đánh dấu. Hình và cột áp lực là
  minh họa không theo tỷ lệ: ghi "minh họa, không theo tỉ lệ" ngay trên hình.
- **Không tên hãng:** không tên, logo, sản phẩm của hãng thiết bị thật; ký hiệu vẽ là ký hiệu chung, có nhãn tiếng
  Việt trên hình.
- **Hình:** sơ đồ vẽ bằng code; không giả ảnh thật, không giả mặt hay giọng người thật.
- **Máy:** việc nặng (giọng, render) chạy lần lượt, không chạy chồng.
- **Giao:** `finalize.py` phải báo ready; câu nghe lại dưới mức vì giọng miền Bắc thì nói rõ từng câu với người dùng.

## Các bước

Chạy `reelcrew skill article-to-video`, chọn look `paper-3b1b`, làm theo các bước của look đó, với những khác biệt
dưới đây. `$SK` là thư mục `scripts/paper-3b1b` của skill đó; `OWN={{SKILL_ROOT}}` là thư mục skill này.

1. **Tạo dự án rồi chép tệp DSCons đè lên** (init không ghi đè, nên chép sau init):
   ```bash
   reelcrew python $SK/init-project.py $P --lang vi --slug <slug>
   cp -R "$OWN/scripts/paper-3b1b/templates/video/." "$P/video/"
   ```
   PowerShell: `Copy-Item -Recurse -Force "$OWN\scripts\paper-3b1b\templates\video\*" "$P\video\"`.
2. **walkthrough.json:** theo `example/walkthrough.json`: `narration` VieNeu Hải Đăng, `watermark` rỗng (logo đã có
   trong cảnh phủ), `pacing` lead 1.0 / gap 0.6 / section_gap 1.4 / tail 4.0, một phần nhạc duy nhất
   `{"from_beat": 1, "prompt": "nền synth miễn phí, không chạy music.py"}`. Lời: câu ngắn, gọi người xem "anh chị",
   đi theo một mạch chính (ví dụ đường đi của nước), có dàn ý đánh số ①②③④, cảnh cuối hỏi lại người xem.
3. **scenes.js:** bản trong skill là khung DSCons: bảng màu, các hàm vẽ (`box`, `line`, `path`, `arrow`, `lbl`,
   `note`), ký hiệu Cơ Điện (`sGate` van chặn, `sCheck` van một chiều, `sPRV` van giảm áp, `sGauge` đồng hồ áp,
   `sPump` bơm), `flow()` cho giọt nước chạy dọc đường ống, hai cảnh mẫu, cảnh hỏi lại có logo và cảnh phủ (nhãn
   bản thử, logo, phụ đề). Giữ các phần đó, thay hai cảnh mẫu bằng một cảnh cho mỗi ý. Bài D9 đầy đủ (sơ đồ tòa nhà
   8 tầng dùng chung tọa độ cho mọi cảnh) ở `example/scenes-d09.js`. Ký hiệu thiếu (quạt, van bướm, công tắc dòng
   chảy...) thì vẽ thêm theo cùng kiểu: nét #005082, nền trắng, có nhãn tiếng Việt.
4. **Giọng:** `voice.py $P --takes 1`, rồi `build-vo.py $P` (bộ nghe trên máy như Whisper là miễn phí; máy chưa có bộ
   nghe thì thêm `--no-words`).
5. **Ảnh tĩnh:** `stills.py $P`, đọc mọi `sheet.jpg`: chữ đủ dấu, nhãn không đè nét, phụ đề không che sơ đồ.
6. **Nhạc** (miễn phí), sau `build-vo.py`, độ dài bằng video cộng 4 giây:
   ```bash
   reelcrew music plan --adapter synth --duration <giây> --tempo 84 --out $P/audio/music/score.json
   reelcrew music make --adapter synth --plan $P/audio/music/score.json --out $P/audio/music/bed-1.mp3
   ```
7. **Render, trộn, giao:** như skill gốc (`reelcrew render ...`, `mix-audio.py $P --music-vol 0.11`, `finalize.py $P`).

## Tệp trong skill này

| Tệp | Vì sao |
|---|---|
| `scripts/paper-3b1b/templates/video/style.css` | Đổi sân khấu đen của 3b1b thành giấy kỹ thuật sáng có lưới, Arial, màu DSCons, kiểu phụ đề, nhãn bản thử, logo |
| `scripts/paper-3b1b/templates/video/scenes.js` | Khung cảnh DSCons: bảng màu, ký hiệu Cơ Điện, cảnh mẫu, cảnh hỏi lại, cảnh phủ |
| `scripts/paper-3b1b/templates/video/assets/07_DSCons_XepNgang_DuongBan_KhongNen.svg` (và `.png`) | Logo ngang chính thức cho nền sáng |
| `dscons/dictionary.json` | Cách đọc thuật ngữ Cơ Điện |
| `example/` | Bài D9: `walkthrough.json`, `scenes-d09.js`, `facts.md`, `mix.json`, 2 ảnh tĩnh |
