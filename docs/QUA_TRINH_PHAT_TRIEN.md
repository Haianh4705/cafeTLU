# Quá trình phát triển dự án CafeTLU 2.1

Tài liệu này ghi lại cách dự án được xây dựng từ đầu đến bản hiện tại (`3f11d46`), gồm các bước làm, lý do chọn hướng đi, những lỗi thật đã gặp và cách xử lý. Cách viết theo mạch làm việc của một sinh viên làm đồ án Python để đọc lại dễ hiểu và tiện chuẩn bị khi bảo vệ.

## 1. Bắt đầu và chốt phạm vi (từ bản 2.0 sang 2.1)

Lúc mới lập đề tài quán cà phê TLU, ý tưởng ban đầu khá rộng: quản lý bàn, sơ đồ bàn, khuyến mãi, mã giảm giá, đơn nháp, huỷ đơn, hoàn tiền và công thức trừ kho tự động. Sau khi phác thảo model và luồng màn hình, mình thấy nếu ôm hết thì thời gian làm backend và giao diện sẽ bị dàn trải, rất dễ làm mỗi thứ một nửa.

Từ đó mình chốt bản 2.1 chỉ giữ luồng bán hàng tại quầy thật chắc:

- Bỏ quản lý bàn, đơn nháp, huỷ đơn và hoàn tiền. Mỗi bản ghi `Order` luôn là một đơn đã thanh toán.
- Bỏ khuyến mãi và mã giảm giá để tổng tiền chỉ có một công thức duy nhất là tổng các dòng món.
- Bỏ công thức món và tự trừ kho khi bán. Kho chỉ quản lý nguyên liệu và điều chỉnh tồn thủ công kèm lý do.
- Giữ các phần có giá trị thực tế và dễ trình diễn gồm phân quyền ba vai trò, tự đăng ký chờ duyệt, ca làm việc có chốt tiền mặt, chống bấm đôi đơn hàng, hoá đơn PDF tiếng Việt, báo cáo biểu đồ, xuất Excel, nhật ký thao tác và đóng gói Windows.

## 2. Quyết định kiến trúc trước khi gõ code

Mình tách dự án làm hai phần rõ ràng trong cùng repo là `server/` (Django REST Framework kết nối MySQL `cafe_tlu`) và `desktop/` (Tkinter với ttkbootstrap).

Lý do chọn tách API thay vì để Tkinter nối thẳng MySQL:

- Đề tài 5 khuyến khích gọi API.
- Tách logic kiểm tra dữ liệu và phân quyền ở backend giúp giao diện không thể tự sửa giá hay vượt quyền.
- Sau này nếu muốn làm thêm app web hoặc mobile thì vẫn dùng lại được toàn bộ API hiện có.
- Toàn bộ nghiệp vụ backend gom trong một app duy nhất là `cafe` cho gọn, đỡ phải nhảy qua nhiều thư mục khi mới làm quen Django.

Một quyết định nữa là giữ token đăng nhập và giỏ món chỉ trong RAM của desktop, không ghi ra file. Như vậy đóng app là sạch phiên, khỏi phải xử lý lưu mật khẩu hay file cấu hình giỏ hàng hỏng.

## 3. Hành trình triển khai theo từng giai đoạn

### 3.1. Giai đoạn nền tảng: M0 và M1 (MySQL, tài khoản, xác thực)

Đầu tiên mình dựng khung Django, đọc cấu hình từ `.env`, kết nối MySQL `cafe_tlu` và viết `GET /api/health/`. Mục đích của endpoint nhỏ này là kiểm tra chắc chắn cả web server lẫn MySQL đều sống trước khi viết tính năng phức tạp hơn.

Sau đó mình tạo model `User` kế thừa `AbstractUser` ngay từ đầu rồi đặt `AUTH_USER_MODEL = "cafe.User"` trước lần `migrate` đầu tiên (trong Django, đổi `User` sau khi đã migrate sẽ rất rối). Ba vai trò được chốt là `ADMIN`, `MANAGER`, `STAFF`.

Một chỗ mình phải dừng lại suy nghĩ là cơ chế token. Ban đầu định làm access token và refresh token riêng, nhưng với app desktop chạy nội bộ trên một máy, việc đó hơi rườm rà. Cuối cùng mình dùng `TokenAuthentication` có sẵn của DRF, mỗi user giữ một token. Desktop không tự gọi refresh; nếu gặp `401` thì xoá token trong RAM và đưa người dùng về màn hình đăng nhập.

