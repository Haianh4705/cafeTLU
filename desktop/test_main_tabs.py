import sys
import unittest
from pathlib import Path
from unittest import mock

DESKTOP = str(Path(__file__).resolve().parent)
if DESKTOP not in sys.path:
    sys.path.insert(0, DESKTOP)

import ttkbootstrap as ttkb

import main


class FakeClient:
    def __init__(self, role):
        self.token = "fake-token"
        self.user = {"username": "nguoi dung", "role": role}
        self.shift_checks = 0

    def login(self, username, password):
        return self.user

    def logout(self):
        self.token = None
        self.user = None

    def get(self, path, params=None):
        path = path.lstrip("/")
        if path == "shifts/current/":
            self.shift_checks += 1
            return {"shift": None}
        if path.startswith("reports/summary"):
            return {
                "date_from": None,
                "date_to": None,
                "order_count": 0,
                "item_quantity": 0,
                "total_revenue": "0.00",
                "by_payment_method": {"CASH": "0.00", "BANK_TRANSFER": "0.00"},
            }
        return []

    def post(self, path, data=None):
        return {}

    def patch(self, path, data=None):
        return {}

    def delete(self, path):
        return None

    def download(self, path, params=None):
        return b""


class RoleTabTests(unittest.TestCase):
    def build(self, role):
        fake = FakeClient(role)
        with mock.patch.object(main, "ApiClient", return_value=fake):
            app = main.CafeApp()
        app.withdraw()
        app.show_workspace()
        app.update_idletasks()
        return app

    def login(self, role):
        fake = FakeClient(role)
        with mock.patch.object(main, "ApiClient", return_value=fake):
            app = main.CafeApp()
        app.withdraw()
        app.username_var.set("nguoi dung")
        app.password_var.set("mat khau")
        app._handle_login()
        app.update_idletasks()
        return app, fake

    def tearDown(self):
        for app in getattr(self, "_apps", []):
            try:
                app._clear_screen()
                app.destroy()
            except Exception:
                pass
        self._apps = []

    def check_tabs(self, role, expected):
        app = self.build(role)
        if not hasattr(self, "_apps"):
            self._apps = []
        self._apps.append(app)
        texts = [app.notebook.tab(tab, "text") for tab in app.notebook.tabs()]
        self.assertEqual(texts, expected)
        return app

    def test_tabs_for_role_mapping(self):
        self.assertEqual(main.tabs_for_role("STAFF"), ("sales", "history"))
        self.assertEqual(
            main.tabs_for_role("MANAGER"), ("menu", "stock", "reports", "audit")
        )
        self.assertEqual(
            main.tabs_for_role("ADMIN"),
            ("menu", "stock", "reports", "audit", "users"),
        )
        self.assertNotIn("sales", main.tabs_for_role("MANAGER"))
        self.assertNotIn("sales", main.tabs_for_role("ADMIN"))
        self.assertEqual(main.tabs_for_role("UNKNOWN"), ("sales", "history"))

    def test_role_sells_only_for_staff(self):
        self.assertTrue(main.role_sells("STAFF"))
        self.assertFalse(main.role_sells("MANAGER"))
        self.assertFalse(main.role_sells("ADMIN"))
        self.assertTrue(main.role_sells("UNKNOWN"))

    def test_staff_login_asks_for_shift(self):
        app, fake = self.login("STAFF")
        if not hasattr(self, "_apps"):
            self._apps = []
        self._apps.append(app)
        self.assertEqual(app.screen_name, "shift")
        self.assertEqual(fake.shift_checks, 1)

    def test_manager_login_skips_shift_screen(self):
        app, fake = self.login("MANAGER")
        if not hasattr(self, "_apps"):
            self._apps = []
        self._apps.append(app)
        self.assertEqual(app.screen_name, "workspace")
        self.assertEqual(fake.shift_checks, 0)

    def test_admin_login_skips_shift_screen(self):
        app, fake = self.login("ADMIN")
        if not hasattr(self, "_apps"):
            self._apps = []
        self._apps.append(app)
        self.assertEqual(app.screen_name, "workspace")
        self.assertEqual(fake.shift_checks, 0)

    def test_staff_sees_only_sales_and_history(self):
        app = self.check_tabs("STAFF", ["Bán hàng", "Lịch sử đơn"])
        self.assertIsNotNone(app.sales_view)
        self.assertIsNone(app.menu_view)
        self.assertIsNone(app.stock_view)
        self.assertIsNone(app.reports_view)
        self.assertIsNone(app.audit_view)
        self.assertIsNone(app.users_view)

    def test_manager_sees_four_tabs_without_sales_or_users(self):
        app = self.check_tabs(
            "MANAGER",
            ["Thực đơn", "Kho", "Báo cáo", "Nhật ký"],
        )
        self.assertIsNotNone(app.menu_view)
        self.assertIsNotNone(app.stock_view)
        self.assertIsNotNone(app.reports_view)
        self.assertIsNotNone(app.audit_view)
        self.assertIsNone(app.users_view)
        self.assertIsNone(app.sales_view)
        self.assertIsNone(app.history_view)

    def test_admin_sees_five_tabs_without_sales(self):
        app = self.check_tabs(
            "ADMIN",
            ["Thực đơn", "Kho", "Báo cáo", "Nhật ký", "Tài khoản"],
        )
        self.assertIsNotNone(app.users_view)
        self.assertIsNone(app.sales_view)


if __name__ == "__main__":
    unittest.main()
