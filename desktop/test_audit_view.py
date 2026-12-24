import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ttkbootstrap as ttkb

from api_client import ApiError
from audit_view import AuditView

LOGS = [
    {
        "id": 2,
        "actor": 2,
        "actor_username": "manager",
        "action": "ORDER_CREATE",
        "object_type": "Order",
        "object_id": 12,
        "description": "Tạo đơn INV-20261223-000012",
        "created_at": "2026-12-23T10:00:00+07:00",
    },
    {
        "id": 1,
        "actor": None,
        "actor_username": None,
        "action": "SHIFT_OPEN",
        "object_type": "",
        "object_id": None,
        "description": "Mở ca với tiền đầu ca 0",
        "created_at": "2026-12-22T08:30:00+07:00",
    },
]


class FakeClient:
    def __init__(self):
        self.calls = []
        self.logs = [dict(log) for log in LOGS]
        self.errors = {}

    def _check(self, method, path):
        error = self.errors.get((method, path))
        if error is not None:
            raise error

    def get(self, path, params=None):
        self.calls.append(("GET", path, params))
        self._check("GET", path)
        if path == "audit-logs/":
            return [dict(log) for log in self.logs]
        raise AssertionError(f"GET {path}")

    def calls_to(self, method, path):
        return [call for call in self.calls if call[0] == method and call[1] == path]


class AuditViewTest(unittest.TestCase):
    def setUp(self):
        self.root = ttkb.Window(themename="bootstrap-light")
        self.root.withdraw()
        self.client = FakeClient()
        self.view = AuditView(self.root, self.client)
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()

    def test_refresh_fills_rows_newest_first(self):
        self.assertEqual(1, len(self.client.calls_to("GET", "audit-logs/")))
        self.assertEqual(2, len(self.view.logs))
        self.assertEqual(("2", "1"), self.view.tree.get_children())
        self.assertEqual(
            (
                "2",
                "23/12/2026 10:00",
                "manager",
                "ORDER_CREATE",
                "Order",
                "12",
                "Tạo đơn INV-20261223-000012",
            ),
            tuple(self.view.tree.item("2", "values")),
        )
        self.assertEqual(
            (
                "1",
                "22/12/2026 08:30",
                "Hệ thống",
                "SHIFT_OPEN",
                "",
                "",
                "Mở ca với tiền đầu ca 0",
            ),
            tuple(self.view.tree.item("1", "values")),
        )
        self.assertIn("2 dòng nhật ký", self.view.message_var.get())

    def test_api_error_is_shown_without_raising(self):
        self.client.errors[("GET", "audit-logs/")] = ApiError(
            403, "Bạn không có quyền xem nhật ký."
        )
        self.assertFalse(self.view.refresh())
        self.assertIn("Bạn không có quyền xem nhật ký.", self.view.message_var.get())
        self.assertEqual((), self.view.tree.get_children())

    def test_reload_after_error_shows_rows_again(self):
        self.client.errors[("GET", "audit-logs/")] = ApiError(500, "Lỗi máy chủ.")
        self.view.refresh()
        self.client.errors.clear()
        self.assertTrue(self.view.refresh())
        self.assertEqual(("2", "1"), self.view.tree.get_children())


if __name__ == "__main__":
    unittest.main()
