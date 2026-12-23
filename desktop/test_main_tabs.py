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

    def login(self, username, password):
        return self.user

    def logout(self):
        self.token = None
        self.user = None

    def get(self, path, params=None):
        path = path.lstrip("/")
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
        self.assertEqual(len(main.tabs_for_role("MANAGER")), 6)
        self.assertEqual(len(main.tabs_for_role("ADMIN")), 7)
        self.assertNotIn("users", main.tabs_for_role("MANAGER"))
        self.assertEqual(main.tabs_for_role("UNKNOWN"), ("sales", "history"))

    def test_staff_sees_only_sales_and_history(self):
        app = self.check_tabs("STAFF", ["Bán hàng", "Lịch sử đơn"])
        self.assertIsNotNone(app.sales_view)
        self.assertIsNone(app.menu_view)
        self.assertIsNone(app.stock_view)
        self.assertIsNone(app.reports_view)
        self.assertIsNone(app.audit_view)
        self.assertIsNone(app.users_view)

    def test_manager_sees_six_tabs_without_users(self):
        app = self.check_tabs(
            "MANAGER",
            ["Bán hàng", "Lịch sử đơn", "Thực đơn", "Kho", "Báo cáo", "Nhật ký"],
        )
        self.assertIsNotNone(app.menu_view)
        self.assertIsNotNone(app.stock_view)
        self.assertIsNotNone(app.reports_view)
        self.assertIsNotNone(app.audit_view)
        self.assertIsNone(app.users_view)

    def test_admin_sees_all_seven_tabs(self):
        app = self.check_tabs(
            "ADMIN",
            [
                "Bán hàng",
                "Lịch sử đơn",
                "Thực đơn",
                "Kho",
                "Báo cáo",
                "Nhật ký",
                "Tài khoản",
            ],
        )
        self.assertIsNotNone(app.users_view)


if __name__ == "__main__":
    unittest.main()
