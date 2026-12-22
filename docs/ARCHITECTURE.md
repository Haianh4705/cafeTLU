# Kiến trúc CafeTLU 2.0

Cập nhật: 22/12/2026. Nền tảng đích: Windows 10/11 64-bit, một máy.

## 1. Mục tiêu và ràng buộc

CafeTLU 2.0 là ứng dụng Python Desktop quản lý quán cà phê TLU. Ứng dụng hướng tới
mức 8 theo rubric: vượt yêu cầu cơ bản, có chức năng mở rộng, giao diện đẹp và báo
cáo tốt.

Ràng buộc đã chốt:

- Chạy trên một máy Windows 10/11 64-bit.
- Công nghệ: Tkinter → Django REST Framework → MySQL.
- MySQL 8 cài trên cùng máy.
- Một người tự viết mã, thời gian 2-3 ngày.
- Kiểm thử thủ công và một vài smoke test API.
- Giao diện Tkinter/ttk, một cửa sổ với `ttk.Notebook`.
- Bộ cài `.exe` gồm desktop và backend; MySQL cài riêng.

Thay đổi so với bản trước:

- Bỏ hoàn toàn bàn, sơ đồ bàn, đơn theo bàn và API bàn.
- Bán tại quầy; giỏ món chỉ nằm trong bộ nhớ desktop.
- Chỉ tạo Order khi bấm thanh toán. Không có đơn OPEN.
- Bỏ huỷ đơn và hoàn tiền.
- Kho chỉ quản lý tồn, không có định lượng và không tự trừ kho.

## 2. Sơ đồ hệ thống

```text
+------------------------------- Máy Windows duy nhất -------------------------------+
|                                                                                   |
|  +-----------------------+       HTTP/JSON + Token       +-----------------------+  |
|  | CafeTLU.exe           | ---------------------------->  | CafeTLU-Server.exe   |  |
|  | Tkinter/ttk           | <----------------------------  | Django + DRF + Waitress| |
|  | giỏ món trong RAM     |         JSON response          | quyền + nghiệp vụ     |  |
|  +-----------------------+                                +-----------+-----------+  |
|                                                                       | Django ORM  |
|                                                                       v             |
|                                                         +-----------------------+   |
|                                                         | MySQL 8 localhost     |   |
|                                                         | database cafetlu      |   |
|                                                         +-----------------------+   |
|                                                                                   |
+-----------------------------------------------------------------------------------+
```

Nguyên tắc:

- Desktop không kết nối MySQL.
- Server quyết định giá, giảm giá, tổng tiền và số hoá đơn.
- Giỏ món không được gửi lên server trước khi thanh toán.
- Backend và desktop là hai tiến trình. Installer tạo shortcut khởi động cả hai.
- API chỉ nghe tại `127.0.0.1:8000`, không mở ra LAN.
- Token chỉ nằm trong bộ nhớ desktop.

## 3. Phạm vi

### 3.1. Lõi

1. Ba vai trò ADMIN, QUẢN LÝ, NHÂN VIÊN; đăng nhập, khoá tài khoản, đặt lại mật khẩu.
2. Thực đơn: loại món, món, giá, tìm kiếm, lọc, bật và ngừng bán.
3. Bán tại quầy: chọn món trong giỏ, thanh toán tạo đơn đã hoàn tất.
4. Ca làm việc: mở ca, đóng ca, chốt tiền mặt và chênh lệch.
5. Thanh toán tiền mặt hoặc chuyển khoản thủ công; hoá đơn hiển thị trên màn hình.
6. Khuyến mãi bằng mã giảm giá và giảm giá trực tiếp.
7. Kho nguyên liệu: tồn, ngưỡng, điều chỉnh tồn và lịch sử thay đổi.
8. Báo cáo doanh thu, số hoá đơn, món bán chạy, biểu đồ và xuất Excel.
9. Ứng dụng desktop và bộ cài Windows.

### 3.2. Phần mở rộng đã chốt

- Tự đăng ký nhân viên; tài khoản chờ ADMIN duyệt.
- AuditLog ghi thao tác trọng yếu; ADMIN và QUẢN LÝ xem.
- Hoá đơn PDF tạo tại desktop bằng ReportLab.

### 3.3. Không làm

Bàn, đặt bàn, đơn theo bàn, đơn nháp, huỷ đơn, hoàn tiền, định lượng món, tự trừ kho,
ảnh món, sao lưu và phục hồi, cổng thanh toán online, khách hàng và tích điểm,
nhiều chi nhánh, web app, đồng bộ nhiều máy.

