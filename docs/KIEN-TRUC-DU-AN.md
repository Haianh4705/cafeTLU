# Kiến trúc dự án CafeTLU 2.0

Học phần Python. Đề tài 5, quản lý quán cà phê TLU.  
Nhóm: ................................  
Cập nhật: 22/12/2026

Bản này chốt phạm vi, kiến trúc và cách chia việc cho nhóm.

## 1. Dự án và phạm vi

CafeTLU 2.0 là ứng dụng quản lý quán cà phê TLU, chạy trên một máy Windows 10 hoặc
Windows 11 64-bit. MySQL 8 cài trên cùng máy. Dự án hướng tới mức 8 theo rubric.
Mức này cần chức năng mở rộng, giao diện sáng và dễ đọc, báo cáo có ảnh chụp và số
liệu.

| Hạng mục | Nội dung |
|---|---|
| Kiến trúc | Tkinter gọi Django REST Framework, backend đọc ghi MySQL |
| Người dùng | ADMIN, QUẢN LÝ, NHÂN VIÊN |
| Thời gian | 2 đến 3 ngày |
| Giao diện | Tkinter/ttk, một cửa sổ với các tab |
| Bộ cài | Tệp `.exe` gồm desktop và backend. MySQL cài riêng. |

### 1.1. Phạm vi đã chốt

| Nhóm | Quyết định |
|---|---|
| Bàn | Bỏ bàn, sơ đồ bàn, đơn theo bàn và API bàn. |
| Bán hàng | Bán tại quầy. Giỏ món nằm trong bộ nhớ desktop. |
| Đơn hàng | Chỉ tạo đơn khi bấm thanh toán. Không có đơn OPEN. |
| Huỷ, hoàn tiền | Bỏ cả hai. Đơn đã tạo không sửa. |
| Tài khoản | Giữ ba vai trò. Thêm tự đăng ký chờ ADMIN duyệt. |
| Thực đơn | Giữ loại món, tìm kiếm, lọc, bật và ngừng bán. |
| Ca | Giữ mở ca, đóng ca và chốt tiền mặt. |
| Khuyến mãi | Giữ mã giảm giá và giảm giá trực tiếp. |
| Kho | Chỉ quản lý nguyên liệu và tồn. Bỏ định lượng và tự trừ kho. |
| Báo cáo | Giữ báo cáo, biểu đồ và xuất Excel. |
| Mở rộng | Giữ tự đăng ký, nhật ký thao tác và hoá đơn PDF. |

## 2. Kiến trúc

```text
+---------------------------- Máy Windows duy nhất -----------------------------+
|                                                                              |
|  +-----------------------+      HTTP và JSON           +-------------------+  |
|  | CafeTLU.exe           | ---------------------------> | CafeTLU-Server.exe|  |
|  | Tkinter, giỏ món RAM  | <--------------------------- | Django REST       |  |
|  +-----------------------+        JSON response         +---------+---------+  |
|                                                                  | Django ORM  |
|                                                                  v             |
|                                                       +---------------------+  |
|                                                       | MySQL 8 localhost   |  |
|                                                       | database cafetlu    |  |
|                                                       +---------------------+  |
|                                                                              |
+------------------------------------------------------------------------------+
```

Desktop không kết nối MySQL. Backend quyết định giá, giảm giá, tổng tiền và số hoá
đơn. Giỏ món không gửi lên backend trước khi thanh toán. Token chỉ nằm trong bộ nhớ
desktop. Bộ cài tạo shortcut khởi động backend rồi mở desktop. API chỉ nghe tại
`127.0.0.1:8000`.

### 2.1. Công nghệ

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ | Python 3.12 64-bit |
| Backend | Django 6.1.4, Django REST Framework 3.18.3 |
| Chạy backend khi đóng gói | Waitress |
| Cơ sở dữ liệu | MySQL 8.4, PyMySQL |
| Giao diện | Tkinter/ttk, `ttk.Notebook`, style tự định nghĩa |
| Gọi API | requests, timeout 10 giây |
| Báo cáo | matplotlib, openpyxl |
| Hoá đơn PDF | ReportLab, DejaVuSans |
| Bộ cài | PyInstaller, Inno Setup |

## 3. Mã nguồn

