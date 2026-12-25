# Báo cáo bài tập lớn học phần Python 2026

Trường Đại học Thăng Long.  
Đề tài 5. Xây dựng ứng dụng Python Desktop kết nối MySQL quản lý quán cà phê TLU (`CafeTLU 2.1`).  
Giáo viên hướng dẫn. ThS. Nguyễn Hùng Cường.  
Sinh viên thực hiện. *(điền tên và mã sinh viên)*  
Hà Nội, tháng 12 năm 2026.  
Mã nguồn tham chiếu. Commit `3f11d46` trên nhánh `main`.

## Mục lục

- [Chương 1. Tổng quan dự án](#chương-1-tổng-quan-dự-án)
- [Chương 2. Cài đặt dự án](#chương-2-cài-đặt-dự-án)
- [Chương 3. Triển khai dự án](#chương-3-triển-khai-dự-án)
- [Chương 4. Kiểm thử và triển khai Windows](#chương-4-kiểm-thử-và-triển-khai-windows)

## Chương 1. Tổng quan dự án

### 1.1. Đề tài dự án

Xây dựng ứng dụng Python Desktop kết nối với cơ sở dữ liệu MySQL để quản lý hoạt động quán cà phê TLU. Theo đề tài 5, ứng dụng gồm các chức năng CRUD, đăng nhập, tìm kiếm, thống kê báo cáo, phân quyền cơ bản và đóng gói bộ cài. Đề bài khuyến khích gọi dữ liệu qua API.

Các chức năng chính trong bản `CafeTLU 2.1` gồm:

- Đăng nhập, tự đăng ký tài khoản chờ duyệt và phân quyền cho ba vai trò `ADMIN`, `MANAGER`, `STAFF`.
- Quản lý loại món và món, tìm kiếm, lọc theo loại hoặc khoảng giá, ngừng bán và bán lại.
- Mở ca, đóng ca, tính tiền mặt dự kiến và chênh lệch cuối ca.
- Bán hàng tại quầy bằng giỏ món trong RAM, thanh toán tiền mặt đúng giá hoặc chuyển khoản, cấp số hoá đơn và chống bấm đôi.
- Xuất hoá đơn PDF khổ A4 có đủ dấu tiếng Việt.
- Quản lý kho nguyên liệu, điều chỉnh tồn kho thủ công kèm lý do và cảnh báo dưới ngưỡng tối thiểu.
- Báo cáo doanh thu tổng hợp, theo ngày, theo loại món, top món bán chạy, vẽ biểu đồ và xuất file Excel bốn trang.
- Xem nhật ký thao tác (`AuditLog`) chỉ đọc.

Những phần không làm trong bản 2.1 gồm quản lý bàn, khuyến mãi, mã giảm giá, đơn nháp, huỷ đơn, hoàn tiền, công thức món và tự trừ kho khi bán.

### 1.2. Thông tin dự án

- Tên dự án. `CafeTLU 2.1`.
- Ngôn ngữ. Python 3.12.
- Phía Desktop. Tkinter và ttkbootstrap 2.2.8 (theme `cafetlu-warm`), requests 2.34.2, matplotlib 3.11.2, ReportLab 5.2.0.
- Phía Backend. Django 5.2.20, Django REST Framework 3.18.3, Waitress 3.0.2, openpyxl 3.1.5.
- Cơ sở dữ liệu. MySQL 8.4 (`cafe_tlu`), kết nối qua PyMySQL 1.2.4.
- Đóng gói Windows. PyInstaller 6.22.3 và Inno Setup 6.

### 1.3. Kiến trúc và phân quyền

Cả backend lẫn desktop chạy trên cùng một máy. Desktop gọi API qua HTTP tại `http://127.0.0.1:8000` và không kết nối thẳng vào MySQL. Token đăng nhập và giỏ món chỉ giữ trong RAM nên khi đóng app là mất.

```mermaid
flowchart LR
    U["Người dùng\n(STAFF, MANAGER, ADMIN)"] --> D["Desktop App\n(Tkinter, ttkbootstrap)\ngiỏ món và token trong RAM"]
    D -- "HTTP, JSON\nAuthorization: Token" --> S["Backend API\n(Django REST Framework)\n127.0.0.1:8000"]
    S -- "ORM, PyMySQL" --> DB[("MySQL 8.4\ncafe_tlu")]
    D --> PDF["Hoá đơn PDF\n(ReportLab)"]
    S --> XLSX["Báo cáo Excel\n(openpyxl)"]
```

| Chức năng | `ADMIN` | `MANAGER` | `STAFF` |
|---|---|---|---|
| Đăng nhập, xem món đang bán | Có | Có | Có |
| Mở ca, bán hàng tại quầy, xem đơn của mình | Không | Không | Có |
| Quản lý thực đơn và loại món | Có | Có | Không |
| Quản lý kho nguyên liệu | Có | Có | Không |
| Xem báo cáo và xuất Excel | Có | Có | Không |
| Xem nhật ký thao tác (`AuditLog`) | Có | Có | Không |
| Quản lý tài khoản, duyệt đăng ký, xoá user chưa có ca | Có | Không | Không |

Giao diện ẩn tab theo `TAB_LAYOUT` trong `desktop/main.py` (`STAFF` 2 tab, `MANAGER` 4 tab, `ADMIN` 5 tab). Backend tự kiểm tra quyền độc lập với giao diện qua `IsStaff`, `IsManagerOrAdmin` và `IsAdmin` trong `server/cafe/permissions.py`.

## Chương 2. Cài đặt dự án

### 2.1. Tạo môi trường ảo và cài thư viện

Đầu tiên tạo môi trường ảo Python 3.12 ở thư mục gốc dự án rồi cài toàn bộ thư viện cho cả backend và desktop từ file `requirements.txt`.

```bash
python3.12 -m venv .venv
source .venv/bin/activate        # Trên Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Thư mục gốc dự án được chia làm ba phần rõ ràng là `server/` cho backend Django, `desktop/` cho ứng dụng Tkinter và `packaging/` cho các tệp đóng gói Windows.

### 2.2. Cấu hình cơ sở dữ liệu MySQL và tệp `.env`

1. Cài đặt và khởi chạy MySQL 8.4 tại `127.0.0.1:3306`.
2. Tạo hai cơ sở dữ liệu `cafe_tlu` (chạy thật) và `test_cafe_tlu` (chạy test tự động) cùng tài khoản `cafetlu_app`.

```sql
CREATE DATABASE cafe_tlu CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER 'cafetlu_app'@'localhost' IDENTIFIED BY 'mat-khau-rieng';
GRANT ALL PRIVILEGES ON cafe_tlu.* TO 'cafetlu_app'@'localhost';
CREATE DATABASE test_cafe_tlu CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
GRANT ALL PRIVILEGES ON test_cafe_tlu.* TO 'cafetlu_app'@'localhost';
```

3. Chép tệp `.env.example` thành `.env` ở thư mục gốc rồi điền thông tin kết nối. Bốn biến bắt buộc là `DJANGO_SECRET_KEY`, `DB_NAME`, `DB_USER` và `DB_PASSWORD`. Thiếu bất kỳ biến nào thì Django sẽ báo lỗi `ImproperlyConfigured` và dừng ngay.

### 2.3. Chạy backend, nạp dữ liệu và mở desktop

1. Vào thư mục `server/`, chạy migration để tạo bảng trong MySQL, nạp dữ liệu nền bằng `seed_data` (có thể nạp thêm dữ liệu mẫu 14 ngày bằng `seed_demo`) rồi khởi chạy server.

```bash
cd server
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py seed_data
../.venv/bin/python manage.py seed_demo   # tuỳ chọn
../.venv/bin/python manage.py runserver 127.0.0.1:8000
```

2. Kiểm tra API sống bằng lệnh `curl http://127.0.0.1:8000/api/health/`. Kết quả đúng là `{"status":"ok","database":"ok"}`.
3. Mở terminal thứ hai tại thư mục gốc và khởi chạy ứng dụng desktop.

```bash
.venv/bin/python desktop/main.py
```

Ba tài khoản demo dùng chung mật khẩu `CafeTLU@2026` gồm `staff` (`STAFF`), `manager` (`MANAGER`) và `admin` (`ADMIN`).

## Chương 3. Triển khai dự án

### 3.1. Desktop (`desktop/`)

#### 3.1.1. Các thành phần dùng chung

Đầu tiên ta tạo bốn file nền tảng mà mọi tab đều dùng tới:

- `desktop/main.py`. Dựng cửa sổ chính bằng ttkbootstrap với theme nền `bootstrap-light`, sau đó gọi `warm_theme.install(self.style)` để áp dụng bảng màu ấm. Khi chưa đăng nhập, màn hình hiện khung đăng nhập và nút mở hộp thoại đăng ký chờ duyệt. Khi đăng nhập xong, nếu vai trò là `STAFF` và chưa có ca `OPEN`, app hiện màn hình mở ca trước rồi mới vào các tab làm việc. `MANAGER` và `ADMIN` vào thẳng workspace theo đúng `TAB_LAYOUT`. Khi gặp lỗi `401`, app xoá token trong RAM và quay lại màn hình đăng nhập.
- `desktop/api_client.py`. Là lớp duy nhất gọi HTTP tới backend. Mọi request đều gắn header `Authorization: Token <key>` nếu có token. Hàm `_request()` trả JSON hoặc ném `ApiError` tiếng Việt (lỗi mạng trả mã `0`, lỗi non-JSON từ `500` trở lên báo máy chủ gặp lỗi, lỗi non-JSON dưới `500` giữ nguyên mã trạng thái HTTP). Hàm `download()` dùng để tải file Excel.
- `desktop/warm_theme.py`. Khai báo tập trung theme `cafetlu-warm` gồm nền kem `#FBF4EA`, chữ nâu `#3B2A20`, màu nhấn gạch `#A9502F`, tiêu đề bảng `#EAD3BA` và lưới `#DDC9B2`. Hoá đơn PDF và báo cáo Excel cũng lấy cùng bảng màu này.
- `desktop/cart.py`. Giữ giỏ món thuần Python trong bộ nhớ RAM, hỗ trợ thêm món, đổi số lượng, sửa ghi chú, gộp dòng trùng ghi chú và tính tổng tiền tạm thời trước khi thanh toán.

#### 3.1.2. Tab Bán hàng (`desktop/sales_view.py`)

1. Giao diện chia hai cột. Cột trái gồm ô tìm món, bảng thực đơn đang bán và nút `Thêm vào giỏ`. Cột phải gồm bảng giỏ món, bốn nút chỉnh số lượng (`-5`, `-1`, `+1`, `+5`), ô ghi chú, ô chọn phương thức thanh toán (`Tiền mặt` hoặc `Chuyển khoản`), ô mã tham chiếu (chỉ hiện khi chọn chuyển khoản) và nút `Thanh toán`.
2. Khi người dùng chọn món rồi bấm `Thêm vào giỏ` hoặc nhấn đúp chuột, món được thêm vào `Cart` trong RAM chứ chưa gọi API. Nếu sửa ghi chú trùng với dòng khác đã có, code kiểm tra tổng số lượng không vượt quá 999 rồi mới gộp dòng.
3. Khi bấm `Thanh toán`, hàm `checkout()` khoá nút và gọi `self.update_idletasks()` để giao diện kịp cập nhật trạng thái chờ, sau đó sinh `request_id` theo nội dung giỏ và gửi `POST /api/orders/`. Nếu mất kết nối (`status = 0`) hoặc gặp `409`, app giữ nguyên `request_id` để bấm lại không tạo hai đơn trùng. Nếu người dùng sửa giỏ món sau khi lỗi, app sinh mã `request_id` mới. Thanh toán xong, giỏ được làm trống và tab Lịch sử đơn tự tải lại.

#### 3.1.3. Tab Lịch sử đơn và xuất hoá đơn PDF (`desktop/sales_view.py`, `desktop/invoice_pdf.py`)

1. Khi mở tab hoặc bấm làm mới, app gọi `GET /api/orders/` để đổ danh sách đơn (sắp theo `id` tăng dần).
2. Khi chọn một dòng đơn, app gọi `GET /api/orders/{id}/` để hiển thị chi tiết từng dòng món ở bảng bên dưới (tên món, đơn giá lúc bán, số lượng, thành tiền, ghi chú).
3. Khi bấm `Xuất PDF`, app mở hộp thoại chọn nơi lưu rồi gọi hàm `render_invoice_pdf()` trong `desktop/invoice_pdf.py`. File PDF khổ A4 dùng ReportLab và font `DejaVuSans.ttf` đóng gói sẵn (ưu tiên đường dẫn `sys._MEIPASS` khi chạy bản đóng gói) để hiển thị đủ dấu tiếng Việt.

#### 3.1.4. Tab Thực đơn (`desktop/menu_view.py`)

1. Giao diện gồm hai bảng cho loại món và món, đi kèm ô tìm kiếm, lọc theo loại, lọc theo khoảng giá, lọc trạng thái bán và form thêm hoặc sửa.
2. Khi bấm thêm, sửa hoặc ngừng bán, app kiểm tra định dạng giá bằng `_parse_price()` (từ chối kiểu trộn dấu như `1,000.000`) rồi gọi API `POST`, `PATCH` hoặc `DELETE` tương ứng. Khi tải lại danh sách, app giữ nguyên bộ lọc đang chọn trên form.

#### 3.1.5. Tab Kho (`desktop/stock_view.py`)

1. Giao diện gồm bảng nguyên liệu (đánh dấu cảnh báo khi `low_stock` là đúng), form thêm hoặc sửa nguyên liệu, khung điều chỉnh tồn kho với ô lý do chọn sẵn và bảng lịch sử `StockMovement` bên dưới.
2. Khi chọn một nguyên liệu, app gọi `GET /api/ingredients/{id}/movements/` để hiện lịch sử thay đổi tồn. Khi bấm cập nhật tồn mới, app gửi `POST /api/ingredients/{id}/adjust/` kèm `new_stock` và lý do. Bán hàng không làm trừ tồn kho.

#### 3.1.6. Tab Báo cáo (`desktop/reports_view.py`)

1. Giao diện gồm bộ lọc `date_from` và `date_to` (dạng `YYYY-MM-DD`), 5 thẻ số liệu tổng quan, biểu đồ cột doanh thu theo ngày nhúng matplotlib, ba bảng chi tiết (theo ngày, top món, theo loại) và nút `Xuất Excel`.
2. Khi bấm xem báo cáo, app kiểm tra hợp lệ hai ô ngày rồi gọi 4 endpoint báo cáo để cập nhật bảng và vẽ lại biểu đồ. Biểu đồ gắn sự kiện `<Destroy>` để huỷ callback `idle_draw` của matplotlib khi đóng cửa sổ.
3. Khi bấm `Xuất Excel`, app kiểm tra ngày bằng `_validate_dates()` trước khi mở hộp thoại chọn nơi lưu, sau đó tải file `.xlsx` qua `client.download("reports/export/", params)`.

#### 3.1.7. Tab Nhật ký (`desktop/audit_view.py`)

Tab chỉ đọc, gọi `GET /api/audit-logs/` để liệt kê các hành động trọng yếu (`LOGIN`, `REGISTER`, `USER_APPROVE`, `USER_LOCK`, `USER_ROLE`, `PASSWORD_RESET`, `USER_DELETE`, `SHIFT_OPEN`, `SHIFT_CLOSE`, `ORDER_CREATE`) theo thứ tự `id` tăng dần. Không có cột mật khẩu hay token.

#### 3.1.8. Tab Tài khoản (`desktop/users_view.py`)

Chỉ hiển thị với `ADMIN`. Giao diện có bộ lọc vai trò/trạng thái, bảng danh sách tài khoản, form tạo hoặc sửa (cho phép đổi `username`), nút duyệt, đặt lại mật khẩu, khoá và xoá. Trước khi gửi request khoá hoặc xoá, app luôn bật hộp thoại `messagebox.askyesno` kèm tên tài khoản để tránh bấm nhầm.

### 3.2. Backend (`server/`)

#### 3.2.1. Kết nối database và điều hướng tới API

1. Các thư viện chính được sử dụng ở phía server:
   - `Django 5.2` là framework web chính, cung cấp ORM để ánh xạ bảng MySQL, hệ thống migration và xác thực tài khoản.
   - `Django REST Framework 3.18` dùng để xây dựng các API trả về JSON, serializer kiểm tra dữ liệu đầu vào và `TokenAuthentication` xác thực qua header `Authorization`.
   - `PyMySQL` đóng vai trò driver kết nối giữa Django và MySQL 8.4.
   - `openpyxl` tạo file báo cáo Excel `.xlsx` bốn trang từ cùng hàm gom số liệu với API.
   - `Waitress` chạy ứng dụng WSGI khi đóng gói thành `CafeTLU-Server.exe` trên Windows.
2. Tệp `server/config/settings.py` nạp biến môi trường từ `.env` (khi chạy bản đóng gói sẽ tìm theo thứ tự `CAFETLU_ENV_FILE`, cạnh tệp exe và `%APPDATA%\CafeTLU\.env`). Ngôn ngữ đặt là `vi` và múi giờ đặt là `Asia/Ho_Chi_Minh`. Riêng khi chạy `manage.py test`, cấu hình tự chuyển sang `MD5PasswordHasher` để tăng tốc kiểm thử mà không ảnh hưởng môi trường chạy thật.
3. Điều hướng URL đi từ `server/config/urls.py` chuyển mọi đường dẫn bắt đầu bằng `/api/` sang `server/cafe/urls.py`. Tại đây, `DefaultRouter` đăng ký 8 viewset (`users`, `categories`, `items`, `shifts`, `orders`, `ingredients`, `audit-logs`, `reports`), kèm 5 đường dẫn rời là `health/`, `auth/login/`, `auth/me/`, `auth/refresh/`, `auth/register/`.

#### 3.2.2. Thiết lập cấu trúc bảng trong database (`server/cafe/models.py`)

Toàn bộ cấu trúc bảng nằm trong `server/cafe/models.py` và được tạo qua 5 file migration từ `0001` đến `0005`.

- Bảng `User` kế thừa `AbstractUser` gồm các trường chính:
  - `role`: vai trò (`ADMIN`, `MANAGER`, `STAFF`), mặc định `STAFF`.
  - `full_name`: họ tên người dùng.
  - `phone`: số điện thoại.
  - Các trường có sẵn như `username`, `password`, `is_active`.
- Bảng `Category` gồm:
  - `name`: tên loại món, duy nhất.
  - `description`: mô tả ngắn.
- Bảng `MenuItem` gồm:
  - `category`: khoá ngoại trỏ tới `Category` (`PROTECT` để không xoá được loại còn món).
  - `name`: tên món, duy nhất.
  - `price`: giá bán, kiểu `Decimal(10,2)`.
  - `unit`: đơn vị tính (`ly`, `cái`, `phần`).
  - `description`: mô tả món.
  - `is_active`: trạng thái đang bán hay ngừng bán.
- Bảng `Shift` gồm:
  - `user`: khoá ngoại tới `User`.
  - `status`: `OPEN` hoặc `CLOSED`.
  - `opened_at`, `closed_at`: thời điểm mở và đóng ca.
  - `opening_cash`, `closing_cash`: tiền đầu ca và tiền đếm cuối ca, kiểu `Decimal(10,2)`.
  - `expected_cash`, `cash_difference`: tiền mặt dự kiến và chênh lệch, kiểu `Decimal(14,2)`.
  - `note`: ghi chú ca làm việc.
  - `open_user`: cột sinh (`GeneratedField`) kèm unique index ở migration `0004` để database chặn một người mở hai ca `OPEN` cùng lúc.
- Bảng `Order` gồm:
  - `shift`: khoá ngoại tới `Shift` (`PROTECT`).
  - `invoice_number`: số hoá đơn duy nhất dạng `INV-YYYYMMDD-000001`.
  - `payment_method`: `CASH` hoặc `BANK_TRANSFER`.
  - `received_amount`, `change_amount`: tiền nhận và tiền thừa, kiểu `Decimal(10,2)`.
  - `payment_reference`: mã tham chiếu ngân hàng khi chuyển khoản.
  - `total_amount`: tổng tiền đơn hàng, kiểu `Decimal(10,2)`.
  - `paid_at`: thời điểm thanh toán.
  - `request_id`: khoá idempotency tuỳ chọn chống bấm đôi (migration `0005`).
- Bảng `OrderItem` gồm:
  - `order`: khoá ngoại tới `Order` (`CASCADE`).
  - `menu_item`: khoá ngoại tới `MenuItem` (`PROTECT`).
  - `item_name`, `unit_price`: bản chụp tên và giá món tại thời điểm bán.
  - `quantity`: số lượng, có ràng buộc lớn hơn 0.
  - `note`: ghi chú riêng của dòng món.
- Bảng `Ingredient` gồm:
  - `name`: tên nguyên liệu, duy nhất.
  - `unit`: đơn vị tính (`g`, `ml`, `quả`).
  - `current_stock`, `min_stock`: tồn hiện tại và ngưỡng tối thiểu, kiểu `Decimal(12,3)`, chặn số âm bằng ràng buộc `CheckConstraint`.
  - `is_active`: trạng thái đang dùng hay ngừng dùng.
- Bảng `StockMovement` gồm:
  - `ingredient`: khoá ngoại tới `Ingredient`.
  - `delta`: lượng thay đổi tồn kho (dương là tăng, âm là giảm).
  - `reason`: lý do điều chỉnh.
  - `created_by`: người thực hiện.
  - `created_at`: thời điểm điều chỉnh.
- Bảng `AuditLog` gồm:
  - `actor`: người thực hiện (có thể rỗng).
  - `action`: mã hành động (`LOGIN`, `ORDER_CREATE`, `SHIFT_OPEN`, ...).
  - `object_type`, `object_id`: loại và mã bản ghi liên quan.
  - `description`: mô tả ngắn, không bao giờ chứa mật khẩu, token hay hash.
  - `created_at`: thời điểm ghi nhận.

#### 3.2.3. Thiết lập routers và API (`server/cafe/views.py`)

**a. Xác thực (`LoginView`, `MeView`, `RefreshView`, `RegisterView`)**
- `POST /api/auth/register/` tạo tài khoản mới với `role=STAFF` và `is_active=false`, kiểm tra mật khẩu qua `validate_password` của Django rồi ghi `AuditLog` (`REGISTER`).
- `POST /api/auth/login/` tra tài khoản bằng `username__iexact`, chặn nếu sai mật khẩu 5 lần trong 5 phút (trả `429`), từ chối tài khoản chưa duyệt hoặc bị khoá (`403`), đúng thì trả token (mỗi tài khoản một token) và ghi `AuditLog` (`LOGIN`).
- `GET /api/auth/me/` trả hồ sơ người dùng đang đăng nhập.
- `POST /api/auth/refresh/` đổi sang token mới làm token cũ trả `401`.

**b. Quản lý tài khoản (`UserViewSet`, chỉ `ADMIN`)**
- `CREATE` (`POST /api/users/`): tạo tài khoản trực tiếp, kiểm tra mật khẩu bằng `validate_password`.
- `READ` (`GET /api/users/` và `/{id}/`): trả danh sách tài khoản sắp theo `id` tăng dần.
- `UPDATE` (`PATCH /api/users/{id}/`): bọc trong `transaction.atomic()` và khoá các dòng `ADMIN` đang hoạt động bằng `select_for_update()` để hai request đồng thời không hạ hoặc khoá mất admin cuối cùng. Hỗ trợ duyệt tài khoản, khoá, đổi vai trò và đổi `username`.
- `DELETE` (`DELETE /api/users/{id}/`): chỉ xoá được tài khoản không phải `ADMIN` và chưa từng có ca làm việc, ngược lại trả `409`.
- Action `POST /api/users/{id}/reset-password/` đặt mật khẩu mới và vô hiệu token cũ.

**c. Thực đơn (`CategoryViewSet`, `MenuItemViewSet`)**
- `CREATE` (`POST`): cần quyền `MANAGER` hoặc `ADMIN`. Nếu trùng tên món hoặc nguyên liệu đang ngừng bán, serializer trả lỗi kèm hướng dẫn chọn món đó và bấm bán lại.
- `READ` (`GET`): mọi tài khoản đã đăng nhập đều xem được. `STAFF` chỉ thấy món `is_active=true`. Mặc định sắp theo `id` tăng dần. `/api/items/` hỗ trợ lọc `q`, `category`, `price_min`, `price_max`, `is_active` và tham số `ordering` (`id`, `name`, `-name`, `price`, `-price`). Tham số sai trả `400`.
- `UPDATE` (`PATCH`): cần `MANAGER` hoặc `ADMIN`. Chặn `PUT` (`405`).
- `DELETE` (`DELETE`): xoá loại còn món trả `400`. Xoá món chỉ đặt `is_active=false` (xoá mềm) và trả `204`.

**d. Ca làm việc (`ShiftViewSet`)**
- `POST /api/shifts/open/`: chỉ `STAFF` được gọi (`MANAGER` và `ADMIN` nhận `403`). Khoá dòng user trong transaction, kiểm tra chưa có ca `OPEN` (nếu đã có trả `409`), tạo ca mới và ghi `AuditLog` (`SHIFT_OPEN`).
- `GET /api/shifts/current/`: trả `{"shift": ...}` hoặc `{"shift": null}`.
- `POST /api/shifts/{id}/close/`: chỉ chủ ca hoặc `ADMIN` được đóng (`403` với người khác). Cộng tiền đầu ca với tổng đơn `CASH` của ca (bỏ qua chuyển khoản) để tính `expected_cash` và `cash_difference`, đổi trạng thái `CLOSED` và ghi `AuditLog` (`SHIFT_CLOSE`).
- `GET /api/shifts/` và `/{id}/`: chỉ `MANAGER` và `ADMIN` xem được, sắp ca mở gần đây nhất lên trên (`-opened_at`, `-id`).

**e. Đơn hàng (`OrderViewSet`)**
- `CREATE` (`POST /api/orders/`): chỉ `STAFF` được gọi (`MANAGER` và `ADMIN` nhận `403`). Mở `transaction.atomic()`, khoá dòng ca `OPEN` của nhân viên (không có ca trả `409`). Nếu `request_id` đã tồn tại, hàm `order_matches_request()` so khớp danh sách món, số lượng, ghi chú, phương thức thanh toán, tổng tiền, tiền nhận, tiền thừa và tham chiếu. Trùng toàn bộ thì trả `200` kèm đơn cũ, lệch bất kỳ trường nào thì trả `409`. Với đơn mới, server tự lấy giá từ `MenuItem` (với `CASH` đặt `received_amount = total_amount` và `change_amount = 0`), cấp số hoá đơn `INV-YYYYMMDD-000001` (thử lại tối đa 10 lần nếu đụng độ), lưu `Order`, `OrderItem` và ghi `AuditLog` (`ORDER_CREATE`) trong cùng transaction rồi trả `201`.
- `READ` (`GET /api/orders/` và `/{id}/`): sắp theo `id` tăng dần. `STAFF` chỉ xem được đơn của mình, xem đơn người khác trả `404`. `MANAGER` và `ADMIN` xem được toàn bộ.
- `UPDATE` và `DELETE`: bị chặn hoàn toàn (`405`).

**f. Kho (`IngredientViewSet`, chỉ `MANAGER` hoặc `ADMIN`)**
- `CREATE`, `READ`, `UPDATE` (`PATCH`), `DELETE` (xoá mềm đặt `is_active=false`). Danh sách sắp theo `id` tăng dần và chặn `PUT` (`405`).
- `POST /api/ingredients/{id}/adjust/`: nhận `new_stock` không âm và `reason` bắt buộc, khoá dòng nguyên liệu trong transaction, cập nhật tồn mới và ghi một bản ghi `StockMovement` với `delta = new_stock - tồn cũ`.
- `GET /api/ingredients/{id}/movements/`: trả lịch sử điều chỉnh của nguyên liệu theo `id` tăng dần.

**g. Báo cáo (`ReportViewSet`, chỉ `MANAGER` hoặc `ADMIN`)**
- Bốn API JSON gồm `/summary/`, `/revenue-by-day/`, `/top-items/` (nhận `limit` từ `1` đến `100`) và `/by-category/`. Tất cả lọc theo `date_from` và `date_to` theo ngày Việt Nam rồi đổi sang khoảng UTC (chặn `date_to = 9999-12-31` trả `400`). Số liệu gom bằng Python trên queryset prefetch nên không phụ thuộc bảng múi giờ MySQL.
- `GET /api/reports/export/` dùng cùng hàm gom số liệu trên để dựng file Excel `.xlsx` bốn trang bằng `openpyxl` (`Tổng hợp`, `Doanh thu theo ngày`, `Top món`, `Theo loại`), ép các chuỗi tên món và tên loại sang kiểu `s` để tránh công thức.

**h. Nhật ký (`AuditLogViewSet`, chỉ `MANAGER` hoặc `ADMIN`)**
- Chỉ hỗ trợ `GET /api/audit-logs/` và `/{id}/`, sắp theo `id` tăng dần. Không cho tạo, sửa hay xoá qua API.

## Chương 4. Kiểm thử và triển khai Windows

### 4.1. Kiểm thử tự động

Chạy thực tế trên commit `3f11d46`:

| Bộ test | Lệnh chạy | Số test | Thời gian | Kết quả |
|---|---|---:|---:|---|
| Backend (dùng DB `test_cafe_tlu`) | `cd server && ../.venv/bin/python manage.py test cafe --noinput` | 174 | ~4.9 giây | Đạt (`OK`) |
| Desktop (fake client, không chạm DB) | `.venv/bin/python -m unittest discover -s desktop -p "test_*.py"` | 165 | ~14.4 giây | Đạt (`OK`) |

Trước khi tối ưu, bộ test backend chạy mất khoảng 122 giây vì mỗi lần tạo user trong test đều chạy băm PBKDF2. Sau khi cấu hình `MD5PasswordHasher` riêng cho lệnh `test` trong `server/config/settings.py`, thời gian giảm xuống còn khoảng 4.9 giây. Chế độ chạy thật vẫn giữ bộ băm mặc định của Django.

Bộ test `server/cafe/tests/test_ordering.py` kiểm tra toàn bộ quy tắc sắp xếp của 8 endpoint danh sách bằng dữ liệu cố tình đặt ngược bảng chữ cái. Các test biên khác bao gồm replay `request_id` khi đổi giá món, `date_to = 9999-12-31`, `limit = 1.5`, chặn ngày sai trước hộp thoại xuất Excel, từ chối chuỗi giá trộn dấu phân cách, lỗi non-JSON `500` và `401` của `ApiClient`.

### 4.2. Dữ liệu demo (`seed_demo`)

Lệnh `manage.py seed_demo` tạo dữ liệu cho 14 ngày gần nhất (`2026-12-10` đến `2026-12-23`) để thử nghiệm báo cáo và giao diện. Chạy lại lần hai sẽ bỏ qua không nhân đôi dữ liệu. Cờ `--reset` chỉ xoá dữ liệu demo để sinh lại.

- 10 tài khoản gồm `admin`, `manager`, `staff`, bốn nhân viên đang làm (`linh`, `huy`, `trang`, `minh`), hai tài khoản chờ duyệt (`anh.nv`, `nam.nv`) và một tài khoản đã khoá (`cuong.nv`).
- 5 loại và 23 món với giá từ 25.000đ đến 65.000đ, có 3 món ngừng bán (`is_active=false`).
- 18 nguyên liệu và 13 lượt `StockMovement`, trong đó 3 nguyên liệu dưới ngưỡng cảnh báo là `Bột cacao`, `Bột matcha` và `Trân châu đen`.
- 28 ca đã đóng, 402 đơn demo và 493 dòng `AuditLog`. Tính thêm 1 đơn thử ngày `2026-12-24` trên database dev thì tổng là 403 đơn với doanh thu 45.564.000đ (`CASH` 27.305.000đ, `BANK_TRANSFER` 18.259.000đ).

### 4.3. Đóng gói và cài đặt trên Windows

Trên Windows 10 hoặc 11, chạy lệnh sau để build hai tệp thực thi và bộ cài:

```powershell
pwsh packaging\build_windows.ps1
```

Các thành phần tạo ra gồm:

- `dist\CafeTLU-Server.exe`: chạy Django bằng Waitress ở `127.0.0.1:8000` và tự chạy migration khi mở (`server/server_entry.py` có bọc `try/except` báo lỗi tiếng Việt nếu thiếu `.env` hoặc MySQL chưa bật).
- `dist\CafeTLU.exe`: app desktop một tệp, đã gói sẵn font `DejaVuSans.ttf`.
- `dist\installer\CafeTLU-Setup.exe`: bộ cài Inno Setup 6 tạo từ `packaging/installer.iss`.

Mục `[Run]`, Start Menu và biểu tượng Desktop đều gọi `start_cafetlu.cmd`. Script này tìm `.env` ở `CAFETLU_ENV_FILE`, cạnh tệp exe và `%APPDATA%\CafeTLU\.env`. Sau đó script mở backend thu nhỏ, chờ tối đa 30 giây cho `/api/health/` trả OK rồi mới bật desktop. Nếu quá 30 giây không kết nối được, script báo lỗi và thoát với mã `1`.

Hai spec PyInstaller đã build thử thành công trên macOS. Trên Windows, `build_windows.ps1` đã chạy thành công, tạo được `.exe` và bộ cài; bản cài đặt đã được chạy thử với backend và desktop cùng hoạt động (`G7`, `M8.8` đạt). Checklist và báo cáo đã hoàn thiện (`G8`, `G9` đạt; không yêu cầu ảnh chụp minh chứng).
