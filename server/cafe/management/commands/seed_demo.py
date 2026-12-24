import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from cafe.models import (
    AuditLog,
    Category,
    Ingredient,
    MenuItem,
    Order,
    OrderItem,
    Shift,
    StockMovement,
    User,
)

VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
DEMO_PASSWORD = "CafeTLU@2026"
DEMO_REQUEST_PREFIX = "demo-"
DEMO_AUDIT_TAG = "[demo]"

DEMO_USERS = [
    ("admin", User.Role.ADMIN, True, "Quản trị hệ thống", "0901000001"),
    ("manager", User.Role.MANAGER, True, "Nguyễn Minh Tuấn", "0901000002"),
    ("staff", User.Role.STAFF, True, "Trần Thảo Vy", "0901000003"),
    ("linh", User.Role.STAFF, True, "Nguyễn Khánh Linh", "0912345601"),
    ("huy", User.Role.STAFF, True, "Trần Quốc Huy", "0912345602"),
    ("trang", User.Role.STAFF, True, "Phạm Thu Trang", "0912345603"),
    ("minh", User.Role.STAFF, True, "Lê Đức Minh", "0912345604"),
    ("anh.nv", User.Role.STAFF, False, "Vũ Ngọc Anh", "0987654301"),
    ("nam.nv", User.Role.STAFF, False, "Đỗ Hoàng Nam", "0987654302"),
    ("cuong.nv", User.Role.STAFF, False, "Hoàng Văn Cường", "0987654303"),
]

DEMO_STAFF_USERNAMES = ("staff", "linh", "huy", "trang", "minh")
PENDING_USERNAMES = ("anh.nv", "nam.nv")
LOCKED_USERNAMES = ("cuong.nv",)
CREATED_DEMO_USERNAMES = (
    "linh",
    "huy",
    "trang",
    "minh",
    "anh.nv",
    "nam.nv",
    "cuong.nv",
)

DEMO_CATEGORIES = [
    ("Cà phê", "Cà phê phin truyền thống và pha máy."),
    ("Trà", "Trà trái cây tươi và trà sữa."),
    ("Bánh ngọt", "Bánh tươi nướng mỗi sáng."),
    ("Nước ép", "Nước ép và sinh tố trái cây theo mùa."),
    ("Đá xay", "Đồ uống đá xay và cacao."),
]

