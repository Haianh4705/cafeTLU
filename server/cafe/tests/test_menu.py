from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from cafe.models import Category, MenuItem, User

PASSWORD = "MatKhau123"


class MenuTests(TestCase):
    def setUp(self):
        self.coffee = Category.objects.create(name="Cà phê")
        self.tea = Category.objects.create(name="Trà")
        self.milk_coffee = MenuItem.objects.create(
            category=self.coffee,
            name="Cà phê sữa",
            price=Decimal("40000"),
        )
        self.iced_tea = MenuItem.objects.create(
            category=self.tea,
            name="Trà đào",
            price=Decimal("45000"),
        )
        self.green_tea = MenuItem.objects.create(
            category=self.tea,
            name="Trà xanh",
            price=Decimal("30000"),
            is_active=False,
        )
        User.objects.create_user(
            username="nhanvien",
            password=PASSWORD,
            role=User.Role.STAFF,
        )
        User.objects.create_user(
            username="quanly",
            password=PASSWORD,
            role=User.Role.MANAGER,
        )
        self.staff = self.as_user("nhanvien")
        self.manager = self.as_user("quanly")

    def as_user(self, username):
        client = APIClient()
        token = client.post(
            "/api/auth/login/",
            {"username": username, "password": PASSWORD},
            format="json",
        ).data["token"]
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def names(self, response):
        return {item["name"] for item in response.data}

    def test_staff_list_hides_inactive_items(self):
        response = self.staff.get("/api/items/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.names(response), {"Cà phê sữa", "Trà đào"})

    def test_staff_active_filter_still_hides_inactive_items(self):
        response = self.staff.get("/api/items/", {"is_active": "false"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_staff_cannot_read_inactive_item(self):
        response = self.staff.get(f"/api/items/{self.green_tea.id}/")
        self.assertEqual(response.status_code, 404)

    def test_manager_can_read_inactive_item(self):
        response = self.manager.get(f"/api/items/{self.green_tea.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "Trà xanh")

    def test_staff_cannot_create_or_delete_items(self):
        create = self.staff.post(
            "/api/items/",
            {"category": self.coffee.id, "name": "Bánh mì", "price": "20000"},
            format="json",
        )
        self.assertEqual(create.status_code, 403)
        response = self.staff.delete(f"/api/items/{self.milk_coffee.id}/")
        self.assertEqual(response.status_code, 403)

    def test_staff_cannot_create_or_delete_categories(self):
        create = self.staff.post(
            "/api/categories/",
            {"name": "Bánh ngọt"},
            format="json",
        )
        self.assertEqual(create.status_code, 403)
        response = self.staff.delete(f"/api/categories/{self.tea.id}/")
        self.assertEqual(response.status_code, 403)

    def test_manager_item_lifecycle(self):
        created = self.manager.post(
            "/api/items/",
            {
                "category": self.coffee.id,
                "name": "  Bánh mì  ",
                "price": "20000",
                "unit": "cái",
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data["name"], "Bánh mì")
        self.assertEqual(created.data["price"], "20000.00")
        item_id = created.data["id"]

        patched = self.manager.patch(
            f"/api/items/{item_id}/",
            {"price": "25000"},
            format="json",
        )
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(patched.data["price"], "25000.00")

        deleted = self.manager.delete(f"/api/items/{item_id}/")
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(MenuItem.objects.get(pk=item_id).is_active)

        restored = self.manager.patch(
            f"/api/items/{item_id}/",
            {"is_active": True},
            format="json",
        )
        self.assertEqual(restored.status_code, 200)
        self.assertEqual(self.staff.get(f"/api/items/{item_id}/").status_code, 200)

    def test_search_filter(self):
        response = self.manager.get("/api/items/", {"q": "trà"})
        self.assertEqual(self.names(response), {"Trà đào", "Trà xanh"})

    def test_category_filter(self):
        response = self.manager.get("/api/items/", {"category": self.tea.id})
        self.assertEqual(self.names(response), {"Trà đào", "Trà xanh"})

    def test_price_range_filter(self):
        response = self.manager.get(
            "/api/items/",
            {"price_min": "40000", "price_max": "45000"},
        )
        self.assertEqual(self.names(response), {"Cà phê sữa", "Trà đào"})

    def test_ordering_by_price(self):
        ascending = self.manager.get("/api/items/", {"ordering": "price"})
        self.assertEqual(
            [item["price"] for item in ascending.data],
            ["30000.00", "40000.00", "45000.00"],
        )
        descending = self.manager.get("/api/items/", {"ordering": "-price"})
        self.assertEqual(
            [item["price"] for item in descending.data],
            ["45000.00", "40000.00", "30000.00"],
        )

    def test_invalid_price_bounds_are_rejected(self):
        for value in ["nan", "abc", "Infinity"]:
            response = self.manager.get("/api/items/", {"price_min": value})
            self.assertEqual(response.status_code, 400)

    def test_invalid_filter_values_are_rejected(self):
        params = [
            {"category": "abc"},
            {"is_active": "maybe"},
            {"ordering": "bogus"},
        ]
        for query in params:
            response = self.manager.get("/api/items/", query)
            self.assertEqual(response.status_code, 400)

    def test_is_active_flag_is_case_insensitive(self):
        response = self.manager.get("/api/items/", {"is_active": "TRUE"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)

    def test_item_price_must_be_positive(self):
        response = self.manager.post(
            "/api/items/",
            {"category": self.coffee.id, "name": "Trà sữa", "price": "0"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_duplicate_item_name_is_rejected(self):
        response = self.manager.post(
            "/api/items/",
            {"category": self.coffee.id, "name": "Cà phê sữa", "price": "10000"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(["Món này đã tồn tại."], response.data["name"])

    def test_duplicate_inactive_item_name_gives_reactivate_hint(self):
        response = self.manager.post(
            "/api/items/",
            {"category": self.coffee.id, "name": "Trà xanh", "price": "10000"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            ["Món này đã ngừng bán. Hãy chọn món đó và bấm Bán lại."],
            response.data["name"],
        )

    def test_patch_item_with_own_name_is_allowed(self):
        response = self.manager.patch(
            f"/api/items/{self.iced_tea.id}/",
            {"name": "Trà đào", "price": "45000"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)

    def test_duplicate_category_name_is_rejected(self):
        response = self.manager.post(
            "/api/categories/",
            {"name": "Trà"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_category_with_items_cannot_be_deleted(self):
        response = self.manager.delete(f"/api/categories/{self.tea.id}/")
        self.assertEqual(response.status_code, 400)
        self.assertTrue(Category.objects.filter(pk=self.tea.id).exists())

    def test_empty_category_can_be_deleted(self):
        empty = Category.objects.create(name="Bánh ngọt")
        response = self.manager.delete(f"/api/categories/{empty.id}/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Category.objects.filter(pk=empty.id).exists())

    def test_put_is_not_allowed(self):
        item = self.manager.put(
            f"/api/items/{self.milk_coffee.id}/",
            {
                "category": self.coffee.id,
                "name": self.milk_coffee.name,
                "price": "41000",
            },
            format="json",
        )
        self.assertEqual(item.status_code, 405)
        category = self.manager.put(
            f"/api/categories/{self.coffee.id}/",
            {"name": self.coffee.name, "description": ""},
            format="json",
        )
        self.assertEqual(category.status_code, 405)

    def test_category_has_no_active_flag(self):
        response = self.manager.get("/api/categories/")
        self.assertEqual(response.status_code, 200)
        for category in response.data:
            self.assertNotIn("is_active", category)
        created = self.manager.post(
            "/api/categories/",
            {"name": "Bánh mặn", "is_active": False},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertNotIn("is_active", created.data)

    def test_list_requires_authentication(self):
        self.assertEqual(APIClient().get("/api/items/").status_code, 401)