## 4. Công nghệ

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ | Python 3.12 64-bit |
| Backend | Django 6.1.4, Django REST Framework 3.18.3 |
| Ứng dụng máy chủ | Waitress |
| Đóng gói backend | PyInstaller |
| Cơ sở dữ liệu | MySQL 8.4, PyMySQL |
| Giao diện | Tkinter/ttk, `ttk.Notebook`, style tự định nghĩa |
| Gọi API | requests, timeout 10 giây |
| Báo cáo | matplotlib, openpyxl |
| Hoá đơn PDF | ReportLab, DejaVuSans |
| Bộ cài | Inno Setup |
| Đóng gói desktop | PyInstaller |

Windows cần thêm gói `tzdata` để Django xử lý múi giờ `Asia/Ho_Chi_Minh`. Không dùng
`runserver` trong bản cài; server đóng gói chạy bằng Waitress.

## 5. Cấu trúc mã nguồn

```text
BTLPython/
├── backend/
│   ├── manage.py
│   ├── server_main.py        # migrate rồi chạy Waitress khi đóng gói
│   ├── config/               # settings, urls
│   ├── accounts/             # User, token, đăng ký, duyệt, quyền
│   ├── cafe/                 # thực đơn, ca, khuyến mãi, đơn, báo cáo
│   ├── inventory/            # nguyên liệu, tồn kho
│   └── audit/                # nhật ký thao tác
├── desktop/
│   ├── app.py
│   ├── api.py
│   ├── config.py
│   ├── screens/
│   └── services/             # PDF, định dạng
├── installer/
│   ├── cafetlu.iss
│   └── start_cafetlu.bat
├── docs/
├── tai-lieu/
├── requirements.txt
└── .env.example
```

Ba app đầu là miền lõi. `audit` là app mở rộng nhỏ. Không tách app báo cáo vì chỉ
đọc dữ liệu từ `cafe`.

## 6. Xác thực và phân quyền

Dùng `rest_framework.authtoken`:

- `POST /api/auth/login/` trả token và hồ sơ người dùng.
- Desktop gửi `Authorization: Token <key>`.
- `POST /api/auth/logout/` xoá token hiện tại.
- `GET /api/auth/me/` trả hồ sơ hiện tại.
- ADMIN khoá tài khoản, duyệt hoặc đặt lại mật khẩu thì xoá token liên quan.

Quyền:

| Chức năng | ADMIN | QUẢN LÝ | NHÂN VIÊN |
|---|---|---|---|
| Đăng nhập, xem món đang bán | Có | Có | Có |
| Mở ca của mình, bán hàng, thanh toán | Có | Có | Có |
| Xem lịch sử đơn của mình | Có | Có | Có |
| Xem toàn bộ lịch sử đơn | Có | Có | Không |
| Quản lý thực đơn, loại món | Có | Có | Không |
| Quản lý khuyến mãi và giảm giá trực tiếp | Có | Có | Không |
| Quản lý kho | Có | Có | Không |
| Báo cáo, Excel | Có | Có | Không |
| Nhật ký thao tác | Có | Có | Không |
| Quản lý tài khoản và duyệt đăng ký | Có | Không | Không |

Tài khoản tự đăng ký có `is_active=false`. Đăng nhập khi chưa duyệt hoặc bị khoá trả
403. Không cho khoá hoặc hạ vai trò ADMIN đang hoạt động cuối cùng.

## 7. Mô hình dữ liệu

Tiền VND dùng `PositiveBigIntegerField`. Tồn kho dùng
`DecimalField(max_digits=12, decimal_places=3)`.

### 7.1. accounts.User

Kế thừa `AbstractUser`:

- `role`: `ADMIN`, `MANAGER`, `STAFF`; mặc định `STAFF`.
- `full_name`: họ tên hiển thị.
- `phone`: số điện thoại.
- `is_active`: kế thừa từ Django; dùng để chờ duyệt hoặc khoá.

`AUTH_USER_MODEL = "accounts.User"` phải đặt trước lần migrate đầu tiên.

### 7.2. Thực đơn

| Model | Trường chính | Ràng buộc |
|---|---|---|
| Category | `name`, `description`, `is_active` | `name` duy nhất; không xoá loại còn món. |
| MenuItem | `category`, `name`, `price`, `description`, `is_active` | `name` duy nhất; `price >= 0`; xoá là ngừng bán. |

### 7.3. Ca, khuyến mãi và đơn

