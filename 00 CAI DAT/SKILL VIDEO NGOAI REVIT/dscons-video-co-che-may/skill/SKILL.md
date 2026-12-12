---
name: dscons-video-co-che-may
description: Video giải thích thiết bị hay hệ Cơ Điện chạy thế nào bằng hình cỗ máy isometric có nhãn tên bộ phận, theo mẫu DSCons (16:9, giọng Hải Đăng, logo DSCons, nét đậm xanh). Dùng khi cần cho người xem thấy cơ chế bên trong - cút ống gió và cánh hướng dòng, quạt, van, bơm, đồng hồ áp, dòng gió hay dòng nước trong ống - bằng một bàn thử vẽ kỹ có số đo chạy. Xây trên look machine của gói animated-explainer (công cụ làm video đi kèm bộ skill).
---

# Video cơ chế máy kiểu DSCons (dscons-video-co-che-may)

Làm ra: video 16:9 dài 45-120 giây. Một bàn thử isometric vẽ bằng code (quạt, ống, cút, van, đồng hồ...), camera đẩy vào
từng bộ phận theo lời đọc, nhãn tên bộ phận màu xanh DSCons bám theo hình, phụ đề, nhạc nền nhẹ. Mẫu đã duyệt: D1 "Vì sao
cút ống gió vuông cần cánh hướng dòng" (`example/`).

Cần có: công cụ làm video đi kèm bộ skill (lệnh `reelcrew`) đã cài và đăng nhập; tài khoản sở hữu gói **animated-explainer** (gói trả phí của công cụ, anh chị tự mua).

## Luật của DSCons (giữ cho mọi video)

- **Giọng:** VieNeu "Hải Đăng", chạy trên máy, miễn phí (mặc định của look khi `--lang vi`). Chỉ 1 bản đọc mỗi câu
  (`--takes 1`): máy yếu so nhiều bản thì bộ nghe (Whisper) treo. Giọng miền Bắc làm máy nghe lẫn tr/ch, d/r/gi, s/x:
  câu bị chấm thấp vì các chữ này thì nghe lại bằng tai, đọc đúng thì giữ; không sửa câu chỉ để lấy điểm.
- **Từ điển:** chép `{{SKILL_ROOT}}/dscons/dictionary.json` vào thư mục làm việc (cạnh `BRAND.md`); đã có tệp thì gộp
  mục `say` và `hear.terms`, không chép đè. Nó dạy giọng đọc VRF, AHU, FCU, PCCC, sprinkler...
- **Nhạc:** nền synth miễn phí của look (`music.py` không có `--from`). Không dùng dịch vụ trả phí (ElevenLabs...) trừ
  khi người dùng tự chọn và đã biết giá.
- **Thương hiệu:** logo DSCons góc trên trái, khung trắng, chữ Arial, màu #005082 (chính), #64C8DC (chỉ mảng lớn như
  dòng gió, không làm chữ nhỏ trên nền trắng), #EBF5FA (nền nhạt). Video làm cho đơn vị khác: thay
  `video/assets/logo-dscons.png` bằng logo PNG nền trong của đơn vị đó, giữ tên tệp.
- **Bản thử:** dòng "Bản thử – nội dung chờ kiểm" ở góc dưới phải (có sẵn trong `page.css`) cho tới khi kỹ sư kiểm xong.
- **Dữ kiện:** mỗi câu kỹ thuật (lời đọc, nhãn, số trên đồng hồ) là một dòng `- [ ]` trong `data/facts.md` để kỹ sư
  đánh dấu. Số trên hình là số minh họa của mô hình thì ghi rõ "minh họa" ở nhãn và trong facts.md.
- **Không tên hãng:** không tên, logo, sản phẩm của hãng thiết bị thật; dùng tên chung (VRF, không VRV).
- **Hình:** hình do AI hoặc code dựng không giả làm ảnh thật; video có ảnh chụp thì ghi "Hình minh họa do AI dựng"
  cạnh hình dựng. Không giả mặt hay giọng người thật.
- **Máy:** việc nặng (dựng hình, giọng, render) chạy lần lượt, không chạy chồng.
- **Giao:** `finalize.py` phải báo `check: ready`; còn cảnh báo thì nói rõ từng cái với người dùng.

## Các bước

Chạy `reelcrew skill animated-explainer`, chọn look `machine`, làm theo `$E/machine/references/steps.md` của nó
(`E` là thư mục `scripts` của skill đó, nó in ra), với những khác biệt dưới đây. `OWN={{SKILL_ROOT}}` là thư mục skill này.

