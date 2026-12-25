# CafeTLU 2.1

Ứng dụng quản lý quán cà phê cho bài tập lớn Python. Backend là Django REST
Framework dùng MySQL, desktop là Tkinter với ttkbootstrap. Toàn bộ chạy trên một máy,
backend nghe `127.0.0.1:8000`, desktop gọi API qua HTTP.

Trạng thái: backend xong M0 đến M6, desktop xong M7 và M8. Bộ cài Windows đã build và
chạy thử thành công trên Windows. Xem [docs/PROGRESS.md](docs/PROGRESS.md).

## Chức năng

| Nhóm | Nội dung |
|---|---|
| Tài khoản | Ba vai trò ADMIN, QUẢN LÝ, NHÂN VIÊN. Tự đăng ký chờ ADMIN duyệt. Khoá, đặt lại mật khẩu, xoá tài khoản chưa từng có ca |
| Thực đơn | Loại món và món, tìm kiếm, lọc theo loại và khoảng giá, ngừng bán và bán lại |
| Ca làm việc | Mở ca, đóng ca, chốt tiền mặt dự kiến và chênh lệch. Mỗi người tối đa một ca OPEN |
| Bán hàng | Giỏ món trong RAM desktop, thanh toán tiền mặt hoặc chuyển khoản, cấp số hoá đơn, chống bấm đôi |
| Hoá đơn | PDF khổ A4, tiếng Việt có dấu, dùng font DejaVuSans đóng gói sẵn |
| Kho | Nguyên liệu, điều chỉnh tồn kèm lý do, lịch sử điều chỉnh, cảnh báo dưới ngưỡng |
| Báo cáo | Tổng hợp, doanh thu theo ngày, top món, doanh thu theo loại, xuất Excel |
| Nhật ký | Ghi đăng nhập, đăng ký, duyệt, khoá, đổi vai trò, đặt lại mật khẩu, xoá tài khoản, mở ca, đóng ca, tạo đơn |

Không có khuyến mãi, mã giảm giá, bàn, đơn nháp, huỷ đơn, hoàn tiền, công thức món
hay tự trừ kho khi bán.

## Phân quyền

| Chức năng | ADMIN | QUẢN LÝ | NHÂN VIÊN |
|---|---|---|---|
| Đăng nhập, xem món đang bán | Có | Có | Có |
| Mở ca, bán tại quầy, xem lịch sử đơn của mình | Không | Không | Có |
| Quản lý thực đơn, loại món | Có | Có | Không |
| Quản lý kho | Có | Có | Không |
| Báo cáo, xuất Excel | Có | Có | Không |
| Nhật ký thao tác | Có | Có | Không |
| Quản lý tài khoản, duyệt đăng ký | Có | Không | Không |

Tab desktop ẩn hẳn theo vai trò. NHÂN VIÊN thấy Bán hàng và Lịch sử đơn; QUẢN LÝ
thấy Thực đơn, Kho, Báo cáo, Nhật ký; ADMIN thấy thêm Tài khoản. Quản lý và admin
không bán hàng nên vào thẳng workspace, không phải mở ca. API vẫn kiểm tra quyền
độc lập với giao diện: chỉ NHÂN VIÊN gọi được `POST /api/shifts/open/` và
`POST /api/orders/`, QUẢN LÝ và ADMIN nhận 403.

## Yêu cầu

- Python 3.12
- MySQL 8.4 đang chạy cùng máy
- Windows 10/11 64-bit hoặc macOS. Bộ cài chỉ build được trên Windows.

Thư viện chính: Django 5.2.20, Django REST Framework 3.18.3, PyMySQL 1.2.4,
ttkbootstrap 2.2.8, requests 2.34.2, ReportLab 5.2.0, openpyxl 3.1.5,
matplotlib 3.11.2, waitress 3.0.2, PyInstaller 6.22.3. Danh sách đầy đủ ở
[requirements.txt](requirements.txt), bản sao cho server ở
[server/requirements.txt](server/requirements.txt).

## Cài đặt

