# Tiến độ và trạng thái dự án

Cập nhật: 25/12/2026. Kiến trúc 2.1 đã được áp dụng. M0 đến M7 xong; M8 xong giao
diện, tệp đóng gói và đã build, chạy thử bộ cài trên Windows.

## Môi trường hiện tại

- Python 3.12.16 trong `.venv`.
- Django 5.2.20, Django REST Framework 3.18.3, ttkbootstrap 2.2.8.
- MySQL 8.4.13 tại `127.0.0.1:3306`.
- Database `cafe_tlu` đã migrate; `test_cafe_tlu` đã tạo và đang rỗng.
- User `cafetlu_app` có quyền trên hai database mới.
- `.env` và `.env.example` đã đổi sang `DB_NAME=cafe_tlu`.
- Repo Git có commit nền `2e9f535`.
- `server/` đã cấu hình MySQL, health API và app `cafe`.
- `desktop/` có đủ tab M7, M8; `packaging/` có script build, spec server, installer, shortcut.
- Desktop 170 unittest xanh; 174 test backend xanh.
- Test tự động backend chạy bằng `manage.py test cafe`, 174 test.
- Test desktop chạy bằng `python -m unittest discover -s desktop -p "test_*.py"`, 170 test.
- MySQL đã nạp bảng múi giờ (`mysql_tzinfo_to_sql`), `CONVERT_TZ` chạy đúng.
- Repo đẩy lên GitHub `Haianh4705/cafeTLU` ở nhánh `main`.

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
| M2 | Hoàn tất | Loại món và món, tìm kiếm, lọc, ngừng bán; có `seed_data`. |
| M3 | Hoàn tất | Mở ca, đóng ca, chốt tiền mặt, chặn hai ca OPEN. |
| M4 | Hoàn tất | Tạo đơn đã thanh toán, số hoá đơn, chống bấm đôi, phân quyền xem đơn. |
| M5 | Hoàn tất | Nguyên liệu, điều chỉnh tồn, lịch sử kho, nhật ký thao tác. |
| M6 | Hoàn tất | Báo cáo doanh thu, theo ngày, top món, theo loại, xuất Excel. |
| M7 | Hoàn tất | Desktop lõi: đăng nhập, mở ca, bán hàng, lịch sử, PDF. |
| M8 | Hoàn tất | Đã build và chạy thử bộ cài trên Windows |

## Kết quả M1

- Đăng nhập admin/manager/staff trả token.
- Tài khoản chưa duyệt đăng nhập trả 403.
- ADMIN duyệt tài khoản qua `PATCH /api/users/{id}/`.
- STAFF gọi `/api/users/` trả 403.
- Refresh token làm token cũ trả 401.
- Không khoá được ADMIN cuối cùng.

## Kết quả M2

- `GET /api/categories/` và `GET /api/items/` cho mọi tài khoản đã đăng nhập.
- STAFF chỉ thấy món `is_active=true`; xem món đã ngừng bán trả 404.
- STAFF ghi loại hoặc món trả 403.
- QUẢN LÝ thêm, sửa giá, ngừng bán và bán lại món.
- `DELETE /api/items/{id}/` chỉ đặt `is_active=false`, không xoá dòng.
- Xoá loại còn món trả 400; xoá loại rỗng trả 204.
- Lọc `q`, `category`, `price_min`, `price_max`, `is_active` và `ordering` chạy
  đúng, sắp xếp ổn định theo `name` rồi `id`.
- Tham số giá sai kiểu hoặc `nan` trả 400 kèm tên tham số.
- `python manage.py seed_data` tạo 4 loại và 8 món, chạy lại không nhân đôi.
- Không còn route khuyến mãi hay bàn; `/api/promotions/` và `/api/tables/` trả 404.

## Kết quả M3

- `POST /api/shifts/open/` mở ca, mặc định tiền đầu ca 0 nếu bỏ trống.
- Mở ca lần hai trả 409, nhờ khoá dòng người dùng trong transaction.
- `GET /api/shifts/current/` trả `{"shift": ...}` hoặc `{"shift": null}`.
- Đóng ca tính tiền mặt dự kiến bằng tiền đầu ca cộng đơn CASH, bỏ qua chuyển khoản.
- Người không phải chủ ca và không phải ADMIN đóng ca trả 403.
- Đóng ca đã đóng trả 409; tiền đóng âm trả 400 và ca vẫn OPEN.
- `GET /api/shifts/` chỉ cho QUẢN LÝ và ADMIN, lọc được theo `status` và `user`.