DEMO_ITEMS = [
    # (name, category, price, unit, description, is_active, weight)
    ("Cà phê sữa", "Cà phê", Decimal("40000"), "ly", "Cà phê phin sữa đặc truyền thống.", True, 18),
    ("Cà phê đen", "Cà phê", Decimal("35000"), "ly", "Cà phê phin rang mộc đậm vị.", True, 14),
    ("Bạc xỉu", "Cà phê", Decimal("39000"), "ly", "Nhiều sữa tươi, thơm nhẹ cà phê.", True, 15),
    ("Cà phê muối", "Cà phê", Decimal("45000"), "ly", "Kem muối béo mặn cân bằng vị đắng.", True, 11),
    ("Americano đá", "Cà phê", Decimal("42000"), "ly", "Espresso pha loãng thanh nhẹ.", True, 8),
    ("Latte nóng", "Cà phê", Decimal("52000"), "ly", "Espresso cùng sữa nóng đánh mịn.", True, 7),
    ("Cappuccino", "Cà phê", Decimal("55000"), "ly", "Bọt sữa dày, hương cà phê rang.", True, 5),
    ("Trà đào", "Trà", Decimal("45000"), "ly", "Trà đen đào ngâm miếng giòn.", True, 16),
    ("Trà xanh", "Trà", Decimal("40000"), "ly", "Trà xanh nhài thanh mát.", True, 9),
    ("Trà tắc mật ong", "Trà", Decimal("32000"), "ly", "Trà tắc chua nhẹ, mật ong rừng.", True, 12),
    ("Trà sen vàng", "Trà", Decimal("49000"), "ly", "Trà ô long hạt sen và kem sữa.", True, 10),
    ("Hồng trà sữa trân châu", "Trà", Decimal("45000"), "ly", "Hồng trà đậm vị kèm trân châu đen.", True, 11),
    ("Trà vải hoa hồng", "Trà", Decimal("48000"), "ly", "Tạm ngừng bán hết mùa vải.", False, 0),
    ("Croissant bơ", "Bánh ngọt", Decimal("35000"), "cái", "Bánh sừng bò bơ Pháp ngàn lớp.", True, 11),
    ("Bánh mì que", "Bánh ngọt", Decimal("25000"), "cái", "Pate nóng giòn ăn kèm tương ớt.", True, 13),
    ("Bông lan trứng muối", "Bánh ngọt", Decimal("42000"), "phần", "Cốt bánh mềm, chà bông và sốt bơ.", True, 7),
    ("Bánh Tiramisu", "Bánh ngọt", Decimal("55000"), "phần", "Tạm ngừng bán do đổi nhà cung cấp.", False, 0),
    ("Nước cam", "Nước ép", Decimal("50000"), "ly", "Cam vắt tươi 100% không pha.", True, 9),
    ("Sinh tố xoài", "Nước ép", Decimal("55000"), "ly", "Xoài chín xay mịn cùng sữa chua.", True, 8),
    ("Nước ép dưa hấu", "Nước ép", Decimal("39000"), "ly", "Dưa hấu tươi ép lạnh.", True, 6),
    ("Matcha đá xay", "Đá xay", Decimal("59000"), "ly", "Matcha Nhật xay đá phủ kem tươi.", True, 6),
    ("Cacao đá xay", "Đá xay", Decimal("55000"), "ly", "Cacao nguyên chất béo thơm.", True, 5),
    ("Matcha kem cheese", "Đá xay", Decimal("65000"), "ly", "Ngừng bán theo menu quý mới.", False, 0),
]

DEMO_INGREDIENTS = [
    # (name, unit, current_stock, min_stock, is_active)
    ("Cà phê hạt", "g", Decimal("1850.000"), Decimal("500.000"), True),
    ("Sữa tươi", "ml", Decimal("4200.000"), Decimal("1000.000"), True),
    ("Sữa đặc", "g", Decimal("1600.000"), Decimal("400.000"), True),
    ("Đường", "g", Decimal("2400.000"), Decimal("500.000"), True),
    ("Trà lá", "g", Decimal("950.000"), Decimal("250.000"), True),
    ("Đào ngâm", "g", Decimal("180.000"), Decimal("300.000"), True),      # low_stock
    ("Bột mì", "g", Decimal("2800.000"), Decimal("600.000"), True),
    ("Bơ", "g", Decimal("900.000"), Decimal("300.000"), True),
    ("Cam", "quả", Decimal("8.000"), Decimal("15.000"), True),           # low_stock
    ("Xoài", "g", Decimal("1400.000"), Decimal("400.000"), True),
    ("Dưa hấu", "g", Decimal("2100.000"), Decimal("500.000"), True),
    ("Mật ong", "ml", Decimal("650.000"), Decimal("200.000"), True),
    ("Trân châu đen", "g", Decimal("150.000"), Decimal("250.000"), True),   # low_stock
    ("Bột matcha", "g", Decimal("60.000"), Decimal("100.000"), True),       # low_stock
    ("Bột cacao", "g", Decimal("70.000"), Decimal("150.000"), True),        # low_stock
    ("Kem tươi", "ml", Decimal("1100.000"), Decimal("300.000"), True),
    ("Trứng muối", "quả", Decimal("24.000"), Decimal("10.000"), True),
    ("Vải ngâm", "g", Decimal("0.000"), Decimal("100.000"), False),
]

