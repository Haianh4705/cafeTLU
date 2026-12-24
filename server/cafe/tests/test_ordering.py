from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from cafe.models import (
    AuditLog,
    Category,
    Ingredient,
    MenuItem,
    Order,
    Shift,
    StockMovement,
    User,
)

PASSWORD = "TestPassword@2026"


class OrderingContractTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Names deliberately unsorted alphabetically to prove sorting is by id, not name.
        cls.admin_user = User.objects.create_user(
            username="z_admin", password=PASSWORD, role=User.Role.ADMIN
        )
        cls.manager_user = User.objects.create_user(
            username="m_manager", password=PASSWORD, role=User.Role.MANAGER
        )
        cls.staff_user = User.objects.create_user(
            username="a_staff", password=PASSWORD, role=User.Role.STAFF
        )

        cls.cat_z = Category.objects.create(name="Zebra Loại")
        cls.cat_a = Category.objects.create(name="Alpha Loại")

        cls.item_z = MenuItem.objects.create(
            category=cls.cat_z, name="Zebra Món", price=Decimal("50000")
        )
        cls.item_a = MenuItem.objects.create(
            category=cls.cat_a, name="Alpha Món", price=Decimal("20000")
        )

        cls.ing_z = Ingredient.objects.create(
            name="Zebra Nguyên liệu", unit="g", current_stock=Decimal("500"), min_stock=Decimal("100")
        )
        cls.ing_a = Ingredient.objects.create(
            name="Alpha Nguyên liệu", unit="g", current_stock=Decimal("500"), min_stock=Decimal("100")
        )
        cls.mov_1 = StockMovement.objects.create(
            ingredient=cls.ing_z, delta=Decimal("100"), reason="Nhập 1", created_by=cls.manager_user
        )
        cls.mov_2 = StockMovement.objects.create(
            ingredient=cls.ing_z, delta=Decimal("-50"), reason="Xuất 2", created_by=cls.manager_user
        )

        now = timezone.now()
        cls.shift_old = Shift.objects.create(
            user=cls.staff_user, status=Shift.Status.CLOSED, opening_cash=Decimal("0")
        )
        Shift.objects.filter(pk=cls.shift_old.pk).update(opened_at=now - timedelta(days=2))
        cls.shift_new = Shift.objects.create(
            user=cls.staff_user, status=Shift.Status.CLOSED, opening_cash=Decimal("0")
        )
        Shift.objects.filter(pk=cls.shift_new.pk).update(opened_at=now - timedelta(days=1))

        cls.order_1 = Order.objects.create(
            shift=cls.shift_old,
            invoice_number="INV-20261220-000001",
            payment_method=Order.PaymentMethod.CASH,
            received_amount=Decimal("50000"),
            change_amount=Decimal("0"),
            total_amount=Decimal("50000"),
        )
        cls.order_2 = Order.objects.create(
            shift=cls.shift_new,
            invoice_number="INV-20261221-000001",
            payment_method=Order.PaymentMethod.CASH,
            received_amount=Decimal("20000"),
            change_amount=Decimal("0"),
            total_amount=Decimal("20000"),
        )

        cls.log_1 = AuditLog.objects.create(
            actor=cls.manager_user, action="FIRST", description="first"
        )
        cls.log_2 = AuditLog.objects.create(
            actor=cls.manager_user, action="SECOND", description="second"
        )

    def _client_for(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def test_users_sorted_by_id_asc(self):
        client = self._client_for(self.admin_user)
        ids = [row["id"] for row in client.get("/api/users/").data]
        self.assertEqual(ids, [self.admin_user.id, self.manager_user.id, self.staff_user.id])

    def test_categories_sorted_by_id_asc(self):
        client = self._client_for(self.manager_user)
        ids = [row["id"] for row in client.get("/api/categories/").data]
        self.assertEqual(ids, [self.cat_z.id, self.cat_a.id])

    def test_items_default_sorted_by_id_asc_and_supports_ordering_param(self):
        client = self._client_for(self.manager_user)
        default_ids = [row["id"] for row in client.get("/api/items/").data]
        self.assertEqual(default_ids, [self.item_z.id, self.item_a.id])
        by_name = [row["id"] for row in client.get("/api/items/", {"ordering": "name"}).data]
        self.assertEqual(by_name, [self.item_a.id, self.item_z.id])
        by_price_desc = [row["id"] for row in client.get("/api/items/", {"ordering": "-price"}).data]
        self.assertEqual(by_price_desc, [self.item_z.id, self.item_a.id])
        by_id = [row["id"] for row in client.get("/api/items/", {"ordering": "id"}).data]
        self.assertEqual(by_id, [self.item_z.id, self.item_a.id])

    def test_orders_sorted_by_id_asc(self):
        client = self._client_for(self.manager_user)
        ids = [row["id"] for row in client.get("/api/orders/").data]
        self.assertEqual(ids, [self.order_1.id, self.order_2.id])

    def test_ingredients_and_movements_sorted_by_id_asc(self):
        client = self._client_for(self.manager_user)
        ing_ids = [row["id"] for row in client.get("/api/ingredients/").data]
        self.assertEqual(ing_ids, [self.ing_z.id, self.ing_a.id])
        mov_ids = [
            row["id"]
            for row in client.get(f"/api/ingredients/{self.ing_z.id}/movements/").data
        ]
        self.assertEqual(mov_ids, [self.mov_1.id, self.mov_2.id])

    def test_audit_logs_sorted_by_id_asc(self):
        client = self._client_for(self.manager_user)
        ids = [row["id"] for row in client.get("/api/audit-logs/").data]
        self.assertEqual(ids, [self.log_1.id, self.log_2.id])

    def test_shifts_sorted_newest_opened_first(self):
        client = self._client_for(self.manager_user)
        ids = [row["id"] for row in client.get("/api/shifts/").data]
        self.assertEqual(ids, [self.shift_new.id, self.shift_old.id])
