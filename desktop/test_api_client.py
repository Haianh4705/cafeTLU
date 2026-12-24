import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

import requests

from api_client import (
    ApiClient,
    ApiError,
    CONNECTION_ERROR_MESSAGE,
    DEFAULT_ERROR_MESSAGE,
    SERVER_ERROR_MESSAGE,
)

USER = {
    "id": 3,
    "username": "staff",
    "full_name": "Nhân viên quầy",
    "email": "",
    "phone": "",
    "role": "STAFF",
    "is_active": True,
}


class FakeApiHandler(BaseHTTPRequestHandler):
    def _handle(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length).decode("utf-8") if length else ""
        self.server.requests.append(
            {
                "method": self.command,
                "path": self.path,
                "headers": {key.lower(): value for key, value in self.headers.items()},
                "body": body,
            }
        )
        if not self.server.responses:
            status, payload, content_type = 500, {"detail": "Chưa đặt phản hồi."}, "application/json"
        else:
            status, payload, content_type = self.server.responses.pop(0)
        if payload is None:
            data = b""
        elif isinstance(payload, bytes):
            data = payload
        else:
            data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if data:
            self.wfile.write(data)

    do_GET = _handle
    do_POST = _handle
    do_PATCH = _handle
    do_DELETE = _handle
    do_PUT = _handle

    def log_message(self, format, *args):
        return


class ApiClientTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeApiHandler)
        cls.server.responses = []
        cls.server.requests = []
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}/api"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self):
        self.server.responses.clear()
        self.server.requests.clear()
        self.client = ApiClient(self.base_url)

    def queue(self, status, payload, content_type="application/json"):
        self.server.responses.append((status, payload, content_type))

    def last_request(self):
        return self.server.requests[-1]

    def login_success(self):
        self.queue(200, {"token": "abc123", "user": USER})
        return self.client.login("staff", "CafeTLU@2026")


class LoginTests(ApiClientTestCase):
    def test_login_success_stores_token_and_user(self):
        user = self.login_success()

        self.assertEqual(user, USER)
        self.assertEqual(self.client.token, "abc123")
        self.assertEqual(self.client.user, USER)
        request = self.last_request()
        self.assertEqual(request["method"], "POST")
        self.assertEqual(request["path"], "/api/auth/login/")
        self.assertEqual(
            json.loads(request["body"]),
            {"username": "staff", "password": "CafeTLU@2026"},
        )
        self.assertNotIn("authorization", request["headers"])

    def test_login_failure_keeps_token_empty(self):
        self.queue(401, {"detail": "Sai tên đăng nhập hoặc mật khẩu."})

        with self.assertRaises(ApiError) as caught:
            self.client.login("staff", "sai-mat-khau")

        self.assertEqual(caught.exception.status, 401)
        self.assertEqual(caught.exception.message, "Sai tên đăng nhập hoặc mật khẩu.")
        self.assertEqual(str(caught.exception), "Sai tên đăng nhập hoặc mật khẩu.")
        self.assertIsNone(self.client.token)
        self.assertIsNone(self.client.user)

    def test_login_without_token_in_response_is_an_error(self):
        self.queue(200, {"user": USER})

        with self.assertRaises(ApiError) as caught:
            self.client.login("staff", "CafeTLU@2026")

        self.assertEqual(caught.exception.status, 0)
        self.assertEqual(caught.exception.message, CONNECTION_ERROR_MESSAGE)
        self.assertIsNone(self.client.token)


class RegisterTests(ApiClientTestCase):
    def test_register_sends_five_fields_and_returns_json(self):
        created = {
            "id": 5,
            "username": "nhanvien2",
            "full_name": "Người mới",
            "email": "moi@example.com",
            "phone": "0900000000",
            "role": "STAFF",
            "is_active": False,
        }
        self.queue(201, created)

        result = self.client.register(
            "nhanvien2",
            "CafeTLU@2026",
            full_name="Người mới",
            email="moi@example.com",
            phone="0900000000",
        )

        self.assertEqual(result, created)
        request = self.last_request()
        self.assertEqual(request["method"], "POST")
        self.assertEqual(request["path"], "/api/auth/register/")
        self.assertEqual(
            json.loads(request["body"]),
            {
                "username": "nhanvien2",
                "password": "CafeTLU@2026",
                "full_name": "Người mới",
                "email": "moi@example.com",
                "phone": "0900000000",
            },
        )
        self.assertNotIn("authorization", request["headers"])

    def test_register_defaults_empty_optional_fields(self):
        self.queue(201, {"id": 6, "username": "nhanvien3", "is_active": False})

        self.client.register("nhanvien3", "CafeTLU@2026")

        self.assertEqual(
            json.loads(self.last_request()["body"]),
            {
                "username": "nhanvien3",
                "password": "CafeTLU@2026",
                "full_name": "",
                "email": "",
                "phone": "",
            },
        )

    def test_register_error_shows_field_message(self):
        self.queue(400, {"username": ["Tài khoản đã tồn tại."], "password": ["Mật khẩu quá ngắn."]})

        with self.assertRaises(ApiError) as caught:
            self.client.register("staff", "x")

        self.assertEqual(caught.exception.status, 400)
        self.assertEqual(caught.exception.message, "Tài khoản đã tồn tại.")