| Model | Trường chính | Ràng buộc |
|---|---|---|
| Shift | `user`, `status`, `opened_at`, `closed_at`, `opening_cash`, `closing_cash`, `expected_cash`, `cash_difference`, `note` | `status` là `OPEN` hoặc `CLOSED`; mỗi người dùng tối đa một ca OPEN. |
| PromotionCode | `code`, `description`, `discount_type`, `value`, `min_order_amount`, `valid_from`, `valid_to`, `max_uses`, `used_count`, `is_active` | `code` duy nhất, viết hoa; `valid_from..valid_to` tính cả hai đầu. |
| Order | `shift`, `invoice_number`, `payment_method`, `received_amount`, `change_amount`, `payment_reference`, `subtotal`, `discount_kind`, `discount_amount`, `promotion`, `manual_discount_reason`, `total_amount`, `paid_at` | Mỗi dòng là một đơn đã thanh toán; `invoice_number` duy nhất; không có trạng thái OPEN. |
| OrderItem | `order`, `menu_item`, `item_name`, `unit_price`, `quantity`, `note` | `quantity > 0`; `item_name` và `unit_price` là snapshot; `line_total = unit_price * quantity`. |

Không còn `DiningTable`, `table`, `service_type` hoặc trạng thái đơn `OPEN`,
`CANCELLED`, `REFUNDED`.

### 7.4. Kho

| Model | Trường chính | Ràng buộc |
|---|---|---|
| Ingredient | `name`, `unit`, `current_stock`, `min_stock`, `is_active` | `name` duy nhất; tồn không âm. |
| StockMovement | `ingredient`, `delta`, `reason`, `created_by`, `created_at` | Mỗi lần điều chỉnh tồn tạo một dòng. Không có quan hệ với Order. |

Không có `RecipeItem` và không có cơ chế tự trừ kho.

### 7.5. AuditLog

- `actor`: người thao tác, có thể null nếu là đăng ký công khai.
- `action`: mã hành động như `LOGIN`, `REGISTER`, `APPROVE_USER`, `CHECKOUT`,
  `OPEN_SHIFT`, `CLOSE_SHIFT`, `ADJUST_STOCK`.
- `object_type`, `object_id`: đối tượng liên quan.
- `description`: mô tả ngắn.
- `created_at`: thời điểm.

Không lưu mật khẩu, token hoặc nội dung nhạy cảm.

## 8. Nghiệp vụ

### 8.1. Đăng ký và duyệt

`POST /api/auth/register/` tạo User `is_active=false`, vai trò `STAFF`. ADMIN xem danh
sách chờ duyệt bằng bộ lọc `is_active=false`, sửa `is_active=true` để duyệt. Có thể
đổi vai trò trước khi duyệt.

### 8.2. Mở ca

- Một người dùng chỉ có tối đa một ca OPEN.
- Mở ca với `opening_cash` không âm.
- Mọi lần thanh toán phải thuộc một ca OPEN của người dùng hiện tại.
- Chủ ca đóng ca; ADMIN được đóng thay.
- Đóng ca nhập `closing_cash`; server lưu snapshot tiền mặt dự kiến và chênh lệch.

### 8.3. Tạo đơn tại quầy

1. Desktop giữ giỏ món trong bộ nhớ.
2. Khi bấm thanh toán, desktop gửi `POST /api/orders/` gồm danh sách items, phương
   thức thanh toán, tiền nhận và thông tin giảm giá.
3. Server kiểm tra ca OPEN, món đang bán và quantity dương.
4. Server lấy giá hiện tại từ `MenuItem`, tính `subtotal` và dùng snapshot đó cho
   `OrderItem`. Client không gửi giá hoặc tổng tiền.
5. Server áp mã hoặc giảm giá trực tiếp, tính `total_amount`.
6. Server tạo Order và OrderItem, sinh `invoice_number`, ghi AuditLog trong cùng
   transaction.
7. Desktop xoá giỏ và hiển thị hoá đơn.

Nút thanh toán bị khoá ngay sau khi bấm để tránh gửi hai lần. API không có endpoint
tạo đơn nháp, thêm dòng sau khi tạo, huỷ đơn hoặc hoàn tiền.

### 8.4. Thanh toán

```text
subtotal     = tổng (unit_price * quantity)
discount     = 0 hoặc giảm từ mã hoặc giảm giá trực tiếp
total_amount = subtotal - discount
```

- `CASH`: cần `received_amount >= total_amount`;
  `change_amount = received_amount - total_amount`.
