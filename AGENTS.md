# AGENTS.md

CafeTLU 2.1 — app quản lý quán cà phê (bài tập lớn Python). Hai phần chạy trên cùng máy:
`server/` (Django 5.2 + DRF + MySQL 8.4, nghe `127.0.0.1:8000`) và `desktop/` (Tkinter +
ttkbootstrap gọi API qua HTTP). Dự án viết **tiếng Việt**: giữ tiếng Việt trong thông báo lỗi
UI, dữ liệu mẫu và tài liệu.

Nguồn chuẩn: `README.md` (tổng quan, quy tắc đã chốt), `docs/ARCHITECTURE.md`,
`docs/API_CONTRACT.md`, `docs/PROGRESS.md`, `docs/TEST_CHECKLIST.md`, `CLAUDE.md`.
Repo này **không** dùng pytest/CI; kiểm thử là Django test runner và `unittest` thuần.

## Lệnh (chạy từ thư mục gốc, dùng `.venv`)

```bash
# Backend — cần MySQL chạy và .env ở thư mục gốc
cd server
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py seed_data        # idempotent, chỉ tạo khi bảng trống
../.venv/bin/python manage.py seed_demo        # tuỳ chọn: dữ liệu 14 ngày cho báo cáo; --reset để sinh lại
../.venv/bin/python manage.py runserver 127.0.0.1:8000

# Backend tests (DB test_cafe_tlu — lệnh tự xoá và tạo lại DB này!)
cd server && ../.venv/bin/python manage.py test cafe --noinput
cd server && ../.venv/bin/python manage.py test cafe.tests.test_orders --noinput
cd server && ../.venv/bin/python manage.py test cafe.tests.test_orders.OrderCreateTests --noinput

# Desktop (cần backend đang chạy)
.venv/bin/python desktop/main.py

# Desktop tests (fake client, không cần backend/DB; 170 test)
.venv/bin/python -m unittest discover -s desktop -p "test_*.py"
.venv/bin/python -m unittest discover -s desktop -p "test_cart_pdf.py"
```

Không chạy test backend khi đang demo bằng chính `test_cafe_tlu`. `seed_data` / `seed_demo`
không được ghi đè dữ liệu người dùng đã sửa. Tài khoản mẫu: `admin` (ADMIN), `manager`
(QUẢN LÝ), `staff` (NHÂN VIÊN), mật khẩu `CafeTLU@2026`.

