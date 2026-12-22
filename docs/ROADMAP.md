# Lộ trình tự phát triển CafeTLU 2.0

Cập nhật: 22/12/2026. Nền tảng: Windows 10/11 64-bit, một máy.

## 1. Cách dùng lộ trình

Mỗi mốc có mục tiêu, việc cần làm, điều kiện đạt và nhóm kiểm thử liên quan. Bạn tự
viết mã. Tôi đọc mã, kiểm tra bằng chứng, phản biện và gợi ý bước tiếp theo.

Sau mỗi mốc:

1. Chạy điều kiện đạt của mốc.
2. Commit phần đã đạt.
3. Gửi tôi đầu ra lệnh kiểm tra, danh sách tệp thay đổi và câu hỏi nếu có.
4. Với mốc giao diện, gửi thêm ảnh chụp màn hình.
5. Chỉ sang mốc sau khi mốc hiện tại đạt.

Nếu kẹt quá 30 phút, gửi lỗi đầy đủ, lệnh gây lỗi, đoạn mã liên quan và những gì đã
thử. Tôi sẽ đặt câu hỏi hoặc chỉ chỗ sửa, không viết mã thay bạn.

## 2. Thời gian

Lịch này cần khoảng 25 giờ làm tập trung, tương đương 3 ngày. Nếu chỉ có 2 ngày, giữ
các mốc M0 đến M6 và M8, gộp phần giao diện còn lại vào M7.

| Ngày | Mốc | Nội dung | Giờ |
|---|---|---|---:|
| Ngày 1 | M0 | Windows, Python, MySQL, Django, health | 0,5 |
| Ngày 1 | M1 | Tài khoản, token, quyền, tự đăng ký | 2,5 |
| Ngày 1 | M2 | Thực đơn và loại món | 2,5 |
| Ngày 1 | M3 | Ca làm việc | 2,5 |
| Ngày 2 | M4 | Đơn tại quầy, thanh toán, khuyến mãi | 4 |
| Ngày 2 | M5 | Kho và nhật ký | 2,5 |
| Ngày 2 | M6 | Báo cáo và Excel | 2,5 |
| Ngày 3 | M7 | Desktop: đăng nhập, giỏ món, thanh toán, PDF | 4 |
| Ngày 3 | M8 | Các tab còn lại, installer, kiểm thử, báo cáo | 4 |

Nếu máy phát triển là macOS, vẫn viết và kiểm thử API được, nhưng phải chuyển sang
máy Windows để build và kiểm tra bộ cài. PyInstaller không cross-compile.

## 3. Dữ liệu mẫu

Lệnh `python manage.py seed_demo` tạo dữ liệu sau và chạy lại được mà không nhân đôi.

### 3.1. Tài khoản

| Username | Vai trò | Mật khẩu |
|---|---|---|
| `admin` | ADMIN | `CafeTLU@2026` |
| `manager` | MANAGER | `CafeTLU@2026` |
| `staff` | STAFF | `CafeTLU@2026` |

Thêm một tài khoản `nhanvienmoi` chưa duyệt nếu cần kiểm thử luồng tự đăng ký.

### 3.2. Thực đơn

| Loại | Món | Giá VND |
|---|---|---:|
| Cà phê | Cà phê sữa | 40.000 |
| Cà phê | Cà phê đen | 35.000 |
| Trà | Trà đào | 45.000 |
| Trà | Trà xanh | 40.000 |
| Bánh ngọt | Croissant bơ | 35.000 |
| Bánh ngọt | Bánh mì que | 25.000 |
| Nước ép | Nước cam | 50.000 |
| Nước ép | Sinh tố xoài | 55.000 |

### 3.3. Kho và khuyến mãi

- Nguyên liệu: Cà phê hạt 500g, Sữa tươi 1000ml, Đường 800g, Trà lá 400g,
  Đào ngâm 300g, Bột mì 1000g, Bơ 500g, Cam 30 quả, Xoài 800g.