```text
BTLPython/
├── backend/
│   ├── server_main.py       # chạy migration rồi chạy Waitress
│   ├── config/              # settings, urls
│   ├── accounts/            # User, token, đăng ký, duyệt, quyền
│   ├── cafe/                # thực đơn, ca, khuyến mãi, đơn, báo cáo
│   ├── inventory/           # nguyên liệu, tồn kho
│   └── audit/               # nhật ký thao tác
├── desktop/
│   ├── app.py
│   ├── api.py
│   ├── config.py
│   ├── screens/
│   └── services/            # PDF, định dạng
├── installer/               # Inno Setup và shortcut
├── docs/
├── tai-lieu/
├── requirements.txt
└── .env.example
```

## 4. Vai trò

| Chức năng | ADMIN | QUẢN LÝ | NHÂN VIÊN |
|---|---|---|---|
| Đăng nhập, xem món đang bán | Có | Có | Có |
| Mở ca của mình, bán tại quầy, thanh toán | Có | Có | Có |
| Xem lịch sử đơn của mình | Có | Có | Có |
| Xem toàn bộ lịch sử đơn | Có | Có | Không |
| Quản lý thực đơn, loại món | Có | Có | Không |
| Quản lý khuyến mãi, giảm giá trực tiếp | Có | Có | Không |
| Quản lý kho | Có | Có | Không |
| Báo cáo, Excel | Có | Có | Không |
| Nhật ký thao tác | Có | Có | Không |
| Quản lý tài khoản, duyệt đăng ký | Có | Không | Không |

API kiểm tra quyền. Tài khoản tự đăng ký có `is_active=false`. ADMIN duyệt thì tài
khoản mới đăng nhập được.

## 5. Dữ liệu

Tiền tính bằng đồng, kiểu số nguyên. Tồn kho dùng `Decimal(12,3)`. Không còn
`DiningTable`, `table`, `service_type` hoặc `RecipeItem`.

| Model | Ý nghĩa |
|---|---|
| `User` | Tài khoản, vai trò, họ tên, số điện thoại, trạng thái hoạt động. |
| `Category`, `MenuItem` | Loại món và món. Món có giá, mô tả và trạng thái bán. |
| `Shift` | Ca của người dùng. Ca có tiền đầu ca, tiền cuối ca, tiền mặt dự kiến và chênh lệch. |
| `PromotionCode` | Mã giảm giá. Mã có loại giảm, giá trị, đơn tối thiểu, thời hạn và lượt dùng. |
| `Order` | Đơn đã thanh toán. Đơn có ca, số hoá đơn, phương thức, tổng tiền và thời điểm trả. |
| `OrderItem` | Dòng món. Dòng món có tên và đơn giá tại lúc bán, số lượng và ghi chú. |
| `Ingredient` | Nguyên liệu. Nguyên liệu có đơn vị, tồn hiện tại và ngưỡng tối thiểu. |
| `StockMovement` | Lịch sử điều chỉnh tồn. Mỗi dòng có delta, lý do và người thực hiện. |
| `AuditLog` | Nhật ký thao tác. Mỗi dòng có người làm, hành động, đối tượng và thời gian. |

`Order` không có trạng thái OPEN, CANCELLED hoặc REFUNDED. Mỗi bản ghi `Order` là một
đơn đã thanh toán.

## 6. Quy tắc nghiệp vụ

- Một người dùng chỉ có tối đa một ca OPEN.
- Chỉ người có ca OPEN được thanh toán.
- Giỏ món nằm trong RAM. Đóng app trước khi thanh toán thì giỏ mất.
- `POST /api/orders/` nhận danh sách món và thông tin thanh toán. API không nhận giá.
- Backend lấy giá hiện tại và lưu tên, giá vào `OrderItem`.
- Một đơn chỉ dùng một mã khuyến mãi hoặc một giảm giá trực tiếp.
- Giảm giá trực tiếp chỉ ADMIN hoặc QUẢN LÝ. Cần lý do và không vượt subtotal.
- Tiền mặt cần `received_amount >= total_amount`. Chuyển khoản không cần tiền thừa.
- Đơn đã tạo không sửa, không huỷ, không hoàn tiền.
- Kho chỉ điều chỉnh thủ công. Không tự trừ khi bán.
- Báo cáo tính tất cả `Order`.

## 7. API

API chạy tại `http://127.0.0.1:8000/api/`. Các endpoint bảo vệ dùng header
`Authorization: Token <key>`.

