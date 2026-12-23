# Kiến trúc dự án CafeTLU 2.0

Học phần Python. Đề tài 5, quản lý quán cà phê TLU.  
Nhóm: ................................  
Cập nhật: 23/12/2026

Bản 2.1 chốt phạm vi, kiến trúc và cách chia việc cho nhóm.

Khác bản 2.0: bỏ toàn bộ nhóm khuyến mãi, mã giảm giá và giảm giá trực tiếp. Luồng
thanh toán còn một đường tính tiền duy nhất là tổng các dòng món. Không còn model
`PromotionCode`, không còn endpoint `/api/promotions/`, không còn quyền khuyến mãi.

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
| Giao diện | ttkbootstrap, một cửa sổ với các tab |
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
| Khuyến mãi | Bỏ. Không mã giảm giá, không giảm giá trực tiếp. |
| Kho | Chỉ quản lý nguyên liệu và tồn. Bỏ định lượng và tự trừ kho. |
| Báo cáo | Giữ báo cáo, biểu đồ và xuất Excel. |
| Mở rộng | Giữ tự đăng ký, nhật ký thao tác và hoá đơn PDF. |

Bỏ khuyến mãi kéo theo ba việc đã chốt: `Order` không có trường giảm giá, báo cáo
không có mục giảm giá, bảng quyền không có quyền khuyến mãi.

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
|                                                       | database cafe_tlu   |  |
|                                                       +---------------------+  |
|                                                                              |
+------------------------------------------------------------------------------+
```

Desktop không kết nối MySQL. Backend quyết định giá, tổng tiền và số hoá đơn. Giỏ
món không gửi lên backend trước khi thanh toán. Token chỉ nằm trong bộ nhớ desktop.
Bộ cài tạo shortcut khởi động backend rồi mở desktop. API chỉ nghe tại
`127.0.0.1:8000`.

### 2.1. Luồng một lần bán

1. Nhân viên đăng nhập. Desktop nhận token và giữ trong bộ nhớ, không ghi ra đĩa.
2. Nếu chưa có ca OPEN, nhân viên mở ca và nhập tiền đầu ca.
3. Nhân viên chọn món. Giỏ món chỉ nằm trong RAM desktop, không gọi API.
4. Bấm thanh toán. Desktop gửi `POST /api/orders/` gồm danh sách món, phương thức
   trả tiền và tiền khách đưa.
5. Backend kiểm tra ca OPEN, lấy giá hiện tại, tính tổng, cấp số hoá đơn và lưu
   `Order` cùng `OrderItem` trong một transaction. Backend trả JSON của đơn.
6. Desktop xoá giỏ, in hoá đơn PDF. Cuối ngày nhân viên đóng ca và chốt tiền mặt.

Không có bước giảm giá trong luồng này. Tổng tiền bằng tổng các dòng món.

### 2.2. Công nghệ

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ | Python 3.12 64-bit |
| Backend | Django 5.2, Django REST Framework 3.18 |
| Chạy backend khi đóng gói | Waitress |
| Cơ sở dữ liệu | MySQL 8.4, PyMySQL |
| Giao diện | Tkinter, ttkbootstrap, `ttk.Notebook` |
| Gọi API | requests, timeout 10 giây |
| Báo cáo | matplotlib, openpyxl |
| Hoá đơn PDF | ReportLab, DejaVuSans |
| Bộ cài | PyInstaller, Inno Setup |

## 3. Mã nguồn

Cây dưới đây là cấu trúc thật của kho mã, không phải cấu trúc dự định.

```text
BTLPython/                     # thư mục gốc của kho mã
├── server/                    # backend Django REST
│   ├── manage.py              # lệnh Django: runserver, migrate, tạo dữ liệu mẫu
│   ├── config/                # settings, urls, wsgi
│   ├── cafe/                  # toàn bộ nghiệp vụ
│   │   ├── models.py          # User, Category, MenuItem, Order, OrderItem, ...
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   ├── permissions.py     # kiểm tra vai trò
│   │   ├── services.py        # tính tiền, số hoá đơn, xử lý ca
│   │   ├── exports.py         # xuất Excel
│   │   └── migrations/
│   ├── seed_data.py           # dữ liệu mẫu
│   ├── test_api.py            # kiểm thử API
│   ├── requirements.txt
│   └── Dockerfile             # chạy backend trong Docker khi phát triển
├── desktop/                   # ứng dụng Tkinter
│   ├── main.py                # điểm vào, cửa sổ chính và các tab
│   ├── api_client.py          # gọi API, gắn token, dịch lỗi sang tiếng Việt
│   ├── menu_view.py           # tab thực đơn
│   ├── orders_view.py         # tab bán hàng: giỏ món, thanh toán
│   ├── reports_view.py        # tab báo cáo và biểu đồ
│   ├── users_view.py          # tab tài khoản và duyệt đăng ký
│   ├── cafe_tlu.spec          # cấu hình PyInstaller cho CafeTLU.exe
│   └── requirements.txt
├── packaging/                 # đóng gói và bộ cài
│   ├── build_windows.ps1      # build exe rồi gọi Inno Setup
│   └── installer.iss          # script bộ cài, tạo shortcut Start CafeTLU
├── docs/                      # tài liệu, hướng dẫn, báo cáo
├── backups/                   # bản sao lưu khi làm việc, không đóng gói
├── compose.yaml               # MySQL 8 và backend cho lúc phát triển
├── .env.example
└── .env                       # không commit
```

Nghiệp vụ nằm gọn trong một app `cafe`. Chỉ tách app riêng khi thật cần, vì thời
gian còn lại dành cho giao diện và bộ cài.

## 4. Vai trò

| Chức năng | ADMIN | QUẢN LÝ | NHÂN VIÊN |
|---|---|---|---|
| Đăng nhập, xem món đang bán | Có | Có | Có |
| Mở ca của mình, bán tại quầy, thanh toán | Có | Có | Có |
| Xem lịch sử đơn của mình | Có | Có | Có |
| Xem toàn bộ lịch sử đơn | Có | Có | Không |
| Quản lý thực đơn, loại món | Có | Có | Không |
| Quản lý kho | Có | Có | Không |
| Báo cáo, Excel | Có | Có | Không |
| Nhật ký thao tác | Có | Có | Không |
| Quản lý tài khoản, duyệt đăng ký | Có | Không | Không |

API kiểm tra quyền. Tài khoản tự đăng ký có `is_active=false`. ADMIN duyệt thì tài
khoản mới đăng nhập được. Không còn quyền khuyến mãi, nên bảng quyền chỉ còn các
mục ở trên.

## 5. Dữ liệu

Tiền dùng `Decimal(10,2)`, đơn vị đồng. Tồn kho dùng `Decimal(12,3)`. Không còn
`DiningTable`, `table`, `service_type`, `RecipeItem` hay `PromotionCode`.

| Model | Ý nghĩa |
|---|---|
| `User` | Tài khoản, vai trò, họ tên, số điện thoại, trạng thái hoạt động. |
| `Category`, `MenuItem` | Loại món và món. Món có giá, đơn vị, mô tả và trạng thái bán. |
| `Shift` | Ca của người dùng. Ca có tiền đầu ca, tiền cuối ca, tiền mặt dự kiến và chênh lệch. |
| `Order` | Đơn đã thanh toán. Đơn có ca, số hoá đơn, phương thức, tổng tiền, tiền khách đưa và thời điểm trả. |
| `OrderItem` | Dòng món. Dòng món có tên và đơn giá tại lúc bán, số lượng và ghi chú. |
| `Ingredient` | Nguyên liệu. Nguyên liệu có đơn vị, tồn hiện tại và ngưỡng tối thiểu. |
| `StockMovement` | Lịch sử điều chỉnh tồn. Mỗi dòng có delta, lý do và người thực hiện. |
| `AuditLog` | Nhật ký thao tác. Mỗi dòng có người làm, hành động, đối tượng và thời gian. |

`Order` không có trạng thái OPEN, CANCELLED hoặc REFUNDED, cũng không có trường
giảm giá. Mỗi bản ghi `Order` là một đơn đã thanh toán.

## 6. Quy tắc nghiệp vụ

- Một người dùng chỉ có tối đa một ca OPEN.
- Chỉ người có ca OPEN được thanh toán.
- Giỏ món nằm trong RAM. Đóng app trước khi thanh toán thì giỏ mất.
- `POST /api/orders/` nhận danh sách món và thông tin thanh toán. API không nhận giá
  và không nhận tổng tiền.
- Backend lấy giá hiện tại và lưu tên, giá vào `OrderItem`.
- Tổng tiền bằng tổng các dòng món. Không có bước trừ giảm giá.
- Tiền mặt cần `received_amount >= total_amount`. Chuyển khoản không cần tiền thừa.
- Đơn đã tạo không sửa, không huỷ, không hoàn tiền.
- Kho chỉ điều chỉnh thủ công. Không tự trừ khi bán.
- Báo cáo tính tất cả `Order` theo tổng tiền của đơn.

## 7. API

API chạy tại `http://127.0.0.1:8000/api/`. Các endpoint bảo vệ dùng header
`Authorization: Token <key>`.

