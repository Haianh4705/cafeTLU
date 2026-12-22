# Tiến độ CafeTLU 2.0

Cập nhật: 22/12/2026.

## Cách làm việc

- Bạn tự viết mã nguồn. Tôi không viết code mẫu, không sửa mã hộ và không tạo mã nguồn thay bạn.
- Tôi giải đáp câu hỏi, gợi ý bước nhỏ, đọc lỗi, đặt câu hỏi kiểm tra và xác nhận mốc dựa trên bằng chứng.
- Sau mỗi bước, bạn gửi: việc đã làm, lệnh đã chạy, đầu ra, lỗi còn gặp và tệp đã thay đổi.
- Nếu kẹt quá 30 phút, gửi nguyên văn lỗi, lệnh gây lỗi, đoạn mã liên quan và những cách đã thử.
- Với mốc giao diện, gửi thêm ảnh chụp màn hình.
- Chỉ sang mốc sau khi điều kiện đạt được xác nhận.

## Môi trường hiện có

- Máy phát triển hiện tại: macOS 27.0.1, arm64.
- Máy đích của bản cài: Windows 10/11 64-bit. Bộ cài phải được build và kiểm tra trên Windows.
- Bạn viết mã trên máy Mac này; bạn đã có máy Windows để build và kiểm tra bộ cài ở M8.
- MySQL 8.4.13 chạy tại `127.0.0.1:3306`.
- Database `cafetlu` và `test_cafetlu` đã tạo, chưa có bảng.
- User `cafetlu_app` đã có quyền truy cập hai database trên.
- Tệp `.env` đã có thông tin kết nối; không commit tệp này.
- Đã tạo `.env.example` và `.gitignore`; cần bổ sung `.DS_Store`.
- Sequel Ace 6.1.0 đã cài. Kết nối `CafeTLU Local` đã lưu trong Favorites.
- Python 3.12.16 nằm tại `/opt/homebrew/bin/python3.12`.
- `python3` mặc định trên máy là 3.9.6; không dùng nó cho dự án.
- Đã có `.venv` Python 3.12.16 và `requirements.txt` 34 dòng.
- Chưa có mã nguồn backend, desktop hoặc repo Git.

## Tiến độ mốc

| Mốc | Trạng thái | Ghi chú |
|---|---|---|
| M0. Chuẩn bị môi trường | Đang làm | Đã xong MySQL, database, `.env`, Sequel Ace, Python venv, thư viện và Git. Còn Django và health API. |
| M1. Tài khoản, token, quyền, tự đăng ký | Chưa bắt đầu | |
| M2. Thực đơn | Chưa bắt đầu | |
| M3. Ca làm việc | Chưa bắt đầu | |
| M4. Đơn tại quầy, thanh toán, khuyến mãi | Chưa bắt đầu | |
| M5. Kho và nhật ký | Chưa bắt đầu | |
| M6. Báo cáo và Excel | Chưa bắt đầu | |
| M7. Desktop: đăng nhập, giỏ món, thanh toán, PDF | Chưa bắt đầu | |
| M8. Giao diện còn lại, bộ cài, kiểm thử, báo cáo | Chưa bắt đầu | |

## Checklist M0

- [x] MySQL 8.4.13 đang chạy tại `127.0.0.1:3306`.
- [x] Tạo database `cafetlu` và `test_cafetlu`.
- [x] Tạo user `cafetlu_app` và cấp quyền.
- [x] Tạo `.env`, `.env.example`, `.gitignore`.
- [x] Cài Sequel Ace và lưu kết nối `CafeTLU Local`.
- [x] Tạo `.venv` bằng Python 3.12.
- [x] Cài thư viện dự án.
- [x] Tạo `requirements.txt`.
- [x] Khởi tạo Git; thêm `.DS_Store` vào `.gitignore`; commit đầu tiên.
- [ ] Tạo project Django và cấu hình MySQL, thời gian, ngôn ngữ.
- [ ] Tạo endpoint health trả trạng thái API và database.
- [ ] Chạy `manage.py check` không lỗi và gọi health thành công.

## Bước hiện tại

**M0.3. Tạo project Django và endpoint health.**

Điều kiện đạt:

- Có `backend/manage.py`, gói `config` và cấu hình đọc `.env`.
- Kết nối được MySQL `cafetlu` bằng tài khoản ứng dụng.
- `python manage.py check` không lỗi.
- `GET /api/health/` trả `status: ok` và `database: ok`.

**M0.2 đã đạt trước đó.** Repo Git đã có commit nền. `.env`, `.venv`,
`.DS_Store`, `build/` và `dist/` không được theo dõi.

## Nhật ký

- 22/12/2026. Chốt kiến trúc CafeTLU 2.0. Chuyển sang lộ trình hỗ trợ học viên.
- 22/12/2026. MySQL, database rỗng, `.env` và kết nối Sequel Ace đã sẵn sàng.
- 22/12/2026. Bắt đầu M0.1. Chưa có `.venv`.
- 22/12/2026. Xác nhận viết mã trên Mac và có máy Windows để kiểm tra bộ cài ở M8.
- 22/12/2026. Hoàn tất M0.1. Dùng Django 6.1.4, bỏ ttkbootstrap, tạo `requirements.txt`.
- 22/12/2026. Hoàn tất M0.2. Khởi tạo repo Git và commit nền.
