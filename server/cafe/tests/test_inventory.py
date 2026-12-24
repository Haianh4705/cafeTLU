from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from cafe.models import Category, Ingredient, MenuItem, StockMovement, User

PASSWORD = "MatKhau123"


class InventoryTests(TestCase):
    def setUp(self):
        self.staff_user = User.objects.create_user(
            username="nhanvien",
            password=PASSWORD,
            role=User.Role.STAFF,
        )
        self.manager_user = User.objects.create_user(
            username="quanly",
            password=PASSWORD,
            role=User.Role.MANAGER,
        )
        self.admin_user = User.objects.create_user(
            username="admin",
            password=PASSWORD,
            role=User.Role.ADMIN,
        )
        self.milk = Ingredient.objects.create(
            name="Sữa tươi",
            unit="ml",
            current_stock=Decimal("1000"),
            min_stock=Decimal("200"),
        )
        self.staff = self.as_user(self.staff_user)
        self.manager = self.as_user(self.manager_user)
        self.admin = self.as_user(self.admin_user)

    def as_user(self, user):
        client = APIClient()
        token = client.post(
            "/api/auth/login/",
            {"username": user.username, "password": PASSWORD},
            format="json",
        ).data["token"]
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def adjust(self, client, ingredient_id, new_stock, reason="Nhập thêm"):
        return client.post(
            f"/api/ingredients/{ingredient_id}/adjust/",
            {"new_stock": new_stock, "reason": reason},
            format="json",
        )


