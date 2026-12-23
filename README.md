# CafeTLU 2.1

Ứng dụng quản lý quán cà phê cho đề tài BTL Python. Backend là Django REST
Framework dùng MySQL. Desktop Tkinter M7 nằm trong `desktop/`, gồm đăng nhập, mở ca,
bán hàng, lịch sử đơn và hoá đơn PDF.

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

## Cấu trúc

```text
server/       Django REST Framework, app cafe, migrations, seed_data, test
desktop/      Tkinter, ttkbootstrap (M7)
packaging/    PyInstaller, Inno Setup (M8)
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