```bash
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Tạo database, user và database test, thay mật khẩu bằng mật khẩu riêng:

```sql
CREATE DATABASE cafe_tlu CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER 'cafetlu_app'@'localhost' IDENTIFIED BY 'mat-khau-rieng';
GRANT ALL PRIVILEGES ON cafe_tlu.* TO 'cafetlu_app'@'localhost';
CREATE DATABASE test_cafe_tlu CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
GRANT ALL PRIVILEGES ON test_cafe_tlu.* TO 'cafetlu_app'@'localhost';
```

Chép `.env.example` thành `.env` ở thư mục gốc rồi điền giá trị thật:

| Biến | Bắt buộc | Ghi chú |
|---|---|---|
| `DJANGO_SECRET_KEY` | Có | Chuỗi dài, ngẫu nhiên |
| `DJANGO_DEBUG` | Không | Mặc định `False`, chỉ bật `True` khi phát triển |
| `DJANGO_ALLOWED_HOSTS` | Không | Mặc định `127.0.0.1,localhost` |
| `DB_NAME` | Có | `cafe_tlu` |
| `DB_USER` | Có | `cafetlu_app` |
| `DB_PASSWORD` | Có | Mật khẩu MySQL |
| `DB_HOST` | Không | Mặc định `127.0.0.1` |
| `DB_PORT` | Không | Mặc định `3306` |

Thiếu biến bắt buộc thì Django dừng và nêu đúng tên biến. Tệp `.env` không bao giờ
được commit.

Nạp bảng múi giờ cho MySQL trên macOS hoặc Linux. Báo cáo lọc ngày bằng khoảng UTC
nên không bắt buộc, nhưng lệnh này giúp các truy vấn `__date` chạy đúng:

```bash
mysql_tzinfo_to_sql /usr/share/zoneinfo | mysql -u root mysql
```

## Chạy backend

```bash
cd server
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py seed_data
../.venv/bin/python manage.py runserver 127.0.0.1:8000
```

`seed_data` là lệnh khởi tạo, chạy lại nhiều lần vẫn an toàn. Nó chỉ tạo tài khoản,
loại, món và nguyên liệu mẫu khi chưa có dữ liệu; không ghi đè mật khẩu, tồn kho,
giá hay trạng thái đã sửa, và cảnh báo khi tài khoản lệch dữ liệu mẫu.

Tài khoản mẫu, mật khẩu `CafeTLU@2026`:

| Username | Vai trò | Ghi chú |
|---|---|---|
| `admin` | ADMIN | Duyệt tài khoản, quản lý người dùng |
| `manager` | QUẢN LÝ | Thực đơn, kho, báo cáo, nhật ký |
| `staff` | NHÂN VIÊN | Bán hàng, mở ca |
| `nhanvienmoi` | NHÂN VIÊN | Chờ duyệt khi vừa tự đăng ký |

Đổi toàn bộ mật khẩu trước khi dùng với dữ liệu thật.

Thực đơn mẫu (4 loại, 8 món): Cà phê (`Cà phê sữa` 40.000, `Cà phê đen` 35.000),
Trà (`Trà đào` 45.000, `Trà xanh` 40.000), Bánh ngọt (`Croissant bơ` 35.000,
`Bánh mì que` 25.000), Nước ép (`Nước cam` 50.000, `Sinh tố xoài` 55.000).

Kho mẫu (9 nguyên liệu): Cà phê hạt 500g, Sữa tươi 1000ml, Đường 800g, Trà lá 400g,
Đào ngâm 300g, Bột mì 1000g, Bơ 500g, Cam 30 quả, Xoài 800g.

Kiểm tra nhanh:

```bash
curl http://127.0.0.1:8000/api/health/
# {"status":"ok","database":"ok"}
```

## Chạy desktop

Backend phải đang chạy ở `127.0.0.1:8000`. Mở cửa sổ desktop:

```bash
.venv/bin/python desktop/main.py
```

Đăng nhập bằng `staff`, mở ca, chọn món, bấm Thanh toán, rồi mở tab Lịch sử đơn để
xuất PDF. Token và giỏ món chỉ nằm trong RAM, đóng app là mất.

Giao diện, hoá đơn PDF và tệp Excel dùng chung bảng màu ấm `cafetlu-warm` khai báo
trong [desktop/warm_theme.py](desktop/warm_theme.py): nền kem `#FBF4EA`, chữ nâu than
`#3B2A20`, màu nhấn gạch nung `#A9502F`, tiêu đề bảng be `#EAD3BA`. Chữ trên nền đạt
tương phản từ 9,4:1 trở lên.

Trong giỏ món, chọn một dòng rồi dùng bốn nút `-5`, `-1`, `+1`, `+5`. Giảm xuống
dưới 1 thì dòng bị xoá khỏi giỏ, tối đa 999 món mỗi dòng, kể cả khi gộp ghi chú vào
dòng khác.

## Quy tắc nghiệp vụ đã chốt

- Quầy thu đúng giá. Với tiền mặt, desktop không có ô tiền khách đưa; backend đặt
  `received_amount` bằng tổng tiền và `change_amount` bằng 0. Mã tham chiếu chỉ dùng
  cho chuyển khoản và không bắt buộc.
- Mỗi đơn là một đơn đã thanh toán, không có trạng thái nháp, huỷ hay hoàn tiền.
- Giá và tên món trên hoá đơn là snapshot lúc bán. Báo cáo dùng tên món và loại hiện
  tại, nên đổi tên món sẽ đổi nhãn trong báo cáo nhưng không đổi hoá đơn cũ.
