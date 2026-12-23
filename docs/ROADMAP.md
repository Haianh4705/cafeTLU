# Lộ trình CafeTLU 2.1

Cập nhật: 23/12/2026. Cấu trúc dự án: `server/`, `desktop/`, `packaging/`.
Môi trường phát triển hiện tại: macOS arm64. Bản cài cuối cùng build trên Windows.

## 1. Cách làm việc

Bạn tự viết mã. Tôi đọc mã, kiểm tra bằng chứng, phản biện và gợi ý bước tiếp theo.
Sau mỗi bước, gửi việc đã làm, lệnh đã chạy, đầu ra, lỗi nếu có và tệp đã thay đổi.
Nếu kẹt quá 30 phút, gửi nguyên văn lỗi, lệnh gây lỗi, đoạn mã liên quan và những
cách đã thử. Chỉ sang mốc sau khi điều kiện đạt được xác nhận.

## 2. Thời gian

Tổng kế hoạch là 24 giờ làm tập trung.

| Mốc | Nội dung | Giờ |
|---|---|---:|
| M0 | Môi trường, Django, MySQL, health API | 0,5 |
| M1 | Tài khoản, token, quyền, tự đăng ký | 2,5 |
| M2 | Thực đơn, loại món, tìm kiếm | 2,5 |
| M3 | Ca làm việc, chốt tiền mặt | 2,5 |
| M4 | Đơn tại quầy, thanh toán | 3 |
| M5 | Kho, điều chỉnh tồn, nhật ký | 2,5 |
| M6 | Báo cáo, biểu đồ, Excel | 2,5 |
| M7 | Desktop: đăng nhập, giỏ món, thanh toán, PDF | 4 |
| M8 | Các tab còn lại, bộ cài, kiểm thử, báo cáo | 4 |

Bản 2.1 bỏ khuyến mãi. Không có mã giảm giá, không có giảm giá trực tiếp, không có
bảng quyền khuyến mãi. Tổng tiền chỉ bằng tổng các dòng món.

## 3. Dữ liệu mẫu

| Username | Vai trò | Mật khẩu |
|---|---|---|
| `admin` | ADMIN | `CafeTLU@2026` |
| `manager` | MANAGER | `CafeTLU@2026` |
| `staff` | STAFF | `CafeTLU@2026` |

Thêm tài khoản `nhanvienmoi` chưa duyệt để kiểm thử luồng tự đăng ký.

| Loại | Món | Giá |
|---|---|---:|
| Cà phê | Cà phê sữa | 40.000 |
| Cà phê | Cà phê đen | 35.000 |
| Trà | Trà đào | 45.000 |
| Trà | Trà xanh | 40.000 |
| Bánh ngọt | Croissant bơ | 35.000 |
| Bánh ngọt | Bánh mì que | 25.000 |
| Nước ép | Nước cam | 50.000 |
| Nước ép | Sinh tố xoài | 55.000 |

Kho mẫu: Cà phê hạt 500g, Sữa tươi 1000ml, Đường 800g, Trà lá 400g, Đào ngâm 300g,
Bột mì 1000g, Bơ 500g, Cam 30 quả, Xoài 800g. Không tạo công thức món.

## 4. M0. Môi trường và health API

**Mục tiêu.** Backend Django kết nối được MySQL và trả health.

**Việc cần làm**

- Cấu trúc `server/config` và `server/cafe`.
- Đọc `.env`, cấu hình MySQL `cafe_tlu`.
- Đặt `LANGUAGE_CODE = "vi"` và `TIME_ZONE = "Asia/Ho_Chi_Minh"`.
- Thêm `rest_framework` vào `INSTALLED_APPS`.
- Tạo endpoint `GET /api/health/`.

**Đạt khi**

- `python manage.py check` không lỗi.
- `curl /api/health/` trả `{"status":"ok","database":"ok"}`.

**Kiểm thử:** A1-A2.

## 5. M1. Tài khoản và token

