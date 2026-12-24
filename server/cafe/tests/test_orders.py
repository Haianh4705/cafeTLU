from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from cafe.models import Category, MenuItem, Order, OrderItem, User

PASSWORD = "MatKhau123"
INVOICE_PATTERN = r"^INV-\d{8}-000001$"
SECOND_INVOICE_PATTERN = r"^INV-\d{8}-000002$"


class OrderTestCase(TestCase):
    def setUp(self):
        self.staff_user = User.objects.create_user(
            username="nhanvien",
            password=PASSWORD,
            role=User.Role.STAFF,
        )
        self.other_staff_user = User.objects.create_user(
            username="nhanvien2",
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
        self.drink = Category.objects.create(name="Đồ uống")
        self.bakery = Category.objects.create(name="Bánh")
        self.milk_coffee = MenuItem.objects.create(
            category=self.drink,
            name="Cà phê sữa",
            price=Decimal("40000"),
        )
        self.croissant = MenuItem.objects.create(
            category=self.bakery,
            name="Croissant bơ",
            price=Decimal("35000"),
        )
        self.bread_stick = MenuItem.objects.create(
            category=self.bakery,
            name="Bánh mì que",
            price=Decimal("25000"),
        )
        self.green_tea = MenuItem.objects.create(
            category=self.drink,
            name="Trà xanh",
            price=Decimal("30000"),
            is_active=False,
        )
        self.staff = self.as_user(self.staff_user)
        self.other_staff = self.as_user(self.other_staff_user)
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

    def open_shift(self, client, opening_cash="100000"):
        return client.post(
            "/api/shifts/open/",
            {"opening_cash": opening_cash},
            format="json",
        )

    def default_items(self):
        return [
            {"menu_item": self.milk_coffee.id, "quantity": 2, "note": "Ít đá"},
            {"menu_item": self.croissant.id, "quantity": 1},
        ]

    def post_order(
        self,
        client,
        items=None,
        payment_method="CASH",
        received_amount="200000.00",
        **extra,
    ):
        payload = {"items": self.default_items() if items is None else items}
        if payment_method is not None:
            payload["payment_method"] = payment_method
        if received_amount is not None:
            payload["received_amount"] = received_amount
        payload.update(extra)
        return client.post("/api/orders/", payload, format="json")


class OrderShiftRequiredTests(OrderTestCase):
    def test_manager_and_admin_cannot_create_order(self):
        for client in (self.manager, self.admin):
            with self.subTest(role=client):
                response = self.post_order(client)
                self.assertEqual(response.status_code, 403)
        self.assertEqual(Order.objects.count(), 0)

    def test_post_without_open_shift_conflicts(self):
        response = self.post_order(
            self.staff,
            items=[{"menu_item": self.milk_coffee.id, "quantity": 1}],
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderItem.objects.count(), 0)

    def test_post_after_shift_is_closed_conflicts(self):
        shift_id = self.open_shift(self.staff).data["id"]
        closed = self.staff.post(
            f"/api/shifts/{shift_id}/close/",
            {"closing_cash": "100000"},
            format="json",
        )
        self.assertEqual(closed.status_code, 200)
        response = self.post_order(self.staff)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderItem.objects.count(), 0)