1. **Tạo dự án rồi chép tệp DSCons đè lên** (init không bao giờ ghi đè, nên chép sau init):
   ```bash
   reelcrew python $E/machine/init-project.py $P --figure new --slug <slug> --theme light --aspect 16:9 --lang vi
   cp -R "$OWN/scripts/machine/templates/video/." "$P/video/"
   ```
   PowerShell: `Copy-Item -Recurse -Force "$OWN\scripts\machine\templates\video\*" "$P\video\"`.
2. **Dựng cỗ máy** như skill gốc (truth first, parts list, audit, line check). `example/figure/` là bàn thử cút ống
   gió của D1 (quạt, ống vuông, cút tròn, hộp cánh, 2 đồng hồ) để tham khảo cách dựng đồ Cơ Điện; không chép nguyên
   cho đề tài khác. Mỗi bộ phận cần nhãn phải nằm trong một nhóm `data-part="<tên>"`. Dòng gió, dòng nước: vẽ thành
   path class `dc-air` (tô #64C8DC, mờ .34), đường chạy trong nhóm `dc-stream`. Tông nét đậm xanh đã nằm trong
   `video/page.css` (áp cho mọi cỗ máy trong video); trang HTML xuất riêng (`export-page.py`) dùng tông trong khối
   `<style>` của `figure.js`, muốn giống video thì chép khối `body.iso[data-theme="light"]` ở cuối `page.css` vào đó.
3. **story.json** như skill gốc, thêm nhãn tên bộ phận:
   - `"tagNames"` ở gốc: `{ "fan": "Quạt cấp gió", "round": ["Cút tròn", "down", 0.5, 0.75] }`. Dạng đầy đủ là
     `[nhãn, "up" | "down", fx, fy]`: nhãn treo trên hay dưới điểm (fx, fy) của khung bộ phận, 0-1; mặc định "up",
     0.5, 0.3. Nhãn ngắn, tối đa khoảng 24 ký tự.
   - Mỗi cảnh: `"tags": ["fan", "duct"]` là các nhóm `data-part` hiện nhãn trong cảnh đó. Cảnh mở (`whole`) và cảnh
     cuối (`answer`) nên gắn đủ các bộ phận chính.
   - Nhãn ra ngoài vùng an toàn (cách mép trái phải 80 px, trên 140 px, dưới 20% khung) thì tự ẩn.
   - Camera: `zoom` tối đa 2.2 (skill gốc cho tới 4) để luôn thấy cả hệ thống; cảnh `whole` và `answer` khoảng 1.35.
   - `story.py $P` rồi đọc `review/story-check.md`. Nhãn và `tags` do `video/page.js` đọc thẳng từ `story.json`.
4. **Giọng:** `reelcrew python $E/machine/voice.py $P --takes 1` (thêm `--check` chỉ khi đã có bộ nghe).
5. **Nhạc:** `reelcrew python $E/machine/music.py $P` (synth miễn phí), sau `build-timeline.py`.
6. **Ảnh tĩnh trước khi render:** mỗi cảnh một ảnh (`build-timeline.py` in sẵn lệnh). Nhìn: nhãn đọc được, không che
   bộ phận đang nói, chữ tiếng Việt đủ dấu, logo và dòng bản thử đúng chỗ.
7. **Render, âm thanh, giao:** như skill gốc (`sfx-needed.py`, `mix-audio.py`, `finalize.py`); tiếng động chỉ dùng bộ
   miễn phí của công cụ, ít và nhẹ (D1: whoosh nhẹ khi chuyển cảnh, một tiếng stamp, hai tiếng click). Gửi người dùng
   kèm 5 mốc giờ để nghe lại và danh sách dòng facts.md chờ kiểm.

## Tệp trong skill này

| Tệp | Vì sao |
|---|---|
| `scripts/machine/templates/video/page.js` | Bản gốc thêm lớp nhãn tên bộ phận (`#dc-tags`, hàm `tags`) đọc `tags` và `tagNames` từ `story.json` |
| `scripts/machine/templates/video/page.css` | Bản gốc thêm: khung trắng, bỏ bóng và chữ góc thẻ, làm mờ phần không nói 0.6, logo, dòng bản thử, Arial, kiểu nhãn, tông nét đậm xanh |
| `scripts/machine/templates/video/assets/logo-dscons.png` | Logo DSCons ngang, nền trong |
| `dscons/dictionary.json` | Cách đọc thuật ngữ Cơ Điện |
| `example/` | Lời và cảnh D1 (`story.json` có `tags`), `facts.md`, cỗ máy D1, 2 ảnh tĩnh |

Sau khi công cụ cập nhật look `machine`, nếu `page.js` gốc đổi nhiều: lấy bản gốc mới, thêm lại phần có chữ `DSCons`
và `dc-tags`, lưu lại skill (`reelcrew skill save dscons-video-co-che-may --from <thư mục> --force`).
