import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ttkbootstrap as ttkb

from api_client import ApiError
import users_view
from users_view import UsersView

USERS = [
    {
        "id": 1,
        "username": "admin",
        "full_name": "Nguyễn Quản Trị",
        "email": "admin@cafetlu.vn",
        "phone": "0900000001",
        "role": "ADMIN",
        "is_active": True,
    },
    {
        "id": 2,
        "username": "manager",
        "full_name": "Trần Quản Lý",
        "email": "manager@cafetlu.vn",
        "phone": "0900000002",
        "role": "MANAGER",
        "is_active": True,
    },
    {
        "id": 3,
        "username": "staff",
        "full_name": "Lê Nhân Viên",
        "email": "staff@cafetlu.vn",
        "phone": "0900000003",
        "role": "STAFF",
        "is_active": False,
    },
]
ACTIVE = "Đang hoạt động"
INACTIVE = "Chưa duyệt hoặc bị khoá"


class FakeClient:
    def __init__(self):
        self.calls = []
        self.users = [dict(user) for user in USERS]
        self.errors = {}

    def _check(self, method, path):
        error = self.errors.get((method, path))
        if error is not None:
            raise error

    def get(self, path, params=None):
        self.calls.append(("GET", path, params))
        self._check("GET", path)
        if path == "users/":
            return [dict(user) for user in self.users]
        raise AssertionError(f"GET {path}")

    def post(self, path, data=None):
        self.calls.append(("POST", path, data))
        self._check("POST", path)
        if path == "users/":
            created = {
                "id": len(self.users) + 1,
                "username": data["username"],
                "full_name": data["full_name"],
                "email": data["email"],
                "phone": data["phone"],
                "role": data["role"],
                "is_active": data["is_active"],
            }
            self.users.append(created)
            return created
        if path.startswith("users/") and path.endswith("/reset-password/"):
            return {"detail": "Đã đặt lại mật khẩu."}
        raise AssertionError(f"POST {path}")

    def patch(self, path, data=None):
        self.calls.append(("PATCH", path, data))
        self._check("PATCH", path)
        user_id = path.strip("/").split("/")[-1]
        for user in self.users:
            if str(user.get("id")) == str(user_id):
                user.update(data)
                return dict(user)
        raise AssertionError(f"PATCH {path}")

    def delete(self, path):
        self.calls.append(("DELETE", path, None))
        self._check("DELETE", path)
        user_id = path.strip("/").split("/")[-1]
        self.users = [
            user for user in self.users if str(user.get("id")) != str(user_id)
        ]
        return None

    def calls_to(self, method, path):
        return [call for call in self.calls if call[0] == method and call[1] == path]


