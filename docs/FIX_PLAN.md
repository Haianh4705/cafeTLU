# Kế hoạch sửa lỗi sau review

Ngày lập: 24/12/2026. Nguồn: bản review toàn dự án. Tài liệu này là checklist để duyệt
trước khi sửa. Chưa sửa dòng code nào.

## Thứ tự và phụ thuộc

| PR | Nội dung | Phụ thuộc | Tệp được sửa |
|---|---|---|---|
| P1 | Kẹt `request_id` sau thanh toán lỗi mạng | Không | `desktop/sales_view.py`, `desktop/test_quantity_buttons.py` hoặc tệp test mới |
| P2 | Khoá mở ca và tạo đơn cho STAFF | Không | `server/cafe/views.py`, `server/cafe/tests/test_shifts.py`, `server/cafe/tests/test_orders.py`, `docs/API_CONTRACT.md` |
| P3 | Xác nhận xoá/khoá tài khoản, cho đổi username | Không | `desktop/users_view.py`, `desktop/test_users_view.py`, `server/cafe/serializers.py`, `server/cafe/tests/test_auth.py` |
| P4 | Báo rõ khi trùng tên món/nguyên liệu đã ngừng dùng | Không | `server/cafe/serializers.py`, `server/cafe/tests/test_menu.py`, `server/cafe/tests/test_inventory.py` |
| P5 | Sửa nhỏ desktop: 999 khi gộp ghi chú, lỗi 500 HTML, validate ngày khi xuất Excel, giữ bộ lọc thực đơn, theme legacy, nuốt lỗi theme | Không | `desktop/sales_view.py`, `desktop/api_client.py`, `desktop/reports_view.py`, `desktop/menu_view.py`, `desktop/main.py`, `desktop/warm_theme.py`, tệp test tương ứng |
| P6 | Bộ cài Windows mở backend cùng desktop, chờ health thay cho `timeout 2` | Không | `packaging/installer.iss`, `packaging/start_cafetlu.cmd` |
| P7 | Cập nhật tài liệu: số test, quyết định phân quyền, ghi chú hoãn phân trang | P2 | `README.md`, `docs/PROGRESS.md`, `docs/ARCHITECTURE.md` |

P3 và P4 cùng chạm `serializers.py` nên làm nối tiếp, không chạy song song. P7 chạy
sau cùng. P1, P2, P5, P6 độc lập, nhánh từ `main`, có thể làm song song.

## Ngoài phạm vi đợt này

- Phân trang danh sách (đơn, nhật ký, tài khoản, ca): hoãn theo quyết định duyệt.
- Gọi API đồng bộ trên main thread của Tkinter: giới hạn đã biết, chấp nhận cho đồ án.
- Bỏ dòng "Khách đưa / Tiền thừa" ở chi tiết đơn: không sai dữ liệu, để lại.

---

## P1. Kẹt `request_id` sau thanh toán lỗi mạng

**Phụ thuộc:** không.
**Tệp:** `desktop/sales_view.py` (`SalesView.checkout`, `_complete_payment`, `__init__`),
test mới trong `desktop/test_cart_pdf.py` hoặc tệp `desktop/test_checkout_request_id.py`.

Thay đổi: lưu cạnh `_pending_request_id` một snapshot của payload (danh sách mục,
phương thức thanh toán, mã tham chiếu). Khi `checkout` chạy:

- Chưa có mã, hoặc payload hiện tại khác snapshot thì sinh mã mới và lưu snapshot.
- Payload giống snapshot thì giữ mã cũ để gửi lại.
- `ApiError` với `status == 0` (mất kết nối hoặc timeout) giữ nguyên mã.
- `ApiError` với `status == 409` giữ nguyên mã, vì server đã có đơn mang mã này và
  thông báo 409 cho người dùng biết.
- `ApiError` với status khác (400, 401, 500) xoá mã để lần bấm sau dùng mã mới.

**Kết quả thấy được:** sau một lần timeout rồi sửa giỏ, bấm Thanh toán tạo được đơn
mới với mã mới. Bấm lại đúng giỏ cũ khi mất mạng vẫn dùng mã cũ.

**Kiểm chứng:**
- Unit: fake client trả `ApiError(0, ...)`; đổi giỏ; xác nhận lần post sau có
  `request_id` khác. Không đổi giỏ; xác nhận mã giữ nguyên.
- Chạy thật: desktop với backend thật, tắt backend giữa lúc bấm Thanh toán, sửa giỏ,
  bật lại, thanh toán thành công.