| Nhóm | Endpoint tiêu biểu |
|---|---|
| Hệ thống | `GET /api/health/` |
| Xác thực | `POST /api/auth/login/`, `POST /api/auth/logout/`, `GET /api/auth/me/` |
| Đăng ký, tài khoản | `POST /api/auth/register/`, `GET, POST /api/auth/users/`, `PATCH /api/auth/users/{id}/` |
| Thực đơn | `GET, POST /api/categories/`, `GET, POST /api/menu-items/` |
| Ca | `GET /api/shifts/current/`, `POST /api/shifts/open/`, `POST /api/shifts/{id}/close/` |
| Khuyến mãi | `GET, POST /api/promotions/`, `PATCH /api/promotions/{id}/` |
| Bán hàng | `POST /api/orders/` tạo đơn đã thanh toán, `GET /api/orders/` lịch sử |
| Kho | `GET, POST /api/ingredients/`, `POST /api/ingredients/{id}/adjust/` |
| Báo cáo | `GET /api/reports/summary/`, `GET /api/reports/top-items/`, `GET /api/reports/export.xlsx` |
| Nhật ký | `GET /api/audit-logs/` |

Không có endpoint `/api/tables/`, mở đơn nháp, huỷ đơn hoặc hoàn tiền.

## 8. Windows và bộ cài

- Windows 10 hoặc Windows 11 64-bit. MySQL 8 cài như service trên cùng máy.
- Khi phát triển, chạy `python manage.py runserver` và `python -m desktop.app`.
- Đóng gói trên Windows. PyInstaller không tạo được bản chạy Windows khi chạy trên
  macOS.
- `CafeTLU-Server.exe` chạy Django bằng Waitress tại `127.0.0.1:8000`. Tệp này chạy
  migration khi khởi động lần đầu.
- `CafeTLU.exe` là desktop Tkinter.
- Inno Setup cài hai tệp và tạo shortcut `Start CafeTLU`. Shortcut chạy backend rồi
  mở desktop.
- MySQL không đóng gói kèm. Bộ cài thông báo cài MySQL trước.
- Tệp `.env` đặt cạnh backend hoặc trong `%APPDATA%\CafeTLU`. Không commit tệp này.

## 9. Kế hoạch

| Mốc | Nội dung | Giờ | Người phụ trách |
|---|---|---:|---|
| M0 | Windows, Python, MySQL, Django, kiểm tra API | 0,5 |  |
| M1 | Tài khoản, token, quyền, tự đăng ký | 2,5 |  |
| M2 | Thực đơn, loại món, tìm kiếm | 2,5 |  |
| M3 | Ca làm việc, chốt tiền mặt | 2,5 |  |
| M4 | Đơn tại quầy, thanh toán, khuyến mãi | 4 |  |
| M5 | Kho, điều chỉnh tồn, nhật ký | 2,5 |  |
| M6 | Báo cáo, biểu đồ, Excel | 2,5 |  |
| M7 | Desktop: đăng nhập, giỏ món, thanh toán, PDF | 4 |  |
| M8 | Các tab còn lại, bộ cài, kiểm thử, báo cáo | 4 |  |

Chia việc theo thế mạnh:

| Vai trò | Việc phụ trách |
|---|---|
| Backend và dữ liệu | Model, API, transaction, báo cáo. |
| Desktop | Khung cửa sổ, giỏ món, thanh toán, PDF, xử lý lỗi. |
| Kiểm thử và báo cáo | Checklist, ảnh chụp, bộ cài, tổng hợp kết quả. |

## 10. Quy ước nhóm

- Đặt tên nhánh `feature/<mốc>-<việc>`. Commit nhỏ, ví dụ `m4: them api tao don`.
- Không commit `.env`, dữ liệu MySQL, `build/` hoặc `dist/`.
- Trước khi gộp, chạy `python manage.py check`, kiểm tra migration và checklist của mốc.
- Khi API đổi, cập nhật [API_CONTRACT.md](API_CONTRACT.md) và báo người làm desktop.
- Không thêm lại bàn, đơn nháp, huỷ, hoàn tiền hoặc định lượng kho nếu chưa thống nhất.
- Không thêm thư viện mới khi chưa báo nhóm.

## 11. Tài liệu

- [Kiến trúc đầy đủ](ARCHITECTURE.md)
- [Hợp đồng API](API_CONTRACT.md)
- [Lộ trình và điều kiện hoàn thành](ROADMAP.md)
- [Checklist kiểm thử](TEST_CHECKLIST.md)

Làm lần lượt M0, M1, M2, M3, M4, M5, M6, M7, M8.