DEMO_NOTES_DRINK = [
    "",
    "",
    "",
    "ít đá",
    "không đường",
    "ít đường",
    "ấm",
    "đá riêng",
    "nhiều sữa",
]
DEMO_NOTES_FOOD = ["", "", "", "hâm nóng", "cắt đôi", "mang về"]
DIFFERENCE_CHOICES = [
    Decimal("0"),
    Decimal("0"),
    Decimal("0"),
    Decimal("0"),
    Decimal("0"),
    Decimal("0"),
    Decimal("0"),
    Decimal("5000"),
    Decimal("-5000"),
    Decimal("10000"),
    Decimal("-10000"),
    Decimal("-15000"),
    Decimal("20000"),
]


def _vn_dt(day: date, hour: int, minute: int, second: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute, second), tzinfo=VN_TZ)


def _pick_order_time(rng: random.Random, day: date, is_morning: bool) -> datetime:
    if is_morning:
        # Peak 07:00-09:00 and 12:00-13:00
        bucket = rng.choices(
            ["peak_am", "mid_am", "peak_noon"],
            weights=[45, 25, 30],
        )[0]
        if bucket == "peak_am":
            hour = rng.choice([7, 8])
        elif bucket == "mid_am":
            hour = rng.choice([9, 10, 11])
        else:
            hour = rng.choice([12, 13])
    else:
        # Peak 15:00-17:00
        bucket = rng.choices(
            ["early_pm", "peak_pm", "evening"],
            weights=[20, 50, 30],
        )[0]
        if bucket == "early_pm":
            hour = 14
        elif bucket == "peak_pm":
            hour = rng.choice([15, 16, 17])
        else:
            hour = rng.choice([18, 19, 20])
    minute = rng.randint(0, 59)
    second = rng.randint(0, 59)
    return _vn_dt(day, hour, minute, second)


