from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from cafe.models import Shift, User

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

    def test_admin_can_change_username(self):
        response = self.as_user(self.admin).patch(
            f"/api/users/{self.staff.id}/",
            {"username": "nhanvien2"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.staff.refresh_from_db()
        self.assertEqual("nhanvien2", self.staff.username)
        login = APIClient().post(
            "/api/auth/login/",
            {"username": "nhanvien2", "password": PASSWORD},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        self.assertTrue(login.data["token"])

    def test_duplicate_username_is_rejected(self):
        response = self.as_user(self.admin).patch(
            f"/api/users/{self.staff.id}/",
            {"username": "admin"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("username", response.data)
        self.staff.refresh_from_db()
        self.assertEqual("nhanvien", self.staff.username)

    def test_password_checked_against_new_username(self):
        response = self.as_user(self.admin).patch(
            f"/api/users/{self.staff.id}/",
            {"username": "trungtenmoi", "password": "trungtenmoi"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)
        self.staff.refresh_from_db()
        self.assertEqual("nhanvien", self.staff.username)
        self.assertTrue(self.staff.check_password(PASSWORD))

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



class UserDeleteTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin",
            password=PASSWORD,
            role=User.Role.ADMIN,
        )
        self.other_admin = User.objects.create_user(
            username="admin2",
            password=PASSWORD,
            role=User.Role.ADMIN,
        )
        self.staff = User.objects.create_user(
            username="nhanvien",
            password=PASSWORD,
            role=User.Role.STAFF,
        )
        self.manager = User.objects.create_user(
            username="quanly",
            password=PASSWORD,
            role=User.Role.MANAGER,
        )
        self.client = APIClient()
        token = self.client.post(
            "/api/auth/login/",
            {"username": "admin", "password": PASSWORD},
            format="json",
        ).data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")

    def test_admin_deletes_account_without_shifts(self):
        response = self.client.delete(f"/api/users/{self.staff.id}/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.staff.id).exists())
        login = APIClient().post(
            "/api/auth/login/",
            {"username": "nhanvien", "password": PASSWORD},
            format="json",
        )
        self.assertEqual(login.status_code, 401)

    def test_cannot_delete_account_with_a_shift(self):
        Shift.objects.create(user=self.staff, status=Shift.Status.CLOSED)
        response = self.client.delete(f"/api/users/{self.staff.id}/")
        self.assertEqual(response.status_code, 409)
        self.assertTrue(User.objects.filter(pk=self.staff.id).exists())

    def test_cannot_delete_admin(self):
        response = self.client.delete(f"/api/users/{self.other_admin.id}/")
        self.assertEqual(response.status_code, 409)
        self.assertTrue(User.objects.filter(pk=self.other_admin.id).exists())

    def test_manager_or_staff_cannot_delete_users(self):
        for username in ("quanly", "nhanvien"):
            client = APIClient()
            token = client.post(
                "/api/auth/login/",
                {"username": username, "password": PASSWORD},
                format="json",
            ).data["token"]
            client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
            self.assertEqual(
                client.delete(f"/api/users/{self.other_admin.id}/").status_code,
                403,
            )

    def test_unknown_user_is_not_found(self):
        self.assertEqual(self.client.delete("/api/users/999999/").status_code, 404)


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


class LoginInputTests(TestCase):
    def test_non_string_username_is_rejected(self):
        response = APIClient().post(
            "/api/auth/login/",
            {"username": 123, "password": "x"},
            format="json",
        )
        self.assertEqual(response.status_code, 401)

    def test_non_object_body_is_rejected(self):
        response = APIClient().post("/api/auth/login/", ["nhanvien"], format="json")
        self.assertEqual(response.status_code, 401)


class PasswordPolicyTests(TestCase):
    def setUp(self):
        User.objects.create_user(
            username="admin",
            password="MatKhau123",
            role=User.Role.ADMIN,
        )
        self.staff = User.objects.create_user(
            username="nhanvien",
            password="MatKhau123",
        )
        self.client = APIClient()
        token = self.client.post(
            "/api/auth/login/",
            {"username": "admin", "password": "MatKhau123"},
            format="json",
        ).data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")

    def test_register_rejects_password_equal_to_username(self):
        response = APIClient().post(
            "/api/auth/register/",
            {"username": "trungten", "password": "trungten"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_admin_create_rejects_weak_password(self):
        response = self.client.post(
            "/api/users/",
            {"username": "nhanvienmoi", "password": "12345678", "role": "STAFF"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_reset_password_rejects_weak_password(self):
        response = self.client.post(
            f"/api/users/{self.staff.id}/reset-password/",
            {"password": "12345678"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.staff.refresh_from_db()
        self.assertTrue(self.staff.check_password("MatKhau123"))


class LoginLockoutTests(TestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_user(username="kholai", password="MatKhau123")

    def tearDown(self):
        cache.clear()

    def test_sixth_attempt_is_locked(self):
        client = APIClient()
        for _ in range(5):
            response = client.post(
                "/api/auth/login/",
                {"username": "kholai", "password": "sai"},
                format="json",
            )
            self.assertEqual(response.status_code, 401)
        locked = client.post(
            "/api/auth/login/",
            {"username": "kholai", "password": "MatKhau123"},
            format="json",
        )
        self.assertEqual(locked.status_code, 429)

    def test_uppercase_username_variant_gets_same_lock(self):
        client = APIClient()
        for _ in range(5):
            response = client.post(
                "/api/auth/login/",
                {"username": "kholai", "password": "sai"},
                format="json",
            )
            self.assertEqual(response.status_code, 401)
        locked = client.post(
            "/api/auth/login/",
            {"username": "KHOLAI", "password": "MatKhau123"},
            format="json",
        )
        self.assertEqual(locked.status_code, 429)

    def test_unknown_username_case_variants_share_counter(self):
        client = APIClient()
        for _ in range(5):
            response = client.post(
                "/api/auth/login/",
                {"username": "nguoila", "password": "x"},
                format="json",
            )
            self.assertEqual(response.status_code, 401)
        blocked = client.post(
            "/api/auth/login/",
            {"username": "NguoiLa", "password": "x"},
            format="json",
        )
        self.assertEqual(blocked.status_code, 429)

    def test_correct_login_resets_failures(self):
        client = APIClient()
        for _ in range(4):
            client.post(
                "/api/auth/login/",
                {"username": "kholai", "password": "sai"},
                format="json",
            )
        ok = client.post(
            "/api/auth/login/",
            {"username": "kholai", "password": "MatKhau123"},
            format="json",
        )
        self.assertEqual(ok.status_code, 200)
        for _ in range(4):
            client.post(
                "/api/auth/login/",
                {"username": "kholai", "password": "sai"},
                format="json",
            )
        again = client.post(
            "/api/auth/login/",
            {"username": "kholai", "password": "MatKhau123"},
            format="json",
        )
        self.assertEqual(again.status_code, 200)