- Ngưỡng tối thiểu khoảng 15-20% tồn ban đầu.
- `CHAO2026`: giảm 10%, đơn tối thiểu 50.000đ, từ 2026-12-01 đến 2027-01-31, 50 lượt.
- `GIAM20K`: giảm 20.000đ, đơn tối thiểu 80.000đ, từ 2026-12-01 đến 2027-01-31, 100 lượt.

Không tạo bàn và không tạo công thức món.

## 4. M0. Chuẩn bị Windows

**Mục tiêu.** Có môi trường Python, MySQL, Django và endpoint health trên Windows.

**Việc cần làm**

- Cài Python 3.12 64-bit và MySQL 8 trên máy Windows đích.
- Tạo database `cafetlu`, user MySQL riêng, điền `.env`; tạo `.env.example`.
- Tạo `.venv`, cài Django, DRF, PyMySQL, python-dotenv, requests,
  matplotlib, openpyxl, reportlab, waitress, tzdata, pyinstaller.
- Tạo project `config` trong `backend/`, cấu hình MySQL, `AUTH_USER_MODEL`,
  `TIME_ZONE="Asia/Ho_Chi_Minh"` và `LANGUAGE_CODE="vi"`.
- Tạo endpoint `GET /api/health/` công khai trả trạng thái API và database.
- Tạo `.gitignore` cho `.venv/`, `.env`, `__pycache__/`, `*.pyc`, `build/`, `dist/`,
  `.pytest_cache/`.

**Đạt khi**

- `python manage.py check` không lỗi.
- `curl http://127.0.0.1:8000/api/health/` trả `database: ok`.
- `.env` không có trong `git status`.

**Kiểm thử:** A1, A2.

## 5. M1. Tài khoản, token, quyền và tự đăng ký

**Mục tiêu.** Ba vai trò đăng nhập đúng quyền; tài khoản tự đăng ký chờ ADMIN duyệt.

**Việc cần làm**

- Tạo app `accounts`, User kế thừa `AbstractUser` với `role`, `full_name`, `phone`.
- Đặt `AUTH_USER_MODEL` trước lần migrate đầu tiên.
- Bật `rest_framework.authtoken`. Làm `/auth/login/`, `/auth/me/`, `/auth/logout/`.
- Làm `POST /auth/register/` công khai, tạo User `is_active=false`, vai trò STAFF.
- Làm CRUD tài khoản cho ADMIN; duyệt bằng `PATCH is_active=true`; reset mật khẩu;
  khoá tài khoản.
- Khi khoá, reset mật khẩu hoặc logout, xoá token liên quan.
- Viết quyền `IsAdmin`, `IsManagerOrAdmin`.
- Tạo `seed_demo` cho ba tài khoản demo.
- Ghi AuditLog cho đăng nhập, đăng ký, duyệt và khoá tài khoản khi app audit có mặt.
  Nếu chưa làm audit ở mốc này, ghi nhận để bổ sung ở M5.

**Đạt khi**

- Ba tài khoản demo đăng nhập được; sai mật khẩu trả 401.
- Tài khoản tự đăng ký chưa đăng nhập được; ADMIN duyệt rồi đăng nhập được.
- STAFF gọi `/api/auth/users/` trả 403; không có token trả 401.
- ADMIN khoá STAFF làm token cũ trả 401; mở khoá đăng nhập lại được.
- Không thể khoá ADMIN cuối cùng.

**Kiểm thử:** A3-A9.

## 6. M2. Thực đơn

**Mục tiêu.** Quản lý loại món và món; tìm kiếm, lọc và ngừng bán đúng.

**Việc cần làm**

- Tạo app `cafe` với `Category` và `MenuItem`.
- Viết ViewSet và serializer. CRUD dành cho QUẢN LÝ/ADMIN.
- Tìm kiếm `q` theo tên hoặc mô tả; lọc `category`, `price_min`, `price_max`,
  `is_active`; sắp xếp ổn định.
- NHÂN VIÊN chỉ thấy món đang bán. Xoá món là đặt `is_active=false`.
- Bổ sung dữ liệu mẫu ở mục 3.2 vào `seed_demo`.

**Đạt khi**

