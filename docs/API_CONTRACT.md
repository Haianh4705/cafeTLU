# Hợp đồng API CafeTLU 2.0

Base URL: `http://127.0.0.1:8000/api/`.

Mọi body và response dùng JSON, trừ tệp Excel. Các endpoint cần đăng nhập dùng header
`Authorization: Token <key>`.

## 1. Mã trạng thái

| Mã | Nghĩa |
|---|---|
| 200 | Thành công. |
| 201 | Tạo mới thành công. |
| 204 | Xoá hoặc đóng thành công, không có body. |
| 400 | Dữ liệu sai như thiếu trường, giá trị âm, mã giảm giá không hợp lệ. |
| 401 | Thiếu token, token sai hoặc mật khẩu sai. |
| 403 | Đã đăng nhập nhưng không đủ quyền, tài khoản chưa duyệt hoặc bị khoá. |
| 404 | Không tìm thấy tài nguyên. |
| 409 | Xung đột trạng thái như chưa mở ca hoặc tài khoản đã tồn tại. |
| 500 | Lỗi máy chủ. |

## 2. Công khai và xác thực

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/health/` | Công khai | Trả `{"status":"ok","database":"ok"}`. |
| POST | `/auth/login/` | Công khai | Đăng nhập; trả token và hồ sơ người dùng. |
| POST | `/auth/register/` | Công khai | Tạo tài khoản chờ duyệt. |
| POST | `/auth/logout/` | Đã đăng nhập | Xoá token hiện tại. |
| GET | `/auth/me/` | Đã đăng nhập | Trả hồ sơ người dùng hiện tại. |

Body đăng nhập:

```json
{"username": "staff", "password": "CafeTLU@2026"}
```

Response:

```json
{
  "token": "…",
  "user": {
    "id": 3,
    "username": "staff",
    "full_name": "Nhân viên demo",
    "role": "STAFF",
    "is_active": true
  }
}
```

Body tự đăng ký:

```json
{
  "username": "nhanvienmoi",
  "password": "Moi@12345",
  "full_name": "Nguyễn Văn Mới",
  "email": "nhanvienmoi@cafetlu.local",
  "phone": "0912345678"
}
```

Tài khoản mới có `role=STAFF`, `is_active=false`. Đăng nhập khi chưa duyệt trả 403.
Khi ADMIN khoá tài khoản, đặt lại mật khẩu hoặc người dùng đăng xuất, token cũ bị xoá.

## 3. Quản lý tài khoản

Chỉ ADMIN.

| Method | Path | Mục đích |
|---|---|---|
| GET | `/auth/users/` | Danh sách tài khoản; lọc `is_active=false` để xem chờ duyệt. |
| POST | `/auth/users/` | Tạo tài khoản trực tiếp. |
| GET, PATCH | `/auth/users/{id}/` | Xem hoặc sửa hồ sơ, vai trò, `is_active`. |
| POST | `/auth/users/{id}/reset-password/` | Đặt mật khẩu mới `{"password":"…"}`. |

Duyệt tài khoản bằng `PATCH /auth/users/{id}/` với `{"is_active": true}`. Không được
khoá hoặc hạ vai trò ADMIN đang hoạt động cuối cùng. Mật khẩu tối thiểu 8 ký tự.

## 4. Thực đơn

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/categories/` | Đã đăng nhập | Danh sách loại món. |
| POST | `/categories/` | QUẢN LÝ, ADMIN | Thêm loại. |
| PATCH | `/categories/{id}/` | QUẢN LÝ, ADMIN | Sửa loại. |
| DELETE | `/categories/{id}/` | QUẢN LÝ, ADMIN | Xoá loại chưa có món; còn món trả 409. |
| GET | `/menu-items/` | Đã đăng nhập | Danh sách món; NHÂN VIÊN chỉ thấy món đang bán. |
| POST | `/menu-items/` | QUẢN LÝ, ADMIN | Thêm món. |
| GET, PATCH | `/menu-items/{id}/` | GET đã đăng nhập; PATCH QUẢN LÝ, ADMIN | Xem hoặc sửa món. |
| DELETE | `/menu-items/{id}/` | QUẢN LÝ, ADMIN | Ngừng bán, đặt `is_active=false`. |

