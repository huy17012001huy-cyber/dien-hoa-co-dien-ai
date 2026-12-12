---
name: dscons-video-con-tro-mo-hinh
description: "Tạo video mô hình Cơ Điện từ FBX với bầy con trỏ, tia quét và hệ hiện dần. Dùng dữ liệu Lấy filter và màu của add-in DSCons, không cần kết nối Revit. Mặc định không đóng logo. Công cụ Python, Node, Chrome hoặc Edge và FFmpeg. Use for a cursor-swarm showcase of an exported Revit MEP model."
---

# Video con trỏ trên mô hình Cơ Điện

Dùng khi người dùng muốn tạo video có bầy con trỏ tương tác với mô hình. Các con trỏ xuất hiện, chỉ và làm từng phần của hệ hiện dần. Có thể điều chỉnh số con trỏ, tên hệ, thời lượng từng đoạn và chữ kết. Không tự khẳng định thứ tự xuất hiện là trình tự thi công thật.

## Đầu vào

- FBX và thư mục `revit-readback` do add-in DSCons xuất từ **cùng một khung nhìn 3D**. Trong dự án khóa, FBX ở `01 CHUAN BI/MO HINH`, dữ liệu ở `01 CHUAN BI/DU LIEU`.
- Python 3.10 trở lên có numpy, Node 22 trở lên, Chrome hoặc Edge, FFmpeg và FFprobe. Kiểm tra trước; hỏi người dùng trước khi cài mục còn thiếu.
- Nhạc do người dùng chọn và có quyền dùng. Tiếng click đi kèm có thông tin giấy phép trong `assets/page/assets/LICENSE-Kenney-CC0.txt`.
- Hỏi người dùng khu vực, hệ cần thể hiện, mục đích video, nơi lưu và có muốn dùng logo hay không. Nếu thiếu tệp, dừng và nói rõ tệp thiếu. Giữ dữ liệu dự án trên máy.

Không kết nối Revit hoặc dùng Revit MCP để lấy màu. Không dùng mô hình mẫu thay tệp dự án. Màu lấy từ kết quả của add-in; nếu dữ liệu không khớp hoặc một phần tử không có màu, lệnh báo lỗi và không ghi đè dữ liệu cảnh. Khi nhiều tệp link cùng loại, mã link phải khớp để tránh tô nhầm. Quy tắc nhận diện link nằm trong `scripts/rules.json`.

## Cách làm

Đường dẫn `<skill>` là thư mục chứa tệp này. `<dự án>` là một thư mục con do người dùng chọn trong `02 SAN PHAM/VIDEO/TU REVIT`. Dùng đường dẫn đầy đủ trong dấu ngoặc kép khi chạy trên Windows.

1. Chép `<skill>/assets/page` thành `<dự án>/page`. Không ghi vào thư mục mẫu của skill.
2. Dựng hình từ FBX: `python "<skill>/scripts/build_scene.py" "<FBX>" "<dự án>/page/scene"`. Nếu báo không nhận ra link, điều chỉnh bản sao quy tắc theo tên link của dự án và truyền qua `--rules`; không đoán.
3. Áp dụng dữ liệu add-in: `python "<skill>/scripts/apply_filter_colours.py" "<dự án>/page/scene" "<revit-readback>"`. Nếu đã dùng bản quy tắc riêng ở bước 2, thêm `--rules "<bản rules.json đó>"`. Đọc kết quả. Nếu có lỗi không khớp, báo người dùng chọn lại FBX và dữ liệu cùng khung nhìn, không dùng màu giả thay.
4. Chỉnh `<dự án>/page/config.js` theo các hệ có trong cảnh và nội dung được người dùng cung cấp. `showLogo` mặc định `false`, phần mở đầu và kết thúc không hiện logo. Chỉ bật khi người dùng yêu cầu và cung cấp logo được phép dùng. Chữ cuối mặc định là ví dụ, sửa theo dự án hoặc bỏ nếu không cần.
5. Chạy máy chủ cục bộ từ thư mục `page`, mở trang để người dùng xem cảnh và màu. Kiểm tra cổng trước khi khởi động và dừng máy chủ do mình tạo khi xong. Cho người dùng xem và duyệt một đoạn trước khi dựng lâu.
6. Lấy mốc: `node "<skill>/scripts/render.mjs" --root "<dự án>/page" --data TIMELINE --out "<dự án>/timeline.json"`.
7. Dựng thử một đoạn: `node "<skill>/scripts/render.mjs" --root "<dự án>/page" --out "<dự án>/frames" --size 1920x1080 --workers 2 --from 0 --to 3`. Hỏi người dùng trước khi dựng cả phim và báo thời gian đo trên máy đó.
8. Lấy mốc tiếng click với `--data EV`, sau đó dùng `scripts/make_audio.py` với nhạc được phép nếu có. Dùng `scripts/finish.py` để ghép khung và âm thanh.
9. Xuất mặc định không logo: `python "<skill>/scripts/finish.py" --frames "<dự án>/frames" --fps 30 --audio "<dự án>/mix.wav" --out "<dự án>/video.mp4"`. Không thêm `--logo` trừ khi người dùng yêu cầu. Nếu họ muốn logo trong mở đầu và kết thúc, cho họ chọn tệp được phép và cấu hình bản dự án; không mặc định dùng logo DSCons.

Giữ video và tệp dự án trong `02 SAN PHAM/VIDEO/TU REVIT`. Báo đường dẫn đầu ra, nguồn âm thanh, những hệ không nhận diện được và phần nào chưa kiểm. Không đẩy mô hình hay dữ liệu add-in lên mạng.

## Tài nguyên

- Tùy chỉnh số chương, tên hệ, chữ kết và logo: `assets/page/config.js`.
- Nhận diện hệ và link: `scripts/rules.json`.
- Cảnh FBX, màu, âm thanh và ghép phim: `scripts/build_scene.py`, `scripts/apply_filter_colours.py`, `scripts/render.mjs`, `scripts/make_audio.py`, `scripts/finish.py`.
- Giải thích bố cục và hiệu ứng có thể tham khảo `references/thiet-ke-va-tuy-chinh.md`. Nếu tài liệu tham khảo mô tả quy trình cũ dùng Revit MCP hoặc logo mặc định, làm theo SKILL.md này.
