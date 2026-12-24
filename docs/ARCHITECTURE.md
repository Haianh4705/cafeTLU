# Kiến trúc triển khai CafeTLU 2.1

Kiến trúc chốt của team nằm ở [KIEN-TRUC-DU-AN.md](KIEN-TRUC-DU-AN.md). Tệp này chỉ
ghi các điểm cần nhớ khi triển khai.

## Cấu trúc

```text
server/       Django REST Framework, app cafe
desktop/      Tkinter, ttkbootstrap, tab bán hàng và báo cáo
packaging/    PyInstaller và Inno Setup
backups/      dữ liệu làm việc, không đóng gói
```

## Quy ước triển khai

- Backend dùng một app `cafe` cho toàn bộ nghiệp vụ.
- Desktop gọi API bằng token và chỉ giữ token trong RAM.
- MySQL dùng database `cafe_tlu`.
- Tiền dùng `Decimal(10,2)`; tồn kho dùng `Decimal(12,3)`.
- Mỗi Order là một đơn đã thanh toán. Không có trạng thái OPEN, CANCELLED hoặc
  REFUNDED.
- Giỏ món chỉ nằm trong RAM desktop.
- Kho chỉ điều chỉnh thủ công bằng `new_stock` kèm lý do, không tự trừ khi bán.
  Mỗi lần điều chỉnh ghi `StockMovement` với `delta` và người làm.
- `AuditLog` ghi `LOGIN`, `REGISTER`, `USER_APPROVE`, `USER_LOCK`, `USER_ROLE`,
  `PASSWORD_RESET`, `USER_DELETE`, `SHIFT_OPEN`, `SHIFT_CLOSE`, `ORDER_CREATE`.
  Không bao giờ ghi mật khẩu, token hay hash vào mô tả.
- `seed_data` tạo 9 nguyên liệu mẫu khi bảng nguyên liệu trống, không ghi đè tồn
  hay ngưỡng đã sửa.
- Báo cáo lọc theo khoảng UTC của ngày Việt Nam. Gom theo ngày và theo món bằng
  Python trên queryset đã prefetch, không dựa vào bảng múi giờ MySQL.
- Excel dựng bằng openpyxl từ cùng hàm gom số liệu với API, nên hai nơi không thể
  lệch nhau. Tên món và loại trong báo cáo là tên hiện tại, còn giá và tên trên
  hoá đơn vẫn là snapshot ở `OrderItem`.
- Không có bàn, khuyến mãi, huỷ đơn, hoàn tiền, đơn nháp hoặc công thức món.
- `Order.request_id` là khoá idempotency tuỳ chọn cho một lần thanh toán. Gửi lại
  cùng mã nhận đúng đơn cũ, không tạo đơn thứ hai.
- Tạo đơn khoá dòng ca OPEN; số hoá đơn theo ngày Việt Nam, đụng độ thì thử lại.
- Loại món chỉ gồm tên và mô tả. Trạng thái bán duy nhất nằm ở món.
- `Shift` không có cột người đóng ca. Ai đóng ca ghi ở `AuditLog` từ M5.
- ADMIN xoá được tài khoản không phải ADMIN và chưa từng có ca; người đã có ca chỉ
  khoá bằng `is_active=false`.
- Mỗi tài khoản một token, dùng chung giữa các lần đăng nhập. Desktop không gọi
  `/api/auth/refresh/`; gặp 401 thì quay về màn hình đăng nhập.
- Bộ đếm đăng nhập sai gắn với `user.pk` khi tên đăng nhập khớp một tài khoản, nên
  mọi cách viết hoa thường dùng chung một bộ đếm.
- `request_id` trùng phải trùng cả nội dung đơn: danh sách món, số lượng, ghi chú,
  phương thức, tiền nhận, tiền thừa và tham chiếu. Lệch một trường là 409.
- Ô tên món và tên loại trong Excel bị ép kiểu chuỗi để không thành công thức.
- Loại món, món và nguyên liệu không nhận PUT, chỉ POST, PATCH, DELETE.
- Quầy thu đúng giá: CASH không có ô tiền khách đưa, backend đặt `received_amount`
  bằng tổng và tiền thừa 0. Mã tham chiếu chỉ hiện khi chọn chuyển khoản.
- STAFF bán hàng và mở ca. MANAGER và ADMIN không có tab Bán hàng, không mở ca;
  sau đăng nhập vào thẳng workspace theo vai trò. API chặn cùng quy tắc: `POST
  /api/shifts/open/` và `POST /api/orders/` dùng `IsStaff`, hai vai trò kia nhận 403.