class RequestTests(ApiClientTestCase):
    def test_get_sends_token_header_and_params(self):
        self.login_success()
        self.queue(200, [{"id": 1, "name": "Cà phê sữa"}])

        result = self.client.get("items/", params={"q": "cà phê", "category": 1})

        self.assertEqual(result, [{"id": 1, "name": "Cà phê sữa"}])
        request = self.last_request()
        self.assertEqual(request["method"], "GET")
        self.assertIn("/api/items/?", request["path"])
        self.assertIn("category=1", request["path"])
        self.assertIn("q=c%C3%A0+ph%C3%AA", request["path"])
        self.assertEqual(request["headers"].get("authorization"), "Token abc123")

    def test_post_sends_json_and_returns_data(self):
        self.login_success()
        shift = {"id": 1, "status": "OPEN", "opening_cash": "100000.00"}
        self.queue(201, shift)

        result = self.client.post("shifts/open/", {"opening_cash": "100000"})

        self.assertEqual(result, shift)
        request = self.last_request()
        self.assertEqual(request["method"], "POST")
        self.assertEqual(request["path"], "/api/shifts/open/")
        self.assertEqual(json.loads(request["body"]), {"opening_cash": "100000"})
        self.assertEqual(request["headers"].get("authorization"), "Token abc123")

    def test_patch_sends_json_and_returns_data(self):
        self.login_success()
        self.queue(200, {"id": 4, "is_active": True})

        result = self.client.patch("users/4/", {"is_active": True})

        self.assertEqual(result, {"id": 4, "is_active": True})
        request = self.last_request()
        self.assertEqual(request["method"], "PATCH")
        self.assertEqual(request["path"], "/api/users/4/")
        self.assertEqual(json.loads(request["body"]), {"is_active": True})

    def test_delete_204_returns_none(self):
        self.login_success()
        self.queue(204, None)

        result = self.client.delete("items/5/")

        self.assertIsNone(result)
        request = self.last_request()
        self.assertEqual(request["method"], "DELETE")
        self.assertEqual(request["path"], "/api/items/5/")
        self.assertEqual(request["headers"].get("authorization"), "Token abc123")

    def test_logout_clears_ram_without_request(self):
        self.login_success()

        self.client.logout()

        self.assertIsNone(self.client.token)
        self.assertIsNone(self.client.user)
        self.assertEqual(len(self.server.requests), 1)
        self.queue(200, [])
        self.client.get("items/")
        self.assertNotIn("authorization", self.last_request()["headers"])


class AuthErrorTests(ApiClientTestCase):
    def test_401_clears_token_and_user(self):
        self.login_success()
        self.queue(401, {"detail": "Token không hợp lệ."})

        with self.assertRaises(ApiError) as caught:
            self.client.get("auth/me/")

        self.assertEqual(caught.exception.status, 401)
        self.assertEqual(caught.exception.message, "Token không hợp lệ.")
        self.assertIsNone(self.client.token)
        self.assertIsNone(self.client.user)
        self.assertEqual(self.last_request()["headers"].get("authorization"), "Token abc123")

    def test_403_keeps_token_and_user(self):
        self.login_success()
        self.queue(403, {"detail": "Không đủ quyền."})

        with self.assertRaises(ApiError) as caught:
            self.client.get("items/1/")

        self.assertEqual(caught.exception.status, 403)
        self.assertEqual(self.client.token, "abc123")
        self.assertEqual(self.client.user, USER)


