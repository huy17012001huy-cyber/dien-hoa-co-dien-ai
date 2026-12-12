# Góc máy quanh công trình

Bản đầu bị chê: xoay vòng tròn gây chóng mặt, cảnh ngoài ngắn 5–6 giây cắt nhau bằng chớp trắng. Từ bản v2:

| Quy tắc | Giá trị |
|---|---|
| Một cảnh ngoài | một chuyển động liền 10–15 giây |
| Xoay | tối đa 25° mỗi cảnh, 4°/s; luôn kèm nâng hoặc hạ máy và đẩy nhẹ vào (dolly) |
| Bắt đầu và dừng | êm (ease in-out), không giật ở đầu cảnh |
| Đường chân trời | luôn thẳng, không nghiêng máy |
| Ống kính | 30–35° cho cảnh ngoài; cảnh trong 60–66° |
| Chuyển cảnh | mờ dần (dissolve) 0,6–0,8 giây, không chớp trắng |
| Cảnh trong | đi bộ tối đa 1,2 m/s, mỗi cảnh ≥ 8 giây |

Gợi ý chuyển động:

- Mở đầu: thấp ở góc công trình, nâng lên góc 3/4, đẩy vào; người xem thấy cả tầng trong 10 giây đầu.
- Mỗi hệ: zoom vùng nhiều ống nhất (`focus(g)`), cung chậm ≤ 15°, máy hạ dần để nhìn rõ tuyến ống.
- Kết: cung rộng quanh góc công trình kèm nâng máy, chậm dần rồi dừng hẳn trên cảnh kết.

Kiểm trước khi render EEVEE: xem bản xem trước three.js cả phim; chuyển động nào gây chóng mặt hay giật thì sửa
`shots.js` rồi xuất lại `TRACK`.
