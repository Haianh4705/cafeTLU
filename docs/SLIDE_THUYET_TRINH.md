# Bộ khung slide thuyết trình CafeTLU 2.1

Thời lượng mục tiêu: 5 đến 7 phút, tổng khoảng 6 phút 5 giây cho 11 slide.

## Phân bổ thời gian

| Slide | Nội dung | Thời lượng |
|---|---|---:|
| 1 | Mở đầu | 20 giây |
| 2 | Mục tiêu và phạm vi | 30 giây |
| 3 | Kiến trúc hệ thống | 45 giây |
| 4 | Công nghệ và dữ liệu | 30 giây |
| 5 | Phân quyền ba vai trò | 30 giây |
| 6 | Ca làm việc và bán hàng | 50 giây |
| 7 | Kho và nhật ký | 30 giây |
| 8 | Báo cáo, PDF, Excel | 35 giây |
| 9 | Đóng gói Windows | 35 giây |
| 10 | Kiểm thử | 25 giây |
| 11 | Hạn chế, hướng phát triển, kết luận | 35 giây |

## Slide 1. Giới thiệu đề tài

**Nội dung trên slide**
- Tên đề tài: Xây dựng ứng dụng quản lý quán cà phê CafeTLU 2.1
- Học phần: Phát triển phần mềm Python
- Sinh viên thực hiện, giảng viên hướng dẫn
- Một dòng mô tả: ứng dụng desktop kết nối backend Django REST API và MySQL

**Cách nói**
“Em xin giới thiệu đồ án xây dựng ứng dụng quản lý quán cà phê CafeTLU. Ứng dụng gồm một backend Django REST API dùng MySQL và một ứng dụng desktop Tkinter, phục vụ ba nhóm người dùng là quản trị viên, quản lý và nhân viên bán hàng.”

## Slide 2. Mục tiêu và phạm vi

**Nội dung trên slide**
- Quản lý tài khoản, đăng ký chờ duyệt, phân quyền ba vai trò
- Quản lý thực đơn, ca làm việc, bán hàng, hoá đơn PDF
- Quản lý kho nguyên liệu, nhật ký thao tác
- Báo cáo doanh thu, biểu đồ và xuất Excel
- Không có khuyến mãi, bàn, đơn nháp, huỷ đơn hoặc tự trừ kho

**Cách nói**
“Mục tiêu của em là xây dựng một ứng dụng đủ các nghiệp vụ cơ bản của quán cà phê nhưng giữ mô hình dữ liệu gọn. Mỗi đơn hàng được xem là đơn đã thanh toán, không có trạng thái nháp hay huỷ. Kho chỉ điều chỉnh thủ công để tránh phụ thuộc vào công thức món.”

## Slide 3. Kiến trúc hệ thống

**Nội dung trên slide**
- Desktop Tkinter gọi HTTP/JSON tới backend
- Backend Django REST Framework xử lý nghiệp vụ và xác thực token
- MySQL lưu dữ liệu
- Cả ba thành phần chạy trên cùng một máy, backend nghe tại `127.0.0.1:8000`
- Sơ đồ đơn giản: Desktop → API → MySQL

**Cách nói**
“Em tách ứng dụng thành hai phần. Desktop chỉ lo giao diện, giỏ món và gọi API. Backend giữ toàn bộ quy tắc nghiệp vụ và kiểm tra quyền độc lập với giao diện. Nhờ vậy mọi thao tác đều đi qua một chỗ, và sau này có thể thay giao diện mà không phải viết lại nghiệp vụ.”

## Slide 4. Công nghệ và dữ liệu

**Nội dung trên slide**
- Backend: Python 3.12, Django 5.2, Django REST Framework, MySQL 8.4
- Desktop: Tkinter, ttkbootstrap, requests, matplotlib, ReportLab
- Excel: openpyxl
- Đóng gói: PyInstaller, Inno Setup, Waitress
- Các bảng chính: User, Category, MenuItem, Shift, Order, OrderItem, Ingredient, StockMovement, AuditLog