- `BANK_TRANSFER`: không cần `received_amount`; có thể lưu `payment_reference`.
- `promotion_code` và `manual_discount_amount` không được cùng có.
- Giảm giá trực tiếp chỉ ADMIN hoặc QUẢN LÝ, cần lý do và không vượt subtotal.
- Mã hợp lệ khi đang bật, trong thời hạn, `used_count < max_uses`,
  `subtotal >= min_order_amount`.
- Thanh toán thành công tăng `used_count` thêm 1.
- Không có hoàn tiền nên `used_count` không giảm.

### 8.5. Đóng ca

```text
expected_cash = opening_cash + tổng total_amount của đơn CASH trong ca
cash_difference = closing_cash - expected_cash
```

Mọi Order đều đã thanh toán, nên không cần kiểm tra đơn OPEN khi đóng ca. Doanh thu
báo cáo là tổng `total_amount` của mọi Order trong khoảng ngày.

### 8.6. Kho

- QUẢN LÝ/ADMIN tạo, sửa, ngừng dùng nguyên liệu.
- Tồn chỉ đổi qua thao tác điều chỉnh có lý do.
- Mỗi thay đổi tạo StockMovement với delta và người thực hiện.
- Không có công thức món và không liên kết kho với đơn hàng.
- Cảnh báo khi `current_stock <= min_stock`.

### 8.7. Báo cáo

- `GET /api/reports/summary/?date_from=&date_to=`.
- `GET /api/reports/top-items/?date_from=&date_to=&limit=10`.
- `GET /api/reports/export.xlsx?date_from=&date_to=`.
- Lọc theo `paid_at` và ngày Việt Nam.
- Workbook gồm ba sheet: Tổng hợp, Doanh thu theo ngày, Món bán chạy.

### 8.8. Nhật ký

Ghi các sự kiện đăng nhập, đăng ký, duyệt/khoá tài khoản, thay đổi thực đơn, khuyến
mãi, kho, mở/đóng ca và tạo đơn. Endpoint đọc chỉ ADMIN/QUẢN LÝ.

### 8.9. Hoá đơn PDF

Desktop tạo PDF từ dữ liệu Order vừa nhận. Font DejaVuSans đi kèm ứng dụng. PDF gồm
số hoá đơn, ngày giờ, thu ngân, danh sách món, giảm giá, tổng, phương thức và tiền
thừa. Không có endpoint PDF ở backend.

## 9. API

Base URL: `http://127.0.0.1:8000/api/`. Chi tiết request và response ở
[API_CONTRACT.md](API_CONTRACT.md).

| Nhóm | Endpoint chính |
|---|---|
| Hệ thống | `GET /health/` |
| Xác thực | `POST /auth/login/`, `POST /auth/logout/`, `GET /auth/me/`, `POST /auth/register/` |
| Tài khoản | `GET/POST /auth/users/`, `PATCH /auth/users/{id}/`, `POST /auth/users/{id}/reset-password/` |
| Thực đơn | `GET/POST /categories/`, `GET/POST /menu-items/`, `PATCH/DELETE /menu-items/{id}/` |
| Ca | `GET /shifts/current/`, `POST /shifts/open/`, `POST /shifts/{id}/close/` |
| Khuyến mãi | `GET/POST /promotions/`, `PATCH/DELETE /promotions/{id}/` |
| Đơn | `GET/POST /orders/`, `GET /orders/{id}/` |
| Kho | `GET/POST /ingredients/`, `PATCH /ingredients/{id}/`, `POST /ingredients/{id}/adjust/` |
| Báo cáo | `GET /reports/summary/`, `GET /reports/top-items/`, `GET /reports/export.xlsx` |
| Nhật ký | `GET /audit-logs/` |

## 10. Desktop

### 10.1. Cấu trúc

- `api.py`: `ApiClient` bọc `requests.Session`, timeout 10 giây, tự gắn token, ném
  `ApiError` kèm mã HTTP và thông điệp tiếng Việt.
- `app.py`: tạo cửa sổ Tk/ttk nền sáng bằng style tự định nghĩa, giữ token và người dùng hiện tại,
  dựng tab theo vai trò.
- `screens/`: mỗi tab một module; `reload()` khi chọn tab.
- `services/`: hàm tiền, ngày, PDF.

### 10.2. Màn hình

