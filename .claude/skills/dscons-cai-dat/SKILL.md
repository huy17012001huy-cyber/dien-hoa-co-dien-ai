---
name: dscons-cai-dat
description: "Cài phần mềm còn thiếu cho khóa Diễn họa Cơ Điện bằng AI trên Windows, gồm FFmpeg và add-in Lấy Màu. Chỉ dùng Whisper khi cần nhận lời từ bản ghi."
when_to_use: "Use when the learner asks to install course tools or transcribe an existing recording."
---

# Cài phần mềm cho khóa học

## Khi nào dùng (When to use)

Dùng khi anh chị nhờ chuẩn bị máy, cài phần mềm còn thiếu hoặc lấy phụ đề từ tiếng nói trong tệp có sẵn. Chỉ hỏi cấu hình hay thời gian dựng thì dùng dscons-kiem-may. Có sẵn kịch bản thì dùng edit-video để tạo phụ đề trực tiếp.

## Cài cơ bản

Làm từng việc một trong thư mục có DOC TRUOC.html. Giữ nguyên bản dùng được, không cập nhật hàng loạt. Báo rõ từng mục thiếu và hỏi trước khi cài. Không nhận thay điều khoản, không tự nâng quyền, không mở hay đóng Revit. Không cài hoặc tải giọng VieNeu. Không kiểm, cài hoặc tải Whisper trong lượt này, kể cả khi được yêu cầu cài tất cả phần cơ bản.

1. Dùng PowerShell kiểm `python --version`, `py -0p`, `node --version`, `git --version`, `ffmpeg -version`, `ffprobe -version` và `Get-Command winget`. Kiểm cả phiên bản đã cài nhưng chưa nhận đường dẫn. Chọn Python có sẵn từ 3.10 trở lên. Nếu thiếu Python hoặc Node.js, sau khi được phép chạy riêng `winget install --id Python.Python.3.12 -e` hoặc `winget install --id OpenJS.NodeJS.LTS -e`. Kiểm lại trong cửa sổ mới. Nếu thiếu winget, hướng dẫn cài từ trang chính thức của từng phần mềm, không tải từ trang lạ.
2. Tìm `edit-video/scripts/check_machine.py` trong bộ skill cùng cấp. Nếu chỉ cần video ngoài Revit thì bỏ `--blender`, bỏ qua Node.js, Blender và add-in. Dùng Python vừa chọn chạy `python -B "<đường dẫn check_machine.py>" --blender`. Đọc cả danh sách khi lệnh báo còn thiếu. Với từng mục đã được đồng ý, chạy lại lệnh đó kèm `--install <mục>` với đúng mã được báo, lần lượt packages, browser, ffmpeg, blender, git. Cài packages trước browser nếu cần. Không dùng --install all. Xác minh lại bằng lệnh không có --install. Dùng đúng Python mà dòng Python for the skills trả về khi dựng phim.
3. Nếu anh chị học với Revit, đọc `00 CAI DAT/ADDIN LAY MAU/huong-dan.html`. Kiểm phiên bản Revit đã cài và add-in đã có. Nếu cần cài, so bốn tệp với SHA256.txt bằng Get-FileHash. Dừng khi không khớp. Kiểm `Get-Process Revit -ErrorAction SilentlyContinue`. Nếu đang mở, đề nghị anh chị lưu và tự đóng, chờ kiểm lại. Khi được đồng ý mới chạy `& ".\00 CAI DAT\ADDIN LAY MAU\cai-dat.bat"`. Đọc thông báo từng phiên bản, kiểm tệp .addin và DLL đích theo hướng dẫn. Không ghi nhận thành công chỉ dựa vào mã thoát. Bỏ qua khi không dùng Revit.

## Phụ đề từ bản ghi có sẵn

Chỉ làm khi anh chị yêu cầu nhận lời từ tệp video hoặc âm thanh. Chạy `python -B "<thư mục skill>/scripts/phu-de.py"` để xem đã có gì. Kiểm cả Python đã cài openai-whisper nếu có. Thiếu FFmpeg thì dùng bước 2 cho riêng ffmpeg. Nếu thiếu Whisper, báo trước về dung lượng thư viện và hỏi riêng. Chỉ sau khi đồng ý mới thêm `--cai` vào lệnh kiểm. Gói cài dùng môi trường riêng trong thư mục người dùng. Không cài vào bộ dựng. Nếu đã có Whisper thì dùng lại.

Dùng mẫu giọng có sẵn trước. Nếu chưa có, hỏi riêng trước khi tải mẫu base đa ngôn ngữ. Chạy `python -B "<thư mục skill>/scripts/phu-de.py" "duong-dan-video.mp4" --out "02 SAN PHAM/VIDEO/NGOAI REVIT/PHU DE 01"`. Chỉ thêm `--tai-mau` nếu người dùng đã cho tải. Giữ tệp gốc trên máy. Không ghi đè phụ đề cũ.

## Kiểm kết quả (Verification)

Báo những gì đã có, vừa cài, còn lỗi và đã bỏ qua. Với phụ đề, mở tệp SRT, so câu đầu, giữa và cuối với tiếng gốc, kiểm lại tên thiết bị và đơn vị Cơ Điện. Không có lời thì báo rõ. Không gửi bản ghi lên mạng.