| Nhóm | Endpoint tiêu biểu |
|---|---|
| Hệ thống | `GET /api/health/` |
| Xác thực | `POST /api/auth/login/`, `GET /api/auth/me/`, `POST /api/auth/refresh/` |
| Đăng ký, tài khoản | `POST /api/auth/register/`, `GET, POST /api/users/`, `PATCH /api/users/{id}/` |
| Thực đơn | `GET, POST /api/categories/`, `GET, POST /api/items/` |
| Ca | `GET /api/shifts/current/`, `POST /api/shifts/open/`, `POST /api/shifts/{id}/close/` |
| Bán hàng | `POST /api/orders/` tạo đơn đã thanh toán, `GET /api/orders/` lịch sử |
| Kho | `GET, POST /api/ingredients/`, `POST /api/ingredients/{id}/adjust/` |
| Báo cáo | `GET /api/reports/summary/`, `GET /api/reports/revenue-by-day/`, `GET /api/reports/top-items/`, `GET /api/reports/by-category/`, `GET /api/reports/export/` |
| Nhật ký | `GET /api/audit-logs/` |

Đăng xuất không cần endpoint riêng: desktop xoá token trong RAM là xong.

Không có endpoint `/api/tables/`, `/api/promotions/`, mở đơn nháp, huỷ đơn hoặc
hoàn tiền.