- Hiệu năng: không đổi, không cần đo.

**Duyệt trước khi merge:** có, sửa luồng tương tác.

## P2. Khoá mở ca và tạo đơn cho STAFF

**Phụ thuộc:** không.
**Tệp:** `server/cafe/views.py` (`ShiftViewSet.get_permissions` cho `open`, `OrderViewSet`
kiểm tra vai trò ở `create`), `server/cafe/tests/test_shifts.py`,
`server/cafe/tests/test_orders.py`, `docs/API_CONTRACT.md` mục 5 và 6.

Thay đổi: `POST /shifts/open/` và `POST /orders/` trả 403 cho QUẢN LÝ và ADMIN. Giữ
nguyên các quyền hiện có của ADMIN đóng ca người khác và xem danh sách đơn, danh sách
ca.

**Kết quả thấy được:** gọi API bằng token `manager` hoặc `admin` trả 403 kèm thông
báo tiếng Việt. `STAFF` vẫn mở ca và thanh toán như cũ.

**Kiểm chứng:**
- Unit: thêm test 403 cho MANAGER và ADMIN ở hai endpoint, test STAFF vẫn 201.
- Chạy thật: `runserver` và `curl` với ba tài khoản mẫu `seed_data`.
- Hiệu năng: không đổi.

**Duyệt trước khi merge:** không, chỉ thêm kiểm tra quyền.

## P3. Xác nhận xoá/khoá tài khoản, cho đổi username

**Phụ thuộc:** không, làm sau P4 hoặc trước P4 nhưng không song song cùng tệp.
**Tệp:** `desktop/users_view.py` (`_delete_selected_user`, `_toggle_selected_active`,
`_save_from_form`), `desktop/test_users_view.py`, `server/cafe/serializers.py`
(`AdminUserSerializer`), `server/cafe/tests/test_auth.py`.

Thay đổi:
- Bấm Xoá tài khoản hỏi `messagebox.askyesno` với tên tài khoản; trả lời không thì
  không gửi request. Bấm Khoá tài khoản cũng hỏi.
- `_save_from_form` gửi kèm `username` đã sửa (bỏ khoảng trắng hai đầu, kiểm tra rỗng).
- Backend trả 400 khi PATCH trùng username; xác nhận `validate_password` nhận
  candidate theo username mới.

**Kết quả thấy được:** hộp thoại xác nhận xuất hiện trước khi xoá/khoá. Đổi
username trong form, bấm Lưu, danh sách hiện tên mới. Đổi trùng tên hiện lỗi từ máy
chủ.

**Kiểm chứng:**
- Unit: mock `messagebox.askyesno` trả False và True cho hai nút; test `_save_from_form`
  gửi `username`; test backend PATCH trùng username trả 400.
- Chạy thật: mở tab Tài khoản, thử xoá một tài khoản nháp và huỷ hộp thoại, đổi
  username tài khoản nháp.
- Hiệu năng: không đổi.

**Duyệt trước khi merge:** có, sửa tương tác.

## P4. Báo rõ khi trùng tên món/nguyên liệu đã ngừng dùng

**Phụ thuộc:** không, chạm `serializers.py` nên nối tiếp P3.
**Tệp:** `server/cafe/serializers.py` (`MenuItemSerializer`, `IngredientSerializer`,
`CategorySerializer` không đổi), `server/cafe/tests/test_menu.py`,
`server/cafe/tests/test_inventory.py`.

Thay đổi: thay `UniqueValidator` tĩnh bằng kiểm tra trong `validate_name`: nếu tên đã
tồn tại và bản ghi đó `is_active=False`, trả lỗi "Món này đã ngừng bán. Hãy chọn món đó
và bấm Bán lại." (tương tự nguyên liệu "Ngừng dùng"/"Dùng lại"). Nếu đang hoạt động,
giữ thông báo "đã tồn tại". Không đổi DB, không đổi migration.

**Kết quả thấy được:** nhập lại tên món đã ngừng bán trong tab Thực đơn hiện hướng dẫn
bán lại thay vì chỉ "đã tồn tại".

**Kiểm chứng:**
- Unit: test tạo món trùng tên món đang ngừng bán nhận thông báo gợi ý; trùng tên món
  đang bán nhận "đã tồn tại". Tương tự nguyên liệu.
- Chạy thật: `runserver` và POST hai lần qua API để xem thông báo.
- Hiệu năng: không đổi.

**Duyệt trước khi merge:** không.

