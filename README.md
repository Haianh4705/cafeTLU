# CafeTLU 2.1

Ứng dụng quản lý quán cà phê cho đề tài BTL Python. Backend là Django REST
Framework dùng MySQL. Desktop Tkinter nằm trong `desktop/`, gồm đăng nhập, mở ca,
bán hàng, lịch sử đơn, hoá đơn PDF và các tab Thực đơn, Kho, Báo cáo, Nhật ký,
Tài khoản hiện theo vai trò.

## Yêu cầu

- Python 3.12
- MySQL 8.4
- Windows hoặc macOS. Bộ cài Windows làm ở M8.

## Cài đặt

```bash
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Tạo database và user MySQL, thay mật khẩu bằng mật khẩu riêng của bạn:

```sql
CREATE DATABASE cafe_tlu CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER 'cafetlu_app'@'localhost' IDENTIFIED BY 'mat-khau-rieng';
GRANT ALL PRIVILEGES ON cafe_tlu.* TO 'cafetlu_app'@'localhost';
CREATE DATABASE test_cafe_tlu CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
GRANT ALL PRIVILEGES ON test_cafe_tlu.* TO 'cafetlu_app'@'localhost';
```

Chép `.env.example` thành `.env` ở thư mục gốc rồi điền giá trị thật. Thiếu biến
bắt buộc thì Django dừng và nêu tên biến. `DJANGO_DEBUG` mặc định `False`, chỉ bật
`True` khi phát triển.

Nạp bảng múi giờ cho MySQL trên macOS hoặc Linux:

```bash
mysql_tzinfo_to_sql /usr/share/zoneinfo | mysql -u root mysql
```

Báo cáo lọc ngày theo khoảng UTC nên không bắt buộc bước này, nhưng lệnh trên giúp
các truy vấn `__date` chạy đúng.

## Chạy backend

```bash
cd server
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py seed_data
../.venv/bin/python manage.py runserver 127.0.0.1:8000
```

`seed_data` là lệnh khởi tạo. Tài khoản, loại, món và nguyên liệu mẫu chỉ được tạo
khi chưa có dữ liệu; chạy lại không nhân đôi và không ghi đè tồn, giá hay trạng
thái đã sửa.

Tài khoản mẫu, mật khẩu `CafeTLU@2026`:

| Username | Vai trò |
|---|---|
| `admin` | ADMIN |
| `manager` | QUẢN LÝ |
| `staff` | NHÂN VIÊN |
| `nhanvienmoi` | NHÂN VIÊN, chờ duyệt khi tạo mới |

Đổi toàn bộ mật khẩu trước khi dùng với dữ liệu thật.

Kiểm tra nhanh:

```bash
curl http://127.0.0.1:8000/api/health/
```

## Chạy desktop

Cần backend đang chạy ở `127.0.0.1:8000`. Mở cửa sổ desktop:

```bash
.venv/bin/python desktop/main.py
```

Đăng nhập bằng `staff`, mở ca, chọn món và thanh toán. Hoá đơn PDF xuất từ tab
Lịch sử đơn. Token và giỏ món chỉ nằm trong RAM, đóng app là mất.

Tab theo vai trò: `staff` thấy Bán hàng và Lịch sử đơn; `manager` thấy Thực đơn,
Kho, Báo cáo, Nhật ký; `admin` thấy thêm Tài khoản. Quản lý và admin không bán
hàng và không phải mở ca. Báo cáo có biểu đồ
doanh thu theo ngày và xuất Excel; Kho có điều chỉnh tồn kèm lý do và lịch sử.

Giao diện, hoá đơn PDF và tệp Excel dùng chung theme `cafetlu-warm` trong
`desktop/warm_theme.py`: nền kem
`#FBF4EA`, chữ nâu than `#3B2A20`, màu nhấn gạch nung `#A9502F`, bảng và tiêu đề
bảng tông be ấm. Chữ trên nền đạt tương phản từ 9,4:1 trở lên. Trong giỏ món, chọn
một dòng rồi dùng bốn nút `-5`, `-1`, `+1`, `+5` để đổi số lượng nhanh; giảm xuống
dưới 1 thì dòng bị xoá khỏi giỏ.