class IngredientAccessTests(InventoryTests):
    def test_manager_lists_ingredients(self):
        response = self.manager.get("/api/ingredients/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[0]["current_stock"], "1000.000")
        self.assertIs(response.data[0]["low_stock"], False)

    def test_staff_is_denied_every_stock_endpoint(self):
        self.assertEqual(self.staff.get("/api/ingredients/").status_code, 403)
        self.assertEqual(
            self.staff.post(
                "/api/ingredients/",
                {"name": "Đường", "unit": "g", "min_stock": "100"},
                format="json",
            ).status_code,
            403,
        )
        self.assertEqual(
            self.staff.patch(
                f"/api/ingredients/{self.milk.id}/",
                {"min_stock": "1"},
                format="json",
            ).status_code,
            403,
        )
        self.assertEqual(
            self.staff.delete(f"/api/ingredients/{self.milk.id}/").status_code,
            403,
        )
        self.assertEqual(
            self.adjust(self.staff, self.milk.id, "1").status_code,
            403,
        )
        self.assertEqual(
            self.staff.get(f"/api/ingredients/{self.milk.id}/movements/").status_code,
            403,
        )

    def test_unauthenticated_requests_are_rejected(self):
        client = APIClient()
        self.assertEqual(client.get("/api/ingredients/").status_code, 401)
        self.assertEqual(
            client.post(
                f"/api/ingredients/{self.milk.id}/adjust/",
                {"new_stock": "1", "reason": "x"},
                format="json",
            ).status_code,
            401,
        )

    def test_admin_can_access_stock(self):
        self.assertEqual(self.admin.get("/api/ingredients/").status_code, 200)


class IngredientCrudTests(InventoryTests):
    def test_create_starts_at_zero_and_ignores_stock(self):
        response = self.manager.post(
            "/api/ingredients/",
            {
                "name": "Đường",
                "unit": "g",
                "min_stock": "100.000",
                "current_stock": "999.000",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["current_stock"], "0.000")
        self.assertIs(response.data["low_stock"], True)

    def test_create_validation(self):
        duplicate = self.manager.post(
            "/api/ingredients/",
            {"name": "Sữa tươi", "unit": "ml", "min_stock": "1"},
            format="json",
        )
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(["Nguyên liệu này đã tồn tại."], duplicate.data["name"])
        negative = self.manager.post(
            "/api/ingredients/",
            {"name": "Muối", "unit": "g", "min_stock": "-1"},
            format="json",
        )
        self.assertEqual(negative.status_code, 400)
        missing = self.manager.post(
            "/api/ingredients/",
            {"unit": "g", "min_stock": "1"},
            format="json",
        )
        self.assertEqual(missing.status_code, 400)

    def test_patch_updates_fields_but_not_stock(self):
        response = self.manager.patch(
            f"/api/ingredients/{self.milk.id}/",
            {"name": "Sữa tươi tiệt trùng", "unit": "lít", "min_stock": "300.000"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.milk.refresh_from_db()
        self.assertEqual(self.milk.name, "Sữa tươi tiệt trùng")
        self.assertEqual(self.milk.unit, "lít")
        self.assertEqual(self.milk.min_stock, Decimal("300.000"))
        self.assertEqual(self.milk.current_stock, Decimal("1000.000"))
        ignored = self.manager.patch(
            f"/api/ingredients/{self.milk.id}/",
            {"current_stock": "9999.000"},
            format="json",
        )
        self.assertEqual(ignored.status_code, 200)
        self.milk.refresh_from_db()
        self.assertEqual(self.milk.current_stock, Decimal("1000.000"))

    def test_duplicate_inactive_ingredient_gives_reuse_hint(self):
        self.manager.delete(f"/api/ingredients/{self.milk.id}/")
        response = self.manager.post(
            "/api/ingredients/",
            {"name": "Sữa tươi", "unit": "ml", "min_stock": "1"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            ["Nguyên liệu này đã ngừng dùng. Hãy chọn nguyên liệu đó và bấm Dùng lại."],
            response.data["name"],
        )

    def test_put_is_not_allowed(self):
        response = self.manager.put(
            f"/api/ingredients/{self.milk.id}/",
            {"name": self.milk.name, "unit": "ml", "min_stock": "100"},
            format="json",
        )
        self.assertEqual(response.status_code, 405)

    def test_delete_is_a_soft_delete(self):
        first = self.manager.delete(f"/api/ingredients/{self.milk.id}/")
        self.assertEqual(first.status_code, 204)
        self.milk.refresh_from_db()
        self.assertFalse(self.milk.is_active)
        second = self.manager.delete(f"/api/ingredients/{self.milk.id}/")
        self.assertEqual(second.status_code, 204)
        self.assertTrue(Ingredient.objects.filter(pk=self.milk.id).exists())


class StockAdjustTests(InventoryTests):
    def test_adjust_records_positive_movement(self):
        response = self.adjust(self.manager, self.milk.id, "1200.000")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["current_stock"], "1200.000")
        self.assertIs(response.data["low_stock"], False)
        movement = StockMovement.objects.get(ingredient=self.milk)
        self.assertEqual(movement.delta, Decimal("200.000"))
        self.assertEqual(movement.reason, "Nhập thêm")
        self.assertEqual(movement.created_by, self.manager_user)
        listed = self.manager.get(f"/api/ingredients/{self.milk.id}/movements/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.data[0]["delta"], "200.000")
        self.assertEqual(listed.data[0]["created_by_username"], "quanly")

    def test_second_adjust_negative_delta_and_warning(self):
        self.adjust(self.manager, self.milk.id, "1200")
        response = self.adjust(self.manager, self.milk.id, "100.000", "Hao hụt")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["current_stock"], "100.000")
        self.assertIs(response.data["low_stock"], True)
        self.milk.refresh_from_db()
        self.assertEqual(self.milk.current_stock, Decimal("100.000"))
        movements = self.manager.get(
            f"/api/ingredients/{self.milk.id}/movements/"
        ).data
        self.assertEqual([row["delta"] for row in movements], ["-1100.000", "200.000"])

    def test_negative_stock_is_rejected(self):
        response = self.adjust(self.manager, self.milk.id, "-1.000")
        self.assertEqual(response.status_code, 400)
        self.milk.refresh_from_db()
        self.assertEqual(self.milk.current_stock, Decimal("1000.000"))
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_blank_reason_is_rejected(self):
        for reason in ("", "   "):
            response = self.adjust(self.manager, self.milk.id, "900", reason)
            self.assertEqual(response.status_code, 400)
        self.milk.refresh_from_db()
        self.assertEqual(self.milk.current_stock, Decimal("1000.000"))
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_missing_new_stock_is_rejected(self):
        response = self.manager.post(
            f"/api/ingredients/{self.milk.id}/adjust/",
            {"reason": "Thiếu số"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_unknown_and_non_numeric_ids_return_404(self):
        self.assertEqual(self.adjust(self.manager, 999999, "1").status_code, 404)
        self.assertEqual(self.adjust(self.manager, "abc", "1").status_code, 404)
        self.assertEqual(
            self.manager.get("/api/ingredients/999999/movements/").status_code,
            404,
        )
        self.assertEqual(
            self.manager.get("/api/ingredients/abc/movements/").status_code,
            404,
        )


class StockAndSalesTests(InventoryTests):
    def test_selling_does_not_change_stock(self):
        category = Category.objects.create(name="Cà phê")
        MenuItem.objects.create(
            category=category,
            name="Cà phê sữa",
            price=Decimal("40000"),
        )
        self.staff.post(
            "/api/shifts/open/",
            {"opening_cash": "100000"},
            format="json",
        )
        response = self.staff.post(
            "/api/orders/",
            {
                "items": [{"menu_item": MenuItem.objects.get().id, "quantity": 2}],
                "payment_method": "CASH",
                "received_amount": "100000",
                "request_id": "stock-check-1",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.milk.refresh_from_db()
        self.assertEqual(self.milk.current_stock, Decimal("1000.000"))
        self.assertEqual(StockMovement.objects.count(), 0)
