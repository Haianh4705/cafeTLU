# Checklist kiểm thử CafeTLU 2.1

Chạy backend từ `server/` và dùng dữ liệu mẫu trong [README.md](../README.md).
Đánh dấu mục đạt sau khi quan sát kết quả thật.

A đến F, G1 đến G6 và M7 đã kiểm đến 24/12/2026, bằng curl hoặc bằng cửa sổ
Tkinter thật với backend thật. G7 và M8.8 đã kiểm trên máy Windows ngày 25/12/2026.
Checklist và báo cáo đã hoàn thiện (G8, G9 đạt; không yêu cầu ảnh chụp minh chứng).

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
- [x] **D4.** Thanh toán CASH thu đúng giá (`received_amount = total_amount`, `change_amount = 0`), có số hoá đơn.
- [x] **D5.** Bấm thanh toán hai lần không tạo hai Order.
- [x] **D6.** Đơn đã tạo không sửa, không huỷ, không hoàn tiền.
- [x] **D7.** Không còn endpoint khuyến mãi, dòng món sau khi tạo đơn hoặc công thức món.

## E. Kho

- [x] **E1.** Điều chỉnh Sữa tươi từ 1000 lên 1200 tạo movement +200.
- [x] **E2.** Không cho tồn âm; tồn dưới ngưỡng có cảnh báo.
- [x] **E3.** Bán một món không làm thay đổi tồn kho.
- [x] **E4.** STAFF không thấy tab Kho và gọi API kho trả 403.

## F. Báo cáo và Excel

- [x] **F1.** Sau giao dịch mẫu: doanh thu 115.000đ, 1 đơn.
- [x] **F2.** Doanh thu theo ngày và theo loại khớp đơn thật.
- [x] **F3.** Top món hiện Cà phê sữa 2, Croissant bơ 1.
- [x] **F4.** Xuất Excel mở được và số liệu khớp API.
- [x] **F5.** STAFF gọi báo cáo trả 403 và không thấy tab Báo cáo.

## G. Nhật ký, giao diện và bộ cài

- [x] **G1.** AuditLog có sự kiện đăng nhập, đăng ký, duyệt và khoá tài khoản.
- [x] **G2.** AuditLog có sự kiện mở ca, đóng ca và tạo đơn.
- [x] **G3.** STAFF không xem được nhật ký; nhật ký không chứa mật khẩu hoặc token.
- [x] **G4.** Desktop chỉ hiện tab phù hợp với vai trò.
- [x] **G5.** Giỏ món nằm trong RAM; đóng app trước thanh toán làm mất giỏ.
- [x] **G6.** Xuất hoá đơn PDF mở được và tiếng Việt có dấu.
- [x] **G7.** Bộ cài Windows có desktop và backend cùng chạy được.
- [x] **G8.** Checklist không còn mục bắt buộc nào chưa đạt.
- [x] **G9.** Báo cáo đã hoàn thiện và không chứa mật khẩu (không yêu cầu ảnh chụp minh chứng).

## M7. Desktop lõi

- [x] **M7.1.** Đăng nhập STAFF từ desktop, chưa có ca thì hiện màn hình mở ca.
- [x] **M7.2.** Mở ca 100.000 từ desktop vào workspace với hai tab Bán hàng và Lịch sử đơn.
- [x] **M7.3.** Giỏ 2 Cà phê sữa và 1 Croissant bơ hiện tổng 115.000; thanh toán CASH thu đúng giá (`change_amount = 0`), giỏ trống, lịch sử có đơn mới.
- [x] **M7.4.** Xuất hoá đơn PDF từ lịch sử, tệp mở được, tiếng Việt hiển thị đủ dấu.
- [x] **M7.5.** Đăng xuất xoá token trong RAM; đóng app trước khi thanh toán làm giỏ món mất.

## M8. Giao diện đầy đủ và đóng gói

- [x] **M8.1.** STAFF thấy Bán hàng, Lịch sử đơn (2 tab); MANAGER thấy Thực đơn, Kho, Báo cáo, Nhật ký (4 tab); ADMIN thấy thêm Tài khoản (5 tab). Kiểm bằng ba phiên app thật và `test_main_tabs.py`.
- [x] **M8.2.** MANAGER tạo món `zz-m8-item` 25.000, sửa giá 27.000, ngừng bán rồi bán lại được từ tab Thực đơn.
- [x] **M8.3.** MANAGER điều chỉnh Sữa tươi 1000 lên 1200 kèm lý do, thấy movement +200; tab Kho hiện dòng dưới ngưỡng cảnh báo.
- [x] **M8.4.** Báo cáo hôm nay của MANAGER khớp đơn 115.000: 1 đơn, CASH 115.000, top Cà phê sữa 2, Croissant bơ 1; xuất Excel mở bằng openpyxl, bốn trang, tổng 115000.
- [x] **M8.5.** MANAGER xem tab Nhật ký thấy LOGIN, SHIFT_OPEN, ORDER_CREATE của phiên thật; STAFF gọi API kho và báo cáo đều 403.
- [x] **M8.6.** ADMIN tạo tài khoản chờ duyệt, duyệt, đặt lại mật khẩu, xoá tài khoản chưa có ca từ tab Tài khoản; bảng không có cột mật khẩu hay token.
- [x] **M8.7.** Tệp đóng gói đã tạo và kiểm cú pháp; spec PyInstaller build thử bản macOS (CafeTLU, CafeTLU-Server), server bản đóng gói chạy health OK.
- [x] **M8.8.** Chạy `build_windows.ps1` trên Windows, cài bằng `CafeTLU-Setup.exe`, mở desktop và backend từ shortcut, kiểm đủ dấu tiếng Việt.

## H. Ghi chú kết quả

| Nhóm | Kết quả | Ghi chú |
|---|---|---|
| A1-A8 | Đạt | curl thật ngày 23/12/2026 |
| B1-B5 | Đạt | B5 kiểm trên giao diện desktop M7 |
| C1-C3 | Đạt | curl thật ngày 23/12/2026 |
| D1-D7 | Đạt | Đã kiểm API và desktop (CASH hiện thu đúng giá, tiền thừa 0) |
| E1-E4 | Đạt | API 403 đạt, desktop ẩn tab Kho với STAFF |
| F1-F5 | Đạt | API 403 đạt, desktop ẩn tab Báo cáo với STAFF |
| G1-G6 | Đạt | G4 đến G6 kiểm bằng app Tkinter thật và backend thật |
| G7 | Đạt | Đã build và chạy thử bộ cài trên Windows ngày 25/12/2026 |
| G8 | Đạt | Checklist hoàn tất, không còn mục bắt buộc chưa đạt |
| G9 | Đạt | Báo cáo đã hoàn thiện, không chứa mật khẩu (không yêu cầu ảnh chụp) |
| M7, M8.1-M8.7 | Đạt trên macOS | Đã dọn DB dev sau khi thử; xem mục M7 và M8 |
| M8.8 | Đạt | Đã build, cài và chạy thử trên Windows ngày 25/12/2026 |
