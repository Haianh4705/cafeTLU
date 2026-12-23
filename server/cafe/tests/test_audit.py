from decimal import Decimal

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from cafe.audit import log_action
from cafe.models import AuditLog, Category, MenuItem, Order, Shift, User

PASSWORD = "MatKhau123"


class AuditTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.staff_user = User.objects.create_user(
            username="nhanvien",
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
        self.staff = self.as_user("nhanvien")
        self.manager = self.as_user("quanly")
        self.admin = self.as_user("admin")

    def as_user(self, username, password=PASSWORD):
        client = APIClient()
        token = client.post(
            "/api/auth/login/",
            {"username": username, "password": password},
            format="json",
        ).data["token"]
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def clear_logs(self):
        AuditLog.objects.all().delete()


class LoginAuditTests(AuditTestCase):
    def test_successful_login_is_logged(self):
        self.clear_logs()
        response = APIClient().post(
            "/api/auth/login/",
            {"username": "nhanvien", "password": PASSWORD},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        log = AuditLog.objects.get()
        self.assertEqual(log.action, "LOGIN")
        self.assertEqual(log.actor, self.staff_user)
        self.assertEqual(log.object_id, str(self.staff_user.id))
        self.assertIn("nhanvien", log.description)

    def test_failed_and_inactive_logins_write_nothing(self):
        self.clear_logs()
        client = APIClient()
        wrong = client.post(
            "/api/auth/login/",
            {"username": "nhanvien", "password": "sai-mat-khau"},
            format="json",
        )
        self.assertEqual(wrong.status_code, 401)
        pending = User.objects.create_user(
            username="choDuyet",
            password=PASSWORD,
            is_active=False,
        )
        blocked = client.post(
            "/api/auth/login/",
            {"username": "choDuyet", "password": PASSWORD},
            format="json",
        )
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(AuditLog.objects.count(), 0)
        self.assertFalse(pending.is_active)

    def test_register_is_logged(self):
        self.clear_logs()
        response = APIClient().post(
            "/api/auth/register/",
            {"username": "taiKhoanMoi", "password": PASSWORD},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        log = AuditLog.objects.get()
        self.assertEqual(log.action, "REGISTER")
        self.assertEqual(log.actor.username, "taiKhoanMoi")
        self.assertIn("taiKhoanMoi", log.description)


class UserActionAuditTests(AuditTestCase):
    def test_approve_lock_role_reset_delete_are_logged(self):
        target = User.objects.create_user(
            username="moiDuyet",
            password=PASSWORD,
            is_active=False,
        )
        self.clear_logs()
        self.assertEqual(
            self.admin.patch(
                f"/api/users/{target.id}/",
                {"is_active": True},
                format="json",
            ).status_code,
            200,
        )
        self.assertEqual(
            self.admin.patch(
                f"/api/users/{target.id}/",
                {"is_active": False},
                format="json",
            ).status_code,
            200,
        )
        self.assertEqual(
            self.admin.patch(
                f"/api/users/{target.id}/",
                {"role": "MANAGER"},
                format="json",
            ).status_code,
            200,
        )
        self.assertEqual(
            self.admin.post(
                f"/api/users/{target.id}/reset-password/",
                {"password": "MatKhau456"},
                format="json",
            ).status_code,
            200,
        )
        self.assertEqual(
            self.admin.delete(f"/api/users/{target.id}/").status_code,
            204,
        )
        logs = list(AuditLog.objects.order_by("id"))
        self.assertEqual(
            [log.action for log in logs],
            [
                "USER_APPROVE",
                "USER_LOCK",
                "USER_ROLE",
                "PASSWORD_RESET",
                "USER_DELETE",
            ],
        )
        for log in logs:
            self.assertEqual(log.actor, self.admin_user)
            self.assertEqual(log.object_id, str(target.id))
        self.assertIn("moiDuyet", logs[-1].description)

    def test_rejected_update_writes_nothing(self):
        self.clear_logs()
        response = self.admin.patch(
            f"/api/users/{self.admin_user.id}/",
            {"is_active": False},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(AuditLog.objects.count(), 0)


class ShiftOrderAuditTests(AuditTestCase):
    def setUp(self):
        super().setUp()
        category = Category.objects.create(name="Cà phê")
        MenuItem.objects.create(
            category=category,
            name="Cà phê sữa",
            price=Decimal("40000"),
        )

    def test_shift_open_order_and_close_are_logged_once(self):
        self.clear_logs()
        opened = self.staff.post(
            "/api/shifts/open/",
            {"opening_cash": "100000"},
            format="json",
        )
        self.assertEqual(opened.status_code, 201)
        shift = Shift.objects.get(pk=opened.data["id"])
        payload = {
            "items": [{"menu_item": MenuItem.objects.get().id, "quantity": 1}],
            "payment_method": "CASH",
            "received_amount": "50000",
            "request_id": "audit-1",
        }
        created = self.staff.post("/api/orders/", payload, format="json")
        self.assertEqual(created.status_code, 201)
        replayed = self.staff.post("/api/orders/", payload, format="json")
        self.assertEqual(replayed.status_code, 200)
        closed = self.staff.post(
            f"/api/shifts/{shift.id}/close/",
            {"closing_cash": "140000"},
            format="json",
        )
        self.assertEqual(closed.status_code, 200)
        logs = list(AuditLog.objects.order_by("id"))
        self.assertEqual(
            [log.action for log in logs],
            ["SHIFT_OPEN", "ORDER_CREATE", "SHIFT_CLOSE"],
        )
        self.assertEqual(logs[0].object_id, str(shift.id))
        self.assertEqual(logs[2].object_id, str(shift.id))
        order = Order.objects.get()
        self.assertEqual(logs[1].object_id, str(order.id))
        self.assertIn(order.invoice_number, logs[1].description)
        for log in logs:
            self.assertEqual(log.actor, self.staff_user)

    def test_admin_closing_records_admin_as_actor(self):
        shift_id = self.staff.post(
            "/api/shifts/open/",
            {"opening_cash": "0"},
            format="json",
        ).data["id"]
        self.clear_logs()
        response = self.admin.post(
            f"/api/shifts/{shift_id}/close/",
            {"closing_cash": "0"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        log = AuditLog.objects.get()
        self.assertEqual(log.action, "SHIFT_CLOSE")
        self.assertEqual(log.actor, self.admin_user)

    def test_rejected_order_writes_nothing(self):
        self.staff.post("/api/shifts/open/", {"opening_cash": "0"}, format="json")
        self.clear_logs()
        response = self.staff.post(
            "/api/orders/",
            {
                "items": [{"menu_item": MenuItem.objects.get().id, "quantity": 1}],
                "payment_method": "CASH",
                "received_amount": "1000",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(AuditLog.objects.count(), 0)


class AuditSecrecyTests(AuditTestCase):
    def test_audit_never_stores_passwords_or_tokens(self):
        self.clear_logs()
        secret_password = "BiMatRieng123!"
        client = APIClient()
        registered = client.post(
            "/api/auth/register/",
            {"username": "biMatUser", "password": secret_password},
            format="json",
        )
        self.assertEqual(registered.status_code, 201)
        new_user = User.objects.get(username="biMatUser")
        new_user.is_active = True
        new_user.save(update_fields=["is_active"])
        login = client.post(
            "/api/auth/login/",
            {"username": "biMatUser", "password": secret_password},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        token_key = login.data["token"]
        new_client = APIClient()
        new_client.credentials(HTTP_AUTHORIZATION=f"Token {token_key}")
        reset = self.admin.post(
            f"/api/users/{new_user.id}/reset-password/",
            {"password": "MatKhauMoi789"},
            format="json",
        )
        self.assertEqual(reset.status_code, 200)
        rows = list(
            AuditLog.objects.values_list(
                "action", "object_type", "object_id", "description"
            )
        )
        blob = " ".join(" ".join(map(str, row)) for row in rows)
        self.assertTrue(rows)
        for secret in (secret_password, "MatKhauMoi789", token_key, PASSWORD):
            self.assertNotIn(secret, blob)


class AuditApiTests(AuditTestCase):
    def setUp(self):
        super().setUp()
        self.clear_logs()
        log_action(self.staff_user, "FIRST", "User", "1", "việc đầu")
        log_action(self.manager_user, "SECOND", "Shift", "2", "việc sau")

    def test_manager_and_admin_can_read_newest_first(self):
        for client in (self.manager, self.admin):
            response = client.get("/api/audit-logs/")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                [row["action"] for row in response.data],
                ["SECOND", "FIRST"],
            )
            self.assertEqual(response.data[0]["actor_username"], "quanly")
            self.assertEqual(response.data[0]["description"], "việc sau")
            self.assertEqual(response.data[0]["object_id"], "2")

    def test_staff_cannot_read_and_anonymous_is_rejected(self):
        self.assertEqual(self.staff.get("/api/audit-logs/").status_code, 403)
        self.assertEqual(APIClient().get("/api/audit-logs/").status_code, 401)

    def test_audit_log_is_read_only(self):
        response = self.manager.post(
            "/api/audit-logs/",
            {"action": "FAKE"},
            format="json",
        )
        self.assertEqual(response.status_code, 405)
        self.assertEqual(AuditLog.objects.count(), 2)