Tham số `/menu-items/`: `q`, `category`, `price_min`, `price_max`, `is_active`,
`ordering`.

```json
{
  "category": 1,
  "name": "Cà phê sữa",
  "price": 40000,
  "description": "Cà phê phin với sữa đặc",
  "is_active": true
}
```

`price` là số nguyên VND, không âm. Không có trường ảnh trong lõi. Không xoá cứng món
đã có trong đơn.

## 5. Ca làm việc

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/shifts/current/` | Đã đăng nhập | Ca OPEN của mình; trả object hoặc `null`. |
| POST | `/shifts/open/` | Đã đăng nhập | Mở ca `{opening_cash: 100000}`. |
| POST | `/shifts/{id}/close/` | Chủ ca, ADMIN | Đóng ca `{closing_cash: 203500, note: ""}`. |
| GET | `/shifts/` | QUẢN LÝ, ADMIN | Danh sách ca để đối soát. |
| GET | `/shifts/{id}/` | Chủ ca, QUẢN LÝ, ADMIN | Chi tiết ca kèm tổng hợp tiền. |

Một người chỉ có một ca OPEN. Mở ca khi đã có ca trả 409. Đóng ca không cần kiểm tra
đơn OPEN vì mọi đơn chỉ được tạo sau khi thanh toán. Ca trả thêm
`cash_sales_total`, `bank_sales_total`, `expected_cash`, `cash_difference`.

## 6. Khuyến mãi

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/promotions/` | Đã đăng nhập | NHÂN VIÊN chỉ thấy mã đang bật và còn hạn. |
| POST | `/promotions/` | QUẢN LÝ, ADMIN | Tạo mã. |
| PATCH | `/promotions/{id}/` | QUẢN LÝ, ADMIN | Sửa mã, bật hoặc tắt. |
| DELETE | `/promotions/{id}/` | QUẢN LÝ, ADMIN | Tắt mã, không xoá cứng. |

```json
{
  "code": "CHAO2026",
  "description": "Giảm 10% đơn từ 50.000đ",
  "discount_type": "PERCENT",
  "value": 10,
  "min_order_amount": 50000,
  "valid_from": "2026-12-01",
  "valid_to": "2027-01-31",
  "max_uses": 50,
  "is_active": true
}
```

`discount_type` là `PERCENT` hoặc `AMOUNT`. `valid_from` và `valid_to` là ngày
`YYYY-MM-DD`, tính cả hai đầu.