| Màn hình | Vai trò | Nội dung |
|---|---|---|
| Đăng nhập | Tất cả | Username, mật khẩu, nút tạo tài khoản và đăng nhập. |
| Đăng ký | Tất cả | Form tạo tài khoản chờ duyệt. |
| Bán hàng | Tất cả | Danh sách món, giỏ món, số lượng, ghi chú, tổng tạm tính, thanh toán. |
| Lịch sử | Tất cả | Danh sách đơn; nhân viên xem đơn của mình, quản lý xem tất cả. |
| Thực đơn | QUẢN LÝ, ADMIN | Tìm kiếm, lọc, thêm sửa, bật/ngừng bán. |
| Kho | QUẢN LÝ, ADMIN | Tồn, ngưỡng, điều chỉnh tồn, lịch sử. |
| Báo cáo | QUẢN LÝ, ADMIN | Bộ lọc ngày, chỉ số, biểu đồ, Excel. |
| Nhật ký | QUẢN LÝ, ADMIN | Danh sách sự kiện. |
| Tài khoản | ADMIN | Người dùng, duyệt đăng ký, khoá, đặt lại mật khẩu. |

### 10.3. Luồng giao diện

- Đăng nhập thành công thì lưu token trong bộ nhớ và dựng tab theo vai trò.
- Bán hàng: chọn món, nhập số lượng, thêm vào giỏ trên RAM; có thể sửa hoặc xoá dòng
  trước khi thanh toán. Không gọi API cho đến khi bấm thanh toán.
- Thanh toán: mở hộp thoại nhập phương thức, tiền nhận, mã hoặc giảm giá trực tiếp.
  Gửi một request tạo đơn. Nếu thành công, xoá giỏ, hiện hoá đơn, có nút lưu PDF.
- Nếu lỗi 409 do chưa mở ca, hiện thông báo và hướng dẫn mở ca; không tạo đơn.
- Nếu lỗi mạng, giữ giỏ và hiện thông báo; người dùng có thể thử lại. Nút thanh toán
  được khoá trong lúc gửi.

## 11. Windows và đóng gói

### 11.1. Phát triển

- Cài Python 3.12 64-bit, MySQL 8.
- Tạo database `cafetlu`, user MySQL và `.env`.
- Chạy backend bằng `python manage.py runserver 127.0.0.1:8000`.
- Chạy desktop bằng `python -m desktop.app`.
- `.env` không commit.

### 11.2. Bộ cài

- Build trên Windows 10/11 64-bit; PyInstaller không cross-compile.
- Tạo `CafeTLU-Server.exe` từ `server_main.py` bằng PyInstaller.
- Tạo `CafeTLU.exe` từ desktop bằng PyInstaller.
- Inno Setup cài hai tệp, tạo shortcut `Start CafeTLU` và shortcut riêng cho server.
- `start_cafetlu.bat` chạy server nền, chờ health rồi mở desktop.
- MySQL không đóng gói; installer thông báo cài MySQL trước.
- Backend đọc cấu hình từ `.env` cạnh server hoặc `%APPDATA%\CafeTLU`.

### 11.3. Kiểm tra bản cài

- Health check trả `ok`.
- Đăng nhập ADMIN, mở ca, bán một đơn, lưu PDF.
- Đăng nhập NHÂN VIÊN và kiểm tra quyền.
- Đóng ca, xem báo cáo, xuất Excel.
- Không có console lỗi khi mở app.

## 12. Quyết định kiến trúc

| Quyết định | Lý do |
|---|---|
| Bỏ bàn và đơn OPEN | Đơn giản hóa luồng, phù hợp một máy và bán tại quầy. |
| Giỏ món ở desktop | Không cần API nháp; tránh trạng thái dở dang trên server. |
| Chỉ tạo Order khi thanh toán | Mỗi Order là một giao dịch hoàn tất, dễ báo cáo và đối soát. |
| Không huỷ, hoàn tiền | Giảm trạng thái và endpoint; phù hợp phạm vi 2-3 ngày. |
| Kho chỉ quản lý tồn | Giữ chức năng mở rộng nhưng không kéo theo định lượng và transaction kho. |
| Ba vai trò | Đáp ứng phân quyền cơ bản và có chỗ cho quản lý. |
| Waitress cho backend đóng gói | Ổn định hơn `runserver` trên Windows. |
| Desktop và backend trong installer | Người dùng chỉ cần cài MySQL và chạy shortcut. |

## 13. Giới hạn

- Chưa có huỷ hoặc hoàn tiền; đơn đã tạo là cố định.
- Kho không tự trừ theo món.
- Không có ảnh món, sao lưu, phục hồi.
- Chưa hỗ trợ nhiều máy hoặc mạng LAN.
- Bộ cài phụ thuộc MySQL cài sẵn trên Windows.
- Chưa có chữ ký số cho installer; Windows SmartScreen có thể cảnh báo.
