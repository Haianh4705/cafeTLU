import sys
import unittest
from pathlib import Path
from unittest import mock

DESKTOP = str(Path(__file__).resolve().parent)
if DESKTOP not in sys.path:
    sys.path.insert(0, DESKTOP)

import tkinter as tk

import ttkbootstrap as ttkb

import main


class FakeClient:
    def __init__(self, shift=None):
        self.token = "fake-token"
        self.user = {"username": "nhan vien", "role": "STAFF"}
        self.shift = shift
        self.posts = []

    def login(self, username, password):
        return self.user

    def logout(self):
        self.token = None
        self.user = None

    def get(self, path, params=None):
        path = path.lstrip("/")
        if path == "shifts/current/":
            return {"shift": self.shift}
        return []

    def post(self, path, data=None):
        self.posts.append((path, data))
        if path == "shifts/open/":
            self.shift = {
                "id": 5,
                "status": "OPEN",
                "opening_cash": data.get("opening_cash", "0"),
                "opened_at": "2026-12-25T08:00:00+07:00",
            }
            return self.shift
        if path.startswith("shifts/") and path.endswith("/close/"):
            self.shift = None
            return {
                "id": 5,
                "status": "CLOSED",
                "expected_cash": "300000.00",
                "cash_difference": "-5000.00",
            }
        return {}

    def patch(self, path, data=None):
        return {}

    def delete(self, path):
        return None

    def download(self, path, params=None):
        return b""


def find_buttons(widget):
    buttons = []
    for child in widget.winfo_children():
        if isinstance(child, ttkb.Button):
            buttons.append(child)
        buttons.extend(find_buttons(child))
    return buttons


def find_entries(widget):
    entries = []
    for child in widget.winfo_children():
        if isinstance(child, ttkb.Entry):
            entries.append(child)
        entries.extend(find_entries(child))
    return entries


def find_toplevel(app):
    for child in app.winfo_children():
        if isinstance(child, tk.Toplevel):
            return child
    return None


class CloseShiftUiTests(unittest.TestCase):
    def build(self, shift=None):
        fake = FakeClient(shift=shift)
        with mock.patch.object(main, "ApiClient", return_value=fake):
            app = main.CafeApp()
        app.withdraw()
        self.addCleanup(self._destroy_app, app)
        return app, fake

    def _destroy_app(self, app):
        try:
            app._clear_screen()
            app.destroy()
        except Exception:
            pass

    def login(self, app):
        app.username_var.set("nhan vien")
        app.password_var.set("mat khau")
        app._handle_login()
        app.update_idletasks()

    def test_open_shift_stores_current_shift_and_shows_close_button(self):
        app, fake = self.build()
        self.login(app)
        self.assertEqual(app.screen_name, "shift")
        app.opening_cash_var.set("100000")
        app.open_shift_button.invoke()
        app.update_idletasks()
        self.assertEqual(app.screen_name, "workspace")
        self.assertEqual(app.current_shift["id"], 5)
        labels = [
            child.cget("text")
            for child in find_buttons(app)
            if isinstance(child, ttkb.Button)
        ]
        self.assertIn("Đóng ca", labels)
        self.assertIn("shifts/open/", [path for path, _ in fake.posts])

    def test_close_shift_dialog_posts_closing_cash_and_returns_to_shift_screen(self):
        app, fake = self.build(
            shift={
                "id": 5,
                "status": "OPEN",
                "opening_cash": "100000.00",
                "opened_at": "2026-12-25T08:00:00+07:00",
            }
        )
        self.login(app)
        self.assertEqual(app.screen_name, "workspace")
        close_button = next(
            button for button in find_buttons(app) if button.cget("text") == "Đóng ca"
        )
        close_button.invoke()
        app.update_idletasks()
        dialog = find_toplevel(app)
        self.assertIsNotNone(dialog)
        entries = find_entries(dialog)
        entries[0].insert(0, "295000")
        entries[1].insert(0, "Thiếu tiền lẻ")
        with mock.patch.object(main.messagebox, "showinfo") as showinfo:
            confirm = next(
                button
                for button in find_buttons(dialog)
                if "Xác nhận" in button.cget("text")
            )
            confirm.invoke()
            app.update_idletasks()
            showinfo.assert_called_once()
        self.assertIn(
            (
                "shifts/5/close/",
                {"closing_cash": "295000", "note": "Thiếu tiền lẻ"},
            ),
            fake.posts,
        )
        self.assertIsNone(app.current_shift)
        self.assertEqual(app.screen_name, "shift")

    def test_close_shift_rejects_invalid_cash_without_posting(self):
        app, fake = self.build(
            shift={
                "id": 5,
                "status": "OPEN",
                "opening_cash": "100000.00",
                "opened_at": "2026-12-25T08:00:00+07:00",
            }
        )
        self.login(app)
        close_button = next(
            button for button in find_buttons(app) if button.cget("text") == "Đóng ca"
        )
        close_button.invoke()
        app.update_idletasks()
        dialog = find_toplevel(app)
        entries = find_entries(dialog)
        entries[0].insert(0, "-100")
        confirm = next(
            button for button in find_buttons(dialog) if "Xác nhận" in button.cget("text")
        )
        confirm.invoke()
        app.update_idletasks()
        self.assertNotIn("shifts/5/close/", [path for path, _ in fake.posts])
        self.assertIsNotNone(find_toplevel(app))


if __name__ == "__main__":
    unittest.main()