## 7. Đơn hàng

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/orders/` | Đã đăng nhập | Lịch sử đơn; NHÂN VIÊN chỉ thấy đơn của mình. |
| POST | `/orders/` | Người có ca OPEN | Tạo đơn đã thanh toán. |
| GET | `/orders/{id}/` | Chủ đơn, QUẢN LÝ, ADMIN | Chi tiết đơn kèm items. |

Không có endpoint mở đơn nháp, thêm dòng sau khi tạo, huỷ đơn hoặc hoàn tiền.

Body tạo đơn:

```json
{
  "items": [
    {"menu_item": 1, "quantity": 2, "note": "ít đá"},
    {"menu_item": 5, "quantity": 1, "note": ""}
  ],
  "payment_method": "CASH",
  "received_amount": 200000,
  "payment_reference": "",
  "promotion_code": "CHAO2026"
}
```

Hoặc giảm giá trực tiếp:

```json
{
  "items": [{"menu_item": 1, "quantity": 2}],
  "payment_method": "BANK_TRANSFER",
  "payment_reference": "CK-001",
  "manual_discount_amount": 10000,
  "manual_discount_reason": "Khách quen"
}
```

Quy tắc:

- `items` phải có ít nhất một dòng; món phải đang bán; `quantity > 0`.
- Client không gửi `unit_price`, `subtotal` hoặc `total_amount`.
- `promotion_code` và `manual_discount_amount` không được cùng có.
- Giảm giá trực tiếp chỉ QUẢN LÝ/ADMIN; cần lý do; không vượt subtotal.
- `CASH` cần `received_amount >= total_amount`.
- `BANK_TRANSFER` không cần `received_amount`.
- Trả 409 nếu người dùng không có ca OPEN.
- Trả 400 nếu mã sai, hết hạn, hết lượt, chưa đủ đơn tối thiểu hoặc dữ liệu sai.
- Response 201 trả đơn đã tạo gồm `invoice_number`, `paid_at`, `items` và tổng tiền.
- Mỗi yêu cầu thành công tạo đúng một Order. Giao diện khoá nút thanh toán sau lần bấm
  đầu để tránh gửi hai lần.
- Không có hoàn tiền nên không có endpoint đổi trạng thái hoặc trả kho.

Bộ lọc `/orders/`: `date_from`, `date_to`, `payment_method`, `q` tìm theo số hoá đơn.
Đơn của NHÂN VIÊN được lọc theo ca của chính họ.

## 8. Kho

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/ingredients/` | QUẢN LÝ, ADMIN | Danh sách nguyên liệu, lọc `q`, `low_stock`. |
| POST | `/ingredients/` | QUẢN LÝ, ADMIN | Thêm nguyên liệu. |
| PATCH | `/ingredients/{id}/` | QUẢN LÝ, ADMIN | Sửa tên, đơn vị, ngưỡng, trạng thái. |
| DELETE | `/ingredients/{id}/` | QUẢN LÝ, ADMIN | Ngừng dùng nguyên liệu. |
| POST | `/ingredients/{id}/adjust/` | QUẢN LÝ, ADMIN | Đặt tồn mới `{new_stock, reason}`. |
| GET | `/ingredients/{id}/movements/` | QUẢN LÝ, ADMIN | Lịch sử StockMovement. |

`current_stock` và `new_stock` dùng chuỗi thập phân tối đa 3 chữ số sau dấu phẩy.
Ví dụ `"250.000"`. Mọi thay đổi tồn tạo StockMovement. Không có công thức món và
không có endpoint recipe.

## 9. Báo cáo và nhật ký

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/reports/summary/` | QUẢN LÝ, ADMIN | Tổng hợp doanh thu trong khoảng ngày. |
| GET | `/reports/top-items/` | QUẢN LÝ, ADMIN | Món bán chạy. |
| GET | `/reports/export.xlsx` | QUẢN LÝ, ADMIN | Tải workbook ba sheet. |
| GET | `/audit-logs/` | QUẢN LÝ, ADMIN | Nhật ký thao tác; lọc `date_from`, `date_to`, `actor`, `action`. |

`date_from`, `date_to` là `YYYY-MM-DD` theo ngày Việt Nam; bỏ trống thì lấy từ ngày
đầu tháng hiện tại đến hôm nay.

`GET /reports/summary/` trả:

```json
{
  "date_from": "2026-12-01",
  "date_to": "2026-12-22",
  "revenue": 103500,
  "order_count": 1,
  "average_order_value": 103500,
  "discount_total": 11500,
  "cash_revenue": 103500,
  "bank_revenue": 0,
  "daily": [{"date": "2026-12-22", "revenue": 103500, "order_count": 1}]
}
```

`/reports/top-items/?limit=10` trả danh sách
`{"item_name", "quantity_sold", "revenue"}`. `limit` từ 1 đến 100.

`/reports/export.xlsx` trả file có ba sheet: `Tổng hợp`, `Doanh thu theo ngày`,
`Món bán chạy`.

## 10. Hoá đơn PDF

Hoá đơn PDF do desktop tạo từ dữ liệu Order. Không có endpoint PDF ở backend.
Tệp gồm số hoá đơn, ngày giờ, tên thu ngân, danh sách món, giảm giá, tổng, phương
thức thanh toán và tiền thừa.

## 11. Endpoint đã bỏ

Các endpoint sau không tồn tại trong kiến trúc này:

- `/tables/`
- mở đơn nháp, thêm hoặc sửa dòng sau khi tạo
- `/orders/{id}/cancel/`
- `/orders/{id}/refund/`
- `/menu-items/{id}/recipe/`
- `/system/backups/`, `/system/restore/`
