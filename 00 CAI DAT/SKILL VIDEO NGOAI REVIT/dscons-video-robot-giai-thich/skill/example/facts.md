# Dữ kiện D8: VRF hay Chiller

Nguồn: ý chung trong nghề do AI soạn, không số liệu. Sếp kiểm từng dòng: đánh [x] nếu đúng, hoặc ghi câu sửa ngay dưới dòng.

## Lời đọc và chữ trên hình
- [ ] VRF (có hãng gọi là VRF) là hệ điều hòa dùng gas lạnh: nhiều dàn lạnh dùng chung một hệ ống gas lạnh.
- [ ] Hệ VRF có dàn nóng đặt ngoài nhà (trong hình đặt trên mái), nối với các dàn lạnh qua ống gas.
- [ ] Với VRF, mỗi khu, mỗi phòng bật tắt và điều khiển riêng.
- [ ] VRF không cần vòng nước lạnh (không có đường ống nước lạnh như hệ Chiller).
- [ ] VRF hợp tòa nhà vừa, nhiều phòng, các phòng dùng vào giờ khác nhau.
- [ ] Chiller là máy làm lạnh nước.
- [ ] Nước lạnh từ Chiller chạy theo ống tới AHU và FCU.
- [ ] AHU là tủ xử lý không khí.
- [ ] FCU là dàn quạt lạnh đặt trong phòng.
- [ ] Hệ Chiller có phòng máy trung tâm đặt máy Chiller.
- [ ] Chiller hợp tòa nhà lớn, tải lạnh lớn và đều.
- [ ] Chiller loại giải nhiệt nước còn cần tháp giải nhiệt.
- [ ] Chọn giữa hai hệ, xem bốn điều: quy mô tòa nhà, cách dùng từng khu, chỗ đặt phòng máy, đội vận hành.
- [ ] Tóm lại: nhiều phòng, dùng giờ khác nhau thì nghĩ tới VRF; tòa nhà lớn, tải đều, có chỗ đặt phòng máy thì nghĩ tới Chiller.

## Sơ đồ (chỉ minh họa, không theo tỷ lệ)
- [ ] Sơ đồ VRF: một ống gas lạnh từ dàn nóng đi xuống trục đứng, rẽ nhánh tới các dàn lạnh ở từng tầng; dàn lạnh sáng tắt khác giờ để chỉ "bật tắt riêng".
- [ ] Sơ đồ Chiller: phòng máy ở tầng dưới cùng; ống nước lạnh đi và ống nước về lên các tầng; AHU ở tầng thấp, FCU ở các tầng trên.
- [ ] Sơ đồ Chiller: tháp giải nhiệt trên mái, nối với Chiller bằng một vòng nước giải nhiệt riêng (nét đứt).

## Cách đọc thuật ngữ (theo dictionary.json của thư mục demo)
- [ ] VRF đọc "vê e ép", Chiller đọc "chi-lơ", AHU đọc "a hát u", FCU đọc "ép xê u", gas đọc "ga".