**Mục tiêu.** Ba vai trò hoạt động đúng quyền; tự đăng ký chờ ADMIN duyệt.

**Việc cần làm**

- Thêm model `User` kế thừa `AbstractUser`, có `role`, `full_name`, `phone`.
- Đặt `AUTH_USER_MODEL` trước lần migrate đầu tiên.
- Làm `/auth/login/`, `/auth/me/`, `/auth/refresh/`, `/auth/register/`.
- Làm quản lý tài khoản cho ADMIN và duyệt đăng ký.
- Khoá tài khoản hoặc đặt lại mật khẩu thì vô hiệu token cũ.

**Đạt khi**

- Ba tài khoản demo đăng nhập được; sai mật khẩu trả 401.
- Tài khoản chưa duyệt không đăng nhập được; ADMIN duyệt rồi đăng nhập được.
- STAFF gọi `/api/users/` trả 403; không token trả 401.
- Không thể khoá ADMIN cuối cùng.

**Kiểm thử:** A1-A8.

## 6. M2. Thực đơn

**Mục tiêu.** Quản lý loại món và món; tìm kiếm, lọc, ngừng bán đúng.

**Việc cần làm**

- Thêm `Category` và `MenuItem`.
- Làm CRUD cho QUẢN LÝ/ADMIN.
- Tìm kiếm `q`, lọc loại và khoảng giá, sắp xếp ổn định.
- NHÂN VIÊN chỉ đọc món đang bán.
- Bổ sung dữ liệu mẫu thực đơn.

**Đạt khi**

- QUẢN LÝ thêm, sửa, ngừng bán và bán lại món.
- NHÂN VIÊN chỉ đọc món đang bán; thao tác ghi trả 403.
- Tìm kiếm và lọc trả đúng kết quả.
- Không xoá được loại còn món; món đã dùng trong đơn cũ không bị xoá cứng.

**Kiểm thử:** B1-B5.

## 7. M3. Ca làm việc

**Mục tiêu.** Mở ca, đóng ca và chốt tiền mặt đúng.

**Việc cần làm**

- Thêm `Shift` với `opening_cash`, `closing_cash`, `expected_cash`,
  `cash_difference`.
- Làm `/shifts/current/`, `/shifts/open/`, `/shifts/{id}/close/`.
- Chặn hai ca OPEN của một người dùng.
- Chỉ chủ ca hoặc ADMIN đóng được ca.

**Đạt khi**

- Mở ca 100.000đ thành công; mở ca lần hai trả 409.
- Đóng ca chưa có đơn: tiền mặt dự kiến bằng tiền đầu ca, chênh lệch đúng.
- Người không phải chủ ca và không phải ADMIN không đóng được ca.

**Kiểm thử:** C1-C3.

## 8. M4. Đơn tại quầy

**Mục tiêu.** Giỏ món ở desktop; bấm thanh toán tạo đúng một đơn đã thanh toán.

**Việc cần làm**

- Thêm `Order` và `OrderItem`, không có trường giảm giá.
- Làm `POST /api/orders/` nhận danh sách món và thông tin thanh toán.
- Backend lấy giá hiện tại, tính tổng tiền và cấp số hoá đơn.
- Chỉ người có ca OPEN được tạo đơn.
- Không làm huỷ đơn, hoàn tiền hoặc sửa đơn sau khi tạo.

**Đạt khi**

- Đơn 2 Cà phê sữa và 1 Croissant bơ có tổng 115.000đ.
- Tiền mặt nhận 200.000đ trả tiền thừa 85.000đ.
- Chưa có ca OPEN thì POST trả 409.
- Mỗi lần POST thành công tạo đúng một Order và một số hoá đơn.
- Không còn endpoint huỷ, hoàn tiền hoặc sửa dòng món.

**Kiểm thử:** D1-D7.

## 9. M5. Kho và nhật ký

**Mục tiêu.** Quản lý nguyên liệu, điều chỉnh tồn thủ công và ghi nhật ký.

