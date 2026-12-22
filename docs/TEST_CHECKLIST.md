# Checklist kiểm thử thủ công CafeTLU 2.0

Chạy trên Windows với backend và desktop đang chạy, dùng dữ liệu mẫu trong
[ROADMAP.md](ROADMAP.md), mục 3. Đánh dấu mục đạt sau khi quan sát kết quả thật.

## A. Nền và tài khoản

- [ ] **A1.** `GET /api/health/` trả `{"status":"ok","database":"ok"}`.
- [ ] **A2.** `python manage.py check` không có lỗi.
- [ ] **A3.** Đăng nhập `admin`, `manager`, `staff` đều vào được; tên và vai trò đúng.
- [ ] **A4.** Sai mật khẩu hoặc tài khoản không tồn tại không vào được; lỗi rõ ràng.
- [ ] **A5.** Tự đăng ký `nhanvienmoi`; tài khoản chưa đăng nhập được và hiện trạng thái chờ duyệt.
- [ ] **A6.** ADMIN duyệt `nhanvienmoi`; tài khoản đăng nhập được với vai trò NHÂN VIÊN.
- [ ] **A7.** STAFF gọi API quản lý tài khoản trả 403; không token trả 401.
- [ ] **A8.** ADMIN khoá STAFF làm token cũ trả 401; đăng nhập lại trả 403; mở khoá đăng nhập được.
- [ ] **A9.** Không thể khoá hoặc hạ vai trò ADMIN đang hoạt động cuối cùng.

## B. Thực đơn

- [ ] **B1.** STAFF chỉ thấy món đang bán; tìm `cà phê` ra đúng món.
- [ ] **B2.** QUẢN LÝ thêm món, sửa giá, ngừng bán rồi bán lại; STAFF không thấy món ngừng bán.
- [ ] **B3.** Tìm kiếm kết hợp lọc loại và khoảng giá trả đúng, không nhân đôi món.
- [ ] **B4.** Không xoá được loại còn món; xoá món là ngừng bán, dữ liệu đơn cũ giữ nguyên.
- [ ] **B5.** Giao diện không còn tab bàn; API không còn `/tables/`; luồng bán không hỏi bàn.

## C. Ca và tạo đơn tại quầy

- [ ] **C1.** Ban đầu `/shifts/current/` trả `null`; mở ca 100.000đ thành công; mở ca lần hai trả 409.
- [ ] **C2.** Đóng ca khi chưa có đơn: tiền mặt dự kiến bằng tiền đầu ca, chênh lệch đúng.
- [ ] **C3.** Không đóng được ca của người khác nếu không phải ADMIN.
- [ ] **C4.** Chưa mở ca thì bấm thanh toán bị chặn, không tạo Order.
- [ ] **C5.** Giỏ món nằm trên desktop; chưa bấm thanh toán thì chưa có Order trong database.
- [ ] **C6.** Bấm thanh toán thành công tạo đúng một Order; giỏ trống; lịch sử đơn có đơn mới.
- [ ] **C7.** Đóng app trước khi thanh toán làm mất giỏ; không có đơn nháp trên server.

## D. Thanh toán và khuyến mãi

- [ ] **D1.** Đơn 2 Cà phê sữa và 1 Croissant bơ có subtotal 115.000đ.
- [ ] **D2.** Thanh toán CASH nhận 200.000đ: tổng 115.000đ, tiền thừa 85.000đ, có số hoá đơn.
- [ ] **D3.** Thanh toán BANK_TRANSFER không cần tiền thừa; hoá đơn hiện đúng phương thức.
- [ ] **D4.** Dùng `CHAO2026` trên đơn 115.000đ: giảm 11.500đ, còn 103.500đ; `used_count` tăng 1.
- [ ] **D5.** Mã hết hạn, bị tắt, hết lượt hoặc chưa đủ đơn tối thiểu trả 400.
- [ ] **D6.** Một đơn không dùng đồng thời mã và giảm tay; gửi cả hai trả 400.
- [ ] **D7.** QUẢN LÝ nhập giảm tay hợp lệ; STAFF gửi giảm tay trả 403.
- [ ] **D8.** Nhận tiền mặt ít hơn tổng trả 400; không tạo Order.
- [ ] **D9.** Bấm thanh toán hai lần không tạo hai Order; nút bị khoá sau lần đầu.
- [ ] **D10.** Ca có đơn CASH 103.500đ và mở ca 100.000đ: tiền mặt dự kiến 203.500đ; đóng với 203.500đ cho chênh lệch 0.
- [ ] **D11.** Không còn nút hoặc API huỷ đơn, hoàn tiền; đơn đã tạo không sửa được.

## E. Kho

- [ ] **E1.** Điều chỉnh Sữa tươi từ 1000 lên 1200 tạo StockMovement +200.
- [ ] **E2.** Tồn dưới ngưỡng hiện cảnh báo; không cho nhập tồn âm.
- [ ] **E3.** Danh sách lịch sử tồn hiện đúng người, thời gian, lý do và delta.
- [ ] **E4.** STAFF không thấy tab Kho và gọi API kho trả 403.
- [ ] **E5.** Bán một món không làm thay đổi tồn kho; màn hình kho không có công thức món.

## F. Báo cáo và Excel

- [ ] **F1.** Sau giao dịch mẫu: doanh thu 103.500đ, 1 đơn, giảm giá 11.500đ.
- [ ] **F2.** Đổi khoảng ngày làm số liệu đổi đúng; không có đơn ngoài khoảng.
- [ ] **F3.** Top món hiện Cà phê sữa 2, Croissant bơ 1; doanh thu món khớp giá bán.
- [ ] **F4.** Xuất Excel mở được, có ba sheet: Tổng hợp, Doanh thu theo ngày, Món bán chạy.
- [ ] **F5.** STAFF gọi báo cáo hoặc Excel trả 403 và không thấy tab Báo cáo.

## G. Nhật ký, PDF, giao diện và bộ cài

- [ ] **G1.** AuditLog có sự kiện đăng nhập, tự đăng ký, duyệt và khoá tài khoản.
- [ ] **G2.** AuditLog có sự kiện mở ca, đóng ca, tạo đơn, điều chỉnh kho.
- [ ] **G3.** STAFF không xem được nhật ký; nhật ký không chứa mật khẩu hoặc token.
- [ ] **G4.** Lưu hoá đơn PDF và mở được bằng trình đọc PDF.
- [ ] **G5.** PDF có đúng số hoá đơn, món, giảm giá, tổng, tiền nhận và tiền thừa.
- [ ] **G6.** Tiếng Việt trong PDF hiển thị đúng dấu.
- [ ] **G7.** STAFF chỉ thấy Bán hàng và Lịch sử; QUẢN LÝ thấy thêm Thực đơn, Kho, Báo cáo, Nhật ký; ADMIN thấy thêm Tài khoản.
- [ ] **G8.** Cài installer trên Windows; shortcut khởi động server và desktop; đăng nhập và bán một đơn thành công.
- [ ] **G9.** Mở app khi backend chưa chạy hiện thông báo hướng dẫn, không treo; có đủ ảnh và báo cáo.

## H. Ghi chú kết quả

Ghi ngày kiểm tra, người kiểm tra, mục chưa đạt và ảnh chụp tương ứng.

| Nhóm | Kết quả | Ghi chú |
|---|---|---|
| A1-A9 |  |  |
| B1-B5 |  |  |
| C1-C7 |  |  |
| D1-D11 |  |  |
| E1-E5 |  |  |
| F1-F5 |  |  |
| G1-G9 |  |  |
