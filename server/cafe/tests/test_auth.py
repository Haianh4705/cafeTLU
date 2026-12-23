from django.test import TestCase
from rest_framework.test import APIClient

from cafe.models import User

PASSWORD = "MatKhau123"


class HealthTests(TestCase):
    def test_health_reports_database_ok(self):
        response = APIClient().get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "ok")
        self.assertEqual(response.data["database"], "ok")


class LoginTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="nhanvien",
            password=PASSWORD,
            role=User.Role.STAFF,
        )

    def login(self, username, password):
        return self.client.post(
            "/api/auth/login/",
            {"username": username, "password": password},
            format="json",
        )

    def test_login_returns_token(self):
        response = self.login("nhanvien", PASSWORD)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["token"])
        self.assertEqual(response.data["user"]["username"], "nhanvien")

    def test_wrong_password_is_rejected(self):
        self.assertEqual(self.login("nhanvien", "sai-mat-khau").status_code, 401)

    def test_unknown_username_is_rejected(self):
        self.assertEqual(self.login("khongtontai", PASSWORD).status_code, 401)

    def test_inactive_user_is_rejected(self):
        self.user.is_active = False
        self.user.save()
        response = self.login("nhanvien", PASSWORD)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.data["detail"],
            "Tài khoản chưa được duyệt hoặc đã bị khoá.",
        )


class MeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        User.objects.create_user(
            username="quanly",
            password=PASSWORD,
            role=User.Role.MANAGER,
        )

    def token(self):
        response = self.client.post(
            "/api/auth/login/",
            {"username": "quanly", "password": PASSWORD},
            format="json",
        )
        return response.data["token"]

    def test_requires_token(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_returns_username_and_role(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token()}")
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["username"], "quanly")
        self.assertEqual(response.data["role"], "MANAGER")


class UserAdminTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            username="admin",
            password=PASSWORD,
            role=User.Role.ADMIN,
        )
        self.staff = User.objects.create_user(
            username="nhanvien",
            password=PASSWORD,
            role=User.Role.STAFF,
        )
        self.inactive = User.objects.create_user(
            username="nhanvienmoi",
            password=PASSWORD,
            role=User.Role.STAFF,
            is_active=False,
        )

    def as_user(self, user):
        client = APIClient()
        token = client.post(
            "/api/auth/login/",
            {"username": user.username, "password": PASSWORD},
            format="json",
        ).data["token"]
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def test_staff_cannot_list_users(self):
        self.assertEqual(self.as_user(self.staff).get("/api/users/").status_code, 403)

    def test_admin_can_list_users(self):
        response = self.as_user(self.admin).get("/api/users/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 3)

    def test_admin_activation_allows_login(self):
        client = self.as_user(self.admin)
        response = client.patch(
            f"/api/users/{self.inactive.id}/",
            {"is_active": True},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        login = APIClient().post(
            "/api/auth/login/",
            {"username": "nhanvienmoi", "password": PASSWORD},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        self.assertTrue(login.data["token"])

    def test_last_admin_cannot_be_locked(self):
        response = self.as_user(self.admin).patch(
            f"/api/users/{self.admin.id}/",
            {"is_active": False},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_reset_password_invalidates_old_token(self):
        victim = APIClient()
        victim_token = victim.post(
            "/api/auth/login/",
            {"username": "nhanvien", "password": PASSWORD},
            format="json",
        ).data["token"]
        victim.credentials(HTTP_AUTHORIZATION=f"Token {victim_token}")
        admin = self.as_user(self.admin)
        response = admin.post(
            f"/api/users/{self.staff.id}/reset-password/",
            {"password": "MatKhauMoi456"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        victim.credentials(HTTP_AUTHORIZATION=f"Token {victim_token}")
        self.assertEqual(victim.get("/api/auth/me/").status_code, 401)
        login = APIClient().post(
            "/api/auth/login/",
            {"username": "nhanvien", "password": "MatKhauMoi456"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        self.assertTrue(login.data["token"])


class RefreshTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        User.objects.create_user(
            username="nhanvien",
            password=PASSWORD,
            role=User.Role.STAFF,
        )
        self.old_token = self.client.post(
            "/api/auth/login/",
            {"username": "nhanvien", "password": PASSWORD},
            format="json",
        ).data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.old_token}")

    def test_refresh_rotates_token(self):
        response = self.client.post("/api/auth/refresh/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        new_token = response.data["token"]
        self.assertNotEqual(new_token, self.old_token)

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.old_token}")
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {new_token}")
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 200)