**Cách nói**
“Phía backend em dùng Django và DRF để tận dụng sẵn cơ chế model, serializer, phân quyền và migration. Phía desktop em dùng Tkinter với ttkbootstrap để giao diện gọn hơn. Dữ liệu nghiệp vụ xoay quanh ca làm việc, đơn hàng và các dòng món. Mỗi dòng món lưu ảnh chụp tên và giá tại thời điểm bán để hoá đơn cũ không đổi khi thực đơn thay đổi.”

## Slide 5. Phân quyền ba vai trò

**Nội dung trên slide**
- `ADMIN`: quản lý tài khoản, thực đơn, kho, báo cáo, nhật ký
- `QUẢN LÝ`: thực đơn, kho, báo cáo, nhật ký
- `NHÂN VIÊN`: mở ca, bán hàng, xem lịch sử đơn của mình
- Giao diện ẩn tab theo vai trò, API vẫn kiểm quyền riêng

**Cách nói**
“Ứng dụng có ba vai trò. Quản trị viên quản lý tài khoản, quản lý và nhân viên có các quyền nghiệp vụ khác nhau. Điểm em muốn nhấn mạnh là quyền không chỉ được ẩn trên giao diện. Backend kiểm tra permission cho từng endpoint, nên gọi API trực tiếp vẫn không vượt được quyền.”

## Slide 6. Ca làm việc và bán hàng

**Nội dung trên slide**
- Nhân viên mở ca trước khi bán, mỗi người tối đa một ca mở
- Giỏ món nằm trong RAM, gộp dòng cùng món và ghi chú
- Thanh toán tiền mặt hoặc chuyển khoản
- Mỗi đơn có số `INV-YYYYMMDD-000001`
- `request_id` chống bấm đôi, giá do server tính
- Đóng ca nhập tiền cuối ca, hiển thị tiền mặt dự kiến và chênh lệch

**Cách nói**
“Với nghiệp vụ bán hàng, desktop giữ giỏ món trong RAM. Khi thanh toán, server tự tính lại tổng tiền từ giá thực đơn, không tin giá do client gửi lên. Mỗi đơn có mã hoá đơn theo ngày và một `request_id`. Nếu mất kết nối rồi gửi lại cùng đơn, backend trả lại đơn cũ thay vì tạo trùng. Ràng buộc một ca mở mỗi người được đặt ngay ở database bằng cột sinh và unique index. Khi hết ca, nhân viên bấm Đóng ca, nhập tiền cuối ca thực đếm và xem ngay tiền mặt dự kiến cùng chênh lệch.”

## Slide 7. Kho và nhật ký thao tác

**Nội dung trên slide**
- Điều chỉnh tồn bằng `new_stock` kèm lý do bắt buộc
- Mỗi lần điều chỉnh ghi một `StockMovement`
- Cảnh báo nguyên liệu dưới ngưỡng tối thiểu
- `AuditLog` ghi đăng nhập, duyệt tài khoản, mở ca, tạo đơn
- Nhật ký không chứa mật khẩu, token hoặc hash

**Cách nói**
“Phần kho của em cố tình không tự trừ khi bán. Quản lý nhập tồn mới và lý do, hệ thống tính phần chênh lệch và lưu thành lịch sử. Song song đó là nhật ký thao tác để truy vết ai đã làm gì. Em lưu ý không ghi mật khẩu hay token vào nhật ký.”

## Slide 8. Báo cáo, hoá đơn PDF và Excel

**Nội dung trên slide**
- Báo cáo tổng quan, doanh thu theo ngày, top món, theo loại
- Lọc theo khoảng ngày Việt Nam
- Biểu đồ doanh thu vẽ bằng matplotlib
- Xuất Excel 4 sheet từ cùng hàm tổng hợp với API
- Hoá đơn PDF khổ A4 dùng font DejaVuSans