class OrderCreateTests(OrderTestCase):
    def setUp(self):
        super().setUp()
        self.open_shift(self.staff)

    def test_cash_order_returns_totals_invoice_and_item_snapshot(self):
        response = self.post_order(self.staff)
        self.assertEqual(response.status_code, 201)
        data = response.data
        self.assertEqual(data["total_amount"], "115000.00")
        self.assertEqual(data["change_amount"], "0.00")
        self.assertEqual(data["received_amount"], "115000.00")
        self.assertRegex(data["invoice_number"], INVOICE_PATTERN)
        self.assertEqual(data["username"], "nhanvien")
        self.assertEqual(data["payment_method"], "CASH")
        self.assertIsNotNone(data["paid_at"])
        self.assertEqual(len(data["items"]), 2)
        lines = {line["item_name"]: line for line in data["items"]}
        self.assertEqual(lines["Cà phê sữa"]["quantity"], 2)
        self.assertEqual(lines["Cà phê sữa"]["unit_price"], "40000.00")
        self.assertEqual(lines["Cà phê sữa"]["line_total"], "80000.00")
        self.assertEqual(lines["Cà phê sữa"]["note"], "Ít đá")
        self.assertEqual(lines["Croissant bơ"]["quantity"], 1)
        self.assertEqual(lines["Croissant bơ"]["unit_price"], "35000.00")
        self.assertEqual(lines["Croissant bơ"]["line_total"], "35000.00")

    def test_second_order_same_day_gets_next_invoice_suffix(self):
        first = self.post_order(self.staff)
        second = self.post_order(self.staff)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertRegex(first.data["invoice_number"], INVOICE_PATTERN)
        self.assertRegex(second.data["invoice_number"], SECOND_INVOICE_PATTERN)

    def test_price_change_does_not_alter_existing_order(self):
        created = self.post_order(self.staff)
        self.assertEqual(created.status_code, 201)
        MenuItem.objects.filter(pk=self.milk_coffee.pk).update(
            price=Decimal("90000")
        )
        detail = self.staff.get(f"/api/orders/{created.data['id']}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data["total_amount"], "115000.00")
        lines = {line["item_name"]: line for line in detail.data["items"]}
        self.assertEqual(lines["Cà phê sữa"]["unit_price"], "40000.00")
        self.assertEqual(lines["Cà phê sữa"]["line_total"], "80000.00")

    def test_bank_transfer_ignores_received_amount_and_keeps_reference(self):
        response = self.post_order(
            self.staff,
            payment_method="BANK_TRANSFER",
            received_amount="200000.00",
            payment_reference="CK123",
        )
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.data["received_amount"])
        self.assertEqual(response.data["change_amount"], "0.00")
        self.assertEqual(response.data["payment_reference"], "CK123")
        order = Order.objects.get(pk=response.data["id"])
        self.assertIsNone(order.received_amount)
        self.assertEqual(order.change_amount, Decimal("0.00"))
        self.assertEqual(order.payment_reference, "CK123")

    def test_cash_without_received_amount_is_accepted(self):
        response = self.post_order(self.staff, received_amount=None)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["received_amount"], "115000.00")
        self.assertEqual(response.data["change_amount"], "0.00")

    def test_cash_ignores_received_amount_below_total(self):
        response = self.post_order(self.staff, received_amount="100000")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["received_amount"], "115000.00")
        self.assertEqual(response.data["change_amount"], "0.00")

    def test_cash_ignores_received_amount_above_total(self):
        response = self.post_order(self.staff, received_amount="200000.00")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["received_amount"], "115000.00")
        self.assertEqual(response.data["change_amount"], "0.00")

    def test_cash_received_equal_to_total_succeeds(self):
        response = self.post_order(self.staff, received_amount="115000")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["change_amount"], "0.00")
        self.assertEqual(response.data["received_amount"], "115000.00")


class OrderValidationTests(OrderTestCase):
    def setUp(self):
        super().setUp()
        self.open_shift(self.staff)

    def test_empty_items_are_rejected(self):
        response = self.post_order(self.staff, items=[])
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_inactive_item_is_rejected(self):
        response = self.post_order(
            self.staff,
            items=[{"menu_item": self.green_tea.id, "quantity": 1}],
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_unknown_item_is_rejected(self):
        response = self.post_order(
            self.staff,
            items=[{"menu_item": 999999, "quantity": 1}],
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_zero_quantity_is_rejected(self):
        response = self.post_order(
            self.staff,
            items=[{"menu_item": self.milk_coffee.id, "quantity": 0}],
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_quantity_above_limit_is_rejected(self):
        response = self.post_order(
            self.staff,
            items=[{"menu_item": self.milk_coffee.id, "quantity": 1000}],
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_invalid_payment_method_is_rejected(self):
        response = self.post_order(self.staff, payment_method="CARD")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_missing_payment_method_is_rejected(self):
        response = self.post_order(self.staff, payment_method=None)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)


class OrderIdempotencyTests(OrderTestCase):
    def setUp(self):
        super().setUp()
        self.open_shift(self.staff)

    def test_same_request_id_returns_existing_order(self):
        first = self.post_order(self.staff, request_id="REQ-1")
        second = self.post_order(self.staff, request_id="REQ-1")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.data["id"], first.data["id"])
        self.assertEqual(
            second.data["invoice_number"],
            first.data["invoice_number"],
        )
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 2)

    def test_same_request_id_with_different_items_conflicts(self):
        first = self.post_order(self.staff, request_id="REQ-DIFF")
        second = self.post_order(
            self.staff,
            items=[{"menu_item": self.milk_coffee.id, "quantity": 1}],
            received_amount="50000.00",
            request_id="REQ-DIFF",
        )
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 409)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 2)

    def test_same_request_id_with_different_payment_conflicts(self):
        first = self.post_order(self.staff, request_id="REQ-PAY")
        second = self.post_order(
            self.staff,
            payment_method="BANK_TRANSFER",
            received_amount=None,
            request_id="REQ-PAY",
        )
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 409)
        self.assertEqual(Order.objects.count(), 1)

    def test_blank_request_id_does_not_deduplicate(self):
        first = self.post_order(self.staff, request_id="")
        second = self.post_order(self.staff, request_id="")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertNotEqual(first.data["id"], second.data["id"])
        self.assertEqual(Order.objects.count(), 2)

    def test_other_staff_cannot_reuse_request_id(self):
        first = self.post_order(self.staff, request_id="REQ-2")
        self.assertEqual(first.status_code, 201)
        self.open_shift(self.other_staff)
        response = self.post_order(self.other_staff, request_id="REQ-2")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 2)

    def test_replay_bank_transfer_after_price_change_returns_409(self):
        first = self.post_order(
            self.staff,
            payment_method="BANK_TRANSFER",
            payment_reference="FT001",
            request_id="REQ-PRICE",
        )
        self.assertEqual(first.status_code, 201)
        MenuItem.objects.filter(pk=self.milk_coffee.pk).update(price="50000.00")
        replay = self.post_order(
            self.staff,
            payment_method="BANK_TRANSFER",
            payment_reference="FT001",
            request_id="REQ-PRICE",
        )
        self.assertEqual(replay.status_code, 409)
        self.assertEqual(Order.objects.count(), 1)