## Kết quả M4

- `POST /api/orders/` chỉ khi có ca OPEN; không có ca trả 409 và không tạo đơn.
- Giá lấy từ `MenuItem` lúc bán, chụp `item_name` và `unit_price` vào `OrderItem`.
- 2 Cà phê sữa và 1 Croissant bơ ra 115.000 (bản M4 ban đầu thu nhận 200.000 trả thừa 85.000; từ 23/12/2026 CASH thu đúng giá, `change_amount = 0`).
- Số hoá đơn `INV-YYYYMMDD-000001` tăng theo ngày Việt Nam.
- `request_id` tuỳ chọn chống bấm đôi: gửi lại nhận 200 cùng đơn cũ, không tạo thêm.
- Đơn CASH được cộng vào `expected_cash` khi đóng ca; chuyển khoản thì không.
- NHÂN VIÊN chỉ thấy đơn của mình; PATCH, PUT, DELETE trả 405.

## Kết quả M5

- `GET /api/ingredients/` cho QUẢN LÝ, ADMIN; NHÂN VIÊN nhận 403.
- `POST /api/ingredients/{id}/adjust/` đặt tồn mới kèm lý do, ghi `StockMovement`
  với delta và người làm. Sữa tươi 1000 lên 1200 tạo movement +200.
- Tồn âm trả 400; tồn dưới ngưỡng có `low_stock: true`.
- Bán món không đổi tồn kho và không tạo movement.
- `seed_data` tạo 9 nguyên liệu mẫu khi bảng trống, chạy lại không ghi đè tồn.
- `AuditLog` ghi LOGIN, REGISTER, USER_APPROVE, USER_LOCK, USER_ROLE,
  PASSWORD_RESET, USER_DELETE, SHIFT_OPEN, SHIFT_CLOSE, ORDER_CREATE. Gửi lại
  cùng `request_id` không ghi thêm ORDER_CREATE. Không ghi mật khẩu hay token.
- `GET /api/audit-logs/` cho QUẢN LÝ, ADMIN; chỉ đọc.

## Kết quả M6

- `GET /api/reports/summary/`, `revenue-by-day/`, `top-items/`, `by-category/`,
  `export/` chỉ cho QUẢN LÝ và ADMIN; NHÂN VIÊN và khách nhận 403/401.
- Lọc `date_from`, `date_to` theo ngày Việt Nam, đổi sang khoảng UTC.
- Đơn mẫu 2 Cà phê sữa và 1 Croissant bơ cho doanh thu 115.000, 1 đơn.
- Top món ra Cà phê sữa 2, Croissant bơ 1; theo loại ra Cà phê 80.000 và Bánh
  ngọt 35.000.
- Tệp Excel tải về mở được bằng openpyxl và `file` nhận là Microsoft Excel 2007+,
  bốn trang khớp số liệu API, không có mục giảm giá.
- `limit` của top món phải từ 1 đến 100, sai trả 400; ngày sai trả 400.

## Kết quả M7

- `desktop/api_client.py` gọi API bằng requests, token chỉ trong RAM, lỗi trả về
  `ApiError` tiếng Việt.
- `desktop/main.py` có đăng nhập, đăng ký chờ duyệt, mở ca và hai tab Bán hàng,
  Lịch sử đơn.
- `desktop/cart.py` giữ giỏ món trong RAM, `desktop/sales_view.py` khoá nút khi
  đang gửi, giữ một `request_id` cho mỗi lần thanh toán.
- `desktop/invoice_pdf.py` xuất hoá đơn A4 bằng ReportLab với DejaVuSans đóng gói
  trong `desktop/assets/fonts`.
- Chạy app Tkinter thật với backend thật: đăng nhập staff, mở ca 100.000, giỏ 2 Cà
  phê sữa và 1 Croissant bơ tổng 115.000 (bản M7 ban đầu thử nhận 200.000 trả thừa
  85.000; từ 23/12/2026 CASH thu đúng giá), giỏ trống, lịch sử có hoá đơn mới, PDF
  mở đủ dấu tiếng Việt, đăng xuất xoá token, đóng app làm mất giỏ.
