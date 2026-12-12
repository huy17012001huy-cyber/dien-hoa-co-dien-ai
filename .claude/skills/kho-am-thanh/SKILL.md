---
name: kho-am-thanh
description: "Kho hiệu ứng âm thanh (tiếng động) cho video đào tạo, mỗi tiếng có nguồn và giấy phép, kèm luật chọn tiếng theo tông và liều lượng. Dùng khi cần gắn hay thêm tiếng động (sound effect, SFX) vào video đang dựng: chuyển cảnh, chữ hiện, thẻ từ khóa, cảnh phụ vào, câu chốt; kể cả khi người dùng chỉ nói \"thêm tiếng động cho video\", \"video nghe trống quá\". Không dùng để chọn nhạc nền hay tạo giọng đọc (skill edit-video lo phần đó)."
when_to_use: "Use when adding sound effects to a video being edited, choosing which sound fits a visual event, or checking that the sounds are audible and not overused."
---

# Kho âm thanh: gắn tiếng động có kỷ luật

Tiếng nằm ngay trong thư mục skill này, tên theo chuẩn `nhóm_mô-tả[-độ-dài]`, chọn bằng cách đọc tên. Danh sách từng
tệp, nguồn và giấy phép ở `00-DANH-MUC.md`; luật chọn tiếng ở `00-CACH-DUNG.md`.

## Khi nào dùng (when to use)

- Gắn tiếng động vào phim đang dựng (spec của skill `edit-video`, trường `sfx`).
- Không dùng cho: nhạc nền, giọng đọc (`edit-video`), video màn hình tĩnh chỉ có lời nói (không gắn tiếng).
- Thư mục chưa có tệp âm thanh nào (bản phát hiện tại có thể chưa kèm kho): bỏ qua bước gắn tiếng, để trống `sfx`,
  báo người dùng phim không có tiếng động; các bước khác vẫn làm bình thường.

## Cách làm (5 bước, đúng thứ tự)

1. **Bắt tông video trước.** Đọc kịch bản, xác định tông (truyền cảm hứng, vui, nghiêm túc, cảnh báo) rồi chỉ chọn
   tiếng cùng tông; bảng tông và tiếng phải tránh ở `00-CACH-DUNG.md` mục 0.
2. **Chỉ chọn điểm đặc biệt quan trọng.** Tiếng đi kèm sự kiện thị giác (chuyển cảnh, chữ hiện, cảnh phụ vào), và chỉ
   ở mở chủ đề, khúc quặt, câu chốt. Chuỗi sự kiện lặp cùng loại chỉ gắn cái đầu tiên. Video khoảng 30 giây: 3–4
   tiếng; 1–2 phút: tối đa 5–7.
3. **Tra `00-DANH-MUC.md`** để chọn đúng tệp; chỉ dùng tệp có dòng ghi nguồn và giấy phép. Mỗi video một kiểu whoosh,
   một kiểu ding, một kiểu pop.
4. **Gắn đúng kỹ thuật.** Dò lặng đầu tệp (`ffmpeg -af silencedetect`) và bù; đặt vào khe lặng giữa các câu, không đè
   lời; âm lượng thấp hơn lời rõ rệt (tiếng gõ, vụt khoảng 0,4–0,5; tiếng vào êm dần 0,6–0,7).
5. **Đo bằng chứng.** Sau khi render, kiểm từng mốc bằng `check_video.py --sfx mixed` của skill `edit-video` (chỉ đo
   các mốc đã thật sự trộn vào phim): mốc nào tăng dưới 1 dB là tiếng chưa vào thật, sửa rồi đo lại.

## Cấm

- Không dùng tệp ngoài kho khi chưa rõ giấy phép; không phát lại tệp của kho cho người khác nếu giấy phép không cho.
- Không gắn tiếng "cho có": tiếng nào không trả lời được "giúp người xem chú ý vào cái gì?" thì bỏ.

## Xong khi (done)

- Mỗi tiếng đã gắn có trong `00-DANH-MUC.md` với nguồn và giấy phép.
- `check_video.py --sfx mixed` cho thấy mọi mốc tiếng nghe rõ; không tiếng nào đè lời.
- Kho trống thì đã báo người dùng phim không có tiếng động.
