from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework.test import APIClient

from cafe.models import Order, Shift, User

PASSWORD = "MatKhau123"


class ShiftTestCase(TestCase):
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


class ShiftOpenTests(ShiftTestCase):
    def test_current_has_null_shift_without_shift(self):
        response = self.staff.get("/api/shifts/current/")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["shift"])

    def test_open_creates_shift_and_current_returns_it(self):
        response = self.open_shift(self.staff)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "OPEN")
        self.assertEqual(response.data["opening_cash"], "100000.00")
        current = self.staff.get("/api/shifts/current/")
        self.assertEqual(current.status_code, 200)
        self.assertEqual(current.json()["shift"]["id"], response.data["id"])

    def test_second_open_conflicts(self):
        self.open_shift(self.staff)
        response = self.open_shift(self.staff)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            Shift.objects.filter(
                user=self.staff_user,
                status=Shift.Status.OPEN,
            ).count(),
            1,
        )

    def test_open_without_opening_cash_starts_at_zero(self):
        response = self.staff.post("/api/shifts/open/", {}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["opening_cash"], "0.00")

    def test_manager_and_admin_cannot_open_shift(self):
        for client in (self.manager, self.admin):
            with self.subTest(role=client):
                response = self.open_shift(client)
                self.assertEqual(response.status_code, 403)
        self.assertEqual(Shift.objects.count(), 0)


class ShiftCloseTests(ShiftTestCase):
    def test_close_reconciles_empty_shift(self):
        shift_id = self.open_shift(self.staff).data["id"]
        response = self.staff.post(
            f"/api/shifts/{shift_id}/close/",
            {"closing_cash": "95000"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "CLOSED")
        self.assertEqual(response.data["expected_cash"], "100000.00")
        self.assertEqual(response.data["cash_difference"], "-5000.00")
        self.assertIsNotNone(response.data["closed_at"])

    def test_close_counts_only_cash_orders(self):
        shift = Shift.objects.create(
            user=self.staff_user,
            opening_cash=Decimal("100000"),
        )
        Order.objects.create(
            shift=shift,
            invoice_number="HD001",
            payment_method=Order.PaymentMethod.CASH,
            total_amount=Decimal("30000"),
        )
        Order.objects.create(
            shift=shift,
            invoice_number="HD002",
            payment_method=Order.PaymentMethod.BANK_TRANSFER,
            total_amount=Decimal("70000"),
        )
        response = self.staff.post(
            f"/api/shifts/{shift.id}/close/",
            {"closing_cash": "130000"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["expected_cash"], "130000.00")
        self.assertEqual(response.data["cash_difference"], "0.00")

    def test_close_already_closed_shift_conflicts(self):
        shift_id = self.open_shift(self.staff).data["id"]
        self.staff.post(
            f"/api/shifts/{shift_id}/close/",
            {"closing_cash": "100000"},
            format="json",
        )
        response = self.staff.post(
            f"/api/shifts/{shift_id}/close/",
            {"closing_cash": "100000"},
            format="json",
        )
        self.assertEqual(response.status_code, 409)

    def test_close_with_negative_cash_is_rejected(self):
        shift_id = self.open_shift(self.staff).data["id"]
        response = self.staff.post(
            f"/api/shifts/{shift_id}/close/",
            {"closing_cash": "-1"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Shift.objects.get(pk=shift_id).status, Shift.Status.OPEN)

    def test_close_non_numeric_id_is_not_found(self):
        response = self.staff.post(
            "/api/shifts/abc/close/",
            {"closing_cash": "1"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_close_handles_expected_cash_above_ten_digits(self):
        shift = Shift.objects.create(
            user=self.staff_user,
            opening_cash=Decimal("100000"),
        )
        for index in range(2):
            Order.objects.create(
                shift=shift,
                invoice_number=f"HD{index}",
                payment_method=Order.PaymentMethod.CASH,
                total_amount=Decimal("60000000"),
            )
        response = self.staff.post(
            f"/api/shifts/{shift.id}/close/",
            {"closing_cash": "0"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["expected_cash"], "120100000.00")
        self.assertEqual(response.data["cash_difference"], "-120100000.00")

    def test_close_unknown_shift_is_not_found(self):
        response = self.staff.post(
            "/api/shifts/999999/close/",
            {"closing_cash": "100000"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)


class ShiftPermissionTests(ShiftTestCase):
    def test_other_staff_cannot_close_shift(self):
        shift_id = self.open_shift(self.staff).data["id"]
        response = self.other_staff.post(
            f"/api/shifts/{shift_id}/close/",
            {"closing_cash": "100000"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Shift.objects.get(pk=shift_id).status, Shift.Status.OPEN)

    def test_admin_can_close_another_users_shift(self):
        shift_id = self.open_shift(self.staff).data["id"]
        response = self.admin.post(
            f"/api/shifts/{shift_id}/close/",
            {"closing_cash": "100000"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "CLOSED")
        self.assertEqual(Shift.objects.get(pk=shift_id).status, Shift.Status.CLOSED)

    def test_staff_cannot_list_shifts(self):
        self.assertEqual(self.staff.get("/api/shifts/").status_code, 403)

    def test_manager_list_filters_by_status(self):
        open_shift = Shift.objects.create(
            user=self.staff_user,
            opening_cash=Decimal("100000"),
        )
        closed_shift = Shift.objects.create(
            user=self.other_staff_user,
            status=Shift.Status.CLOSED,
            opening_cash=Decimal("50000"),
        )
        response = self.manager.get("/api/shifts/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {row["id"] for row in response.data},
            {open_shift.id, closed_shift.id},
        )
        filtered = self.manager.get("/api/shifts/", {"status": "CLOSED"})
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual([row["id"] for row in filtered.data], [closed_shift.id])

    def test_invalid_list_filters_are_rejected(self):
        for query in ({"status": "BOGUS"}, {"user": "abc"}):
            response = self.manager.get("/api/shifts/", query)
            self.assertEqual(response.status_code, 400)

    def test_user_filter_matches_only_that_user(self):
        Shift.objects.create(user=self.staff_user, opening_cash=Decimal("100000"))
        Shift.objects.create(user=self.other_staff_user, opening_cash=Decimal("100000"))
        response = self.manager.get(
            "/api/shifts/",
            {"user": str(self.staff_user.id)},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["username"], "nhanvien")

    def test_current_requires_authentication(self):
        self.assertEqual(APIClient().get("/api/shifts/current/").status_code, 401)


class ShiftConstraintTests(TestCase):
    def test_database_rejects_second_open_shift(self):
        user = User.objects.create_user(
            username="nhanvien",
            password=PASSWORD,
            role=User.Role.STAFF,
        )
        Shift.objects.create(user=user, opening_cash=Decimal("0"))
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Shift.objects.create(user=user, opening_cash=Decimal("0"))
