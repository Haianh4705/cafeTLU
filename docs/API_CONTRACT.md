# Hợp đồng API CafeTLU 2.1

Base URL: `http://127.0.0.1:8000/api/`.

Các endpoint bảo vệ dùng header `Authorization: Token <key>`. Bản 2.1 bỏ toàn bộ
khuyến mãi, mã giảm giá và giảm giá trực tiếp.

## 1. Mã trạng thái

| Mã | Nghĩa |
|---|---|
| 200 | Thành công. |
| 201 | Tạo mới. |
| 204 | Xoá hoặc đóng thành công. |
| 400 | Dữ liệu sai. |
| 401 | Thiếu token, token sai hoặc mật khẩu sai. |
| 403 | Không đủ quyền, tài khoản chưa duyệt hoặc bị khoá. |
| 404 | Không tìm thấy. |
| 409 | Xung đột trạng thái. |
| 429 | Đăng nhập sai quá nhiều lần. |
| 500 | Lỗi máy chủ. |

## 2. Hệ thống và xác thực

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/health/` | Công khai | API và MySQL còn sống. |
| POST | `/auth/login/` | Công khai | Trả token và hồ sơ người dùng. |
| GET | `/auth/me/` | Đã đăng nhập | Hồ sơ hiện tại. |
| POST | `/auth/refresh/` | Đã đăng nhập | Cấp token mới cho phiên hiện tại. |
| POST | `/auth/register/` | Công khai | Tạo tài khoản chờ duyệt. |

Body đăng nhập:

```json
{"username": "staff", "password": "CafeTLU@2026"}
```

Tài khoản tự đăng ký có `role=STAFF` và `is_active=false`. Đăng nhập khi chưa duyệt
trả 403. Không có endpoint logout riêng. Desktop xoá token trong RAM khi đăng xuất.

Sai mật khẩu hoặc tên đăng nhập không tồn tại trả 401. Sai 5 lần cho cùng một tài
khoản trong 5 phút thì lần kế tiếp trả 429, bất kể cách viết hoa thường của tên
đăng nhập; đăng nhập đúng xoá bộ đếm. Tên đăng nhập không tồn tại cũng đếm theo
cách viết đã chuẩn hoá. Mỗi tài khoản một token, hai lần đăng nhập nhận cùng key,
nên desktop không gọi `/auth/refresh/`; gặp 401 thì quay về đăng nhập.

## 3. Tài khoản

Chỉ ADMIN.

| Method | Path | Mục đích |
|---|---|---|
| GET | `/users/` | Danh sách tài khoản. |
| POST | `/users/` | Tạo tài khoản trực tiếp. |
| GET, PATCH | `/users/{id}/` | Xem hoặc sửa hồ sơ, vai trò, `is_active`. |
| DELETE | `/users/{id}/` | Xoá tài khoản không phải ADMIN và chưa từng có ca. |
| POST | `/users/{id}/reset-password/` | Đặt mật khẩu mới. |

Duyệt tài khoản bằng `PATCH /api/users/{id}/` với `{"is_active": true}`. Không được
khoá hoặc hạ vai trò ADMIN đang hoạt động cuối cùng.

Xoá tài khoản trả 204 kèm xoá token, giải phóng tên đăng nhập. Tài khoản ADMIN hoặc
tài khoản đã có ca trả 409; người đã nghỉ chỉ nên khoá bằng `is_active=false`.
Hai quyết định đã chốt: không có cột `closed_by` trên ca, ai đóng ca tra ở
`/api/audit-logs/` từ M5; mỗi tài khoản một token dùng chung, desktop không cần gọi
`/api/auth/refresh/`.

## 4. Thực đơn

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/categories/` | Đã đăng nhập | Danh sách loại món. |
| POST | `/categories/` | QUẢN LÝ, ADMIN | Thêm loại. |
| PATCH | `/categories/{id}/` | QUẢN LÝ, ADMIN | Sửa loại. |
| DELETE | `/categories/{id}/` | QUẢN LÝ, ADMIN | Xoá loại chưa có món. |
| GET | `/items/` | Đã đăng nhập | NHÂN VIÊN chỉ thấy món đang bán. |
| POST | `/items/` | QUẢN LÝ, ADMIN | Thêm món. |
| GET, PATCH | `/items/{id}/` | GET đã đăng nhập; PATCH QUẢN LÝ, ADMIN | Xem hoặc sửa món. |
| DELETE | `/items/{id}/` | QUẢN LÝ, ADMIN | Ngừng bán món. |

