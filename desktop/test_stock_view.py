import os
import sys
import unittest
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ttkbootstrap as ttkb

from api_client import ApiError
from stock_view import StockView

INGREDIENTS = [
    {
        "id": 1,
        "name": "Sữa tươi",
        "unit": "lít",
        "current_stock": "1000.000",
        "min_stock": "200.000",
        "is_active": True,
        "low_stock": False,
    },
    {
        "id": 2,
        "name": "Đường",
        "unit": "kg",
        "current_stock": "10.000",
        "min_stock": "50.000",
        "is_active": True,
        "low_stock": True,
    },
    {
        "id": 3,
        "name": "Bột matcha",
        "unit": "kg",
        "current_stock": "0.000",
        "min_stock": "5.000",
        "is_active": False,
        "low_stock": True,
    },
]

MOVEMENTS = {
    1: [
        {
            "id": 2,
            "ingredient": 1,
            "delta": "-10.000",
            "reason": "Hao hụt",
            "created_by": 2,
            "created_by_username": "manager",
            "created_at": "2026-12-23T10:00:00+07:00",
        },
        {
            "id": 1,
            "ingredient": 1,
            "delta": "200.000",
            "reason": "Nhập thêm",
            "created_by": 2,
            "created_by_username": "manager",
            "created_at": "2026-12-22T09:00:00+07:00",
        },
    ],
}


class StockReasonTests(unittest.TestCase):
    def setUp(self):
        self.root = ttkb.Window(themename="bootstrap-light")
        import warm_theme

        warm_theme.install(self.root.style)
        self.root.withdraw()
        self.client = FakeClient()
        self.view = StockView(self.root, self.client)
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()

    def test_reason_field_offers_preset_choices(self):
        values = list(self.view.reason_entry.cget("values"))
        self.assertEqual(
            values,
            ["Nhập hàng", "Hao hụt", "Kiểm kê", "Hết hạn", "Sai số"],
        )

    def test_preset_reason_is_sent_to_api(self):
        ingredient_id = self.view.ingredients[0]["id"]
        self.view.reason_var.set("Nhập hàng")
        self.view.new_stock_var.set("1200.000")
        ok = self.view.adjust(ingredient_id, "1200.000", "Nhập hàng")
        self.assertTrue(ok)
        payloads = [
            call for call in self.client.calls if "adjust" in call[1]
        ]
        self.assertEqual(payloads[0][2]["reason"], "Nhập hàng")

    def test_free_text_reason_still_accepted(self):
        ingredient_id = self.view.ingredients[0]["id"]
        ok = self.view.adjust(ingredient_id, "900.000", "Kiểm kê tháng 12")
        self.assertTrue(ok)


class FakeClient:
    def __init__(self):
        self.calls = []
        self.ingredients = [dict(ingredient) for ingredient in INGREDIENTS]
        self.movements = {key: [dict(row) for row in rows] for key, rows in MOVEMENTS.items()}
        self.errors = {}

    def _check(self, method, path):
        error = self.errors.get((method, path))
        if error is not None:
            raise error

    def get(self, path, params=None):
        self.calls.append(("GET", path, params))
        self._check("GET", path)
        if path == "ingredients/":
            return [dict(ingredient) for ingredient in self.ingredients]
        if path.startswith("ingredients/") and path.endswith("/movements/"):
            ingredient_id = int(path.strip("/").split("/")[1])
            return [dict(row) for row in self.movements.get(ingredient_id, [])]
        raise AssertionError(f"GET {path}")

    def post(self, path, data=None):
        self.calls.append(("POST", path, data))
        self._check("POST", path)
        if path == "ingredients/":
            created = {
                "id": len(self.ingredients) + 1,
                "name": data["name"],
                "unit": data["unit"],
                "current_stock": "0.000",
                "min_stock": data["min_stock"],
                "is_active": True,
                "low_stock": True,
            }
            self.ingredients.append(created)
            return dict(created)
        if path.startswith("ingredients/") and path.endswith("/adjust/"):
            ingredient_id = int(path.strip("/").split("/")[1])
            ingredient = self._find(ingredient_id)
            ingredient["current_stock"] = data["new_stock"]
            ingredient["low_stock"] = Decimal(
                ingredient["current_stock"]
            ) < Decimal(ingredient["min_stock"])
            self.movements.setdefault(ingredient_id, []).insert(
                0,
                {
                    "id": 900 + ingredient_id,
                    "ingredient": ingredient_id,
                    "delta": "0.000",
                    "reason": data["reason"],
                    "created_by": 2,
                    "created_by_username": "manager",
                    "created_at": "2026-12-23T11:00:00+07:00",
                },
            )
            return dict(ingredient)
        raise AssertionError(f"POST {path}")

    def patch(self, path, data=None):
        self.calls.append(("PATCH", path, data))
        self._check("PATCH", path)
        ingredient_id = int(path.strip("/").split("/")[1])
        ingredient = self._find(ingredient_id)
        ingredient.update(data)
        return dict(ingredient)

    def delete(self, path):
        self.calls.append(("DELETE", path, None))
        self._check("DELETE", path)
        return None

    def _find(self, ingredient_id):
        for ingredient in self.ingredients:
            if str(ingredient.get("id")) == str(ingredient_id):
                return ingredient
        raise AssertionError(f"ingredient {ingredient_id}")

    def calls_to(self, method, path):
        return [call for call in self.calls if call[0] == method and call[1] == path]


