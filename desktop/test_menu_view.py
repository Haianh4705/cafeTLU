import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ttkbootstrap as ttkb

from api_client import ApiError
from menu_view import MenuView

CATEGORIES = [
    {"id": 1, "name": "Cà phê", "description": "Cà phê phin"},
    {"id": 2, "name": "Trà", "description": "Trà trái cây"},
]

ITEMS = [
    {
        "id": 1,
        "category": 1,
        "category_name": "Cà phê",
        "name": "Cà phê sữa",
        "price": "40000.00",
        "unit": "ly",
        "description": "Cà phê phin với sữa đặc",
        "is_active": True,
    },
    {
        "id": 2,
        "category": 2,
        "category_name": "Trà",
        "name": "Trà đào",
        "price": "45000.00",
        "unit": "ly",
        "description": "Trà đào cam sả",
        "is_active": False,
    },
]


class FakeClient:
    def __init__(self):
        self.calls = []
        self.categories = [dict(category) for category in CATEGORIES]
        self.items = [dict(item) for item in ITEMS]
        self.errors = {}

    def _check(self, method, path):
        error = self.errors.get((method, path))
        if error is not None:
            raise error

    def get(self, path, params=None):
        self.calls.append(("GET", path, params))
        self._check("GET", path)
        if path == "categories/":
            return [dict(category) for category in self.categories]
        if path == "items/":
            return [dict(item) for item in self._filtered(params or {})]
        raise AssertionError(f"GET {path}")

    def _filtered(self, params):
        result = list(self.items)
        query = params.get("q")
        if query:
            result = [
                item
                for item in result
                if str(query).casefold() in str(item.get("name", "")).casefold()
            ]
        category = params.get("category")
        if category is not None:
            result = [
                item for item in result if str(item.get("category")) == str(category)
            ]
        return result

    def post(self, path, data=None):
        self.calls.append(("POST", path, data))
        self._check("POST", path)
        if path == "categories/":
            created = {
                "id": len(self.categories) + 1,
                "name": data["name"],
                "description": data["description"],
            }
            self.categories.append(created)
            return created
        if path == "items/":
            created = dict(data)
            created["id"] = 99
            created["category_name"] = self._category_name(data.get("category"))
            created["is_active"] = True
            self.items.append(created)
            return created
        raise AssertionError(f"POST {path}")

    def patch(self, path, data=None):
        self.calls.append(("PATCH", path, data))
        self._check("PATCH", path)
        item_id = path.strip("/").split("/")[-1]
        for item in self.items:
            if str(item.get("id")) == str(item_id):
                item.update(data)
                return dict(item)
        return {}

    def delete(self, path):
        self.calls.append(("DELETE", path, None))
        self._check("DELETE", path)
        return None

    def _category_name(self, category_id):
        for category in self.categories:
            if str(category.get("id")) == str(category_id):
                return category.get("name", "")
        return ""

    def calls_to(self, method, path):
        return [call for call in self.calls if call[0] == method and call[1] == path]