**Cách nói**
“Báo cáo nhận khoảng ngày theo giờ Việt Nam rồi đổi sang UTC để lọc dữ liệu. Điểm em làm là API và file Excel dùng chung một hàm gom số liệu, nên số trên giao diện và số trong file không thể lệch nhau. Hoá đơn PDF dùng font DejaVuSans đóng gói sẵn để hiển thị đủ dấu tiếng Việt.”

## Slide 9. Đóng gói và triển khai Windows

**Nội dung trên slide**
- PyInstaller đóng gói `CafeTLU.exe` và `CafeTLU-Server.exe`
- Inno Setup tạo bộ cài `CafeTLU-Setup.exe`
- `start_cafetlu.cmd` mở backend, chờ health check rồi mở desktop
- Cấu hình MySQL và `.env`, MySQL không đi kèm bộ cài
- Đã build, cài đặt và chạy thử thành công trên Windows

**Cách nói**
“Khi đóng gói, em tạo hai tệp thực thi cho desktop và backend, sau đó dùng Inno Setup để làm bộ cài. Shortcut sẽ mở backend thu nhỏ, chờ API health trả về rồi mới bật desktop để tránh lỗi mất kết nối. Bộ cài đã được build, cài và chạy thử trên Windows. Máy cài vẫn cần MySQL 8 và tệp `.env` trỏ tới database.”

## Slide 10. Kiểm thử

**Nội dung trên slide**
- Backend chạy Django test runner trên MySQL, 174 test
- Desktop chạy `unittest` với fake client, 170 test
- Kiểm thử thủ công theo checklist từ A đến G và M7, M8
- Các nhóm chính: xác thực, phân quyền, ca, đơn, kho, báo cáo, nhật ký, đóng gói

**Cách nói**
“Bộ test backend chạy trên MySQL thật và kiểm tra cả các quy tắc như trùng `request_id`, hai ca mở cùng lúc hay quyền truy cập. Bộ test desktop dùng client giả nên không cần backend. Hiện có 174 test backend và 170 test desktop đều đạt, cùng với checklist kiểm thử thủ công.”

## Slide 11. Hạn chế, hướng phát triển và kết luận

**Nội dung trên slide**
- Hạn chế: chưa có giao diện xem lịch sử ca cho quản lý, danh sách chưa phân trang, gọi API đồng bộ trên giao diện
- Chưa có huỷ đơn, hoàn tiền, khuyến mãi, quản lý bàn, tự trừ kho
- Hướng phát triển: phân trang, gọi API bất đồng bộ, thêm lịch sử ca cho quản lý, kiểm thử thêm trên máy Windows sạch
- Kết luận: ứng dụng đã đáp ứng các nghiệp vụ chính của quán và có nền tảng để mở rộng

**Cách nói**
“Đồ án đã hoàn thành các nghiệp vụ chính từ tài khoản, thực đơn, ca, bán hàng đến kho và báo cáo. Hạn chế còn lại là giao diện chưa có lịch sử ca cho quản lý, các danh sách chưa phân trang và gọi API đang chạy đồng bộ nên giao diện có thể khựng khi mạng chậm. Hướng phát triển tiếp theo của em là bổ sung các phần đó và thử bộ cài trên một máy Windows sạch. Em xin cảm ơn thầy cô và các bạn đã lắng nghe.”

## Gợi ý khi trình bày

Không đọc nguyên văn chữ trên slide. Mỗi slide chỉ nói 2 đến 4 câu như lời thoại gợi ý, rồi chuyển ý. Dành thời gian nhiều nhất cho slide 6 về ca và bán hàng vì đây là phần thể hiện rõ nghiệp vụ nhất. Nếu có thời gian demo, có thể thay slide 7 và 8 bằng một đoạn demo 45 giây từ đăng nhập đến bán hàng rồi xuất báo cáo, và bỏ bớt lời thoại chi tiết của hai slide đó.

Một số câu hỏi thường gặp nên chuẩn bị trước: vì sao tách API thay vì desktop nối thẳng MySQL, vì sao kho không tự trừ khi bán, vì sao dùng `request_id`, và làm sao chặn một nhân viên mở hai ca cùng lúc.