class ErrorMessageTests(ApiClientTestCase):
    def setUp(self):
        super().setUp()
        self.client.token = "abc123"
        self.client.user = USER

    def failed_get(self, status, payload):
        self.queue(status, payload)
        with self.assertRaises(ApiError) as caught:
            self.client.get("items/")
        return caught.exception

    def test_detail_message(self):
        error = self.failed_get(409, {"detail": "Bạn đang có ca mở. Hãy đóng ca trước."})

        self.assertEqual(error.status, 409)
        self.assertEqual(error.message, "Bạn đang có ca mở. Hãy đóng ca trước.")

    def test_first_field_list_message(self):
        error = self.failed_get(400, {"username": ["Tài khoản đã tồn tại."], "password": ["Yếu."]})

        self.assertEqual(error.status, 400)
        self.assertEqual(error.message, "Tài khoản đã tồn tại.")

    def test_nested_field_message(self):
        error = self.failed_get(
            400,
            {"items": [{"menu_item": ["Món này đã ngừng bán."]}]},
        )

        self.assertEqual(error.status, 400)
        self.assertEqual(error.message, "Món này đã ngừng bán.")

    def test_detail_is_preferred_over_field_errors(self):
        error = self.failed_get(400, {"username": ["Tài khoản đã tồn tại."], "detail": "Dữ liệu sai."})

        self.assertEqual(error.message, "Dữ liệu sai.")

    def test_fallback_message(self):
        error = self.failed_get(500, {"unexpected": True})

        self.assertEqual(error.status, 500)
        self.assertEqual(error.message, DEFAULT_ERROR_MESSAGE)

    def test_error_with_empty_body_keeps_status_and_fallback(self):
        error = self.failed_get(500, None)

        self.assertEqual(error.status, 500)
        self.assertEqual(error.message, DEFAULT_ERROR_MESSAGE)

    def test_string_field_value_message(self):
        error = self.failed_get(400, {"status": "status chỉ nhận OPEN hoặc CLOSED."})

        self.assertEqual(error.message, "status chỉ nhận OPEN hoặc CLOSED.")


class TransportErrorTests(ApiClientTestCase):
    def test_connection_error(self):
        closed = ApiClient("http://127.0.0.1:1/api")

        with self.assertRaises(ApiError) as caught:
            closed.get("items/")

        self.assertEqual(caught.exception.status, 0)
        self.assertEqual(caught.exception.message, CONNECTION_ERROR_MESSAGE)

    def test_timeout(self):
        with mock.patch.object(
            self.client.session,
            "request",
            side_effect=requests.exceptions.Timeout("hết giờ"),
        ):
            with self.assertRaises(ApiError) as caught:
                self.client.get("items/")

        self.assertEqual(caught.exception.status, 0)
        self.assertEqual(caught.exception.message, CONNECTION_ERROR_MESSAGE)

    def test_bad_json(self):
        self.queue(200, b"<html>khong phai json</html>", "text/html")

        with self.assertRaises(ApiError) as caught:
            self.client.get("items/")

        self.assertEqual(caught.exception.status, 0)
        self.assertEqual(caught.exception.message, CONNECTION_ERROR_MESSAGE)

    def test_non_json_server_error(self):
        self.queue(500, b"<html>Internal Server Error</html>", "text/html")

        with self.assertRaises(ApiError) as caught:
            self.client.get("items/")

        self.assertEqual(caught.exception.status, 500)
        self.assertEqual(caught.exception.message, SERVER_ERROR_MESSAGE)

    def test_non_json_client_error_preserves_status(self):
        self.client.token = "tok"
        self.queue(401, b"<html>Unauthorized</html>", "text/html")

        with self.assertRaises(ApiError) as caught:
            self.client.get("items/")

        self.assertEqual(caught.exception.status, 401)
        self.assertIsNone(self.client.token)

    def test_download_non_json_server_error(self):
        self.queue(500, b"<html>Internal Server Error</html>", "text/html")

        with self.assertRaises(ApiError) as caught:
            self.client.download("reports/export/")

        self.assertEqual(caught.exception.status, 500)
        self.assertEqual(caught.exception.message, SERVER_ERROR_MESSAGE)

    def test_download_401_clears_token(self):
        self.client.token = "tok"
        self.queue(401, b"<html>Unauthorized</html>", "text/html")

        with self.assertRaises(ApiError) as caught:
            self.client.download("reports/export/")

        self.assertEqual(caught.exception.status, 401)
        self.assertIsNone(self.client.token)


if __name__ == "__main__":
    unittest.main()