class MenuViewTest(unittest.TestCase):
    def setUp(self):
        self.root = ttkb.Window(themename="bootstrap-light")
        self.root.withdraw()
        self.client = FakeClient()
        self.view = MenuView(self.root, self.client)
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()

    def test_refresh_loads_categories_and_items(self):
        self.assertEqual("GET", self.client.calls[0][0])
        self.assertEqual("categories/", self.client.calls[0][1])
        self.assertEqual("GET", self.client.calls[1][0])
        self.assertEqual("items/", self.client.calls[1][1])
        self.assertIsNone(self.client.calls[1][2])
        self.assertEqual(2, len(self.view.categories))
        self.assertEqual(2, len(self.view.items))
        self.assertEqual(("1", "2"), self.view.categories_tree.get_children())
        self.assertEqual(("1", "2"), self.view.items_tree.get_children())
        self.assertEqual(
            ("1", "Cà phê sữa", "Cà phê", "40.000đ", "ly", "Đang bán"),
            tuple(self.view.items_tree.item("1", "values")),
        )
        self.assertEqual(
            ("2", "Trà đào", "Trà", "45.000đ", "ly", "Ngừng bán"),
            tuple(self.view.items_tree.item("2", "values")),
        )

    def test_create_item_posts_payload(self):
        self.client.calls.clear()
        self.assertTrue(
            self.view.create_item(1, "Bạc xỉu", "35000", "ly", "Cà phê sữa đá")
        )
        posts = self.client.calls_to("POST", "items/")
        self.assertEqual(1, len(posts))
        self.assertEqual(
            {
                "category": 1,
                "name": "Bạc xỉu",
                "price": "35000.00",
                "unit": "ly",
                "description": "Cà phê sữa đá",
            },
            posts[0][2],
        )
        self.assertIn("Bạc xỉu", self.view.message_var.get())
        self.assertTrue(self.client.calls_to("GET", "categories/"))

    def test_create_item_rejects_non_positive_price(self):
        self.client.calls.clear()
        for price in ("0", "0.00", "-5", "", "abc"):
            self.assertFalse(self.view.create_item(1, "Món lỗi", price, "ly", ""))
        self.assertEqual([], self.client.calls_to("POST", "items/"))
        self.assertEqual("Giá phải là số lớn hơn 0.", self.view.message_var.get())

    def test_create_item_requires_category(self):
        self.client.calls.clear()
        self.assertFalse(self.view.create_item(None, "Món lỗi", "20000", "ly", ""))
        self.assertEqual([], self.client.calls_to("POST", "items/"))
        self.assertEqual("Chọn loại món cho món mới.", self.view.message_var.get())

    def test_update_item_patches(self):
        self.client.calls.clear()
        self.assertTrue(
            self.view.update_item(2, {"price": "50000", "name": "Trà đào cam sả"})
        )
        patches = self.client.calls_to("PATCH", "items/2/")
        self.assertEqual(1, len(patches))
        self.assertEqual(
            {"price": "50000.00", "name": "Trà đào cam sả"}, patches[0][2]
        )
        self.assertIn("Đã cập nhật", self.view.message_var.get())

    def test_update_item_rejects_bad_price(self):
        self.client.calls.clear()
        self.assertFalse(self.view.update_item(2, {"price": "-1"}))
        self.assertEqual([], self.client.calls_to("PATCH", "items/2/"))
        self.assertEqual("Giá phải là số lớn hơn 0.", self.view.message_var.get())

    def test_set_item_active_patches(self):
        self.client.calls.clear()
        self.assertTrue(self.view.set_item_active(1, False))
        patches = self.client.calls_to("PATCH", "items/1/")
        self.assertEqual(1, len(patches))
        self.assertEqual({"is_active": False}, patches[0][2])
        self.assertIn("Đã ngừng bán", self.view.message_var.get())

    def test_delete_category_calls_delete(self):
        self.client.calls.clear()
        self.assertTrue(self.view.delete_category(2))
        deletes = self.client.calls_to("DELETE", "categories/2/")
        self.assertEqual(1, len(deletes))
        self.assertIn("Đã xoá loại Trà.", self.view.message_var.get())

    def test_create_category_posts(self):
        self.client.calls.clear()
        self.assertTrue(self.view.create_category("Sinh tố", "Đồ uống mát"))
        posts = self.client.calls_to("POST", "categories/")
        self.assertEqual(1, len(posts))
        self.assertEqual({"name": "Sinh tố", "description": "Đồ uống mát"}, posts[0][2])

    def test_api_error_is_shown_without_raising(self):
        self.client.errors[("POST", "items/")] = ApiError(400, "Món này đã tồn tại.")
        self.client.calls.clear()
        self.assertFalse(self.view.create_item(1, "Cà phê sữa", "40000", "ly", ""))
        self.assertEqual(1, len(self.client.calls_to("POST", "items/")))
        self.assertIn("Món này đã tồn tại.", self.view.message_var.get())

    def test_search_sends_query_and_category_filters(self):
        self.client.calls.clear()
        self.view.search_var.set("Trà")
        self.view.filter_category_var.set("Trà")
        self.view.search()
        gets = self.client.calls_to("GET", "items/")
        self.assertEqual({"q": "Trà", "category": 2}, gets[-1][2])
        self.assertEqual(("2",), self.view.items_tree.get_children())

    def test_reload_keeps_current_item_filters(self):
        self.view.search_var.set("Trà")
        self.view.filter_category_var.set("Trà")
        self.client.calls.clear()
        self.view._reload()
        gets = self.client.calls_to("GET", "items/")
        self.assertEqual({"q": "Trà", "category": 2}, gets[-1][2])
        self.assertEqual(("2",), self.view.items_tree.get_children())

    def test_refresh_keeps_going_when_categories_fail(self):
        self.client.errors[("GET", "categories/")] = ApiError(500, "Lỗi máy chủ.")
        self.client.calls.clear()
        self.assertFalse(self.view.refresh())
        self.assertEqual(1, len(self.client.calls_to("GET", "items/")))
        self.assertEqual(("1", "2"), self.view.items_tree.get_children())
        self.assertEqual(
            "Không tải được loại món: Lỗi máy chủ.", self.view.message_var.get()
        )

    def test_refresh_reports_items_failure(self):
        self.client.errors[("GET", "items/")] = ApiError(403, "Không đủ quyền.")
        self.assertFalse(self.view.refresh())
        self.assertEqual(2, len(self.view.categories))
        self.assertEqual(
            "Không tải được thực đơn: Không đủ quyền.", self.view.message_var.get()
        )

    def test_search_failure_is_shown(self):
        self.client.errors[("GET", "items/")] = ApiError(
            400, "category phải là số nguyên."
        )
        self.view.search()
        self.assertEqual(
            "Không tải được thực đơn: category phải là số nguyên.",
            self.view.message_var.get(),
        )

    def test_mixed_separator_price_is_rejected(self):
        from decimal import Decimal
        from menu_view import _parse_price

        self.assertIsNone(_parse_price("1,000.000"))
        self.assertEqual(Decimal("1000000"), _parse_price("1.000.000"))
        self.assertEqual(Decimal("1000000"), _parse_price("1,000,000"))


if __name__ == "__main__":
    unittest.main()
