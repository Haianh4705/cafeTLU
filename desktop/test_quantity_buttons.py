import sys
import unittest
from pathlib import Path

DESKTOP = str(Path(__file__).resolve().parent)
if DESKTOP not in sys.path:
    sys.path.insert(0, DESKTOP)

import ttkbootstrap as ttkb

import main
import warm_theme
from sales_view import SalesView


class FakeClient:
    def get(self, path, params=None):
        if path.lstrip("/") == "items/":
            return [
                {
                    "id": 1,
                    "name": "Cà phê sữa",
                    "price": "40000.00",
                    "is_active": True,
                    "category": 1,
                }
            ]
        return []


class QuantityButtonTests(unittest.TestCase):
    def setUp(self):
        self.root = ttkb.Window(themename="bootstrap-light")
        warm_theme.install(self.root.style)
        self.root.withdraw()
        self.view = SalesView(self.root, FakeClient())
        self.view.add_item("1")
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()

    def select_line(self):
        self.view.cart_tree.selection_set("0")
        self.root.update_idletasks()

    def quantity(self):
        return self.view.cart.lines()[0]["quantity"]

    def test_four_buttons_exist_with_exact_labels(self):
        labels = [
            self.view.decrease_five_button.cget("text"),
            self.view.decrease_one_button.cget("text"),
            self.view.increase_one_button.cget("text"),
            self.view.increase_five_button.cget("text"),
        ]
        self.assertEqual(labels, ["-5", "-1", "+1", "+5"])

    def test_plus_and_minus_change_selected_line(self):
        self.select_line()
        self.view.increase_five_button.invoke()
        self.assertEqual(self.quantity(), 6)
        self.view.decrease_five_button.invoke()
        self.assertEqual(self.quantity(), 1)
        self.view.increase_one_button.invoke()
        self.assertEqual(self.quantity(), 2)
        self.view.decrease_one_button.invoke()
        self.assertEqual(self.quantity(), 1)

    def test_minus_below_one_removes_line(self):
        self.view.cart.set_quantity(1, 3, note="")
        self.view._refresh_cart()
        self.select_line()
        self.view.decrease_five_button.invoke()
        self.assertTrue(self.view.cart.is_empty())

    def test_maximum_is_enforced(self):
        self.view.cart.set_quantity(1, 994, note="")
        self.view._refresh_cart()
        self.select_line()
        self.view.increase_five_button.invoke()
        self.assertEqual(self.quantity(), 999)
        self.view.increase_one_button.invoke()
        self.assertEqual(self.quantity(), 999)
        self.assertIn("999", self.view.message_var.get())

    def test_note_merge_respects_maximum(self):
        self.view.cart.clear()
        self.view.cart.add(
            {"id": 1, "name": "Cà phê sữa", "price": "40000.00"}, 994, ""
        )
        self.view.cart.add(
            {"id": 1, "name": "Cà phê sữa", "price": "40000.00"}, 10, "ít đá"
        )
        self.view._refresh_cart(select_index=1)
        self.view.cart_tree.selection_set("1")
        self.view.note_var.set("")
        self.view._apply_note_selected()
        self.assertIn("999", self.view.message_var.get())
        lines = self.view.cart.lines()
        self.assertEqual(2, len(lines))
        self.assertEqual(994, lines[0]["quantity"])
        self.assertEqual(10, lines[1]["quantity"])

    def test_without_selection_shows_message(self):
        self.view.cart_tree.selection_remove(*self.view.cart_tree.selection())
        self.view.increase_five_button.invoke()
        self.assertEqual(self.quantity(), 1)
        self.assertIn("Chọn một dòng", self.view.message_var.get())


class WarmThemeTests(unittest.TestCase):
    def test_main_uses_warm_theme_constant(self):
        self.assertEqual(main.THEME_NAME, warm_theme.THEME_NAME)

    def test_window_uses_warm_theme(self):
        root = ttkb.Window(themename="bootstrap-light")
        warm_theme.install(root.style)
        root.withdraw()
        try:
            self.assertEqual(root.style.theme.name, warm_theme.THEME_NAME)
            self.assertEqual(root.style.colors.bg.lower(), "#fbf4ea")
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
