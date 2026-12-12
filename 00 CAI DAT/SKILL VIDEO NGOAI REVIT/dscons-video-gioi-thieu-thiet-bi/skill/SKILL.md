---
name: dscons-video-gioi-thieu-thiet-bi
description: Video dọc 9:16 khoảng 40 giây giới thiệu một thiết bị Cơ Điện theo mẫu DSCons (look farm-market, kiểu fresh, màu và logo DSCons, giọng Hải Đăng) - câu hỏi mở đầu, 3 điểm nên biết có hình to, các bước dùng hay vệ sinh, lời kết. Dùng khi kỹ sư bán hàng hay kỹ thuật cần giới thiệu dàn lạnh cassette, quạt hút, bơm, tủ điện, đầu phun... cho Zalo, TikTok, Facebook, từ ảnh chụp thiết bị thật đã che tên hãng hoặc hình vẽ bằng code. Xây trên look farm-market của gói product-video (công cụ làm video đi kèm bộ skill).
---

# Video giới thiệu thiết bị kiểu DSCons (dscons-video-gioi-thieu-thiet-bi)

Làm ra: video dọc 1080x1920 khoảng 40 giây trên nền giấy xanh nhạt DSCons: câu hỏi mở đầu, thiết bị ra mắt, 3 điểm
nên biết (mỗi điểm một hình to gần hết chiều ngang khung, nhãn số 1/3, 2/3, 3/3), các bước (ví dụ vệ sinh lưới lọc),
lời kết. Logo DSCons và dòng "Bản thử – nội dung chờ kiểm / Hình minh họa do AI dựng" ở dải trên mọi khung. Mẫu đã
duyệt: D10 "Giới thiệu dàn lạnh cassette âm trần" (`example/`).

Cần có: công cụ làm video đi kèm bộ skill (lệnh `reelcrew`) đã cài và đăng nhập; tài khoản sở hữu gói **product-video** (gói trả phí của công cụ, anh chị tự mua).

## Luật của DSCons (giữ cho mọi video)

- **Giọng:** VieNeu "Hải Đăng", chạy trên máy, miễn phí. Init của look chọn giọng khác: sửa `story.json` ›
  `"voice": { "engine": "vieneu", "voice": "Hải Đăng", "tempo": 1.0 }`. Chỉ 1 bản đọc mỗi câu (`--takes 1`): máy yếu so
  nhiều bản thì bộ nghe (Whisper) treo. Giọng miền Bắc làm máy nghe lẫn tr/ch, d/r/gi, s/x: câu bị chấm thấp vì các
  chữ này thì nghe lại bằng tai, đọc đúng thì giữ; không sửa câu chỉ để lấy điểm.
- **Từ điển:** chép `{{SKILL_ROOT}}/dscons/dictionary.json` vào thư mục làm việc (cạnh `BRAND.md`); đã có tệp thì gộp
  mục `say` và `hear.terms` (cassette, inverter...).
- **Nhạc:** `music.py --synth` (miễn phí). Không `--make` (có phí) trừ khi người dùng tự chọn và đã biết giá.
- **Thương hiệu:** màu #005082, #64C8DC (mảng lớn, nhãn số), #EBF5FA (nền), chữ Arial, logo chính thức (đưa vào bằng
  `--brand`, không gõ lại chữ DSCons). Video làm cho đơn vị khác: sửa `dscons/brand.json` thành của đơn vị đó (tên,
  màu, 3 tệp logo PNG nền trong).
- **Bản thử:** dòng "Bản thử – nội dung chờ kiểm" trong khung logo ở dải trên cho tới khi kỹ sư kiểm xong; kiểm xong
  thì xóa chữ đó trong `#draft-badge` của `video/index.html` dự án.
- **Ảnh thiết bị:** ưu tiên ảnh chụp thiết bị thật, **che tên hãng, logo, tem nhãn** (`reelcrew redact scan`, vùng
  trong `data/redaction.json`, `redact apply`, `redact verify`, dựng từ bản `-redacted`). Không có ảnh thật thì vẽ bằng
  code (như `example/draw/`) hoặc tạo ảnh AI (`illustrations.py`, có phí: hỏi trước). Mọi hình vẽ hay ảnh AI có nhãn
  "Hình minh họa do AI dựng" cạnh hình (`"caption"` của cảnh `illus` hay `howto` trong story.json) và dòng đó trong khung logo; video chỉ toàn
  ảnh chụp thật thì xóa `<span>Hình minh họa do AI dựng</span>` trong `#draft-badge`. Ảnh AI không được giả làm ảnh
  chụp công trình thật.