class StockViewTest(unittest.TestCase):
    def setUp(self):
        self.root = ttkb.Window(themename="bootstrap-light")
        self.root.withdraw()
        self.client = FakeClient()
        self.view = StockView(self.root, self.client)
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()

    def test_refresh_fills_rows(self):
        self.assertEqual(3, len(self.view.ingredients))
        self.assertEqual(("1", "2", "3"), self.view.ingredients_tree.get_children())
        self.assertEqual(
            (
                "1",
                "Sữa tươi",
                "lít",
                "1000.000",
                "200.000",
                "Đủ tồn",
                "Đang dùng",
            ),
            tuple(self.view.ingredients_tree.item("1", "values")),
        )
        self.assertEqual(
            "Ngừng dùng", self.view.ingredients_tree.item("3", "values")[6]
        )
        self.assertIn("3 nguyên liệu", self.view.message_var.get())

    def test_low_stock_row_is_flagged(self):
        values = tuple(self.view.ingredients_tree.item("2", "values"))
        self.assertEqual("Cảnh báo dưới ngưỡng", values[5])
        self.assertIn("danger", self.view.ingredients_tree.item("2", "tags"))
        self.assertNotIn("danger", self.view.ingredients_tree.item("1", "tags"))

    def test_adjust_posts_payload_and_refreshes(self):
        self.client.calls.clear()
        self.assertTrue(self.view.adjust(1, "1200.000", "Nhập thêm"))
        posts = self.client.calls_to("POST", "ingredients/1/adjust/")
        self.assertEqual(1, len(posts))
        self.assertEqual(
            {"new_stock": "1200.000", "reason": "Nhập thêm"}, posts[0][2]
        )
        post_index = self.client.calls.index(posts[0])
        refresh_indexes = [
            index
            for index, call in enumerate(self.client.calls)
            if call[:2] == ("GET", "ingredients/")
        ]
        self.assertTrue(refresh_indexes)
        self.assertGreater(min(refresh_indexes), post_index)
        self.assertEqual(1, len(self.client.calls_to("GET", "ingredients/1/movements/")))
        self.assertIn("1200.000", self.view.message_var.get())
        self.assertEqual(
            "1200.000", self.view.ingredients_tree.item("1", "values")[3]
        )
        self.assertEqual(3, len(self.view.movements))

    def test_adjust_rejects_blank_reason_and_negative_stock(self):
        self.client.calls.clear()
        self.assertFalse(self.view.adjust(1, "1200.000", "   "))
        self.assertEqual("Cần lý do điều chỉnh.", self.view.message_var.get())
        self.assertFalse(self.view.adjust(1, "-5", "Nhập thêm"))
        self.assertEqual("Tồn mới phải là số không âm.", self.view.message_var.get())
        self.assertFalse(self.view.adjust(1, "", "Nhập thêm"))
        self.assertEqual("Tồn mới phải là số không âm.", self.view.message_var.get())
        self.assertFalse(self.view.adjust(None, "1200.000", "Nhập thêm"))
        self.assertEqual([], self.client.calls_to("POST", "ingredients/1/adjust/"))

    def test_load_movements_newest_first(self):
        self.client.calls.clear()
        self.assertTrue(self.view.load_movements(1))
        self.assertEqual(1, self.view.selected_id)
        self.assertEqual(2, len(self.view.movements))
        self.assertEqual(("2", "1"), self.view.movements_tree.get_children())
        values = tuple(self.view.movements_tree.item("2", "values"))
        self.assertEqual("23/12/2026 10:00", values[0])
        self.assertEqual("-10.000 lít", values[1])
        self.assertEqual("Hao hụt", values[2])
        self.assertEqual("manager", values[3])

    def test_selecting_ingredient_loads_movements(self):
        self.client.calls.clear()
        self.view.ingredients_tree.selection_set("1")
        self.view.ingredients_tree.event_generate("<<TreeviewSelect>>")
        self.root.update()
        self.assertEqual("Sữa tươi", self.view.name_var.get())
        self.assertEqual("lít", self.view.unit_var.get())
        self.assertEqual("200.000", self.view.min_stock_var.get())
        self.assertEqual("1000.000", self.view.new_stock_var.get())
        self.assertEqual(1, self.view.selected_id)
        self.assertEqual(2, len(self.view.movements))

    def test_create_ingredient_posts(self):
        self.client.calls.clear()
        self.assertTrue(self.view.create_ingredient("Kem tươi", "lít", "100"))
        posts = self.client.calls_to("POST", "ingredients/")
        self.assertEqual(1, len(posts))
        self.assertEqual(
            {"name": "Kem tươi", "unit": "lít", "min_stock": "100.000"}, posts[0][2]
        )
        self.assertIn("Kem tươi", self.view.message_var.get())

    def test_update_ingredient_patches(self):
        self.client.calls.clear()
        self.assertTrue(
            self.view.update_ingredient(2, {"name": "Đường mía", "min_stock": "60"})
        )
        patches = self.client.calls_to("PATCH", "ingredients/2/")
        self.assertEqual(1, len(patches))
        self.assertEqual({"name": "Đường mía", "min_stock": "60.000"}, patches[0][2])
        self.assertIn("Đã cập nhật", self.view.message_var.get())

    def test_set_ingredient_active_patches(self):
        self.client.calls.clear()
        self.assertTrue(self.view.set_ingredient_active(3, True))
        patches = self.client.calls_to("PATCH", "ingredients/3/")
        self.assertEqual(1, len(patches))
        self.assertEqual({"is_active": True}, patches[0][2])
        self.assertIn("Đã dùng lại", self.view.message_var.get())

    def test_api_error_is_shown_without_raising(self):
        self.client.errors[("GET", "ingredients/")] = ApiError(
            403, "Bạn không có quyền quản lý kho."
        )
        self.assertFalse(self.view.refresh())
        self.assertIn("Bạn không có quyền quản lý kho.", self.view.message_var.get())
        self.assertEqual((), self.view.ingredients_tree.get_children())


if __name__ == "__main__":
    unittest.main()