**Việc cần làm**

- Thêm `Ingredient` và `StockMovement`.
- Làm CRUD nguyên liệu và điều chỉnh tồn bằng `new_stock` kèm lý do.
- Thêm `AuditLog` và ghi các thao tác trọng yếu.
- Làm `/api/audit-logs/` cho QUẢN LÝ/ADMIN.

**Đạt khi**

- Điều chỉnh Sữa tươi từ 1000 lên 1200 tạo movement +200.
- Không cho tồn âm và có cảnh báo dưới ngưỡng.
- Bán một món không làm thay đổi tồn kho.
- STAFF không xem được kho hoặc nhật ký.

**Kiểm thử:** E1-E4, G1-G2.

## 10. M6. Báo cáo và Excel

**Mục tiêu.** Báo cáo doanh thu theo ngày, theo loại, món bán chạy và xuất Excel.

**Việc cần làm**

- Làm `/reports/summary/`, `/reports/revenue-by-day/`,
  `/reports/top-items/`, `/reports/by-category/`, `/reports/export/`.
- Lọc theo `paid_at` trong khoảng ngày Việt Nam.
- Xuất Excel bằng openpyxl.

**Đạt khi**

- Sau giao dịch mẫu, doanh thu là 115.000đ.
- Doanh thu ngày, theo loại và món bán chạy khớp đơn thật.
- STAFF gọi báo cáo trả 403.
- Excel mở được và số liệu khớp API.

**Kiểm thử:** F1-F5.

## 11. M7. Desktop lõi

**Mục tiêu.** Chạy được đăng nhập, mở ca, chọn món, thanh toán và lưu PDF.

**Việc cần làm**

- Tạo `desktop/api_client.py` dùng requests và token trong RAM.
- Làm màn hình đăng nhập, đăng ký, mở ca.
- Làm tab bán hàng: chọn món, giỏ món trong RAM, thanh toán.
- Làm tab lịch sử đơn và xuất hoá đơn PDF.
- Không lưu token ra tệp; không lưu giỏ món ra tệp.

**Đạt khi**

- Đăng nhập STAFF, mở ca và bán một đơn thành công.
- Sau thanh toán, giỏ món trống và lịch sử đơn có đơn mới.
- Xuất PDF mở được, tiếng Việt hiển thị đúng dấu.
- Đóng app trước khi thanh toán thì giỏ món mất.

**Kiểm thử:** C4-C5, D1-D5, H1-H4.

## 12. M8. Giao diện còn lại và đóng gói

**Mục tiêu.** Hoàn thiện giao diện theo vai trò và có bộ cài Windows.

**Việc cần làm**

- Làm tab Thực đơn, Kho, Báo cáo, Nhật ký, Tài khoản.
- Chỉ hiện tab theo vai trò.
- Build backend bằng PyInstaller trên Windows.
- Tạo `CafeTLU-Server.exe` và `CafeTLU.exe`.
- Dùng Inno Setup tạo bộ cài và shortcut khởi động.
- Chạy checklist kiểm thử trên Windows.

**Đạt khi**

- Mỗi vai trò chỉ thấy tab phù hợp.
- Bộ cài Windows chạy được; backend và desktop cùng hoạt động.
- Checklist không còn mục bắt buộc nào chưa đạt.
- Báo cáo có ảnh chụp đầy đủ.

**Kiểm thử:** G3-G8.

## 13. Nếu trễ tiến độ

- Hết ngày 1 mà M1-M2 chưa xong: dừng trang trí, chỉ làm API đúng checklist.
- Hết ngày 2 mà M4 chưa xong: bỏ tab phụ, giữ bán hàng và báo cáo.
- Không thêm lại bàn, khuyến mãi, huỷ, hoàn tiền, đơn nháp hoặc định lượng kho.
- Không cắt đăng nhập, thực đơn, ca, thanh toán, báo cáo hoặc đóng gói.
*** End Patch