- 52 unittest desktop xanh; DB dọn về nền sau khi thử.

## Kết quả M8 trên macOS

- Thêm các tab Thực đơn, Kho, Báo cáo (bảng, biểu đồ matplotlib, xuất Excel),
  Nhật ký, Tài khoản; `main.py` ẩn hẳn tab không thuộc vai trò.
- Chạy app Tkinter thật với backend thật: từ 23/12/2026 STAFF 2 tab, MANAGER 4 tab,
  ADMIN 5 tab (ban đầu M8 thử 2/6/7 trước khi bỏ tab Bán hàng của quản lý/admin). MANAGER tạo món, sửa giá, ngừng bán rồi bán lại; điều chỉnh Sữa tươi
  1000 lên 1200 với movement +200; báo cáo 1 đơn 115.000 và Excel bốn trang mở
  bằng openpyxl; xem nhật ký. ADMIN tạo, duyệt, đặt lại mật khẩu và xoá tài khoản.
- Thêm `ApiClient.download`, font trong `sys._MEIPASS`; settings tìm `.env` cạnh
  tệp thực thi và `%APPDATA%\CafeTLU`.
- Tạo `desktop/cafe_tlu.spec`, `packaging/cafe_server.spec`,
  `packaging/build_windows.ps1`, `packaging/installer.iss`,
  `packaging/start_cafetlu.cmd`, `server/server_entry.py`.
- Đã build thử hai spec bằng PyInstaller trên macOS: `CafeTLU` và
  `CafeTLU-Server` chạy được; server đóng gói trả health OK. Đây là bản macOS,
  không thay thế bản `.exe` Windows.
- Đã chạy `build_windows.ps1`, tạo bộ cài bằng Inno Setup và chạy thử thành công
  trên Windows ngày 25/12/2026: G7 và M8.8 đạt. Checklist và báo cáo đã hoàn thiện
  (G8, G9 đạt; không yêu cầu ảnh chụp minh chứng).

## Nhật ký

- 23/12/2026. Hoàn tất M0.3 và M1. Backend chạy MySQL, health API, xác thực và
  quản lý tài khoản.
- 23/12/2026. Hoàn tất M2. API thực đơn, phân quyền theo vai trò và lệnh
  `seed_data` idempotent.
- 23/12/2026. Thêm 33 test tự động cho M1 và M2, tích checklist A1-A8 và B1-B4.
  Đẩy mã nguồn lên GitHub.
- 23/12/2026. Hoàn tất M3. Ca làm việc, chốt tiền mặt và 14 test mới, tích C1-C3.
- 23/12/2026. Rà soát toàn bộ `server/cafe`, ghi danh sách phát hiện gửi người
  duyệt. Chốt bốn quyết định sản phẩm: bỏ `Category.is_active`, dùng `AuditLog` cho
  người đóng ca, ADMIN xoá được tài khoản chưa từng có ca, một token mỗi tài khoản.
  Đã bỏ `Category.is_active` và thêm `DELETE /api/users/{id}/`; 53 test đều xanh.
- 23/12/2026. Sửa theo gói A: refresh đồng thời không còn 500, đăng nhập chịu
  username không phải chuỗi, `expected_cash` và `cash_difference` lên 14 chữ số,
  mọi đường ghi mật khẩu qua `validate_password`, một ca OPEN mỗi người ràng buộc
  bằng cột sinh và unique index, id ca không phải số trả 404.
- 23/12/2026. Sửa theo gói B: `seed_data` chỉ khởi tạo, không nhân đôi khi món mẫu
  bị đổi tên và không ghi đè giá đã sửa; bộ lọc thực đơn trả 400 khi tham số sai.
- 23/12/2026. Sửa theo gói C: nạp bảng múi giờ MySQL, `DEBUG` mặc định `False`,
  thiếu `.env` báo `ImproperlyConfigured` nêu tên biến, sai đăng nhập 5 lần thì
  khoá 5 phút trả 429. Tổng 67 test xanh.
- 23/12/2026. Hoàn tất M4. API đơn tại quầy, 29 test mới, tổng 96 test xanh, tích
  D1 và D3-D7. Thêm `Order.request_id` qua migration 0005.