- STAFF chỉ đọc món đang bán; POST/PATCH/DELETE trả 403.
- QUẢN LÝ thêm, sửa, ngừng bán và bán lại món.
- Tìm `cà phê` đúng; lọc loại và khoảng giá đúng.
- Không xoá được loại còn món; món đã dùng trong đơn cũ không bị xoá cứng.

**Kiểm thử:** B1-B5.

## 7. M3. Ca làm việc

**Mục tiêu.** Mở và đóng ca đúng; mỗi người chỉ có một ca OPEN.

**Việc cần làm**

- Thêm `Shift` vào `cafe`.
- Làm `/shifts/current/`, `/shifts/open/`, `/shifts/{id}/close/`.
- Mở ca khoá dòng User để chặn hai ca OPEN.
- Chủ ca đóng ca; ADMIN được đóng thay; QUẢN LÝ chỉ xem danh sách ca.
- Khi đóng ca, lưu `closing_cash`, `expected_cash`, `cash_difference` và `closed_at`.
- Tạo lỗi 409 khi mở ca lần hai hoặc đóng ca không phải ca OPEN.

**Đạt khi**

- Mở ca 100.000đ; mở lần hai trả 409.
- Chưa có ca OPEN, `/shifts/current/` trả `null`.
- Đóng ca với tiền mặt thực đếm; response có tiền mặt dự kiến và chênh lệch.
- Không thể đóng ca của người khác nếu không phải ADMIN.

**Kiểm thử:** C1-C3.

## 8. M4. Đơn tại quầy, thanh toán, khuyến mãi

**Mục tiêu.** Giỏ món ở desktop; bấm thanh toán tạo đúng một đơn đã thanh toán; mã
khuyến mãi và giảm giá trực tiếp hoạt động.

**Việc cần làm**

- Thêm `PromotionCode`, `Order`, `OrderItem`.
- Làm `POST /api/orders/` nhận `items`, phương thức, tiền nhận, mã hoặc giảm tay.
- Kiểm tra người dùng có ca OPEN; món đang bán; quantity dương; items không rỗng.
- Lấy giá từ DB, tính subtotal; không nhận giá hoặc tổng tiền từ client.
- Áp mã hoặc giảm trực tiếp; một nguồn giảm duy nhất; tăng `used_count` khi thành công.
- Sinh `invoice_number` dạng `INV-YYYYMMDD-000001`; lưu `paid_at`.
- Làm `GET /api/orders/`, `GET /api/orders/{id}/`; nhân viên chỉ thấy đơn của mình.
- Không làm endpoint mở đơn nháp, sửa dòng, huỷ hoặc hoàn tiền.
- Thêm dữ liệu mẫu khuyến mãi.

**Đạt khi**

- Chưa mở ca, POST `/api/orders/` trả 409.
- Đơn 2 Cà phê sữa và 1 Croissant bơ: subtotal 115.000đ.
- Dùng `CHAO2026`: giảm 11.500đ, total 103.500đ.
- Tiền mặt nhận 200.000đ: tiền thừa 96.500đ; chuyển khoản không cần tiền thừa.
- Mã sai hoặc hết hạn trả 400; mã và giảm tay cùng lúc trả 400.
- STAFF gửi giảm tay trả 403.
- Mỗi request thành công tạo đúng một Order; bấm hai lần không tạo hai đơn nếu nút
  thanh toán đã bị khoá.
- Không có trạng thái OPEN; đơn tạo xong là đơn đã thanh toán.

**Kiểm thử:** D1-D11.

## 9. M5. Kho và nhật ký

**Mục tiêu.** Quản lý tồn kho thủ công và ghi nhật ký thao tác.

**Việc cần làm**

- Tạo app `inventory` với `Ingredient`, `StockMovement`.
- Làm CRUD nguyên liệu, điều chỉnh tồn bằng `new_stock` và `reason`, xem lịch sử.
- Khi điều chỉnh, tính `delta = new_stock - current_stock`; lưu StockMovement và cập
  nhật tồn trong cùng transaction.
