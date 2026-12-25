# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Tổng quan

CafeTLU 2.1 — ứng dụng quản lý quán cà phê (đồ án Python), hai phần chạy trên cùng một máy:

- `server/`: Django 5.2 + DRF + MySQL 8.4, một app nghiệp vụ duy nhất `cafe`, nghe `127.0.0.1:8000`.
- `desktop/`: Tkinter + ttkbootstrap, gọi API qua HTTP, giữ token và giỏ món chỉ trong RAM.
- `packaging/`: PyInstaller + Inno Setup cho Windows (đã build và chạy thử trên Windows).
- `docs/`: hợp đồng API, kiến trúc, progress, checklist kiểm thử.

Tài liệu nguồn chuẩn: `README.md` (tổng quan + quy tắc đã chốt), `docs/ARCHITECTURE.md` (quy ước triển khai), `docs/API_CONTRACT.md` (mã trạng thái từng endpoint), `docs/PROGRESS.md` (trạng thái mốc). Dự án viết tiếng Việt — giữ tiếng Việt trong thông báo lỗi UI, dữ liệu mẫu và tài liệu.

## Lệnh thường dùng

Chạy từ thư mục gốc, dùng `.venv`:

```bash
# Backend (cần MySQL chạy, .env tồn tại; chạy từ server/)
cd server
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py seed_data
../.venv/bin/python manage.py runserver 127.0.0.1:8000

# Test backend (dùng DB test_cafe_tlu, tự xoá/tạo lại DB này)
cd server && ../.venv/bin/python manage.py test cafe --noinput
# Một nhóm test / một test:
cd server && ../.venv/bin/python manage.py test cafe.tests.test_orders --noinput
cd server && ../.venv/bin/python manage.py test cafe.tests.test_orders.OrderCreateTests --noinput

# Desktop (cần backend đang chạy)
.venv/bin/python desktop/main.py

# Test desktop (unittest, fake client, không cần backend/DB)
.venv/bin/python -m unittest discover -s desktop -p "test_*.py"
.venv/bin/python -m unittest discover -s desktop -p "test_cart_pdf.py"

# Đóng gói Windows (chỉ chạy trên Windows)
pwsh packaging\build_windows.ps1
```

`.env` bắt buộc có `DJANGO_SECRET_KEY`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` (xem `.env.example`); thiếu thì Django dừng với `ImproperlyConfigured`. `DJANGO_DEBUG` mặc định `False`.

## Kiến trúc & luồng dữ liệu

- **Backend một app `cafe`**: `models.py` → `serializers.py` (validate ở biên) → `views.py` (viewset + view đăng nhập/đăng ký) → `permissions.py` (`IsAdmin`, `IsManagerOrAdmin`, `IsStaff`). Nghiệp vụ phụ trợ: `audit.py` (ghi `AuditLog`), `reports.py` (gom số liệu + dựng workbook Excel từ cùng một hàm, nên API và Excel không thể lệch nhau).
- **Xác thực**: DRF `TokenAuthentication` (`Authorization: Token <key>`), mỗi user một token. Desktop không gọi `/auth/refresh/`; gặp 401 thì quay về màn hình đăng nhập.
- **Phân quyền 3 vai trò** `ADMIN`, `QUẢN LÝ` (`MANAGER`), `NHÂN VIÊN` (`STAFF`). Desktop ẩn tab theo `TAB_LAYOUT` trong `desktop/main.py` (STAFF: 2 tab Bán hàng + Lịch sử đơn; MANAGER: 4 tab Thực đơn + Kho + Báo cáo + Nhật ký; ADMIN: 5 tab, thêm Tài khoản). API tự kiểm quyền độc lập với UI.
- **Desktop**: `main.py` dựng cửa sổ/đăng nhập/mở ca/tab; `api_client.py` là lớp HTTP duy nhất (token trong RAM, `ApiError` tiếng Việt, `download()` cho file); `cart.py` là giỏ món thuần Python; mỗi `*_view.py` là một tab. Theme `cafetlu-warm` khai báo tập trung trong `warm_theme.py` và dùng chung cho UI, PDF (`invoice_pdf.py`) và Excel.
- **Test desktop** dùng fake client truyền vào các view (`base_url`/client param), không chạm mạng hay DB. Test view Tk dựng root rồi huỷ — ttkbootstrap chỉ cho một root mỗi tiến trình và `warm_theme.install(style)` cần gọi sau khi tạo cửa sổ.

## Quy tắc nghiệp vụ đã chốt (không được phá vỡ)

- Mỗi `Order` là một đơn đã thanh toán; **không** có trạng thái nháp/huỷ/hoàn tiền, không bàn, không khuyến mãi, không công thức món.
- Quầy thu đúng giá: tiền mặt thì `received_amount = tổng`, `change_amount = 0`; `reference` chỉ cho chuyển khoản và không bắt buộc.
- `Order.request_id` là khoá idempotency tuỳ chọn: trùng mã + trùng toàn bộ nội dung đơn → trả 200 kèm đơn cũ; trùng mã nhưng lệch bất kỳ trường nào → 409.
- Số hoá đơn `INV-YYYYMMDD-000001` theo ngày Việt Nam; tạo đơn khoá dòng ca OPEN, đụng độ số thì thử lại. `OrderItem` là snapshot giá/tên lúc bán — báo cáo dùng tên món/loại hiện tại.
- Mỗi user tối đa một ca `OPEN`, ràng buộc ở DB bằng cột sinh `open_user` + unique index (migration 0004), không chỉ ở code.
- Kho chỉ điều chỉnh thủ công bằng `new_stock` + lý do, mỗi lần ghi một `StockMovement`; bán hàng không trừ kho.
- Xoá mềm: món/loại/nguyên liệu ngừng dùng là `is_active=false` hoặc chỉ xoá khi chưa có tham chiếu (ADMIN chỉ xoá được user không phải ADMIN và chưa từng có ca). Không nhận `PUT` cho loại/món/nguyên liệu — chỉ POST/PATCH/DELETE.
- Tiền dùng `Decimal(10,2)` (riêng `Shift.expected_cash`/`cash_difference` là `Decimal(14,2)`), tồn kho `Decimal(12,3)`.
- `AuditLog` chỉ ghi hành động và mô tả; **không bao giờ** đưa mật khẩu, token hay hash vào log. Mọi đường ghi mật khẩu đều qua `validate_password` của Django.
- Sai mật khẩu 5 lần cho cùng tài khoản (gắn `user.pk`, không phụ thuộc hoa/thường) → khoá 5 phút trả 429; bộ đếm dùng cache tiến trình nên chỉ chính xác với một tiến trình Waitress.
- Báo cáo lọc ngày theo khoảng UTC của ngày Việt Nam, gom bằng Python trên queryset prefetch (không dựa bảng múi giờ MySQL). Chuỗi người dùng nhập khi ghi Excel phải ép kiểu chuỗi để tránh công thức.
- `seed_data` idempotent: chỉ tạo khi bảng trống, không ghi đè dữ liệu người dùng đã sửa.