- **Dữ kiện:** mỗi câu kỹ thuật (lời đọc, chữ trên thẻ) là một dòng `- [ ]` trong `data/facts.md` để kỹ sư đánh
  dấu. Không giá, không con số hiệu suất khi chưa có nguồn.
- **Không tên hãng:** không tên, logo, mã sản phẩm của hãng thật; gọi bằng tên chung (dàn lạnh cassette âm trần,
  VRF).
- **Máy:** việc nặng (giọng, render) chạy lần lượt, không chạy chồng.
- **Giao:** `reelcrew deliver ... --check` phải báo ready, hoặc chỉ còn cảnh báo đã giải thích (D10 còn 3 cảnh báo:
  chữ thẻ lướt qua mép trái lúc đang bay vào, một chữ "gió" đứng riêng dòng cuối).

## Các bước

Chạy `reelcrew skill product-video`, chọn look `farm-market` kiểu `fresh`, làm theo bảng bước và `STYLE.md` của look,
với những khác biệt dưới đây. `$SK` là `shared/scripts/motion` của skill đó; `OWN={{SKILL_ROOT}}`.

1. **Tạo dự án với thương hiệu DSCons, rồi chép tệp DSCons đè lên** (init không ghi đè, nên chép sau init):
   ```bash
   reelcrew python $SK/init-project.py $P --look farm-market --aspect 9:16 --lang vi --style fresh --brand "$OWN/dscons/brand.json"
   cp -R "$OWN/looks/farm-market/video/." "$P/video/"
   ```
   PowerShell: `Copy-Item -Recurse -Force "$OWN\looks\farm-market\video\*" "$P\video\"`. `index.html` trong skill
   đã điền sẵn khổ 1080x1920 và kiểu `fresh`; skill này chỉ làm khổ đó.
2. **Lời và cảnh:** theo `example/story.json`: hook (câu hỏi nỗi đau của người dùng) → giới thiệu thiết bị → 3 điểm
   nên biết, mỗi điểm 2 câu ngắn → các bước → lời kết hỏi lại người xem. Rồi `check-story.py $P`.
3. **Ảnh:** `media.py $P <thư mục ảnh>` như look gốc (ảnh thật đã che hãng). Hình vẽ bằng code: mở trang vẽ của mình
   bằng `reelcrew render <trang>.html --data IMGS --out imgs.json`, rồi chạy tệp lưu kiểu
   `example/draw/save-views-v2.py` để ghi `video/assets/media/illus-*.png`. `video/dscons-hinh-lon.css` đặt hình minh
   họa to (980x680) và đưa chữ ghi chú vào vùng an toàn x 60-940; hình mới lệch thì sửa tệp này, giữ chữ trong vùng đó.
4. **Giọng:** lệnh `reelcrew tts takes` của bước 3 skill gốc, thêm `--adapter vieneu --voice "Hải Đăng" --takes 1`.
5. **Nhạc, timeline, tiếng động:** `music.py $P --synth`, `build-timeline.py $P`, tiếng động miễn phí
   (`reelcrew python $SH/sfx_needed.py $P --own $P/audio/sfx/sfx-set.json --free`, `$SH` là `shared/scripts` của skill gốc), không `sfx make` (có phí) khi chưa hỏi.
6. **Ảnh tĩnh, render, trộn, giao:** như skill gốc; ở ảnh tĩnh xem logo và dòng bản thử không đè chữ thẻ, chữ nằm trong
   vùng an toàn 9:16 (`reelcrew check ... --page`).

## Tệp trong skill này

| Tệp | Vì sao |
|---|---|
| `looks/farm-market/video/index.html` | Bản gốc (điền 1080x1920, kiểu fresh) thêm `dscons-hinh-lon.css` và khung logo + dòng bản thử + "Hình minh họa do AI dựng" |
| `looks/farm-market/video/styles/fresh.css` | Bản gốc thêm khối màu DSCons, Arial, kiểu khung logo |
| `looks/farm-market/video/dscons-hinh-lon.css` | Hình minh họa to gần hết chiều ngang, chữ ghi chú trong vùng an toàn |
| `dscons/brand.json`, `dscons/logo/` | Thương hiệu DSCons cho `--brand` (logo 01 biểu trưng, 07 ngang nền sáng, 08 ngang nền tối) |
| `dscons/dictionary.json` | Cách đọc thuật ngữ Cơ Điện |
| `example/` | D10: `story.json`, `facts.md`, trang vẽ dàn lạnh bằng code (`draw/`), 2 ảnh tĩnh |