Loại chỉ có `id`, `name`, `description`, không có trạng thái bán. Trạng thái bán
nằm ở từng món qua `MenuItem.is_active`.

Tham số `/items/`: `q`, `category`, `price_min`, `price_max`, `is_active`,
`ordering`.

`DELETE /api/items/{id}/` là ngừng bán, chỉ đặt `is_active=false` và luôn trả 204
vì món có thể đã nằm trong đơn cũ. `DELETE /api/categories/{id}/` trả 400 khi loại
còn món. STAFF xem món đã ngừng bán nhận 404.

Tham số sai bị từ chối bằng 400 kèm tên tham số, không bị lặng lẽ bỏ qua.
`category` phải là số nguyên. `price_min`, `price_max` phải là số hữu hạn.
`is_active` nhận `true`, `false`, `1`, `0` không phân biệt hoa thường. `ordering`
chỉ nhận `id`, `name`, `-name`, `price`, `-price`; thiếu thì sắp theo `id`.
PUT không được hỗ trợ trên loại món, món và nguyên liệu, trả 405; chỉ có POST, PATCH,
DELETE.

```json
{
  "category": 1,
  "name": "Cà phê sữa",
  "price": "40000.00",
  "description": "Cà phê phin với sữa đặc",
  "is_active": true
}
```

Giá dùng `Decimal(10,2)`. Không có trường ảnh trong bản này.

## 5. Ca làm việc

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/shifts/current/` | Đã đăng nhập | Ca OPEN của mình, bọc trong `shift`. |
| POST | `/shifts/open/` | NHÂN VIÊN | Mở ca bằng `opening_cash`; QUẢN LÝ, ADMIN nhận 403. |
| POST | `/shifts/{id}/close/` | Chủ ca, ADMIN | Đóng ca bằng `closing_cash`. |
| GET | `/shifts/` | QUẢN LÝ, ADMIN | Danh sách ca để đối soát, mới nhất trước (`-opened_at`, `-id`). |
| GET | `/shifts/{id}/` | QUẢN LÝ, ADMIN | Chi tiết một ca. |

Mỗi người chỉ có tối đa một ca OPEN. Mở ca lần hai trả 409. Đóng ca lưu tiền mặt dự
kiến và chênh lệch.

`GET /api/shifts/` nhận `status` là `OPEN` hoặc `CLOSED` và `user` là id số nguyên.
Giá trị khác trả 400, không bị bỏ qua. Bỏ trống tham số thì không lọc.

`GET /api/shifts/current/` trả 200 kèm `{"shift": {...}}` khi đang mở và
`{"shift": null}` khi không có ca. Tiền mặt dự kiến bằng tiền đầu ca cộng tổng các
đơn CASH của ca đó; đơn chuyển khoản không tính. Đóng ca đã đóng trả 409, người
không phải chủ ca và không phải ADMIN trả 403, id không tồn tại hoặc không phải số
trả 404. `expected_cash` và `cash_difference` dùng `Decimal(14,2)` vì là tổng của
nhiều đơn; tiền đầu ca, tiền đóng ca và tổng đơn vẫn `Decimal(10,2)`. Mỗi người
tối đa một ca OPEN được ràng buộc ngay ở MySQL, không chỉ ở mã.

## 6. Bán hàng

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/orders/` | Đã đăng nhập | NHÂN VIÊN chỉ thấy đơn của mình. |
| POST | `/orders/` | NHÂN VIÊN có ca OPEN | Tạo đơn đã thanh toán; QUẢN LÝ, ADMIN nhận 403. |
| GET | `/orders/{id}/` | Chủ đơn, QUẢN LÝ, ADMIN | Chi tiết đơn. |

Body:

```json
{
  "items": [
    {"menu_item": 1, "quantity": 2, "note": "ít đá"},
    {"menu_item": 5, "quantity": 1, "note": ""}
  ],
  "payment_method": "CASH",
  "payment_reference": ""
}
```

Quy tắc:

- `items` phải có ít nhất một dòng; món phải đang bán.
- Client không gửi giá, tổng tiền hoặc số hoá đơn.
- Backend lấy giá hiện tại, lưu snapshot tên và giá vào `OrderItem`.
- Tổng tiền bằng tổng các dòng món. Không có bước giảm giá.
- `CASH` không cần gửi `received_amount`. Backend luôn đặt `received_amount` bằng
  `total_amount` và `change_amount` bằng 0, vì quầy thu đúng giá. Gửi kèm giá trị
  khác cũng bị bỏ qua, không gây lỗi.