- Không làm công thức món, không tự trừ kho khi bán.
- Tạo app `audit` với `AuditLog`, ghi các sự kiện đăng nhập, đăng ký, duyệt, sửa thực
  đơn, khuyến mãi, kho, ca và tạo đơn.
- Làm `GET /api/audit-logs/` cho QUẢN LÝ/ADMIN.
- Không ghi mật khẩu hoặc token vào mô tả.

**Đạt khi**

- Điều chỉnh Sữa tươi 1000 lên 1200 tạo movement +200.
- Tồn dưới ngưỡng hiện cảnh báo; không cho tồn âm.
- Mọi thay đổi đơn, kho, tài khoản quan trọng có AuditLog.
- STAFF gọi audit hoặc kho trả 403.

**Kiểm thử:** E1-E5, G1-G3.

## 10. M6. Báo cáo và Excel

**Mục tiêu.** Báo cáo đúng doanh thu, món bán chạy, biểu đồ và tệp Excel.

**Việc cần làm**

- Viết service báo cáo trong `cafe/services.py`.
- Lọc theo `paid_at` trong khoảng ngày Việt Nam.
- `GET /api/reports/summary/` trả doanh thu, số đơn, trung bình, giảm giá, doanh thu
  tiền mặt, chuyển khoản và doanh thu ngày.
- `GET /api/reports/top-items/` gom theo tên món snapshot, số lượng và doanh thu.
- `GET /api/reports/export.xlsx` tạo ba sheet bằng openpyxl.
- Viết thêm endpoint trống nếu không có dữ liệu; không trả lỗi 500.

**Đạt khi**

- Sau giao dịch mẫu: doanh thu 103.500đ, 1 đơn, giảm 11.500đ.
- Đổi khoảng ngày làm số liệu đổi đúng.
- Top món: Cà phê sữa 2, Croissant bơ 1.
- Excel mở được, có ba sheet và số khớp API.
- STAFF gọi báo cáo trả 403.

**Kiểm thử:** F1-F5.

## 11. M7. Desktop lõi

**Mục tiêu.** Chạy được luồng đăng nhập, mở ca, chọn món, thanh toán, xem hoá đơn
và lưu PDF.

**Việc cần làm**

- Tạo `desktop/api.py`, `desktop/config.py`, `desktop/app.py`.
- Dùng Tk/ttk với style nền sáng tự định nghĩa; làm màn hình đăng nhập và đăng ký.
- Sau đăng nhập, dựng tab theo vai trò.
- Làm tab Bán hàng: danh sách món, giỏ món trong RAM, sửa số lượng, ghi chú, tổng
  tạm tính, nút thanh toán.
- Hộp thoại thanh toán: CASH hoặc BANK_TRANSFER, tiền nhận, mã, giảm tay.
- Gửi một request `POST /orders/`; khoá nút trong lúc gửi; thành công thì xoá giỏ,
  hiện hoá đơn, cho lưu PDF.
- Làm khu vực mở ca, đóng ca. Nếu chưa có ca, chặn thanh toán và hướng dẫn mở ca.
- Tạo PDF bằng ReportLab với font DejaVuSans.
- Gặp 401 thì quay về đăng nhập; gặp lỗi hiển thị thông báo tiếng Việt.

**Đạt khi**

- Đăng nhập STAFF, mở ca 100.000đ, mở app không lỗi.
- Thêm 2 Cà phê sữa và 1 Croissant bơ; thanh toán CASH 200.000đ.
- Hoá đơn hiện 115.000đ, giảm 11.500đ, còn 103.500đ, thừa 96.500đ.
- Lưu PDF và mở được, tiếng Việt có dấu.
- Sau thanh toán giỏ trống; lịch sử đơn có đơn mới.
- Chưa mở ca thì không gửi được thanh toán.

**Kiểm thử:** C4-C6, D1-D5, G4-G6.

## 12. M8. Các tab còn lại, installer, kiểm thử, báo cáo

**Mục tiêu.** Ứng dụng đủ màn hình theo vai trò, cài được trên Windows và có bằng
chứng nộp bài.

**Việc cần làm**