class OrderAccessTests(OrderTestCase):
    def setUp(self):
        super().setUp()
        self.open_shift(self.staff)
        self.staff_order = self.post_order(self.staff).data

    def test_staff_lists_only_own_orders(self):
        self.open_shift(self.other_staff)
        self.post_order(self.other_staff)
        response = self.staff.get("/api/orders/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [row["id"] for row in response.data],
            [self.staff_order["id"]],
        )

    def test_other_staff_without_orders_lists_empty(self):
        response = self.other_staff.get("/api/orders/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_manager_and_admin_list_all_orders(self):
        self.open_shift(self.other_staff)
        other_order = self.post_order(self.other_staff).data
        expected = [self.staff_order["id"], other_order["id"]]
        for client in (self.manager, self.admin):
            with self.subTest(client=client):
                response = client.get("/api/orders/")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    [row["id"] for row in response.data],
                    expected,
                )

    def test_other_staff_cannot_read_order_detail(self):
        response = self.other_staff.get(
            f"/api/orders/{self.staff_order['id']}/"
        )
        self.assertEqual(response.status_code, 404)

    def test_manager_can_read_any_order_detail(self):
        response = self.manager.get(
            f"/api/orders/{self.staff_order['id']}/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.staff_order["id"])

    def test_unauthenticated_get_and_post_return_401(self):
        anonymous = APIClient()
        self.assertEqual(anonymous.get("/api/orders/").status_code, 401)
        self.assertEqual(self.post_order(anonymous).status_code, 401)


class OrderMethodTests(OrderTestCase):
    def setUp(self):
        super().setUp()
        self.open_shift(self.staff)
        self.order = self.post_order(self.staff).data

    def test_manager_cannot_patch_put_or_delete_order(self):
        url = f"/api/orders/{self.order['id']}/"
        for method in ("patch", "put", "delete"):
            with self.subTest(method=method):
                response = getattr(self.manager, method)(url, {}, format="json")
                self.assertEqual(response.status_code, 405)

    def test_cancel_and_refund_routes_do_not_exist(self):
        self.assertEqual(
            self.manager.get("/api/orders/cancel/").status_code,
            404,
        )
        self.assertEqual(
            self.manager.post(
                f"/api/orders/{self.order['id']}/cancel/",
                {},
                format="json",
            ).status_code,
            404,
        )
        self.assertEqual(
            self.manager.post(
                f"/api/orders/{self.order['id']}/refund/",
                {},
                format="json",
            ).status_code,
            404,
        )


class OrderShiftCloseTests(OrderTestCase):
    def test_cash_order_is_included_in_shift_close(self):
        shift_id = self.open_shift(self.staff, opening_cash="100000").data["id"]
        order = self.post_order(self.staff)
        self.assertEqual(order.status_code, 201)
        self.assertEqual(order.data["total_amount"], "115000.00")
        response = self.staff.post(
            f"/api/shifts/{shift_id}/close/",
            {"closing_cash": "215000"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["expected_cash"], "215000.00")
        self.assertEqual(response.data["cash_difference"], "0.00")

    def test_bank_transfer_order_does_not_change_expected_cash(self):
        shift_id = self.open_shift(self.staff, opening_cash="100000").data["id"]
        order = self.post_order(
            self.staff,
            payment_method="BANK_TRANSFER",
            received_amount=None,
            payment_reference="CK123",
        )
        self.assertEqual(order.status_code, 201)
        response = self.staff.post(
            f"/api/shifts/{shift_id}/close/",
            {"closing_cash": "100000"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["expected_cash"], "100000.00")
        self.assertEqual(response.data["cash_difference"], "0.00")