class UsersViewTest(unittest.TestCase):
    def setUp(self):
        self.root = ttkb.Window(themename="bootstrap-light")
        self.root.withdraw()
        self.client = FakeClient()
        self.view = UsersView(self.root, self.client)
        self.root.update_idletasks()
        self.initial_calls = list(self.client.calls)
        self.client.calls.clear()

    def tearDown(self):
        self.root.destroy()

    def _select(self, user_id):
        self.view.tree.selection_set(user_id)
        self.root.update()

    def test_initial_refresh_fills_tree(self):
        self.assertEqual("GET", self.initial_calls[0][0])
        self.assertEqual("users/", self.initial_calls[0][1])
        self.assertIsNone(self.initial_calls[0][2])
        self.assertEqual(3, len(self.view.users))
        self.assertEqual(("1", "2", "3"), self.view.tree.get_children())
        self.assertEqual(
            (
                "1",
                "admin",
                "Nguyễn Quản Trị",
                "ADMIN",
                ACTIVE,
                "admin@cafetlu.vn",
                "0900000001",
            ),
            self.view.tree.item("1", "values"),
        )
        self.assertEqual(
            (
                "2",
                "manager",
                "Trần Quản Lý",
                "QUẢN LÝ",
                ACTIVE,
                "manager@cafetlu.vn",
                "0900000002",
            ),
            self.view.tree.item("2", "values"),
        )
        self.assertEqual(
            (
                "3",
                "staff",
                "Lê Nhân Viên",
                "NHÂN VIÊN",
                INACTIVE,
                "staff@cafetlu.vn",
                "0900000003",
            ),
            self.view.tree.item("3", "values"),
        )
        self.assertEqual("Đã tải 3 tài khoản.", self.view.message_var.get())

    def test_tree_shows_no_secret_columns(self):
        columns = tuple(self.view.tree["columns"])
        self.assertEqual(
            ("id", "username", "full_name", "role", "is_active", "email", "phone"),
            columns,
        )
        for column in columns:
            self.assertNotIn("password", column.casefold())
            self.assertNotIn("token", column.casefold())
            self.assertNotIn("hash", column.casefold())
        for row in self.view.tree.get_children():
            for value in self.view.tree.item(row, "values"):
                self.assertNotIn("pbkdf2", str(value))
                self.assertNotIn("$2", str(value))

    def test_create_user_posts_exact_payload(self):
        self.assertTrue(self.view.create_user("newstaff", "CafeTLU@2026"))
        posts = self.client.calls_to("POST", "users/")
        self.assertEqual(1, len(posts))
        self.assertEqual(
            {
                "username": "newstaff",
                "password": "CafeTLU@2026",
                "full_name": "",
                "email": "",
                "phone": "",
                "role": "STAFF",
                "is_active": True,
            },
            posts[0][2],
        )
        self.assertEqual(1, len(self.client.calls_to("GET", "users/")))
        self.assertIn("Đã thêm tài khoản newstaff.", self.view.message_var.get())
        self.assertIn("4", self.view.tree.get_children())

    def test_create_user_posts_full_details(self):
        self.assertTrue(
            self.view.create_user(
                "manager2",
                "CafeTLU@2026",
                "MANAGER",
                "Trần Quản Lý Hai",
                "manager2@cafetlu.vn",
                "0900000004",
            )
        )
        posts = self.client.calls_to("POST", "users/")
        self.assertEqual(
            {
                "username": "manager2",
                "password": "CafeTLU@2026",
                "full_name": "Trần Quản Lý Hai",
                "email": "manager2@cafetlu.vn",
                "phone": "0900000004",
                "role": "MANAGER",
                "is_active": True,
            },
            posts[0][2],
        )

    def test_create_user_rejects_blank_username_or_password(self):
        for username, password in (("", "CafeTLU@2026"), ("  ", "x"), ("new", "")):
            self.assertFalse(self.view.create_user(username, password))
        self.assertEqual([], self.client.calls_to("POST", "users/"))
        self.assertEqual(
            "Vui lòng nhập tên đăng nhập và mật khẩu.",
            self.view.message_var.get(),
        )

    def test_create_user_rejects_unknown_role(self):
        self.assertFalse(self.view.create_user("newstaff", "CafeTLU@2026", "BOSS"))
        self.assertEqual([], self.client.calls_to("POST", "users/"))
        self.assertEqual("Vai trò không hợp lệ.", self.view.message_var.get())

    def test_update_user_patches_and_refreshes(self):
        self.assertTrue(
            self.view.update_user(
                2, {"full_name": "Trần Quản Lý Mới", "role": "MANAGER"}
            )
        )
        patches = self.client.calls_to("PATCH", "users/2/")
        self.assertEqual(1, len(patches))
        self.assertEqual(
            {"full_name": "Trần Quản Lý Mới", "role": "MANAGER"}, patches[0][2]
        )
        self.assertEqual(1, len(self.client.calls_to("GET", "users/")))
        self.assertIn("Đã cập nhật tài khoản manager.", self.view.message_var.get())

    def test_update_user_requires_user_and_data(self):
        self.assertFalse(self.view.update_user(None, {"email": "a@b.c"}))
        self.assertFalse(self.view.update_user(2, {}))
        self.assertEqual([], self.client.calls_to("PATCH", "users/2/"))
        self.assertEqual(
            "Không có thông tin cần cập nhật.", self.view.message_var.get()
        )

    def test_update_user_rejects_unknown_role(self):
        self.assertFalse(self.view.update_user(2, {"role": "BOSS"}))
        self.assertEqual([], self.client.calls_to("PATCH", "users/2/"))
        self.assertEqual("Vai trò không hợp lệ.", self.view.message_var.get())

    def test_set_user_active_false_patches_lock(self):
        self.assertTrue(self.view.set_user_active(1, False))
        patches = self.client.calls_to("PATCH", "users/1/")
        self.assertEqual(1, len(patches))
        self.assertEqual({"is_active": False}, patches[0][2])
        self.assertEqual(1, len(self.client.calls_to("GET", "users/")))
        self.assertIn("Đã khoá tài khoản admin.", self.view.message_var.get())
        self.assertEqual(INACTIVE, self.view.tree.item("1", "values")[4])

    def test_set_user_active_true_patches_approval(self):
        self.assertTrue(self.view.set_user_active(3, True))
        patches = self.client.calls_to("PATCH", "users/3/")
        self.assertEqual({"is_active": True}, patches[0][2])
        self.assertIn("Đã duyệt tài khoản staff.", self.view.message_var.get())
        self.assertEqual(ACTIVE, self.view.tree.item("3", "values")[4])

    def test_set_user_active_shows_api_error_without_raising(self):
        self.client.errors[("PATCH", "users/1/")] = ApiError(
            400, "Không thể khoá hoặc hạ vai trò ADMIN cuối cùng."
        )
        self.assertFalse(self.view.set_user_active(1, False))
        self.assertIn(
            "Không đổi được trạng thái tài khoản: "
            "Không thể khoá hoặc hạ vai trò ADMIN cuối cùng.",
            self.view.message_var.get(),
        )
        self.assertEqual(3, len(self.view.users))
        self.assertEqual(ACTIVE, self.view.tree.item("1", "values")[4])

    def test_reset_password_posts_exact_payload_without_refresh(self):
        self.assertTrue(self.view.reset_password(3, "MatKhauMoi@2026"))
        posts = self.client.calls_to("POST", "users/3/reset-password/")
        self.assertEqual(1, len(posts))
        self.assertEqual({"password": "MatKhauMoi@2026"}, posts[0][2])
        self.assertEqual([], self.client.calls_to("GET", "users/"))
        self.assertIn(
            "Đã đặt lại mật khẩu cho tài khoản staff.", self.view.message_var.get()
        )
        self.assertEqual("", self.view.password_var.get())
        for row in self.view.tree.get_children():
            for value in self.view.tree.item(row, "values"):
                self.assertNotIn("MatKhauMoi@2026", str(value))

    def test_reset_password_requires_selection_and_password(self):
        self.assertFalse(self.view.reset_password(None, "MatKhauMoi@2026"))
        self.assertFalse(self.view.reset_password(3, ""))
        self.assertEqual([], self.client.calls_to("POST", "users/3/reset-password/"))
        self.assertEqual("Mật khẩu mới không được để trống.", self.view.message_var.get())

    def test_reset_password_shows_api_error(self):
        self.client.errors[("POST", "users/3/reset-password/")] = ApiError(
            400, "Mật khẩu quá ngắn."
        )
        self.assertFalse(self.view.reset_password(3, "123"))
        self.assertIn(
            "Không đặt lại được mật khẩu: Mật khẩu quá ngắn.",
            self.view.message_var.get(),
        )
        self.assertEqual([], self.client.calls_to("GET", "users/"))

    def test_delete_user_calls_delete_and_refreshes(self):
        self.assertTrue(self.view.delete_user(3))
        self.assertEqual(1, len(self.client.calls_to("DELETE", "users/3/")))
        self.assertEqual(1, len(self.client.calls_to("GET", "users/")))
        self.assertIn("Đã xoá tài khoản staff.", self.view.message_var.get())
        self.assertEqual(("1", "2"), self.view.tree.get_children())

    def test_delete_user_shows_conflict(self):
        self.client.errors[("DELETE", "users/2/")] = ApiError(
            409, "Tài khoản đã có ca làm việc, không thể xoá."
        )
        self.assertFalse(self.view.delete_user(2))
        self.assertIn(
            "Không xoá được tài khoản: Tài khoản đã có ca làm việc, không thể xoá.",
            self.view.message_var.get(),
        )
        self.assertIn("2", self.view.tree.get_children())

    def test_delete_user_requires_user(self):
        self.assertFalse(self.view.delete_user(None))
        self.assertEqual([], self.client.calls_to("DELETE", "users/None/"))
        self.assertIn("Chọn một tài khoản", self.view.message_var.get())

    def test_search_filters_by_text(self):
        self.view.search_var.set("trần")
        self.assertEqual(("2",), self.view.tree.get_children())
        self.view.search_var.set("")
        self.assertEqual(("1", "2", "3"), self.view.tree.get_children())

    def test_role_filter_narrows_list(self):
        self.view.role_filter_var.set("STAFF")
        self.view._on_filter_change()
        self.assertEqual(("3",), self.view.tree.get_children())
        self.view.role_filter_var.set("ADMIN")
        self.view._on_filter_change()
        self.assertEqual(("1",), self.view.tree.get_children())

    def test_status_filter_narrows_list(self):
        self.view.status_filter_var.set(INACTIVE)
        self.view._on_filter_change()
        self.assertEqual(("3",), self.view.tree.get_children())
        self.view.status_filter_var.set(ACTIVE)
        self.view._on_filter_change()
        self.assertEqual(("1", "2"), self.view.tree.get_children())

    def test_selecting_row_fills_form_but_not_password(self):
        self.view.password_var.set("tam-thoi")
        self._select("3")
        self.assertEqual("3", str(self.view.selected_user_id))
        self.assertEqual("staff", self.view.username_var.get())
        self.assertEqual("", self.view.password_var.get())
        self.assertEqual("Lê Nhân Viên", self.view.full_name_var.get())
        self.assertEqual("staff@cafetlu.vn", self.view.email_var.get())
        self.assertEqual("0900000003", self.view.phone_var.get())
        self.assertEqual("STAFF", self.view.role_var.get())
        self.assertEqual("", self.view.is_active_var.get())
        self.assertEqual("Duyệt tài khoản", self.view.toggle_active_button["text"])

    def test_selecting_active_row_offers_lock(self):
        self._select("1")
        self.assertEqual("ADMIN", self.view.role_var.get())
        self.assertEqual("1", self.view.is_active_var.get())
        self.assertEqual("Khoá tài khoản", self.view.toggle_active_button["text"])

    def test_save_button_patches_form_fields(self):
        self._select("3")
        self.view.full_name_var.set("Lê Nhân Viên Mới")
        self.view.email_var.set("le@cafetlu.vn")
        self.view.role_var.set("MANAGER")
        self.view.password_var.set("MatKhauMoi@2026")
        self.view.save_button.invoke()
        patches = self.client.calls_to("PATCH", "users/3/")
        self.assertEqual(1, len(patches))
        self.assertEqual(
            {
                "username": "staff",
                "full_name": "Lê Nhân Viên Mới",
                "email": "le@cafetlu.vn",
                "phone": "0900000003",
                "role": "MANAGER",
                "is_active": False,
                "password": "MatKhauMoi@2026",
            },
            patches[0][2],
        )
        self.assertEqual("", self.view.password_var.get())
        self.assertIn("Đã cập nhật tài khoản staff.", self.view.message_var.get())

    def test_save_button_patches_new_username(self):
        self._select("3")
        self.view.username_var.set("  staff_moi  ")
        self.view.save_button.invoke()
        patches = self.client.calls_to("PATCH", "users/3/")
        self.assertEqual(1, len(patches))
        self.assertEqual("staff_moi", patches[0][2]["username"])
        self.assertIn("Đã cập nhật tài khoản staff_moi.", self.view.message_var.get())

    def test_save_button_rejects_empty_username(self):
        self._select("3")
        self.view.username_var.set("   ")
        self.view.save_button.invoke()
        self.assertEqual([], self.client.calls_to("PATCH", "users/3/"))
        self.assertEqual("Tên đăng nhập không được để trống.", self.view.message_var.get())

    def test_create_button_posts_form_fields(self):
        self.view.username_var.set("barista")
        self.view.password_var.set("CafeTLU@2026")
        self.view.full_name_var.set("Phạm Pha Chế")
        self.view.role_var.set("STAFF")
        self.view.is_active_var.set("")
        self.view.create_button.invoke()
        posts = self.client.calls_to("POST", "users/")
        self.assertEqual(1, len(posts))
        self.assertEqual(
            {
                "username": "barista",
                "password": "CafeTLU@2026",
                "full_name": "Phạm Pha Chế",
                "email": "",
                "phone": "",
                "role": "STAFF",
                "is_active": False,
            },
            posts[0][2],
        )
        self.assertIn("Đã thêm tài khoản barista.", self.view.message_var.get())
        self.assertEqual("", self.view.username_var.get())
        self.assertEqual("", self.view.password_var.get())

    def test_toggle_button_locks_selected_active_user(self):
        self._select("2")
        with mock.patch.object(users_view.messagebox, "askyesno", return_value=True) as ask:
            self.view.toggle_active_button.invoke()
        self.assertEqual(1, ask.call_count)
        patches = self.client.calls_to("PATCH", "users/2/")
        self.assertEqual(1, len(patches))
        self.assertEqual({"is_active": False}, patches[0][2])
        self.assertIn("Đã khoá tài khoản manager.", self.view.message_var.get())

    def test_toggle_button_keeps_user_active_when_lock_cancelled(self):
        self._select("2")
        with mock.patch.object(users_view.messagebox, "askyesno", return_value=False):
            self.view.toggle_active_button.invoke()
        self.assertEqual([], self.client.calls_to("PATCH", "users/2/"))
        self.assertTrue(self.client.users[1]["is_active"])

    def test_toggle_button_approves_selected_pending_user(self):
        self._select("3")
        with mock.patch.object(users_view.messagebox, "askyesno") as ask:
            self.view.toggle_active_button.invoke()
        self.assertEqual(0, ask.call_count)
        patches = self.client.calls_to("PATCH", "users/3/")
        self.assertEqual({"is_active": True}, patches[0][2])
        self.assertIn("Đã duyệt tài khoản staff.", self.view.message_var.get())

    def test_reset_password_button_uses_form_password(self):
        self._select("3")
        self.view.password_var.set("MatKhauMoi@2026")
        self.view.reset_password_button.invoke()
        posts = self.client.calls_to("POST", "users/3/reset-password/")
        self.assertEqual(1, len(posts))
        self.assertEqual({"password": "MatKhauMoi@2026"}, posts[0][2])
        self.assertEqual("", self.view.password_var.get())

    def test_delete_button_deletes_selected_user(self):
        self._select("3")
        with mock.patch.object(users_view.messagebox, "askyesno", return_value=True) as ask:
            self.view.delete_button.invoke()
        self.assertEqual(1, ask.call_count)
        self.assertEqual(1, len(self.client.calls_to("DELETE", "users/3/")))
        self.assertIsNone(self.view.selected_user_id)
        self.assertEqual("", self.view.username_var.get())
        self.assertIn("Đã xoá tài khoản staff.", self.view.message_var.get())

    def test_delete_button_keeps_user_when_cancelled(self):
        self._select("3")
        with mock.patch.object(users_view.messagebox, "askyesno", return_value=False):
            self.view.delete_button.invoke()
        self.assertEqual([], self.client.calls_to("DELETE", "users/3/"))
        self.assertEqual(3, self.view.selected_user_id)

    def test_refresh_failure_sets_message(self):
        self.client.errors[("GET", "users/")] = ApiError(403, "Không đủ quyền.")
        self.assertFalse(self.view.refresh())
        self.assertEqual("Không tải được tài khoản: Không đủ quyền.", self.view.message_var.get())
        self.assertEqual((), self.view.tree.get_children())


if __name__ == "__main__":
    unittest.main()