- Tab Thực đơn cho QUẢN LÝ/ADMIN: tìm kiếm, lọc, thêm, sửa, ngừng bán.
- Tab Kho: danh sách, điều chỉnh tồn, lịch sử.
- Tab Nhật ký cho QUẢN LÝ/ADMIN.
- Tab Báo cáo: biểu đồ matplotlib, bảng tổng hợp, nút xuất Excel.
- Tab Tài khoản: danh sách, tạo, sửa, duyệt, khoá, reset mật khẩu.
- Tab Lịch sử đơn: lọc ngày, xem chi tiết, mở PDF nếu đã lưu.
- Sửa lỗi giao diện: font, khoảng cách, bảng cuộn, nút không bị cắt.
- Tạo `server_main.py` dùng Waitress, chạy migration khi khởi động.
- Build `CafeTLU-Server.exe` và `CafeTLU.exe` bằng PyInstaller trên Windows.
- Tạo `installer/cafetlu.iss` với Inno Setup; tạo shortcut khởi động server rồi desktop.
- Chạy toàn bộ [TEST_CHECKLIST.md](TEST_CHECKLIST.md).
- Chụp ảnh các bước chính, viết báo cáo theo mẫu, ghi rõ giới hạn.
- Kiểm tra app khi backend chưa chạy; hiển thị lỗi hướng dẫn thay vì treo.

**Đạt khi**

- `staff` không thấy tab quản lý; `manager` thấy Kho, Báo cáo, Nhật ký; `admin` thấy
  cả Tài khoản.
- ADMIN duyệt được tài khoản tự đăng ký.
- Báo cáo và Excel đúng.
- Cài installer trên Windows, chạy shortcut, đăng nhập, bán hàng, lưu PDF, đóng ca.
- Không có mật khẩu thật trong mã nguồn, báo cáo hoặc installer.

**Kiểm thử:** G7-G9.

## 13. Phần mở rộng

Ba phần mở rộng đã chốt nằm ngay trong các mốc:

- Tự đăng ký chờ duyệt ở M1, giao diện duyệt ở M8.
- AuditLog ở M5, giao diện xem ở M8.
- Hoá đơn PDF ở M7.

Không thêm ảnh món, sao lưu, phục hồi hoặc cổng thanh toán trong phạm vi này.

## 14. Nếu trễ tiến độ

- Hết ngày 1 mà M1-M3 chưa xong: dừng mọi trang trí, chỉ làm API và kiểm tra bằng curl.
- Hết ngày 2 mà checkout chưa xong: cắt giao diện quản lý, giữ bán hàng, ca, báo cáo.
- Hết ngày 2 mà desktop chưa chạy: bỏ tab phụ, chỉ giữ đăng nhập, bán hàng, hoá đơn.
- Không cắt: đăng nhập, thực đơn, ca, checkout, báo cáo, đóng gói.
- Không thêm lại bàn, đơn nháp, huỷ, hoàn tiền hoặc định lượng kho để "cho đẹp".

## 15. Những điều nên tránh

- Không tạo `DiningTable`, `table`, `service_type` hoặc API `/tables/`.
- Không để client tự tính tổng tiền rồi gửi lên server.
- Không lưu giỏ món trên server.
- Không thêm trạng thái OPEN cho Order.
- Không thêm huỷ đơn hoặc hoàn tiền khi chưa thống nhất lại.
- Không trừ kho tự động; kho chỉ là số liệu quản lý thủ công.
- Không build installer trên macOS rồi mong chạy trên Windows.
- Không cam kết bộ cài tự cài MySQL; MySQL cài riêng.
- Không commit `.env` hoặc mật khẩu thật.
- Không làm installer trước khi backend và desktop chạy ổn định.

## 16. Bắt đầu ngay

Làm M0 trên máy Windows đích. Khi xong, gửi:

1. Phiên bản Windows, Python, MySQL.
2. Kết quả `python manage.py check`.
3. Kết quả `GET /api/health/`.
4. Cây thư mục và lỗi gặp phải.

Tôi sẽ kiểm tra M0 trước khi bạn sang M1.