class Command(BaseCommand):
    help = "Sinh dữ liệu vận hành mẫu sát thực tế cho 14 ngày gần nhất (tách biệt với seed_data)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Xoá dữ liệu demo đã sinh trước đó rồi tạo lại.",
        )

    def handle(self, *args, **options):
        reset = options["reset"]
        rng = random.Random(20261224)

        with transaction.atomic():
            if reset:
                self._reset_demo_data()
            elif Order.objects.filter(request_id__startswith=DEMO_REQUEST_PREFIX).exists():
                self.stdout.write(
                    "Dữ liệu demo đã tồn tại. Dùng `manage.py seed_demo --reset` để sinh lại."
                )
                return

            users = self._ensure_users()
            categories = self._ensure_categories()
            items, active_items, weights = self._ensure_items(categories)
            ingredients = self._ensure_ingredients()

            today_vn = timezone.localtime(timezone.now(), VN_TZ).date()
            start_day = today_vn - timedelta(days=14)
            end_day = today_vn - timedelta(days=1)

            manager = users["manager"]
            staff_pool = [users[name] for name in DEMO_STAFF_USERNAMES]

            movements_count = self._create_stock_movements(
                ingredients, manager, start_day, end_day, rng
            )
            audit_logs = self._build_user_audit_logs(users, start_day)
            shifts_count, orders_count, order_items_count = self._create_shifts_and_orders(
                start_day=start_day,
                end_day=end_day,
                staff_pool=staff_pool,
                active_items=active_items,
                weights=weights,
                rng=rng,
                audit_logs=audit_logs,
            )

            for log_spec in audit_logs:
                log_obj = AuditLog.objects.create(
                    actor=log_spec.actor,
                    action=log_spec.action,
                    object_type=log_spec.object_type,
                    object_id=log_spec.object_id,
                    description=log_spec.description,
                )
                AuditLog.objects.filter(pk=log_obj.pk).update(
                    created_at=log_spec._demo_ts
                )
            created_logs_count = len(audit_logs)

        low_stock_count = sum(
            1
            for ing in ingredients.values()
            if ing.is_active and ing.current_stock < ing.min_stock
        )
        self.stdout.write(
            f"Đã sinh dữ liệu demo 14 ngày ({start_day:%Y-%m-%d} → {end_day:%Y-%m-%d}): "
            f"{len(users)} tài khoản, {len(categories)} loại, {len(items)} món, "
            f"{len(ingredients)} nguyên liệu ({low_stock_count} dưới ngưỡng), "
            f"{shifts_count} ca, {orders_count} đơn, {order_items_count} dòng món, "
            f"{movements_count} điều chỉnh kho, {created_logs_count} nhật ký."
        )

    def _reset_demo_data(self):
        demo_orders = list(
            Order.objects.filter(request_id__startswith=DEMO_REQUEST_PREFIX)
        )
        demo_shift_ids = {order.shift_id for order in demo_orders}
        Order.objects.filter(request_id__startswith=DEMO_REQUEST_PREFIX).delete()
        Shift.objects.filter(pk__in=demo_shift_ids).delete()
        StockMovement.objects.filter(reason__startswith="[DEMO]").delete()
        AuditLog.objects.filter(description__endswith=DEMO_AUDIT_TAG).delete()

    def _ensure_users(self):
        users = {}
        for username, role, is_active, full_name, phone in DEMO_USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "role": role,
                    "is_active": is_active,
                    "full_name": full_name,
                    "phone": phone,
                },
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save(update_fields=["password"])
            users[username] = user
        return users

    def _ensure_categories(self):
        categories = {}
        for name, description in DEMO_CATEGORIES:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={"description": description},
            )
            categories[name] = cat
        return categories

    def _ensure_items(self, categories):
        items = {}
        active_items = []
        weights = []
        for name, cat_name, price, unit, desc, is_active, weight in DEMO_ITEMS:
            item, _ = MenuItem.objects.get_or_create(
                name=name,
                defaults={
                    "category": categories[cat_name],
                    "price": price,
                    "unit": unit,
                    "description": desc,
                    "is_active": is_active,
                },
            )
            items[name] = item
            if item.is_active and weight > 0:
                active_items.append(item)
                weights.append(weight)
        return items, active_items, weights

    def _ensure_ingredients(self):
        ingredients = {}
        for name, unit, current_stock, min_stock, is_active in DEMO_INGREDIENTS:
            ing, _ = Ingredient.objects.get_or_create(
                name=name,
                defaults={
                    "unit": unit,
                    "current_stock": current_stock,
                    "min_stock": min_stock,
                    "is_active": is_active,
                },
            )
            ingredients[name] = ing
        return ingredients

    def _create_stock_movements(self, ingredients, manager, start_day, end_day, rng):
        planned = [
            ("Cà phê hạt", Decimal("1000.000"), "[DEMO] Nhập hàng đầu kỳ", start_day, 8, 15),
            ("Sữa tươi", Decimal("3000.000"), "[DEMO] Nhập hàng sữa tươi", start_day, 8, 25),
            ("Đường", Decimal("1000.000"), "[DEMO] Nhập đường trắng", start_day + timedelta(days=1), 9, 5),
            ("Trà lá", Decimal("500.000"), "[DEMO] Nhập trà lá lô mới", start_day + timedelta(days=2), 9, 40),
            ("Bột mì", Decimal("1500.000"), "[DEMO] Nhập bột làm bánh", start_day + timedelta(days=3), 10, 0),
            ("Đào ngâm", Decimal("-220.000"), "[DEMO] Hao hụt pha chế tuần 1", start_day + timedelta(days=5), 18, 10),
            ("Sữa tươi", Decimal("-600.000"), "[DEMO] Kiểm kê cuối tuần 1", start_day + timedelta(days=6), 19, 30),
            ("Cam", Decimal("-12.000"), "[DEMO] Loại bỏ quả dập", start_day + timedelta(days=8), 11, 20),
            ("Bột cacao", Decimal("-130.000"), "[DEMO] Kiểm kê giữa kỳ", start_day + timedelta(days=9), 14, 45),
            ("Cà phê hạt", Decimal("500.000"), "[DEMO] Nhập bổ sung hạt rang", start_day + timedelta(days=10), 8, 30),
            ("Xoài", Decimal("-250.000"), "[DEMO] Hao hụt sơ chế", start_day + timedelta(days=11), 17, 15),
            ("Kem tươi", Decimal("600.000"), "[DEMO] Nhập kem tươi cuối kỳ", start_day + timedelta(days=12), 9, 10),
            ("Đào ngâm", Decimal("-100.000"), "[DEMO] Kiểm kê tồn thấp", end_day, 19, 0),
        ]
        count = 0
        for name, delta, reason, day, hour, minute in planned:
            ing = ingredients.get(name)
            if ing is None:
                continue
            obj = StockMovement.objects.create(
                ingredient=ing,
                delta=delta,
                reason=reason,
                created_by=manager,
            )
            StockMovement.objects.filter(pk=obj.pk).update(
                created_at=_vn_dt(day, hour, minute, rng.randint(0, 59))
            )
            count += 1
        return count

    def _build_user_audit_logs(self, users, start_day):
        logs = []
        admin = users["admin"]
        base_day = start_day - timedelta(days=1)

        def add(actor, action, obj_type, obj_id, desc, ts):
            entry = AuditLog(
                actor=actor,
                action=action,
                object_type=obj_type,
                object_id=str(obj_id),
                description=f"{desc} {DEMO_AUDIT_TAG}",
            )
            entry._demo_ts = ts
            logs.append(entry)

        for idx, uname in enumerate(PENDING_USERNAMES):
            u = users[uname]
            add(u, "REGISTER", "User", u.id, f"Tự đăng ký tài khoản {uname}", _vn_dt(base_day, 10, 15 + idx * 20))
        for idx, uname in enumerate(LOCKED_USERNAMES):
            u = users[uname]
            add(admin, "USER_LOCK", "User", u.id, f"Khoá tài khoản {uname}", _vn_dt(base_day, 16, 30 + idx * 10))
        for idx, uname in enumerate(("linh", "huy", "trang", "minh")):
            u = users[uname]
            add(admin, "USER_APPROVE", "User", u.id, f"Duyệt tài khoản {uname}", _vn_dt(base_day, 9, idx * 10))
        return logs

    def _next_invoice_seq(self, prefix: str) -> int:
        latest = (
            Order.objects.filter(invoice_number__startswith=prefix)
            .order_by("-invoice_number")
            .values_list("invoice_number", flat=True)
            .first()
        )
        return int(latest[len(prefix):]) + 1 if latest else 1

    def _create_shifts_and_orders(
        self,
        start_day,
        end_day,
        staff_pool,
        active_items,
        weights,
        rng,
        audit_logs,
    ):
        total_shifts = 0
        total_orders = 0
        total_order_items = 0

        day = start_day
        while day <= end_day:
            day_prefix = f"INV-{day:%Y%m%d}-"
            seq = self._next_invoice_seq(day_prefix)

            morning_staff, afternoon_staff = rng.sample(staff_pool, 2)
            for is_morning, staff_user in ((True, morning_staff), (False, afternoon_staff)):
                opened_at = _vn_dt(day, 7, 0) if is_morning else _vn_dt(day, 14, 0)
                closed_at = _vn_dt(day, 14, 0) if is_morning else _vn_dt(day, 21, 30)
                opening_cash = Decimal(rng.choice(["500000", "800000", "1000000"]))
                shift = Shift.objects.create(
                    user=staff_user,
                    status=Shift.Status.CLOSED,
                    closed_at=closed_at,
                    opening_cash=opening_cash,
                    note="Ca sáng" if is_morning else "Ca chiều",
                )
                Shift.objects.filter(pk=shift.pk).update(opened_at=opened_at)
                total_shifts += 1

                login_log = AuditLog(
                    actor=staff_user,
                    action="LOGIN",
                    object_type="User",
                    object_id=str(staff_user.id),
                    description=f"Đăng nhập {staff_user.username} {DEMO_AUDIT_TAG}",
                )
                login_log._demo_ts = opened_at - timedelta(minutes=rng.randint(2, 8))
                audit_logs.append(login_log)

                open_log = AuditLog(
                    actor=staff_user,
                    action="SHIFT_OPEN",
                    object_type="Shift",
                    object_id=str(shift.id),
                    description=f"Mở ca #{shift.id}, tiền đầu ca {opening_cash} {DEMO_AUDIT_TAG}",
                )
                open_log._demo_ts = opened_at
                audit_logs.append(open_log)

                order_count = rng.randint(8, 20)
                order_times = sorted(
                    _pick_order_time(rng, day, is_morning) for _ in range(order_count)
                )
                cash_total = Decimal("0")

                for paid_at in order_times:
                    line_count = rng.choices([1, 2, 3, 4], weights=[38, 40, 17, 5])[0]
                    chosen_items = rng.choices(active_items, weights=weights, k=line_count)
                    lines_data = []
                    order_total = Decimal("0")
                    for menu_item in chosen_items:
                        qty = rng.choices([1, 2, 3], weights=[70, 24, 6])[0]
                        if menu_item.category.name == "Bánh ngọt":
                            note = rng.choice(DEMO_NOTES_FOOD)
                        else:
                            note = rng.choice(DEMO_NOTES_DRINK)
                        lines_data.append((menu_item, qty, note))
                        order_total += menu_item.price * qty

                    payment_method = rng.choices(
                        [Order.PaymentMethod.CASH, Order.PaymentMethod.BANK_TRANSFER],
                        weights=[62, 38],
                    )[0]
                    if payment_method == Order.PaymentMethod.CASH:
                        received_amount = order_total
                        payment_reference = ""
                        cash_total += order_total
                    else:
                        received_amount = None
                        payment_reference = f"FT{day:%y%m%d}{seq:06d}"

                    invoice_number = f"{day_prefix}{seq:06d}"
                    request_id = f"{DEMO_REQUEST_PREFIX}{day:%Y%m%d}-{seq:04d}"
                    seq += 1

                    order = Order.objects.create(
                        shift=shift,
                        invoice_number=invoice_number,
                        payment_method=payment_method,
                        received_amount=received_amount,
                        change_amount=Decimal("0"),
                        payment_reference=payment_reference,
                        total_amount=order_total,
                        request_id=request_id,
                    )
                    Order.objects.filter(pk=order.pk).update(paid_at=paid_at)
                    total_orders += 1
                    for menu_item, qty, note in lines_data:
                        OrderItem.objects.create(
                            order=order,
                            menu_item=menu_item,
                            item_name=menu_item.name,
                            unit_price=menu_item.price,
                            quantity=qty,
                            note=note,
                        )
                        total_order_items += 1
                    order_log = AuditLog(
                        actor=staff_user,
                        action="ORDER_CREATE",
                        object_type="Order",
                        object_id=str(order.id),
                        description=f"{order.invoice_number}, tổng {order.total_amount} {DEMO_AUDIT_TAG}",
                    )
                    order_log._demo_ts = paid_at
                    audit_logs.append(order_log)

                expected_cash = opening_cash + cash_total
                cash_diff = rng.choice(DIFFERENCE_CHOICES)
                closing_cash = expected_cash + cash_diff
                shift_note = "Ca sáng" if is_morning else "Ca chiều"
                if cash_diff > 0:
                    shift_note = f"{shift_note} (thừa {cash_diff:,.0f}đ khi chốt ca)"
                elif cash_diff < 0:
                    shift_note = f"{shift_note} (thiếu {abs(cash_diff):,.0f}đ khi chốt ca)"

                Shift.objects.filter(pk=shift.pk).update(
                    expected_cash=expected_cash,
                    closing_cash=closing_cash,
                    cash_difference=cash_diff,
                    note=shift_note,
                )
                close_log = AuditLog(
                    actor=staff_user,
                    action="SHIFT_CLOSE",
                    object_type="Shift",
                    object_id=str(shift.id),
                    description=f"Đóng ca #{shift.id}, chênh lệch {cash_diff} {DEMO_AUDIT_TAG}",
                )
                close_log._demo_ts = closed_at
                audit_logs.append(close_log)

            day += timedelta(days=1)

        return total_shifts, total_orders, total_order_items