- `BANK_TRANSFER` không có `received_amount`; `payment_reference` là mã giao dịch
  ngân hàng, không bắt buộc.
- Trả 409 nếu người dùng không có ca OPEN. Khoá dòng ca khi tạo đơn để đóng ca
  đồng thời không bỏ sót đơn.
- Mỗi lần POST thành công tạo đúng một Order. Không có đơn OPEN, huỷ hoặc hoàn tiền.
- Số hoá đơn dạng `INV-YYYYMMDD-000001`, tăng theo ngày Việt Nam.
- `request_id` là tuỳ chọn, tối đa 64 ký tự. Client giữ một mã cho mỗi lần thanh
  toán; gửi lại cùng mã nhận 200 kèm đúng đơn cũ, không tạo đơn thứ hai. Mã đã
  thuộc người khác trả 409. Cùng mã nhưng khác danh sách món, số lượng, ghi chú,
  phương thức thanh toán, tổng tiền hoặc tham chiếu cũng trả 409 và không trả đơn
  cũ. Với `CASH`, backend chuẩn hoá `received_amount = total_amount` và
  `change_amount = 0` trước khi so sánh. Bỏ trống thì mỗi lần POST là một đơn mới.
- Response trả đơn đã lưu, gồm `id`, `invoice_number`, `shift`, `username`,
  `payment_method`, `received_amount`, `change_amount`, `payment_reference`,
  `total_amount`, `paid_at` và `items`. Với CASH, `change_amount` luôn `"0.00"`. Mỗi dòng gồm `id`, `menu_item`,
  `item_name`, `unit_price`, `quantity`, `note`, `line_total`.
- PATCH, PUT, DELETE trên đơn trả 405; không có route huỷ, hoàn tiền hay sửa dòng.
- `GET /api/orders/` sắp theo `id` tăng dần; NHÂN VIÊN chỉ thấy đơn của mình và xem đơn
  người khác trả 404.

