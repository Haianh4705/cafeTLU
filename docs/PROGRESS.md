# Tiến độ và trạng thái dự án

Cập nhật: 23/12/2026. Kiến trúc 2.1 đã được áp dụng. M0 và M1 đã triển khai,
chưa commit.

## Môi trường hiện tại

- Python 3.12.16 trong `.venv`.
- Django 5.2.20, Django REST Framework 3.18.3, ttkbootstrap 2.2.8.
- MySQL 8.4.13 tại `127.0.0.1:3306`.
- Database `cafe_tlu` đã migrate; `test_cafe_tlu` đã tạo và đang rỗng.
- User `cafetlu_app` có quyền trên hai database mới.
- `.env` và `.env.example` đã đổi sang `DB_NAME=cafe_tlu`.
- Repo Git có commit nền `2e9f535`.
- `server/` đã cấu hình MySQL, health API và app `cafe`.
- `desktop/` và `packaging/` chưa có mã nguồn.

## Thay đổi 2.1 đã áp dụng

- Bỏ toàn bộ khuyến mãi, mã giảm giá và giảm giá trực tiếp.
- `Order` không còn trường giảm giá; báo cáo không có mục giảm giá.
- Chuyển cấu trúc backend từ `backend/` sang `server/`.
- Đổi database sang `cafe_tlu`.
- Đổi tài liệu API, lộ trình và kiến trúc triển khai theo bản 2.1.
- Giao diện dùng Tkinter và ttkbootstrap.

## Tiến độ mốc

| Mốc | Trạng thái | Ghi chú |
|---|---|---|
| M0 | Hoàn tất | Health API trả `database: ok`; `manage.py check` sạch. |
| M1 | Hoàn tất | User, token, tự đăng ký, duyệt và quyền đã chạy. |
| M2 | Chưa bắt đầu | |
| M3 | Chưa bắt đầu | |
| M4 | Chưa bắt đầu | |
| M5 | Chưa bắt đầu | |
| M6 | Chưa bắt đầu | |
| M7 | Chưa bắt đầu | |
| M8 | Chưa bắt đầu | |

## Kết quả M1

- Đăng nhập admin/manager/staff trả token.
- Tài khoản chưa duyệt đăng nhập trả 403.
- ADMIN duyệt tài khoản qua `PATCH /api/users/{id}/`.
- STAFF gọi `/api/users/` trả 403.
- Refresh token làm token cũ trả 401.
- Không khoá được ADMIN cuối cùng.

Bước tiếp theo là M2. Thực đơn và loại món.

## Nhật ký

- 23/12/2026. Hoàn tất M0.3 và M1. Backend chạy MySQL, health API, xác thực và
  quản lý tài khoản.