- Theme `cafetlu-warm` dùng cho cả giao diện, hoá đơn PDF và tệp Excel: nền kem
  `#FBF4EA`, tiêu đề gạch `#A9502F`, tiêu đề bảng `#EAD3BA`, lưới `#DDC9B2`.
- Desktop M7 gồm `api_client.py`, `main.py`, `cart.py`, `sales_view.py`,
  `invoice_pdf.py`; font DejaVuSans nằm trong `desktop/assets/fonts`. Token và giỏ
  món chỉ trong RAM. Mỗi lần thanh toán giữ một `request_id` gắn với nội dung giỏ,
  phương thức và tham chiếu; giỏ đổi sau lỗi mất kết nối thì sinh mã mới, còn lỗi 409
  giữ mã cũ. Nút gửi bị khoá trong khi đang gửi.
- Hộp thoại đăng ký trên desktop tạo tài khoản chờ duyệt; mở ca bắt buộc trước khi
  vào tab Bán hàng.
- Giao diện dùng theme riêng `cafetlu-warm` khai báo trong `desktop/warm_theme.py`,
  đăng ký bằng `Style.register_theme` vì ttkbootstrap chỉ cho một root mỗi tiến
  trình; `main.py` gọi `warm_theme.install(self.style)` ngay sau khi tạo cửa sổ.
- Desktop M8 thêm `menu_view.py`, `stock_view.py`, `reports_view.py` (bảng và biểu
  đồ matplotlib nhúng Tk, xuất Excel qua `ApiClient.download`), `audit_view.py`,
  `users_view.py`. `main.py` dựng tab theo `TAB_LAYOUT`: STAFF hai tab, MANAGER
  sáu tab, ADMIN bảy tab; tab không thuộc vai trò không được tạo.
- Đóng gói: `server/server_entry.py` chạy migrate rồi Waitress; khi đông cứng,
  `settings.py` tìm `.env` cạnh tệp thực thi, rồi `%APPDATA%\CafeTLU\.env`.
  `desktop/cafe_tlu.spec` gói font vào `assets/fonts`, `invoice_pdf.py` ưu tiên font
  trong `sys._MEIPASS`. `packaging/cafe_server.spec`, `build_windows.ps1`,
  `installer.iss`, `start_cafetlu.cmd` tạo hai exe và bộ cài. Spec đã build thử bản
  macOS để kiểm gói; bản `.exe` và bộ cài chưa build trên Windows tại đây.
  `start_cafetlu.cmd` chờ tối đa 30 giây cho `GET /api/health/` rồi mở desktop, và
  `installer.iss` chạy tệp này sau khi cài.
- Danh sách chưa phân trang (đơn, nhật ký, tài khoản, ca). Quyết định hoãn, xem
  `docs/FIX_PLAN.md`.
- `Shift.expected_cash` và `cash_difference` dùng `Decimal(14,2)` cho tổng tiền;
  các khoản tiền lẻ khác dùng `Decimal(10,2)`.
- Một ca OPEN mỗi người là ràng buộc DB qua cột sinh `open_user` và unique index.
- Mật khẩu ở mọi đường ghi đều qua `validate_password` của Django.
- `seed_data` là lệnh khởi tạo: bảng loại, món đã có dữ liệu thì giữ nguyên, không
  ghi đè tên, giá hay trạng thái người dùng đã sửa.
- `DEBUG` mặc định `False`; bật bằng `DJANGO_DEBUG=True` trong `.env`.
- Thiếu biến bắt buộc thì Django dừng với `ImproperlyConfigured` nêu tên biến.
- Ca mở quá nửa đêm: MySQL phải có bảng múi giờ. Cài bằng
  `mysql_tzinfo_to_sql /usr/share/zoneinfo | mysql -u root mysql`. Khi làm báo cáo
  ở M6 lọc ngày theo khoảng UTC của ngày Việt Nam để không phụ thuộc bảng này.
- Đăng nhập sai 5 lần cùng tên đăng nhập thì khoá 5 phút trong cache tiến trình.

## Thứ tự triển khai

Làm theo [ROADMAP.md](ROADMAP.md): M0 → M1 → M2 → M3 → M4 → M5 → M6 → M7 → M8.

M0 tạo khung Django và health API. M1 thêm User và xác thực. Các mốc sau thêm thực
đơn, ca, đơn, kho, nhật ký, báo cáo, desktop và bộ cài.
