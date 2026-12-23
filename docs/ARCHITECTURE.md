# Kiến trúc triển khai CafeTLU 2.1

Kiến trúc chốt của team nằm ở [KIEN-TRUC-DU-AN.md](KIEN-TRUC-DU-AN.md). Tệp này chỉ
ghi các điểm cần nhớ khi triển khai.

## Cấu trúc

```text
server/       Django REST Framework, app cafe
desktop/      Tkinter, ttkbootstrap, tab bán hàng và báo cáo
packaging/    PyInstaller và Inno Setup
backups/      dữ liệu làm việc, không đóng gói
```

## Quy ước triển khai

- Backend dùng một app `cafe` cho toàn bộ nghiệp vụ.
- Desktop gọi API bằng token và chỉ giữ token trong RAM.
- MySQL dùng database `cafe_tlu`.
- Tiền dùng `Decimal(10,2)`; tồn kho dùng `Decimal(12,3)`.
- Mỗi Order là một đơn đã thanh toán. Không có trạng thái OPEN, CANCELLED hoặc
  REFUNDED.
- Giỏ món chỉ nằm trong RAM desktop.
- Kho chỉ điều chỉnh thủ công, không tự trừ khi bán.
- Không có bàn, khuyến mãi, huỷ đơn, hoàn tiền, đơn nháp hoặc công thức món.

## Thứ tự triển khai

Làm theo [ROADMAP.md](ROADMAP.md): M0 → M1 → M2 → M3 → M4 → M5 → M6 → M7 → M8.

M0 tạo khung Django và health API. M1 thêm User và xác thực. Các mốc sau thêm thực
đơn, ca, đơn, kho, nhật ký, báo cáo, desktop và bộ cài.
*** End Patch