- Số hoá đơn dạng `INV-YYYYMMDD-000001`, tăng theo ngày Việt Nam.
- `request_id` là khoá idempotency tuỳ chọn cho một lần thanh toán. Gửi lại cùng mã
  và cùng nội dung nhận 200 kèm đơn cũ; cùng mã nhưng khác nội dung trả 409. Desktop
  giữ mã sau lỗi mất kết nối hoặc 409 nếu giỏ không đổi, và đổi mã khi sửa giỏ hoặc
  phương thức thanh toán.
- Mỗi người tối đa một ca OPEN, ràng buộc bằng cột sinh `open_user` và unique index ở
  MySQL, không chỉ ở mã ứng dụng. Chỉ NHÂN VIÊN mở ca và tạo đơn ở cả API lẫn giao
  diện.
- Mỗi tài khoản một token. Desktop không gọi `/api/auth/refresh/`; gặp 401 thì quay
  về màn hình đăng nhập.
- Sai mật khẩu 5 lần cho cùng tài khoản thì khoá 5 phút, trả 429. Bộ đếm gắn với tài
  khoản nên đổi cách viết hoa thường không tránh được.
- Kho chỉ điều chỉnh thủ công bằng `new_stock` kèm lý do, mỗi lần ghi một
  `StockMovement`. Bán hàng không đụng tồn kho.
- Ngừng bán món là xoá mềm `is_active=false`, không xoá dòng, để hoá đơn cũ còn
  tham chiếu.
- Nhật ký không bao giờ chứa mật khẩu, token hay hash.

## Kiểm thử

Backend, dùng database `test_cafe_tlu`, 174 test:

```bash
cd server
../.venv/bin/python manage.py test cafe --noinput
```

Desktop, 170 test, dùng fake client nên không cần backend và không ghi database:

```bash
.venv/bin/python -m unittest discover -s desktop -p "test_*.py"
```

Không chạy bộ test backend khi đang phục vụ demo từ cùng database test, vì lệnh này
xoá và tạo lại `test_cafe_tlu`. Kiểm thử thủ công theo
[docs/TEST_CHECKLIST.md](docs/TEST_CHECKLIST.md). G7 và M8.8 đã tích sau khi build và
chạy thử trên Windows; G8 và G9 cũng đã hoàn tất (checklist và báo cáo đã xong, không
yêu cầu ảnh chụp).

## API

Base URL `http://127.0.0.1:8000/api/`. Endpoint bảo vệ dùng header
`Authorization: Token <key>`. Hợp đồng chi tiết ở
[docs/API_CONTRACT.md](docs/API_CONTRACT.md).

| Nhóm | Endpoint |
|---|---|
| Hệ thống | `GET /health/` |
| Xác thực | `POST /auth/login/`, `GET /auth/me/`, `POST /auth/refresh/`, `POST /auth/register/` |
| Tài khoản | `GET, POST /users/`, `GET, PATCH, DELETE /users/{id}/`, `POST /users/{id}/reset-password/` |
| Thực đơn | `GET, POST /categories/`, `GET, PATCH, DELETE /categories/{id}/`, `GET, POST /items/`, `GET, PATCH, DELETE /items/{id}/` |
| Ca | `GET /shifts/`, `GET /shifts/current/`, `POST /shifts/open/`, `POST /shifts/{id}/close/` |
| Đơn | `GET, POST /orders/`, `GET /orders/{id}/` |
| Kho | `GET, POST /ingredients/`, `GET, PATCH, DELETE /ingredients/{id}/`, `POST /ingredients/{id}/adjust/`, `GET /ingredients/{id}/movements/` |
| Báo cáo | `GET /reports/summary/`, `GET /reports/revenue-by-day/`, `GET /reports/top-items/`, `GET /reports/by-category/`, `GET /reports/export/` |
| Nhật ký | `GET /audit-logs/`, `GET /audit-logs/{id}/` |

Báo cáo nhận `date_from`, `date_to` dạng `YYYY-MM-DD` theo ngày Việt Nam; bỏ trống
một đầu là không giới hạn. `top-items` nhận thêm `limit` từ 1 đến 100. Tệp Excel trả
`application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, tên
`cafetlu-report-<from>-<to>.xlsx`.

## Cấu trúc

```text
server/                    Django REST Framework
  config/                  settings, urls, wsgi, asgi
  cafe/                    một app nghiệp vụ
    models.py              User, Category, MenuItem, Shift, Order, OrderItem,
                           Ingredient, StockMovement, AuditLog
    serializers.py         vào/ra API, validate ở biên
    views.py               các viewset và view xác thực
    permissions.py         IsAdmin, IsManagerOrAdmin, IsStaff
    audit.py               helper ghi AuditLog
    reports.py             gom số liệu báo cáo và dựng workbook Excel
    management/commands/   seed_data
    migrations/            0001 đến 0005
    tests/                 test_auth, test_menu, test_seed, test_shifts,
                           test_orders, test_inventory, test_audit, test_reports
  server_entry.py          điểm vào cho CafeTLU-Server.exe, migrate rồi chạy Waitress
