import sys
import unittest
from pathlib import Path
from unittest import mock

DESKTOP = str(Path(__file__).resolve().parent)
if DESKTOP not in sys.path:
    sys.path.insert(0, DESKTOP)

import main


class FakeHistoryClient:
    """Small in-memory backend whose orders are returned oldest first, like the API."""

    def __init__(self):
        self.token = "fake-token"
        self.user = {"id": 3, "username": "staff", "role": "STAFF"}
        self._next_id = 4
        self._orders = [
            self._make_order(1, "INV-20261224-000001", "2026-12-24T08:00:00+07:00"),
            self._make_order(2, "INV-20261224-000002", "2026-12-24T09:00:00+07:00"),
            self._make_order(3, "INV-20261224-000003", "2026-12-24T10:00:00+07:00"),
        ]

    @staticmethod
    def _make_order(order_id, invoice_number, paid_at):
        return {
            "id": order_id,
            "invoice_number": invoice_number,
            "paid_at": paid_at,
            "username": "staff",
            "payment_method": "CASH",
            "payment_reference": "",
            "total_amount": "40000.00",
            "received_amount": "40000.00",
            "change_amount": "0.00",
            "items": [
                {
                    "id": order_id * 10,
                    "menu_item": 1,
                    "item_name": "Cà phê sữa",
                    "unit_price": "40000.00",
                    "quantity": 1,
                    "note": "",
                    "line_total": "40000.00",
                }
            ],
        }

    def logout(self):
        self.token = None
        self.user = None

    def get(self, path, params=None):
        path = path.lstrip("/")
        if path == "items/":
            return [{"id": 1, "name": "Cà phê sữa", "price": "40000.00", "is_active": True}]
        if path == "orders/":
            return [dict(order) for order in self._orders]
        if path.startswith("orders/"):
            order_id = int(path.split("/")[1])
            for order in self._orders:
                if order["id"] == order_id:
                    return dict(order)
            raise AssertionError(f"Không có đơn {order_id}")
        return []

    def post(self, path, data=None):
        if path.lstrip("/") != "orders/":
            return {}
        order = self._make_order(
            self._next_id,
            "INV-20261224-000004",
            "2026-12-24T11:00:00+07:00",
        )
        self._next_id += 1
        self._orders.append(order)
        return dict(order)


class HistoryAfterPaymentTests(unittest.TestCase):
    def setUp(self):
        self.fake = FakeHistoryClient()
        with mock.patch.object(main, "ApiClient", return_value=self.fake):
            self.app = main.CafeApp()
        self.app.withdraw()
        self.app.show_workspace()
        self.app.update_idletasks()

    def tearDown(self):
        try:
            self.app._clear_screen()
            self.app.destroy()
        except Exception:
            pass

    def _checkout(self):
        sales = self.app.sales_view
        sales.add_item(1)
        sales.checkout()
        self.app.update_idletasks()
        self.app.update()

    def test_checkout_refreshes_history_and_selects_new_order(self):
        self._checkout()

        history = self.app.history_view
        self.assertIn("4", history.orders_tree.get_children())
        self.assertEqual(history.orders_tree.selection(), ("4",))
        self.assertIn("INV-20261224-000004", history.detail_var.get())

    def test_history_after_reopen_still_lists_new_order(self):
        self._checkout()

        self.app._clear_screen()
        self.app.show_workspace()
        self.app.update_idletasks()

        history = self.app.history_view
        self.assertIn("4", history.orders_tree.get_children())
        self.assertEqual(
            history.orders_tree.item("4", "values")[0], "INV-20261224-000004"
        )


if __name__ == "__main__":
    unittest.main()