## 7. Kho

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/ingredients/` | QUẢN LÝ, ADMIN | Danh sách nguyên liệu. |
| GET | `/ingredients/{id}/` | QUẢN LÝ, ADMIN | Chi tiết một nguyên liệu. |
| POST | `/ingredients/` | QUẢN LÝ, ADMIN | Thêm nguyên liệu. |
| PATCH | `/ingredients/{id}/` | QUẢN LÝ, ADMIN | Sửa tên, đơn vị, ngưỡng, trạng thái. |
| DELETE | `/ingredients/{id}/` | QUẢN LÝ, ADMIN | Ngừng dùng nguyên liệu. |
| POST | `/ingredients/{id}/adjust/` | QUẢN LÝ, ADMIN | Đặt tồn mới kèm lý do. |
| GET | `/ingredients/{id}/movements/` | QUẢN LÝ, ADMIN | Lịch sử điều chỉnh tồn. |

Tồn kho dùng `Decimal(12,3)`. Không có công thức món và không tự trừ kho khi bán.

- `GET /api/ingredients/` gồm cả nguyên liệu đã ngừng dùng, sắp theo `id` tăng dần. Mỗi dòng
  có `id`, `name`, `unit`, `current_stock`, `min_stock`, `is_active`, `low_stock`.
- `low_stock` đúng khi `current_stock < min_stock`, dùng làm cảnh báo dưới ngưỡng.
- `POST` tạo nguyên liệu với `name`, `unit`, `min_stock`, `is_active`; tồn bắt đầu
  0. `current_stock` chỉ đọc, PATCH gửi kèm bị bỏ qua.
- `DELETE /api/ingredients/{id}/` là ngừng dùng, đặt `is_active=false`, trả 204.
- `POST /api/ingredients/{id}/adjust/` nhận `{"new_stock": "1200.000", "reason": "Nhập thêm"}`.
  `new_stock` là số không âm, `reason` bắt buộc. Trong cùng giao dịch, tồn được
  đặt bằng `new_stock` và một `StockMovement` ghi `delta = new_stock - tồn cũ`.
  Trả 200 kèm nguyên liệu đã cập nhật. Không ghi gì khi 400.
- `GET /api/ingredients/{id}/movements/` trả lịch sử sắp theo `id` tăng dần, mỗi dòng có
  `delta`, `reason`, `created_by`, `created_by_username`, `created_at`.
- Mọi thao tác kho chỉ QUẢN LÝ và ADMIN; NHÂN VIÊN nhận 403.

## 8. Báo cáo và nhật ký

| Method | Path | Quyền | Mục đích |
|---|---|---|---|
| GET | `/reports/summary/` | QUẢN LÝ, ADMIN | Tổng hợp doanh thu. |
| GET | `/reports/revenue-by-day/` | QUẢN LÝ, ADMIN | Doanh thu theo ngày. |
| GET | `/reports/top-items/` | QUẢN LÝ, ADMIN | Món bán chạy. |
| GET | `/reports/by-category/` | QUẢN LÝ, ADMIN | Doanh thu theo loại món. |
| GET | `/reports/export/` | QUẢN LÝ, ADMIN | Xuất Excel. |
| GET | `/audit-logs/` | QUẢN LÝ, ADMIN | Nhật ký thao tác. |

`date_from`, `date_to` dùng `YYYY-MM-DD` theo ngày Việt Nam. Báo cáo tính tất cả
Order trong khoảng ngày. Không có mục giảm giá.

### Báo cáo

`date_from`, `date_to` tuỳ chọn, dạng `YYYY-MM-DD`; thiếu hoặc rỗng là không giới
hạn một đầu. Sai định dạng hoặc `date_from > date_to` trả 400. Ngày Việt Nam được
đổi sang khoảng UTC `[start, end)` để lọc `paid_at`, không dùng `CONVERT_TZ`.
`date_from` và `date_to` trong phản hồi là ngày đã lọc hoặc `null`.

| Endpoint | Phản hồi |
|---|---|
| `/reports/summary/` | `date_from`, `date_to`, `order_count`, `item_quantity`, `total_revenue`, `by_payment_method` với đủ hai khoá `CASH`, `BANK_TRANSFER` |
| `/reports/revenue-by-day/` | Danh sách `date`, `order_count`, `revenue`, tăng dần theo ngày, chỉ ngày có đơn |
| `/reports/top-items/` | Danh sách `menu_item`, `item_name`, `quantity`, `revenue`, sắp giảm dần theo số lượng rồi doanh thu rồi tên. Tham số `limit` từ 1 đến 100, mặc định 10; sai trả 400 |
| `/reports/by-category/` | Danh sách `category`, `category_name`, `quantity`, `revenue`, sắp giảm dần theo doanh thu rồi tên |
| `/reports/export/` | Tệp `.xlsx` kiểu `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, tên `cafetlu-report-<from>-<to>.xlsx` (`all` khi trống). Bốn trang: `Tổng hợp`, `Doanh thu theo ngày`, `Top món`, `Theo loại`. Doanh thu là ô số định dạng `#,##0.00`. Không có dòng hay cột giảm giá |

Mọi số tiền trong báo cáo JSON là chuỗi hai chữ số thập phân. `top-items` và
`by-category` dùng tên món và tên loại hiện tại trong `MenuItem`. Tên món và tên
loại trong Excel luôn được ghi thành ô chuỗi, kể cả khi bắt đầu bằng `=`, `+`, `-`
hay `@`, nên không bao giờ thành công thức.

`GET /api/audit-logs/` trả nhật ký sắp theo `id` tăng dần; `GET /api/audit-logs/{id}/` đọc
một dòng. Mỗi dòng gồm `id`, `actor`,
`actor_username`, `action`, `object_type`, `object_id`, `description`,
`created_at`. Các hành động được ghi: `LOGIN`, `REGISTER`, `USER_APPROVE`,
`USER_LOCK`, `USER_ROLE`, `PASSWORD_RESET`, `USER_DELETE`, `SHIFT_OPEN`,
`SHIFT_CLOSE`, `ORDER_CREATE`. Mô tả không chứa mật khẩu, token hay hash. Gửi lại
cùng `request_id` không ghi thêm `ORDER_CREATE`. Chỉ QUẢN LÝ và ADMIN đọc được,
không có route ghi.

## 9. Endpoint không tồn tại

- `/tables/`
- `/promotions/`
- mở đơn nháp, huỷ đơn, hoàn tiền
- tạo hoặc sửa dòng món sau khi tạo đơn
- công thức món hoặc tự trừ kho
