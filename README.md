# Telegram AI Bot Cloud V1

Chạy bot trên Railway (hoặc máy chủ Docker khác), không cần mở máy tính cá nhân. Sau khi thiết lập, sử dụng bot trên Telegram. Đây là mã nguồn sẵn để triển khai, chưa phải bot đã được host.

## Cài đặt một lần (có thể sử dụng trình duyệt)

1. Mở https://t.me/BotFather trên Telegram, gửi `/newbot`, đặt tên và username. Giữ bí mật token.
2. Mở https://platform.openai.com/api-keys, tạo API key, cấu hình thanh toán và hạn mức sử dụng phù hợp. Không gửi API key hoặc bot token vào nhóm/chat khác.
3. Tạo repository **private** tại https://github.com/new. Giải nén gói này, upload nội dung thư mục gốc lên repository (bao gồm Dockerfile, railway.toml, bot.py, core.py, requirements.txt). Không upload file .env chứa bí mật.
4. Mở https://railway.com, tạo project từ GitHub repo vừa tạo. Gắn Volume vào service, mount path `/data`. Bot sẽ dừng nếu nhận thấy chạy trên Railway mà chưa có Volume, để tránh mất dữ liệu.
5. Trong Variables của service, nhập `TELEGRAM_BOT_TOKEN` và `OPENAI_API_KEY`, tùy chọn `OPENAI_MODEL=gpt-4.1-mini`. Chưa cần OWNER_ID nếu chưa biết ID. Không cần domain công khai hay port vì bot nhận cập nhật bằng polling.
6. Deploy. Tắt chế độ Serverless/sleep nếu có; dùng một replica duy nhất. Không chạy cùng token ở máy chủ khác. Kiểm tra Logs.
7. Mở chat riêng với bot, gửi `/id`. Sao chép User ID của chính mình vào biến `OWNER_ID` trên Railway và redeploy. Khi chưa có OWNER_ID bot chỉ dùng để lấy ID; không tự nhận người dùng đầu tiên làm chủ.
8. Thêm bot vào nhóm, cho phép gửi tin nhắn. Để học từ reply bình thường, gửi `/setprivacy` cho BotFather, chọn bot, Disable và thêm lại bot vào nhóm nếu cần. Thông báo thành viên về việc bot đọc và lưu mẫu hỏi đáp; không dùng nhóm chứa dữ liệu nhạy cảm.
9. Trong nhóm, chủ bot gửi `/enable`, `/autolearn on` nếu muốn tự học. Kiểm tra bằng `/ask` và tạo một lịch thử.

## Điều khiển ngay trên Telegram

- `/start` hoặc `/help` — hướng dẫn.
- `/teach Câu hỏi | Câu trả lời` — dạy mẫu trong chat.
- Reply câu hỏi với `/learn Câu trả lời` — học thủ công.
- `/autolearn on` hoặc `/autolearn off` — bật/tắt học câu reply của chủ bot.
- `/rule Nội dung` — quy tắc trong nhóm.
- `/memory`, `/forget ID` — xem/xóa bộ nhớ của chat.
- Chat riêng: `/globalteach Câu hỏi | Câu trả lời`, `/globalrule Nội dung`, `/globalmemory`, `/globalforget ID` — kiến thức chung.
- `/ask Nội dung` — hỏi AI; chủ bot cũng có thể chat tự nhiên trong chat riêng.
- `/remind @username | daily 18:00 | Nộp báo cáo` — nhắc hằng ngày trong nhóm.
- `/remind @username | 2027-01-01 09:00 | Nội dung` — nhắc một lần (chọn ngày tương lai).
- Reply tin của thành viên: `/remind daily 18:00 | Nội dung` — nhắc bằng user ID, kể cả không có username.
- `/reminders`, `/cancel ID` — xem/hủy lịch nhóm.
- `/disable` — tắt AI và tự học, không hủy lịch nhắc đang hoạt động.

Lịch sử dụng múi giờ Việt Nam. Bot chỉ học từ câu trả lời chủ bot, không tự huấn luyện lại mô hình, không truy xuất lịch sử nhóm trước khi được thêm. Bot không tự động trả lời mọi tin nhắn nhóm: thành viên dùng /ask. Các mẫu liên quan và câu hỏi có thể được gửi đến OpenAI để sinh câu trả lời.

## Chi phí và vận hành

Railway: https://railway.com/pricing. API tính riêng theo sử dụng. Kiểm tra thanh toán, ngân sách, tình trạng dịch vụ và sao lưu volume định kỳ trong Railway. Không xóa volume khi cập nhật chương trình. Một số sự cố hạ tầng có thể làm lịch gửi muộn; khởi động lại sẽ xử lý lịch còn đến hạn. Nếu ngắt kết nối ngay sau gửi và trước khi ghi nhận, có thể gửi trùng.

Tài liệu: https://docs.railway.com/volumes ; https://docs.railway.com/builds/dockerfiles ; https://core.telegram.org/bots/faq

## Kiểm thử

`python -m unittest test_core.py` kiểm tra logic nội bộ. Cần token, key và một nhóm thử để kiểm tra tích hợp thực tế. Không đưa bí mật vào repo hoặc file ZIP.
