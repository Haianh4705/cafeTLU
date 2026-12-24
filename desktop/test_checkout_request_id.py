import sys
import unittest
from pathlib import Path

DESKTOP = str(Path(__file__).resolve().parent)
if DESKTOP not in sys.path:
    sys.path.insert(0, DESKTOP)

import ttkbootstrap as ttkb

import warm_theme
from api_client import ApiError
from sales_view import SalesView


ITEMS = [
    {"id": 1, "name": "Cà phê sữa", "price": "40000.00", "is_active": True},
    {"id": 2, "name": "Trà đào", "price": "45000.00", "is_active": True},
]


class FakeClient:
    def __init__(self):
        self.posts = []
        self.responses = []

    def get(self, path, params=None):
        if path.lstrip("/") == "items/":
            return ITEMS
        return []

    def post(self, path, data=None):
        self.posts.append(dict(data or {}))
        if self.responses:
            response = self.responses.pop(0)
            if isinstance(response, Exception):
                raise response
            return response
        return {"invoice_number": "INV-20261224-000001"}


class CheckoutRequestIdTests(unittest.TestCase):
    def setUp(self):
        self.root = ttkb.Window(themename="bootstrap-light")
        warm_theme.install(self.root.style)
        self.root.withdraw()
        self.client = FakeClient()
        self.view = SalesView(self.root, self.client)
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()

    def add(self, item_id):
        self.view.add_item(str(item_id))
        self.view.note_var.set("")
        self.root.update_idletasks()

    def test_retry_after_timeout_with_same_cart_reuses_request_id(self):
        self.add(1)
        self.client.responses = [ApiError(0, "Không kết nối được máy chủ."), {"id": 1}]
        self.view.checkout()
        self.view.checkout()
        self.assertEqual(len(self.client.posts), 2)
        self.assertEqual(
            self.client.posts[0]["request_id"], self.client.posts[1]["request_id"]
        )

    def test_changed_cart_after_timeout_gets_new_request_id(self):
        self.add(1)
        self.client.responses = [ApiError(0, "Không kết nối được máy chủ.")]
        self.view.checkout()
        self.add(2)
        self.view.checkout()
        self.assertEqual(len(self.client.posts), 2)
        self.assertNotEqual(
            self.client.posts[0]["request_id"], self.client.posts[1]["request_id"]
        )

    def test_changed_payment_method_gets_new_request_id(self):
        self.add(1)
        self.client.responses = [ApiError(0, "Không kết nối được máy chủ.")]
        self.view.checkout()
        self.view.payment_var.set("Chuyển khoản")
        self.view.reference_var.set("FT123")
        self.view.checkout()
        self.assertNotEqual(
            self.client.posts[0]["request_id"], self.client.posts[1]["request_id"]
        )

    def test_conflict_keeps_request_id_until_cart_changes(self):
        self.add(1)
        self.client.responses = [ApiError(409, "Mã yêu cầu đã được dùng cho một đơn khác.")]
        self.view.checkout()
        self.view.checkout()
        self.assertEqual(
            self.client.posts[0]["request_id"], self.client.posts[1]["request_id"]
        )

    def test_validation_error_clears_request_id(self):
        self.add(1)
        self.client.responses = [ApiError(400, "Món đã ngừng bán.")]
        self.view.checkout()
        self.view.checkout()
        self.assertNotEqual(
            self.client.posts[0]["request_id"], self.client.posts[1]["request_id"]
        )


if __name__ == "__main__":
    unittest.main()