- 23/12/2026. Hoàn tất M5. Kho, điều chỉnh tồn, 9 nguyên liệu mẫu, nhật ký thao
  tác và API nhật ký. Tổng 125 test xanh, tích E1-E3, G1, G2.
- 23/12/2026. Hoàn tất M6. Báo cáo doanh thu, biểu đồ theo ngày, top món, theo
  loại và xuất Excel. Thêm 21 test, tổng 146 test xanh, tích F1-F4.
- 23/12/2026. Rà soát toàn bộ mã, sửa G1 đến G5: khoá đăng nhập theo tài khoản,
  `request_id` khác nội dung trả 409, ô tên trong Excel ép kiểu chuỗi, bỏ PUT trên
  loại, món, nguyên liệu, bộ lọc ca sai trả 400. Thêm README, tích G3, điền bảng H. Tổng 155 test xanh.
- 23/12/2026. Hoàn tất M7. Desktop lõi Tkinter, 52 unittest desktop, kiểm luồng thật
  với backend, tích B5, D2, G5, G6 và mục M7.
- 23/12/2026. Hoàn tất M8 phần macOS: năm tab mới theo vai trò, 79 test mới, tổng 131 test desktop; tạo bộ tệp đóng gói Windows; kiểm spec bản macOS; tích E4, F5, G4.
- 23/12/2026. Đổi giao diện desktop sang theme ấm `gruvbox-light`, rồi thay bằng
  theme riêng `cafetlu-warm` trong `desktop/warm_theme.py` sau khi người dùng thấy
  chưa đủ ấm: nền #FBF4EA, chữ #3B2A20, nhấn #A9502F, bảng và tiêu đề bảng tông be,
  biểu đồ báo cáo lấy màu nhấn của theme. Thay hai nút Tăng/Giảm bằng bốn nút `-5`,
  `-1`, `+1`, `+5`, có test biên dưới và biên 999. Tổng 138 test desktop xanh.
- 23/12/2026. Bỏ tab Bán hàng của MANAGER và ADMIN, hai vai trò này vào thẳng
  workspace và không mở ca. CASH thu đúng giá: bỏ ô tiền khách đưa ở giao diện và
  backend đặt `received_amount` bằng tổng, tiền thừa 0; mã tham chiếu chỉ hiện khi
  chuyển khoản. Hoá đơn PDF và tệp Excel dùng bảng màu ấm của theme, Excel có tiêu
  đề màu, tô đầu bảng, viền, đóng băng dòng đầu. Tab Kho có ô lý do chọn sẵn.
  146 test desktop và 156 test backend xanh.
- 24/12/2026. Sửa theo kế hoạch P1–P7 sau review: desktop đổi `request_id` khi giỏ đổi sau
  lỗi thanh toán; API chỉ cho NHÂN VIÊN mở ca và tạo đơn (QUẢN LÝ, ADMIN nhận 403);
  tab Tài khoản hỏi xác nhận khi khoá hoặc xoá và cho đổi username; trùng tên món
  hoặc nguyên liệu đã ngừng dùng báo hướng dẫn bán lại/dùng lại; sửa nhỏ desktop
  (gộp ghi chú không vượt 999, lỗi 500 HTML báo máy chủ gặp lỗi, kiểm ngày trước
  khi xuất Excel, giữ bộ lọc thực đơn khi tải lại, theme nền `bootstrap-light` để hết
  cảnh báo, bỏ nuốt lỗi trong `warm_theme.py`); `start_cafetlu.cmd` chờ health tối
  đa 30 giây và bộ cài chạy tệp này. Phân trang danh sách hoãn lại. 160 test desktop
  và 164 test backend xanh.
- 25/12/2026. Build và chạy thử thành công bộ cài Windows (G7, M8.8); cập nhật tài
  liệu trạng thái đóng gói.
- 25/12/2026. Hoàn thiện checklist và báo cáo (G8, G9 đạt; không yêu cầu ảnh chụp).
- 25/12/2026. Rà soát end-to-end toàn bộ luồng trên database `cafe_tlu_verify` riêng với backend và desktop thật: 71/71 bước kiểm chứng đạt. Bổ sung nút Đóng ca trên desktop kèm hộp thoại nhập tiền cuối ca, ghi chú và hiển thị tiền mặt dự kiến, chênh lệch; thêm 3 test desktop (tổng 170).
