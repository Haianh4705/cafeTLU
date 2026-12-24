import requests

DEFAULT_BASE_URL = "http://127.0.0.1:8000/api"
TIMEOUT_SECONDS = 10
CONNECTION_ERROR_MESSAGE = "Không kết nối được máy chủ."
DEFAULT_ERROR_MESSAGE = "Yêu cầu không thành công."
SERVER_ERROR_MESSAGE = "Máy chủ gặp lỗi, thử lại sau."


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def _first_message(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        for entry in value:
            message = _first_message(entry)
            if message:
                return message
        return ""
    if isinstance(value, dict):
        for entry in value.values():
            message = _first_message(entry)
            if message:
                return message
    return ""


def _error_message(data):
    if isinstance(data, dict):
        detail = data.get("detail")
        if isinstance(detail, str) and detail.strip():
            return detail.strip()
    message = _first_message(data)
    if message:
        return message
    return DEFAULT_ERROR_MESSAGE


class ApiClient:
    def __init__(self, base_url=DEFAULT_BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.token = None
        self.user = None
        self.session = requests.Session()

    def login(self, username, password):
        payload = {"username": username, "password": password}
        data = self._request("POST", "auth/login/", json=payload)
        if not isinstance(data, dict) or not data.get("token"):
            raise ApiError(0, CONNECTION_ERROR_MESSAGE)
        self.token = data["token"]
        self.user = data.get("user")
        return self.user

    def register(self, username, password, full_name="", email="", phone=""):
        payload = {
            "username": username,
            "password": password,
            "full_name": full_name,
            "email": email,
            "phone": phone,
        }
        return self._request("POST", "auth/register/", json=payload)

    def logout(self):
        self.token = None
        self.user = None

    def get(self, path, params=None):
        return self._request("GET", path, params=params)

    def post(self, path, data=None):
        return self._request("POST", path, json=data)

    def patch(self, path, data=None):
        return self._request("PATCH", path, json=data)

    def delete(self, path):
        return self._request("DELETE", path)

    def download(self, path, params=None):
        url = f"{self.base_url}/{path.lstrip('/')}"
        headers = {}
        if self.token:
            headers["Authorization"] = f"Token {self.token}"
        try:
            response = self.session.get(
                url,
                params=params,
                headers=headers,
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException:
            raise ApiError(0, CONNECTION_ERROR_MESSAGE) from None
        if response.status_code == 401 and self.token is not None:
            self.token = None
            self.user = None
        if not response.ok:
            try:
                data = response.json()
            except ValueError:
                message = (
                    SERVER_ERROR_MESSAGE
                    if response.status_code >= 500
                    else DEFAULT_ERROR_MESSAGE
                )
                raise ApiError(response.status_code, message) from None
            raise ApiError(response.status_code, _error_message(data))
        return response.content

    def _request(self, method, path, **kwargs):
        url = f"{self.base_url}/{path.lstrip('/')}"
        headers = {}
        if self.token:
            headers["Authorization"] = f"Token {self.token}"
        try:
            response = self.session.request(
                method,
                url,
                headers=headers,
                timeout=TIMEOUT_SECONDS,
                **kwargs,
            )
        except requests.RequestException:
            raise ApiError(0, CONNECTION_ERROR_MESSAGE) from None

        if response.status_code == 401 and self.token is not None:
            self.token = None
            self.user = None

        if response.status_code == 204:
            return None

        if not response.content:
            if response.ok:
                return None
            raise ApiError(response.status_code, DEFAULT_ERROR_MESSAGE)

        try:
            data = response.json()
        except ValueError:
            if response.status_code >= 500:
                raise ApiError(response.status_code, SERVER_ERROR_MESSAGE) from None
            if not response.ok:
                raise ApiError(response.status_code, DEFAULT_ERROR_MESSAGE) from None
            raise ApiError(0, CONNECTION_ERROR_MESSAGE) from None

        if not response.ok:
            raise ApiError(response.status_code, _error_message(data))
        return data