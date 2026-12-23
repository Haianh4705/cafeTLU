from decimal import Decimal

from django.core.management.base import BaseCommand

from cafe.models import Category, MenuItem, User


PASSWORD = "CafeTLU@2026"

USERS = [
    ("admin", User.Role.ADMIN, True),
    ("manager", User.Role.MANAGER, True),
    ("staff", User.Role.STAFF, True),
    ("nhanvienmoi", User.Role.STAFF, False),
]

CATEGORIES = ["Cà phê", "Trà", "Bánh ngọt", "Nước ép"]

ITEMS = [
    ("Cà phê sữa", "Cà phê", Decimal("40000")),
    ("Cà phê đen", "Cà phê", Decimal("35000")),
    ("Trà đào", "Trà", Decimal("45000")),
    ("Trà xanh", "Trà", Decimal("40000")),
    ("Croissant bơ", "Bánh ngọt", Decimal("35000")),
    ("Bánh mì que", "Bánh ngọt", Decimal("25000")),
    ("Nước cam", "Nước ép", Decimal("50000")),
    ("Sinh tố xoài", "Nước ép", Decimal("55000")),
]


class Command(BaseCommand):
    help = "Tạo dữ liệu mẫu cho CafeTLU."

    def handle(self, *args, **options):
        user_created = 0
        user_drift = []
        for username, role, is_active in USERS:
            user = User.objects.filter(username=username).first()
            if user is None:
                User.objects.create_user(
                    username=username,
                    password=PASSWORD,
                    role=role,
                    is_active=is_active,
                )
                user_created += 1
            elif user.role != role or user.is_active != is_active:
                user_drift.append(username)

        category_created = 0
        categories = {category.name: category for category in Category.objects.all()}
        if not categories:
            for name in CATEGORIES:
                categories[name] = Category.objects.create(name=name)
                category_created += 1

        item_created = 0
        if not MenuItem.objects.exists():
            for name, category_name, price in ITEMS:
                category = categories.get(category_name)
                if category is None:
                    category = Category.objects.create(name=category_name)
                    categories[category_name] = category
                    category_created += 1
                MenuItem.objects.create(
                    name=name,
                    category=category,
                    price=price,
                )
                item_created += 1

        self.stdout.write(
            f"Người dùng: tạo mới {user_created}. "
            f"Loại: tạo mới {category_created}. "
            f"Món: tạo mới {item_created}."
        )
        if user_drift:
            self.stdout.write(
                f"Cảnh báo: {', '.join(user_drift)} khác dữ liệu mẫu, "
                "giữ nguyên trạng thái hiện tại."
            )