desktop/                   Tkinter và ttkbootstrap
  main.py                  cửa sổ chính, đăng nhập, mở ca, tab theo vai trò
  api_client.py            gọi API, giữ token trong RAM, ApiError tiếng Việt
  warm_theme.py            bảng màu ấm dùng chung
  sales_view.py            tab bán hàng và tab lịch sử đơn
  cart.py                  giỏ món thuần Python
  invoice_pdf.py           hoá đơn PDF bằng ReportLab
  menu_view.py             tab thực đơn
  stock_view.py            tab kho
  reports_view.py          tab báo cáo, biểu đồ matplotlib, xuất Excel
  audit_view.py            tab nhật ký
  users_view.py            tab tài khoản
  assets/fonts/            DejaVuSans.ttf
  cafe_tlu.spec            cấu hình PyInstaller cho desktop
  test_*.py                170 unittest
packaging/                 đóng gói Windows
  build_windows.ps1        tạo venv build, chạy PyInstaller, gọi Inno Setup
  cafe_server.spec         PyInstaller cho CafeTLU-Server
  installer.iss            script Inno Setup
  start_cafetlu.cmd        mở backend rồi mở desktop
docs/                      kiến trúc, hợp đồng API, tiến độ, checklist
tai-lieu/                  đề bài và tài liệu tham khảo
backups/                   dữ liệu làm việc, không đóng gói
```

## Đóng gói Windows

Phải build trên Windows 10 hoặc Windows 11 64-bit. Cài sẵn Python 3.12 64-bit,
Inno Setup 6 nếu muốn tạo bộ cài tự động, và MySQL 8 đang chạy với database
`cafe_tlu`. MySQL không đi kèm bộ cài.

```powershell
pwsh packaging\build_windows.ps1
```

Script tạo `.venv-build`, cài `requirements.txt`, chạy PyInstaller cho hai spec rồi
gọi Inno Setup nếu tìm thấy. Kết quả:

- `dist\CafeTLU-Server.exe`: Django và Waitress tại `127.0.0.1:8000`, tự chạy
  migration khi khởi động.
- `dist\CafeTLU.exe`: desktop một tệp, đã gói font DejaVuSans.
- `dist\installer\CafeTLU-Setup.exe`: bộ cài, tạo shortcut `Start CafeTLU`.

Sau khi cài, chép `.env.example` trong thư mục cài thành `.env` rồi điền thông tin
MySQL. Tệp `.env` có thể đặt cạnh `CafeTLU-Server.exe` hoặc trong
`%APPDATA%\CafeTLU\.env`. Shortcut `Start CafeTLU` mở backend thu nhỏ, chờ tối đa
30 giây cho `GET /api/health/` trả về rồi mới mở desktop. Bộ cài chạy shortcut này
sau khi cài xong.

Bản `.exe` và bộ cài đã build và chạy thử thành công trên Windows (G7, M8.8 đạt).
Trên macOS chỉ kiểm được cú pháp spec và build thử bản macOS.

## Tài liệu

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) quy ước triển khai và các quyết định
  đã chốt
- [docs/API_CONTRACT.md](docs/API_CONTRACT.md) hợp đồng từng endpoint, mã trạng thái
- [docs/PROGRESS.md](docs/PROGRESS.md) trạng thái từng mốc và nhật ký
- [docs/TEST_CHECKLIST.md](docs/TEST_CHECKLIST.md) checklist kiểm thử A đến G, M7, M8
- [docs/SLIDE_THUYET_TRINH.md](docs/SLIDE_THUYET_TRINH.md) bộ khung slide và lời thoại thuyết trình 5 đến 7 phút

## Ghi chú vận hành

- Backend chỉ nghe `127.0.0.1`, không mở ra mạng ngoài.
- `DJANGO_DEBUG` mặc định `False`. Bật `True` sẽ trả trang lỗi chi tiết, chỉ dùng khi
  phát triển.
- Khoá đăng nhập dùng cache tiến trình. Chạy nhiều tiến trình Waitress thì mỗi tiến
  trình đếm riêng, nên bộ đếm chỉ chính xác khi một tiến trình.
- Bảng múi giờ MySQL giúp `CONVERT_TZ` và `__date` đúng, nhưng báo cáo không phụ
  thuộc vào nó.
- Các việc đã chủ động hoãn: phân trang danh sách (đơn, nhật ký, tài khoản, ca),
  gọi HTTP bất đồng bộ trên luồng nền thay vì main thread Tkinter, và bỏ dòng
  "Khách đưa / Tiền thừa" ở chi tiết đơn.