## P5. Sửa nhỏ desktop

**Phụ thuộc:** không, nhưng tránh sửa `desktop/sales_view.py` cùng lúc với P1.
**Tệp:** các tệp liệt kê bên dưới và test tương ứng.

Mỗi mục là một thay đổi nhỏ, làm và kiểm từng mục:

1. `desktop/sales_view.py` `_apply_note_selected`: trước khi gộp vào dòng cùng ghi
   chú, kiểm tổng số lượng không quá 999, quá thì báo như `add_item`.
2. `desktop/api_client.py` `_request`: server trả non-JSON khi `status_code >= 500` báo
   "Máy chủ gặp lỗi, thử lại sau." thay cho "Không kết nối được máy chủ." Lỗi mất kết
   nối vẫn giữ câu cũ.
3. `desktop/reports_view.py` `export_excel`: validate `date_from`, `date_to` bằng cùng
   hàm với `load_report` trước khi gọi API.
4. `desktop/menu_view.py` `_reload`: tải lại theo `_item_params()` đang hiển thị trên
   form để danh sách khớp bộ lọc.
5. `desktop/main.py`: đổi `themename="flatly"` sang `themename="bootstrap-light"` (tên
   theme 2.0 có trong bản 2.2.8) để hết cảnh báo `DeprecationWarning`. Chạy test
   desktop để xác nhận `warm_theme.install` vẫn phủ theme.
6. `desktop/warm_theme.py`: bỏ `except Exception: pass`, thay bằng không bọc hoặc in
   cảnh báo ra stderr.

**Kiểm chứng:**
- Unit: thêm test cho mục 1, 2, 3; chạy toàn bộ test desktop.
- Chạy thật: mở app với backend, thử lọc thực đơn rồi thêm món; kiểm tra không còn
  cảnh báo theme khi khởi động.
- Hiệu năng: không đổi.

**Duyệt trước khi merge:** không, trừ mục 5 (thay đổi giao diện khởi động) nên xem
ảnh chụp cửa sổ ngay sau khi đổi.

## P6. Bộ cài Windows mở backend cùng desktop

**Phụ thuộc:** không. Không kiểm được thật trên macOS, chỉ kiểm cú pháp.
**Tệp:** `packaging/installer.iss`, `packaging/start_cafetlu.cmd`.

Thay đổi:
- Mục `[Run]` của `installer.iss` chạy `start_cafetlu.cmd` thay cho `CafeTLU.exe`, mô
  tả "Mở CafeTLU ngay sau khi cài".
- `start_cafetlu.cmd`: chờ tối đa 30 giây, mỗi giây gọi `curl` hoặc `powershell` tới
  `http://127.0.0.1:8000/api/health/`, thành công mới mở `CafeTLU.exe`; quá hạn thì
  báo file log hoặc cửa sổ backend thu nhỏ vẫn mở.

**Kết quả thấy được:** sau khi cài, bấm mở app thì backend chạy xong trước khi đăng
nhập hiện ra, không còn lỗi "Không kết nối được máy chủ." lần đầu.

**Kiểm chứng:**
- Unit: không có test tự động cho `.cmd`/`.iss`; kiểm cú pháp bằng mắt và
  `build_windows.ps1 -SkipInstaller` (chưa chạy được ở macOS).
- Chạy thật: mục M8.8 trên máy Windows.
- Hiệu năng: không liên quan.

**Duyệt trước khi merge:** có, nhưng cần máy Windows để nghiệm thu.

## P7. Cập nhật tài liệu

**Phụ thuộc:** P2.
**Tệp:** `README.md`, `docs/PROGRESS.md`, `docs/ARCHITECTURE.md`,
`docs/API_CONTRACT.md` nếu P2 chưa sửa.

Thay đổi: ghi rõ chỉ STAFF mở ca và tạo đơn; cập nhật số test desktop/backend sau khi
thêm test; ghi phân trang là việc hoãn.

**Kiểm chứng:** đọc lại đối chiếu code và kết quả chạy test.

---

## Điều kiện nghiệm thu mỗi PR

- Test backend: `cd server && ../.venv/bin/python manage.py test cafe --noinput`.
- Test desktop: `.venv/bin/python -m unittest discover -s desktop -p "test_*.py"`.
- Không thêm test nào bị bỏ qua mà không ghi lý do.
- Mỗi PR là một nhánh riêng từ `main`, một commit hoặc vài commit nhỏ, chưa push khi
  chưa được duyệt.