## 8. Windows và bộ cài

- Windows 10 hoặc Windows 11 64-bit. MySQL 8 dùng chung máy, database `cafe_tlu`.
- Lúc phát triển: `docker compose up -d db` cho MySQL, sau đó `cd server` rồi chạy
  `python manage.py migrate` và `python manage.py runserver`. Desktop chạy bằng
  `python desktop\main.py`.
- Đóng gói trên Windows. PyInstaller không tạo được bản chạy Windows khi chạy trên
  macOS.
- `pwsh packaging\build_windows.ps1` tạo `dist\CafeTLU.exe` và, nếu máy có Inno
  Setup 6, tạo bộ cài `dist\installer\CafeTLU-Setup.exe`.
- `CafeTLU-Server.exe` chạy Django bằng Waitress tại `127.0.0.1:8000` và chạy
  migration khi khởi động lần đầu. Tệp này cần spec PyInstaller riêng, làm ở M8.
- Inno Setup cài hai tệp và tạo shortcut `Start CafeTLU`. Shortcut chạy backend rồi
  mở desktop.
- MySQL không đóng gói kèm. Bộ cài thông báo cài MySQL trước.
- Tệp `.env` đặt cạnh `server/` hoặc trong `%APPDATA%\CafeTLU`. Không commit tệp
  này.

## 9. Kế hoạch

| Mốc | Nội dung | Giờ | Người phụ trách |
|---|---|---:|---|
| M0 | Windows, Python, MySQL, Django, kiểm tra API | 0,5 |  |
| M1 | Tài khoản, token, quyền, tự đăng ký | 2,5 |  |
| M2 | Thực đơn, loại món, tìm kiếm | 2,5 |  |
| M3 | Ca làm việc, chốt tiền mặt | 2,5 |  |
| M4 | Đơn tại quầy, thanh toán | 3 |  |
| M5 | Kho, điều chỉnh tồn, nhật ký | 2,5 |  |
| M6 | Báo cáo, biểu đồ, Excel | 2,5 |  |
| M7 | Desktop: đăng nhập, giỏ món, thanh toán, PDF | 4 |  |
| M8 | Các tab còn lại, bộ cài, kiểm thử, báo cáo | 4 |  |

Tổng 24 giờ. Bỏ khuyến mãi tiết kiệm khoảng một giờ ở M4 và bớt việc kiểm thử ở M8.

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
- Khi API đổi, cập nhật tài liệu API và báo người làm desktop.
- Không thêm lại bàn, đơn nháp, huỷ, hoàn tiền, khuyến mãi hoặc định lượng kho nếu
  chưa thống nhất.
- Không thêm thư viện mới khi chưa báo nhóm.

## 11. Tài liệu

- [Kiến trúc triển khai](ARCHITECTURE.md)
- [Hợp đồng API](API_CONTRACT.md)
- [Lộ trình từng mốc](ROADMAP.md)
- [Tiến độ hiện tại](PROGRESS.md)
- [Checklist kiểm thử](TEST_CHECKLIST.md)

Làm lần lượt M0, M1, M2, M3, M4, M5, M6, M7, M8.