`.env` bắt buộc có `DJANGO_SECRET_KEY`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` (xem
`.env.example`); thiếu thì Django dừng với `ImproperlyConfigured`. Khi đóng gói, `settings.py`
tìm `.env` cạnh exe rồi `%APPDATA%\CafeTLU\.env`; `CAFETLU_ENV_FILE` ghi đè đường dẫn.

## Kiến trúc & điểm vào

- Backend một app duy nhất `server/cafe`: `models.py` → `serializers.py` (validate ở biên) →
  `views.py` (viewset + login/register) → `permissions.py` (`IsAdmin`, `IsManagerOrAdmin`,
  `IsStaff`). `audit.py` ghi `AuditLog`; `reports.py` gom số liệu và dựng workbook Excel từ
  **cùng một hàm** để API và Excel không lệch nhau. `server/server_entry.py` là entrypoint
  đóng gói (migrate rồi Waitress).
- Xác thực DRF `TokenAuthentication` (`Authorization: Token <key>`), mỗi user một token.
  Desktop không gọi `/api/auth/refresh/`; gặp 401 thì xoá token và về màn hình đăng nhập.
- Ba vai trò `ADMIN`, `MANAGER` (`QUẢN LÝ`), `STAFF` (`NHÂN VIÊN`). Chỉ STAFF mở ca và tạo
  đơn; MANAGER/ADMIN không có tab Bán hàng, vào thẳng workspace. API kiểm quyền độc lập
  (`POST /api/shifts/open/`, `POST /api/orders/` là `IsStaff`).
- Desktop là các module phẳng trong `desktop/` (import lẫn nhau trực tiếp, không phải package):
  `main.py` (cửa sổ, đăng nhập, mở ca, `TAB_LAYOUT`), `api_client.py` (lớp HTTP duy nhất,
  token trong RAM, `ApiError` tiếng Việt, `download()` cho file), `cart.py` (giỏ thuần Python),
  `*_view.py` (mỗi tab), `warm_theme.py` (theme `cafetlu-warm` dùng chung UI/PDF/Excel),
  `invoice_pdf.py` (ReportLab, font DejaVuSans trong `desktop/assets/fonts`).
- `packaging/` build Windows bằng PyInstaller + Inno Setup (`build_windows.ps1`); đã build
  và chạy thử thành công trên Windows. `desktop/cafe_tlu.spec` và `packaging/cafe_server.spec` được
  phép commit dù `.gitignore` bỏ qua `*.spec`.

## Quy tắc nghiệp vụ không được phá vỡ

- Mỗi `Order` là đơn đã thanh toán; **không** có nháp/huỷ/hoàn tiền, bàn, khuyến mãi, công
  thức món. Quầy thu đúng giá: CASH có `received_amount = tổng`, `change_amount = 0`;
  `reference` chỉ dùng cho chuyển khoản và không bắt buộc.
- `Order.request_id` là idempotency key tuỳ chọn: trùng mã + trùng toàn bộ nội dung đơn →
  200 kèm đơn cũ; trùng mã nhưng lệch bất kỳ trường nào → 409. Desktop giữ mã qua lỗi mất
  kết nối/409 nếu giỏ không đổi, đổi mã khi sửa giỏ/phương thức.
- Số hoá đơn `INV-YYYYMMDD-000001` theo ngày Việt Nam; tạo đơn khoá dòng ca OPEN, đụng số
  thì thử lại. `OrderItem` là snapshot tên/giá lúc bán; báo cáo dùng tên món/loại hiện tại.
- Mỗi user tối đa một ca OPEN, ràng buộc ở DB bằng cột sinh `open_user` + unique index
  (migration 0004), không chỉ ở code.
- Kho chỉ điều chỉnh thủ công bằng `new_stock` + lý do, mỗi lần ghi một `StockMovement`;
  bán hàng **không** trừ kho.
- Xoá mềm: món dùng `DELETE /api/items/{id}/` → `is_active=false`, không xoá dòng. Loại/
  nguyên liệu chỉ xoá khi chưa có tham chiếu. ADMIN chỉ xoá được user không phải ADMIN và
  chưa từng có ca. Loại/món/nguyên liệu **không nhận PUT**, chỉ POST/PATCH/DELETE.
- Tiền `Decimal(10,2)` (riêng `Shift.expected_cash`/`cash_difference` là `Decimal(14,2)`),
  tồn kho `Decimal(12,3)`.
- `AuditLog` chỉ ghi hành động + mô tả; **không bao giờ** đưa mật khẩu, token hay hash vào log.
  Mọi đường ghi mật khẩu qua `validate_password` của Django.
- Sai mật khẩu 5 lần cho cùng tài khoản (gắn `user.pk`, không phân biệt hoa/thường) → khoá 5
  phút trả 429; bộ đếm dùng cache tiến trình nên chỉ đúng khi một tiến trình Waitress.
- Báo cáo lọc ngày theo khoảng UTC của ngày Việt Nam, gom bằng Python trên queryset prefetch
  (không dựa bảng múi giờ MySQL). Chuỗi người dùng nhập khi ghi Excel phải ép kiểu chuỗi để
  tránh công thức.

## Quy ước desktop & test

- Test desktop dùng fake client truyền vào view (`base_url`/client param), không chạm mạng hay
  DB. Test view Tk dựng root rồi huỷ trong `tearDown`; ttkbootstrap chỉ cho **một root mỗi tiến
  trình** và `warm_theme.install(style)` phải gọi ngay sau khi tạo cửa sổ.
- Test desktop import module phẳng (`import main`) nên phải chạy từ thư mục gốc bằng
  `unittest discover -s desktop` hoặc thêm `desktop/` vào `sys.path` như các test hiện có.
- Backend test dùng MySQL thật và `PASSWORD_HASHERS = MD5PasswordHasher` chỉ khi `sys.argv[1]
  == "test"` (trong `settings.py`), nên đừng gọi `manage.py` theo cách lạ với lệnh test.
- Giữ tiếng Việt có dấu trong UI/PDF/Excel; theme màu tập trung ở `warm_theme.py`, không
  hardcode màu rải rác.