Lỗi gặp ở giai đoạn này:

- Khi test thiếu biến trong `.env`, Django báo lỗi `KeyError` khó hiểu. Mình thêm hàm `required_env()` để báo đúng tên biến bị thiếu bằng `ImproperlyConfigured`.
- Khi thử gọi API refresh đồng thời, có lúc phát sinh lỗi `500` do tranh chấp xoá/tạo token. Mình sửa lại bằng transaction để an toàn hơn.
- Thử đăng nhập bằng username viết hoa khác nhau (`KHOLAI` và `kholai`) có thể lách bộ đếm khoá sai mật khẩu. Mình chuyển sang khoá theo `user.pk` và tra tài khoản bằng `username__iexact`, sai 5 lần trong 5 phút trả `429`.

### 3.2. Giai đoạn thực đơn: M2 (loại món, món, tìm kiếm và dữ liệu mẫu)

Mình thêm `Category` và `MenuItem` cùng bộ lọc theo tên (`q`), loại (`category`), khoảng giá (`price_min`, `price_max`), trạng thái (`is_active`) và sắp xếp (`ordering`).

Hai quyết định thay đổi trong lúc làm:

- Lúc đầu `Category` cũng có cột `is_active`, nhưng khi làm UI thấy rất rối vì vừa có loại ngừng bán vừa có món ngừng bán. Mình bỏ `Category.is_active` ở migration `0003`, chỉ giữ trạng thái bán duy nhất trên `MenuItem`.
- `DELETE /api/items/{id}/` không xoá cứng dòng món mà chỉ đặt `is_active = false`, vì món đó có thể đã nằm trong `OrderItem` cũ. Riêng `Category` nếu vẫn còn món thì trả `400` nhờ `on_delete=models.PROTECT`.

Lỗi gặp ở giai đoạn này:

- Chạy `seed_data` lần hai bị ghi đè lại giá món mà mình vừa sửa tay để test. Mình sửa `seed_data` theo hướng chỉ tạo dữ liệu khi bảng còn trống, không đè lên dữ liệu người dùng đã sửa.
- Tham số giá truyền sai kiểu (như `abc` hoặc `nan`) ban đầu bị bỏ qua âm thầm. Mình đổi sang kiểm tra chặt và trả `400` kèm tên trường để frontend biết rõ lỗi.
- Khi người dùng tạo lại một món đã ngừng bán, lỗi chỉ ghi `"đã tồn tại"` làm người dùng tưởng bị bug. Mình sửa serializer để báo rõ là món đã ngừng bán, hãy chọn món đó rồi bấm bán lại.

### 3.3. Giai đoạn ca làm việc: M3

Mỗi nhân viên bán hàng cần mở ca với tiền đầu ca (`opening_cash`), cuối ngày nhập tiền đếm thực tế (`closing_cash`), server tính tiền mặt dự kiến (`expected_cash`) bằng tiền đầu ca cộng tổng các đơn tiền mặt trong ca, rồi ra chênh lệch (`cash_difference`).

Lỗi gặp ở giai đoạn này:

- Nếu chỉ dùng `if Shift.objects.filter(...).exists()` trong code Python thì khi hai request mở ca đến cùng lúc vẫn có thể lọt cả hai. Mình xử lý tận gốc ở MySQL bằng cột sinh `open_user` (`GeneratedField`) kèm unique index ở migration `0004`.
- Tiền lẻ dùng `Decimal(10,2)`, nhưng tổng doanh thu một ca đông có thể vượt 8 chữ số phần nguyên. Mình nới riêng `expected_cash` và `cash_difference` lên `Decimal(14,2)`.
- Truyền `id` ca không phải số nguyên vào URL có lúc gây lỗi bất ngờ thay vì `404`. Mình xử lý lại để trả `404` chuẩn.

### 3.4. Giai đoạn bán hàng tại quầy: M4

Khi tạo đơn (`POST /api/orders/`), backend tuyệt đối không tin giá hay tổng tiền do client gửi lên. Server tự lấy giá từ `MenuItem`, chụp lại `item_name` và `unit_price` vào `OrderItem` để sau này có tăng giá món thì hoá đơn cũ vẫn đúng số tiền khách đã trả.

Lỗi gặp ở giai đoạn này:

- Rủi ro bấm đúp nút Thanh toán hoặc mất mạng ngay lúc server đã lưu đơn khiến nhân viên bấm lại và tạo ra hai đơn trùng. Mình thêm trường `Order.request_id` (migration `0005`). Gửi lại cùng mã và cùng nội dung sẽ trả `200` kèm đơn cũ.
- Khi rà soát sâu hơn, phát hiện lỗ hổng: nếu gửi lại cùng `request_id` nhưng cố tình đổi ghi chú, đổi số lượng, hoặc đổi giá món ở đơn `BANK_TRANSFER` thì code cũ vẫn trả `200` đơn cũ. Mình bổ sung hàm `order_matches_request()` kiểm tra đủ các trường kể cả `total_amount`; lệch bất kỳ trường nào đều trả `409`.
- Số hoá đơn dạng `INV-YYYYMMDD-000001` dễ bị đụng độ khi hai nhân viên bấm thanh toán cùng giây. Mình khoá dòng ca `OPEN` trong `transaction.atomic()`, bắt `IntegrityError` và thử lại tối đa 10 lần.
- Chuyển `log_action("ORDER_CREATE", ...)` vào trong `transaction.atomic()` để không bao giờ xảy ra cảnh đơn đã lưu mà thiếu nhật ký.

### 3.5. Giai đoạn kho và nhật ký: M5

Mình thêm `Ingredient` (tồn kho dùng `Decimal(12,3)` và `CheckConstraint` chặn số âm ở database) cùng `StockMovement` ghi lại mỗi lần điều chỉnh (`delta = new_stock - tồn cũ`, kèm lý do và người làm).

Với `AuditLog`, nguyên tắc cứng là chỉ đọc qua API và không bao giờ đưa mật khẩu, token hay hash vào cột mô tả.

### 3.6. Giai đoạn báo cáo và xuất Excel: M6

Báo cáo gồm 4 API JSON (`summary`, `revenue-by-day`, `top-items`, `by-category`) và 1 API xuất Excel (`export`).

Lỗi gặp ở giai đoạn này:

- Ban đầu mình định dùng hàm `CONVERT_TZ` của MySQL để lọc ngày Việt Nam, nhưng trên máy không nạp sẵn bảng múi giờ MySQL thì truy vấn trả về rỗng. Cách xử lý sạch nhất là đổi ngày Việt Nam (`YYYY-MM-DD`) sang khoảng UTC `[start, end)` ngay trong Python rồi lọc `paid_at`, gom số liệu bằng Python trên queryset đã `prefetch_related`. Nhờ vậy code chạy đúng trên mọi máy dù MySQL có bảng múi giờ hay chưa.
- Nếu đặt tên món bắt đầu bằng `=`, `+`, `-` hoặc `@`, khi xuất Excel có thể bị hiểu nhầm thành công thức. Mình ép các ô chuỗi sang `data_type = "s"`.
- Tới đợt review sau mới phát hiện nếu truyền `date_to=9999-12-31`, dòng `end_date + timedelta(days=1)` bị `OverflowError` gây lỗi `500`. Mình thêm kiểm tra `end_date == date.max` để trả `400`.
- Dùng chung đúng một hàm gom số liệu cho cả API JSON và workbook Excel để số liệu hai nơi không bao giờ lệch nhau.

### 3.7. Giai đoạn Desktop: M7 và M8

Desktop ban đầu chỉ làm luồng lõi (`api_client.py`, `main.py`, `cart.py`, `sales_view.py`, `invoice_pdf.py`) để bán được một đơn và xuất PDF tiếng Việt. Sau đó mới mở rộng thêm 5 tab còn lại (`menu_view.py`, `stock_view.py`, `reports_view.py`, `audit_view.py`, `users_view.py`).

Những chỗ chỉnh lại sau khi tự dùng thử giao diện:

- Font mặc định của ReportLab không hiển thị dấu tiếng Việt (bị biến thành ô vuông). Mình nhúng sẵn `DejaVuSans.ttf` vào `desktop/assets/fonts/` và ưu tiên đọc qua `sys._MEIPASS` khi đóng gói.
- Giao diện mặc định của ttkbootstrap trông hơi lạnh và cảnh báo deprecated với theme `flatly`. Mình chuyển nền sang `bootstrap-light` và tự khai báo theme `cafetlu-warm` trong `desktop/warm_theme.py` để cả app, PDF và Excel dùng chung bảng màu kem nâu ấm mắt.
- Lúc đầu mỗi dòng trong giỏ chỉ có hai nút `+` và `-`, bấm mua 10 ly khá mỏi tay. Mình thay bằng bốn nút `-5`, `-1`, `+1`, `+5`.
- Tự dùng thử thấy vai trò `MANAGER` và `ADMIN` không trực tiếp đứng quầy mà vẫn bị bắt mở ca và hiện tab Bán hàng. Mình bỏ tab Bán hàng ở hai vai trò này (giờ `STAFF` 2 tab, `MANAGER` 4 tab, `ADMIN` 5 tab) và khoá luôn ở API bằng quyền `IsStaff`.
- Ở quầy thật hay thu đúng giá cho gọn. Mình bỏ ô tiền khách đưa ở giao diện tiền mặt, backend luôn gán `received_amount = total_amount` và `change_amount = 0`.
- Khi test gộp dòng do sửa ghi chú trùng, phát hiện có thể vượt giới hạn 999 món. Mình chặn lại ngay trước khi gộp.
- Sau một lần timeout mạng, nếu nhân viên sửa giỏ món rồi bấm thanh toán lại, app cũ vẫn giữ `request_id` cũ nên server trả `409` mãi. Mình gắn `request_id` với snapshot nội dung giỏ: giỏ giống cũ thì giữ mã, giỏ đổi thì sinh mã mới.
- Lỗi non-JSON `500` (trang HTML từ server/proxy) trước đó bị `api_client.py` báo nhầm thành `"Không kết nối được máy chủ."`. Mình tách rõ `SERVER_ERROR_MESSAGE` cho mã `>= 500` và giữ nguyên mã trạng thái cho lỗi non-JSON `< 500`.
- Biểu đồ matplotlib nhúng trong Tk sau khi đóng cửa sổ vẫn chạy callback `idle_draw` gây hàng loạt dòng lỗi `invalid command name` khi chạy unittest. Mình bắt sự kiện `<Destroy>` trên widget canvas để huỷ callback sạch sẽ.
- Ô nhập giá ở tab Thực đơn trước đó dùng regex cho phép trộn dấu (`1,000.000`). Mình sửa lại regex bắt buộc đồng nhất dấu chấm hoặc dấu phẩy.
- Tab Báo cáo trước đó mở hộp thoại lưu file Excel xong mới kiểm tra ngày sai. Mình tách `_validate_dates()` gọi trước `asksaveasfilename`.

### 3.8. Đợt sắp xếp lại dữ liệu và đóng gói Windows

Khi mở app xem thử, dữ liệu mỗi tab lại sắp một kiểu (user theo tên, đơn theo ngày giảm dần, nguyên liệu theo tên). Mình thống nhất lại ở backend: 7 danh sách (`users`, `categories`, `items`, `orders`, `ingredients`, `movements`, `audit-logs`) đều sắp theo `id` tăng dần, riêng `shifts` sắp ca mở gần đây nhất lên trên (`-opened_at`, `-id`). Để không bị hồi quy, mình viết riêng file `test_ordering.py` đặt tên dữ liệu ngược bảng chữ cái (`Zebra` tạo trước `Alpha`).

Ở phần đóng gói Windows (`packaging/`), mình tự rà soát ra ba lỗi rất dễ gặp ngoài đời thật:

- Biểu tượng ngoài Desktop trước đó trỏ thẳng tới `CafeTLU.exe` thay vì `start_cafetlu.cmd`, nên người dùng bấm icon là báo lỗi mất kết nối vì backend chưa chạy. Mình đổi lại cả `[Run]`, Start Menu và Desktop đều chạy `start_cafetlu.cmd`.
- `start_cafetlu.cmd` ban đầu chỉ kiểm `.env` cạnh file exe, trong khi `settings.py` hỗ trợ cả `%APPDATA%\CafeTLU\.env`. Ngoài ra, khi chờ 30 giây không thấy backend lên, script dừng `pause` rồi vẫn chạy `CafeTLU.exe`. Mình bổ sung kiểm tra đủ 3 vị trí `.env` và thêm `exit /b 1` khi timeout.
- `server_entry.py` trước đó không có `try/except` quanh `django.setup()` và `migrate`, nên nếu MySQL chưa bật thì cửa sổ server tắt phụt ngay. Mình bọc `try/except` để in lỗi tiếng Việt rõ ràng và chờ người dùng bấm Enter mới đóng.

### 3.9. Sinh dữ liệu demo (`seed_demo`) và tối ưu bộ test

Khi cần dữ liệu đẹp để quay demo và xem biểu đồ 14 ngày, mình viết thêm command `seed_demo.py` tách biệt với `seed_data.py`. Lúc chạy thật trên MySQL vấp ngay hai lỗi quen thuộc của Django:

- Các trường `opened_at`, `paid_at`, `created_at` có `auto_now_add=True` nên truyền ngày cũ vào `create()` bị Django ghi đè thành giờ hiện tại. Mình phải gọi `.filter(pk=...).update(...)` ngay sau khi tạo.
- Ban đầu dùng `bulk_create()` rồi `bulk_update()` cho nhanh, nhưng MySQL qua PyMySQL không trả `pk` về object sau `bulk_create()`, gây lỗi `ValueError`. Mình đổi lại dùng `create()` trong transaction; khoảng 400 đơn vẫn chạy xong dưới vài giây.

Cuối cùng là chuyện tốc độ test. Chạy `manage.py test cafe --noinput` với 167 test mất hơn 2 phút (`122.48s`), làm mình ngại chạy test mỗi lần sửa code. Khi kiểm tra nguyên nhân, hoá ra không phải do MySQL chậm mà do mỗi lần tạo user trong test đều chạy băm mật khẩu PBKDF2 của Django. Mình cấu hình `MD5PasswordHasher` riêng khi chạy lệnh `test` trong `server/config/settings.py` (không đụng tới production). Kết quả thời gian giảm xuống còn **4.9 giây** cho 174 test (nhanh hơn gần 25 lần).

## 4. Tóm tắt các lỗi tiêu biểu và cách xử lý

| Vấn đề gặp phải | Nguyên nhân gốc | Cách xử lý |
|---|---|---|
| Hai request mở ca đồng thời lọt cả hai | Chỉ kiểm tra trong Python | Thêm cột sinh `open_user` và unique index ở MySQL |
| Lọc ngày Việt Nam trên báo cáo bị rỗng | Máy chưa nạp bảng múi giờ MySQL | Đổi ngày VN sang khoảng UTC trong Python |
| Sửa giỏ sau lỗi mạng vẫn bị `409` mãi | Giữ nguyên `request_id` cũ khi giỏ đã đổi | Gắn `request_id` với snapshot nội dung giỏ |
| Replay `BANK_TRANSFER` sau khi đổi giá trả `200` cũ | `order_matches_request()` chưa so `total_amount` | So khớp cả `total_amount` và mọi trường đơn |
| `date_to=9999-12-31` trả lỗi `500` | `date.max + timedelta(days=1)` bị `OverflowError` | Chặn `end_date == date.max`, trả `400` |
| Sai mật khẩu hoa/thường lách khoá `429` | Bộ đếm khoá gắn với chuỗi username thô | Tra `username__iexact` và khoá theo `user.pk` |
| HTML `500` báo nhầm mất kết nối | Parse JSON fail đều trả lỗi mạng `0` | Tách `SERVER_ERROR_MESSAGE` cho mã `>= 500` |
| PDF mất dấu tiếng Việt | Font mặc định ReportLab thiếu glyph | Nhúng `DejaVuSans.ttf`, ưu tiên `sys._MEIPASS` |
| Unittest desktop in lỗi `idle_draw` | Callback matplotlib chưa huỷ khi destroy Tk | Bắt sự kiện `<Destroy>` để `after_cancel` |
| Test backend chạy hết ~122 giây | Băm PBKDF2 lặp lại ở mọi `setUp()` | Dùng `MD5PasswordHasher` riêng khi chạy `test` |
| `seed_demo` lỗi `bulk_update` và sai ngày | PyMySQL không trả `pk`; `auto_now_add` đè giờ | Dùng `create()` và `update()` lại timestamp |
| Icon Desktop mở app báo lỗi kết nối | Shortcut trỏ thẳng `CafeTLU.exe` | Đổi mọi shortcut gọi `start_cafetlu.cmd` |

## 5. Những đánh đổi và việc chưa làm

Vì đây là đồ án chạy nội bộ trên một máy, mình chủ động giữ phạm vi vừa sức và ghi lại rõ ba giới hạn đã chấp nhận:

- Các danh sách (đơn, nhật ký, tài khoản, ca) chưa phân trang.
- App desktop gọi HTTP đồng bộ trên main thread của Tkinter (có thể khựng nhẹ một nhịp nếu mạng chậm, bù lại code đơn giản và không gặp lỗi thread với Tkinter).
- Bộ cài Windows mới kiểm được cú pháp và build thử spec trên macOS; vẫn cần chạy `build_windows.ps1` và cài thử `CafeTLU-Setup.exe` trực tiếp trên máy Windows trước ngày nộp.