## Kiểm thử

```bash
cd server
../.venv/bin/python manage.py test cafe --noinput
```

Bộ test backend dùng database `test_cafe_tlu`.

Test desktop:

```bash
.venv/bin/python -m unittest discover -s desktop -p "test_*.py"
```
 Không chạy lệnh này khi backend đang phục vụ
một buổi demo từ cùng database test. Kiểm thử thủ công theo
[docs/TEST_CHECKLIST.md](docs/TEST_CHECKLIST.md).

## Đóng gói Windows

Bản Windows phải build trên Windows 10 hoặc Windows 11 64-bit. Cài sẵn:

- Python 3.12 64-bit và PowerShell 7 (`pwsh`) hoặc Windows PowerShell 5.
- Inno Setup 6 nếu muốn tạo bộ cài tự động.
- MySQL 8 đang chạy với database `cafe_tlu`; MySQL không đi kèm bộ cài.

Từ thư mục gốc dự án trên Windows:

```powershell
pwsh packaging\build_windows.ps1
```

Script tạo `.venv-build`, cài `requirements.txt`, chạy PyInstaller cho
`packaging\cafe_server.spec` và `desktop\cafe_tlu.spec`, rồi gọi Inno Setup nếu
có. Kết quả:

- `dist\CafeTLU-Server.exe`: Django và Waitress tại `127.0.0.1:8000`, tự chạy
  migration khi khởi động.
- `dist\CafeTLU.exe`: desktop một tệp, đã gói font DejaVuSans.
- `dist\installer\CafeTLU-Setup.exe`: bộ cài, tạo shortcut `Start CafeTLU`.

Sau khi cài, chép `.env.example` trong thư mục cài thành `.env` rồi điền thông
tin MySQL. Tệp `.env` có thể đặt cạnh `CafeTLU-Server.exe` hoặc trong
`%APPDATA%\CafeTLU\.env`. Shortcut `Start CafeTLU` mở backend thu nhỏ, chờ 2
giây rồi mở desktop. Trên macOS chỉ kiểm được cú pháp và spec bằng bản macOS,
không thay thế bản build Windows.

## Cấu trúc

```text
server/       Django REST Framework, app cafe, migrations, seed_data, test
desktop/      Tkinter, ttkbootstrap, các tab theo vai trò, font DejaVuSans, spec
packaging/    build_windows.ps1, cafe_server.spec, installer.iss, start_cafetlu.cmd
docs/         Kiến trúc, hợp đồng API, lộ trình, tiến độ, checklist
tai-lieu/     Đề bài và tài liệu tham khảo
backups/      Dữ liệu làm việc, không đóng gói
```

## Điểm cần nhớ

- Backend chỉ nghe `127.0.0.1:8000`, không mở ra mạng ngoài.
- Mỗi tài khoản một token; desktop giữ token trong RAM và không gọi
  `/api/auth/refresh/`, gặp 401 thì đăng nhập lại.
- Sai mật khẩu 5 lần cho cùng tài khoản thì khoá 5 phút, trả 429.
- Giỏ món nằm ở client. Mỗi lần `POST /api/orders/` thành công tạo đúng một đơn đã
  thanh toán. `request_id` giữ nguyên qua các lần gửi lại của cùng một lần thanh
  toán.
- Giá món, tên món trên hoá đơn là snapshot lúc bán. Báo cáo dùng tên món và loại
  hiện tại.
- Không có khuyến mãi, bàn, huỷ đơn, hoàn tiền hay tự trừ kho.

Tài liệu chi tiết nằm trong [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md),
[docs/API_CONTRACT.md](docs/API_CONTRACT.md), [docs/ROADMAP.md](docs/ROADMAP.md) và
[docs/PROGRESS.md](docs/PROGRESS.md).
