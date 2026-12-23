# Checklist kiểm thử CafeTLU 2.1

Chạy backend từ `server/` và dùng dữ liệu mẫu trong [ROADMAP.md](ROADMAP.md), mục 3.
Đánh dấu mục đạt sau khi quan sát kết quả thật.

A, B, C, D, E1 đến E3, F1 đến F4, G1 đến G3, G5, G6 và M7 đã kiểm đến
23/12/2026, bằng curl hoặc bằng cửa sổ Tkinter thật. E4 và F5 còn chờ tab Kho và
Báo cáo ở M8 nên chưa tích dù phần API của chúng đã đạt 403.

## A. Nền và tài khoản

- [x] **A1.** `GET /api/health/` trả `{"status":"ok","database":"ok"}`.
- [x] **A2.** `python manage.py check` không có lỗi.
- [x] **A3.** Đăng nhập `admin`, `manager`, `staff` đều vào được; vai trò đúng.
- [x] **A4.** Sai mật khẩu hoặc tài khoản không tồn tại không vào được.
- [x] **A5.** Tự đăng ký `nhanvienmoi`; tài khoản chưa đăng nhập được.
- [x] **A6.** ADMIN duyệt `nhanvienmoi`; tài khoản đăng nhập được.
- [x] **A7.** STAFF gọi `/api/users/` trả 403; không token trả 401.
- [x] **A8.** ADMIN khoá STAFF làm token cũ trả 401; không thể khoá ADMIN cuối cùng.

## B. Thực đơn

- [x] **B1.** STAFF chỉ thấy món đang bán; tìm `cà phê` ra đúng món.
- [x] **B2.** QUẢN LÝ thêm món, sửa giá, ngừng bán rồi bán lại.
- [x] **B3.** Lọc loại và khoảng giá trả đúng; không nhân đôi món.
- [x] **B4.** Không xoá được loại còn món; món đã dùng trong đơn cũ không bị xoá cứng.
- [x] **B5.** Giao diện và API không còn chức năng bàn hoặc khuyến mãi.

## C. Ca làm việc

- [x] **C1.** Mở ca 100.000đ thành công; mở ca lần hai trả 409.
- [x] **C2.** Đóng ca chưa có đơn: tiền mặt dự kiến bằng tiền đầu ca, chênh lệch đúng.
- [x] **C3.** Không chủ ca và không phải ADMIN không đóng được ca.

## D. Đơn tại quầy

- [x] **D1.** Chưa mở ca thì thanh toán trả 409 và không tạo Order.
- [x] **D2.** Giỏ món nằm trên desktop; chưa bấm thanh toán thì chưa có Order.
- [x] **D3.** Đơn 2 Cà phê sữa và 1 Croissant bơ có tổng 115.000đ.
- [x] **D4.** Thanh toán CASH nhận 200.000đ: tiền thừa 85.000đ, có số hoá đơn.
- [x] **D5.** Bấm thanh toán hai lần không tạo hai Order.
- [x] **D6.** Đơn đã tạo không sửa, không huỷ, không hoàn tiền.
- [x] **D7.** Không còn endpoint khuyến mãi, dòng món sau khi tạo đơn hoặc công thức món.

## E. Kho

- [x] **E1.** Điều chỉnh Sữa tươi từ 1000 lên 1200 tạo movement +200.
- [x] **E2.** Không cho tồn âm; tồn dưới ngưỡng có cảnh báo.
- [x] **E3.** Bán một món không làm thay đổi tồn kho.
- [ ] **E4.** STAFF không thấy tab Kho và gọi API kho trả 403.

## F. Báo cáo và Excel

- [x] **F1.** Sau giao dịch mẫu: doanh thu 115.000đ, 1 đơn.
- [x] **F2.** Doanh thu theo ngày và theo loại khớp đơn thật.
- [x] **F3.** Top món hiện Cà phê sữa 2, Croissant bơ 1.
- [x] **F4.** Xuất Excel mở được và số liệu khớp API.
- [ ] **F5.** STAFF gọi báo cáo trả 403 và không thấy tab Báo cáo.

## G. Nhật ký, giao diện và bộ cài

- [x] **G1.** AuditLog có sự kiện đăng nhập, đăng ký, duyệt và khoá tài khoản.
- [x] **G2.** AuditLog có sự kiện mở ca, đóng ca và tạo đơn.
- [x] **G3.** STAFF không xem được nhật ký; nhật ký không chứa mật khẩu hoặc token.
- [ ] **G4.** Desktop chỉ hiện tab phù hợp với vai trò.
- [x] **G5.** Giỏ món nằm trong RAM; đóng app trước thanh toán làm mất giỏ.
- [x] **G6.** Xuất hoá đơn PDF mở được và tiếng Việt có dấu.
- [ ] **G7.** Bộ cài Windows có desktop và backend cùng chạy được.
- [ ] **G8.** Checklist không còn mục bắt buộc nào chưa đạt.
- [ ] **G9.** Báo cáo có ảnh chụp đủ bước và không chứa mật khẩu.

## M7. Desktop lõi

- [x] **M7.1.** Đăng nhập STAFF từ desktop, chưa có ca thì hiện màn hình mở ca.
- [x] **M7.2.** Mở ca 100.000 từ desktop vào workspace với hai tab Bán hàng và Lịch sử đơn.
- [x] **M7.3.** Giỏ 2 Cà phê sữa và 1 Croissant bơ hiện tổng 115.000; thanh toán CASH nhận 200.000 báo tiền thừa 85.000, giỏ trống, lịch sử có đơn mới.
- [x] **M7.4.** Xuất hoá đơn PDF từ lịch sử, tệp mở được, tiếng Việt hiển thị đủ dấu.
- [x] **M7.5.** Đăng xuất xoá token trong RAM; đóng app trước khi thanh toán làm giỏ món mất.

## H. Ghi chú kết quả

| Nhóm | Kết quả | Ghi chú |
|---|---|---|
| A1-A8 | Đạt | curl thật ngày 23/12/2026 |
| B1-B5 | Đạt | B5 kiểm trên giao diện desktop M7 |
| C1-C3 | Đạt | curl thật ngày 23/12/2026 |
| D1, D3-D7 | Đạt | D2 chờ desktop M7 |
| E1-E3 | Đạt | E4 phần API 403 đạt, tab chờ M7 |
| F1-F4 | Đạt | F5 phần API 403 đạt, tab chờ M7 |
| G1-G3, G5, G6 | Đạt | G5, G6 kiểm bằng app Tkinter thật |
| G4, G7-G9 | Chờ M8 | Tab theo vai trò, bộ cài Windows, ảnh chụp báo cáo |
| M7.1-M7.5 | Đạt | Chạy app thật với backend thật, dọn DB sau khi thử |
