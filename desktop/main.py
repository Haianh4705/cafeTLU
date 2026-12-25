from decimal import Decimal, InvalidOperation
from tkinter import messagebox

import ttkbootstrap as ttk

from audit_view import AuditView
from menu_view import MenuView
from reports_view import ReportsView
from sales_view import SalesView, HistoryView
from stock_view import StockView
from users_view import UsersView
from api_client import ApiClient, ApiError
from invoice_pdf import format_money, format_paid_at

import warm_theme

APP_TITLE = "CafeTLU"
THEME_NAME = warm_theme.THEME_NAME
ROLE_LABELS = {
    "ADMIN": "ADMIN",
    "MANAGER": "QUẢN LÝ",
    "STAFF": "NHÂN VIÊN",
}
TAB_LAYOUT = {
    "STAFF": ("sales", "history"),
    "MANAGER": ("menu", "stock", "reports", "audit"),
    "ADMIN": ("menu", "stock", "reports", "audit", "users"),
}
TAB_LABELS = {
    "sales": "Bán hàng",
    "history": "Lịch sử đơn",
    "menu": "Thực đơn",
    "stock": "Kho",
    "reports": "Báo cáo",
    "audit": "Nhật ký",
    "users": "Tài khoản",
}


def tabs_for_role(role):
    return TAB_LAYOUT.get(role, TAB_LAYOUT["STAFF"])


def role_sells(role):
    return "sales" in tabs_for_role(role)


def _valid_opening_cash(raw):
    try:
        value = Decimal(raw)
    except InvalidOperation:
        return False
    if not value.is_finite() or value < 0:
        return False
    return value.as_tuple().exponent >= -2


class CafeApp(ttk.Window):
    def __init__(self, base_url=None):
        super().__init__(title=APP_TITLE, themename="bootstrap-light", size=(1160, 720))
        warm_theme.install(self.style)
        self.minsize(1000, 640)
        self.client = ApiClient() if base_url is None else ApiClient(base_url)
        self.current_shift = None
        self.screen = None
        self.screen_name = ""
        self.username_var = None
        self.password_var = None
        self.login_error_var = None
        self.login_button = None
        self.register_button = None
        self.opening_cash_var = None
        self.shift_error_var = None
        self.open_shift_button = None
        self.notebook = None
        self.sales_view = None
        self.history_view = None
        self.menu_view = None
        self.stock_view = None
        self.reports_view = None
        self.audit_view = None
        self.users_view = None
        self._session_watch_id = None
        self.title_font = ttk.nametofont("TkDefaultFont").copy()
        self.title_font.configure(size=28, weight="bold")
        self.header_font = ttk.nametofont("TkDefaultFont").copy()
        self.header_font.configure(size=16, weight="bold")
        self.withdraw()
        self.show_login()
        self.place_window_center()
        self.deiconify()

    def _clear_screen(self):
        if self._session_watch_id is not None:
            self.after_cancel(self._session_watch_id)
            self._session_watch_id = None
        if self.screen is not None:
            self.screen.destroy()
        self.screen = None
        self.screen_name = ""
        self.username_var = None
        self.password_var = None
        self.login_error_var = None
        self.login_button = None
        self.register_button = None
        self.opening_cash_var = None
        self.shift_error_var = None
        self.open_shift_button = None
        self.notebook = None
        self.sales_view = None
        self.history_view = None
        self.menu_view = None
        self.stock_view = None
        self.reports_view = None
        self.audit_view = None
        self.users_view = None

    def _user_summary(self):
        user = self.client.user if isinstance(self.client.user, dict) else {}
        username = str(user.get("username") or "")
        role = str(user.get("role") or "")
        return username, ROLE_LABELS.get(role, role)

    def _set_login_buttons(self, state):
        if self.login_button is not None:
            self.login_button.configure(state=state)
        if self.register_button is not None:
            self.register_button.configure(state=state)

    def show_login(self, message=""):
        self._clear_screen()
        self.current_shift = None
        self.screen_name = "login"
        self.screen = ttk.Frame(self, padding=24)
        self.screen.pack(fill="both", expand=True)
        card = ttk.Frame(self.screen, padding=40)
        card.pack(expand=True)
        ttk.Label(card, text="CafeTLU", font=self.title_font, bootstyle="primary").pack(pady=(0, 4))
        ttk.Label(card, text="Quản lý quán cà phê", bootstyle="secondary").pack(pady=(0, 24))
        form = ttk.Frame(card)
        form.pack(fill="x")
        self.username_var = ttk.StringVar(value="")
        self.password_var = ttk.StringVar(value="")
        self.login_error_var = ttk.StringVar(value=message)
        ttk.Label(form, text="Tên đăng nhập").pack(anchor="w")
        username_entry = ttk.Entry(form, textvariable=self.username_var, width=34)
        username_entry.pack(fill="x", pady=(4, 12))

        def focus_password(event=None):
            password_entry.focus_set()

        username_entry.bind("<Return>", focus_password)
        ttk.Label(form, text="Mật khẩu").pack(anchor="w")
        password_entry = ttk.Entry(form, textvariable=self.password_var, show="•", width=34)
        password_entry.pack(fill="x", pady=(4, 12))
        password_entry.bind("<Return>", self._handle_login)
        ttk.Label(
            form,
            textvariable=self.login_error_var,
            bootstyle="danger",
            wraplength=340,
            justify="left",
        ).pack(anchor="w")
        buttons = ttk.Frame(form)
        buttons.pack(fill="x", pady=(16, 0))
        self.login_button = ttk.Button(
            buttons,
            text="Đăng nhập",
            bootstyle="primary",
            command=self._handle_login,
        )
        self.login_button.pack(side="left", expand=True, fill="x", padx=(0, 6))
        self.register_button = ttk.Button(
            buttons,
            text="Đăng ký",
            bootstyle="secondary-outline",
            command=self._open_register_dialog,
        )
        self.register_button.pack(side="left", expand=True, fill="x", padx=(6, 0))
        username_entry.focus_set()

    def _handle_login(self, event=None):
        username = self.username_var.get().strip()
        password = self.password_var.get()
        if not username or not password:
            self.login_error_var.set("Vui lòng nhập tên đăng nhập và mật khẩu.")
            return
        self.login_error_var.set("")
        self._set_login_buttons("disabled")
        self.update_idletasks()
        try:
            self.client.login(username, password)
            role = str((self.client.user or {}).get("role") or "STAFF")
            if role_sells(role):
                current = self.client.get("shifts/current/")
            else:
                current = None
        except ApiError as error:
            self.client.logout()
            self._set_login_buttons("normal")
            self.login_error_var.set(error.message)
            return
        self._set_login_buttons("normal")
        shift = current.get("shift") if isinstance(current, dict) else None
        self.current_shift = shift if isinstance(shift, dict) else None
        if self.current_shift or not role_sells(role):
            self.show_workspace()
        else:
            self.show_shift_open()

    def _open_register_dialog(self):
        dialog = ttk.Toplevel(title="Đăng ký tài khoản", transient=self, resizable=(False, False))
        dialog.withdraw()
        body = ttk.Frame(dialog, padding=28)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="Đăng ký tài khoản", font=self.header_font, bootstyle="primary").pack(anchor="w")
        ttk.Label(
            body,
            text="Tài khoản mới sẽ chờ ADMIN duyệt trước khi đăng nhập được.",
            bootstyle="secondary",
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(4, 16))
        username_var = ttk.StringVar(value=self.username_var.get().strip())
        password_var = ttk.StringVar(value="")
        full_name_var = ttk.StringVar(value="")
        error_var = ttk.StringVar(value="")
        ttk.Label(body, text="Tên đăng nhập").pack(anchor="w")
        username_entry = ttk.Entry(body, textvariable=username_var, width=36)
        username_entry.pack(fill="x", pady=(4, 10))
        ttk.Label(body, text="Mật khẩu").pack(anchor="w")
        password_entry = ttk.Entry(body, textvariable=password_var, show="•", width=36)
        password_entry.pack(fill="x", pady=(4, 10))
        ttk.Label(body, text="Họ tên (không bắt buộc)").pack(anchor="w")
        full_name_entry = ttk.Entry(body, textvariable=full_name_var, width=36)
        full_name_entry.pack(fill="x", pady=(4, 10))
        ttk.Label(
            body,
            textvariable=error_var,
            bootstyle="danger",
            wraplength=360,
            justify="left",
        ).pack(anchor="w")
        buttons = ttk.Frame(body)
        buttons.pack(fill="x", pady=(16, 0))
        create_button = ttk.Button(buttons, text="Tạo tài khoản", bootstyle="primary")
        create_button.pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(
            buttons,
            text="Huỷ",
            bootstyle="secondary-outline",
            command=dialog.destroy,
        ).pack(side="left", expand=True, fill="x", padx=(6, 0))

        def submit(event=None):
            username = username_var.get().strip()
            password = password_var.get()
            full_name = full_name_var.get().strip()
            if not username or not password:
                error_var.set("Vui lòng nhập tên đăng nhập và mật khẩu.")
                return
            create_button.configure(state="disabled")
            dialog.update_idletasks()
            try:
                self.client.register(username, password, full_name=full_name)
            except ApiError as error:
                create_button.configure(state="normal")
                error_var.set(error.message)
                return
            dialog.destroy()
            messagebox.showinfo(
                APP_TITLE,
                "Đăng ký thành công. Tài khoản đang chờ ADMIN duyệt.",
                parent=self,
            )

        create_button.configure(command=submit)
        username_entry.bind("<Return>", lambda event: password_entry.focus_set())
        password_entry.bind("<Return>", submit)
        full_name_entry.bind("<Return>", submit)
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        dialog.update_idletasks()
        dialog.place_window_center()
        dialog.deiconify()
        dialog.grab_set()
        username_entry.focus_set()

    def show_shift_open(self):
        self._clear_screen()
        self.current_shift = None
        self.screen_name = "shift"
        username, role_label = self._user_summary()
        self.screen = ttk.Frame(self, padding=24)
        self.screen.pack(fill="both", expand=True)
        card = ttk.Frame(self.screen, padding=40)
        card.pack(expand=True)
        ttk.Label(card, text="Mở ca làm việc", font=self.title_font, bootstyle="primary").pack(pady=(0, 6))
        ttk.Label(card, text=f"Xin chào {username} ({role_label})", bootstyle="secondary").pack(pady=(0, 18))
        ttk.Label(
            card,
            text="Bạn chưa có ca làm việc nào đang mở.\nVui lòng mở ca để bắt đầu bán hàng.",
            justify="center",
        ).pack(pady=(0, 18))
        form = ttk.Frame(card)
        form.pack(fill="x")
        ttk.Label(form, text="Tiền đầu ca (đ)").pack(anchor="w")
        self.opening_cash_var = ttk.StringVar(value="0")
        cash_entry = ttk.Entry(form, textvariable=self.opening_cash_var, width=32)
        cash_entry.pack(fill="x", pady=(4, 10))
        cash_entry.bind("<Return>", self._handle_open_shift)
        self.shift_error_var = ttk.StringVar(value="")
        ttk.Label(
            form,
            textvariable=self.shift_error_var,
            bootstyle="danger",
            wraplength=340,
            justify="left",
        ).pack(anchor="w")
        buttons = ttk.Frame(form)
        buttons.pack(fill="x", pady=(16, 0))
        self.open_shift_button = ttk.Button(
            buttons,
            text="Mở ca",
            bootstyle="primary",
            command=self._handle_open_shift,
        )
        self.open_shift_button.pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(
            buttons,
            text="Đăng xuất",
            bootstyle="secondary-outline",
            command=self._handle_logout,
        ).pack(side="left", expand=True, fill="x", padx=(6, 0))
        cash_entry.focus_set()

    def _handle_open_shift(self, event=None):
        raw = self.opening_cash_var.get().strip()
        if not raw:
            self.shift_error_var.set("Vui lòng nhập tiền đầu ca.")
            return
        if not _valid_opening_cash(raw):
            self.shift_error_var.set("Tiền đầu ca không hợp lệ.")
            return
        self.shift_error_var.set("")
        self.open_shift_button.configure(state="disabled")
        self.update_idletasks()
        try:
            shift = self.client.post("shifts/open/", {"opening_cash": raw})
        except ApiError as error:
            if error.status == 401:
                self.client.logout()
                self.show_login(error.message)
                return
            self.open_shift_button.configure(state="normal")
            self.shift_error_var.set(error.message)
            return
        self.current_shift = shift if isinstance(shift, dict) else None
        self.show_workspace()

    def show_workspace(self):
        self._clear_screen()
        self.screen_name = "workspace"
        username, role_label = self._user_summary()
        self.screen = ttk.Frame(self)
        self.screen.pack(fill="both", expand=True)
        header = ttk.Frame(self.screen, padding=(18, 12))
        header.pack(fill="x")
        ttk.Label(header, text="CafeTLU", font=self.header_font, bootstyle="primary").pack(side="left")
        ttk.Button(
            header,
            text="Đăng xuất",
            bootstyle="secondary-outline",
            command=self._handle_logout,
        ).pack(side="right")
        role = str((self.client.user or {}).get("role") or "STAFF")
        if role_sells(role) and isinstance(self.current_shift, dict):
            ttk.Button(
                header,
                text="Đóng ca",
                bootstyle="warning-outline",
                command=self._open_close_shift_dialog,
            ).pack(side="right", padx=(0, 8))
            ttk.Label(
                header,
                text=(
                    f"Ca #{self.current_shift.get('id', '')} • "
                    f"Tiền đầu ca {format_money(self.current_shift.get('opening_cash', '0'))}"
                ),
                bootstyle="secondary",
            ).pack(side="right", padx=(0, 16))
        ttk.Label(
            header,
            text=f"{username}  •  {role_label}",
            bootstyle="secondary",
        ).pack(side="right", padx=(0, 16))
        ttk.Separator(self.screen).pack(fill="x")
        self.notebook = ttk.Notebook(self.screen)
        self.notebook.pack(fill="both", expand=True, padx=16, pady=14)
        builders = {
            "sales": lambda: SalesView(self.notebook, self.client, on_paid=self._on_paid),
            "history": lambda: HistoryView(self.notebook, self.client),
            "menu": lambda: MenuView(self.notebook, self.client),
            "stock": lambda: StockView(self.notebook, self.client),
            "reports": lambda: ReportsView(self.notebook, self.client),
            "audit": lambda: AuditView(self.notebook, self.client),
            "users": lambda: UsersView(self.notebook, self.client),
        }
        attributes = {
            "sales": "sales_view",
            "history": "history_view",
            "menu": "menu_view",
            "stock": "stock_view",
            "reports": "reports_view",
            "audit": "audit_view",
            "users": "users_view",
        }
        for key in tabs_for_role(role):
            view = builders[key]()
            setattr(self, attributes[key], view)
            self.notebook.add(view, text=TAB_LABELS[key])
        self._start_session_watch()

    def _open_close_shift_dialog(self):
        shift = self.current_shift
        if not isinstance(shift, dict):
            messagebox.showinfo(APP_TITLE, "Bạn không có ca đang mở.", parent=self)
            return
        dialog = ttk.Toplevel(title="Đóng ca", transient=self, resizable=(False, False))
        dialog.withdraw()
        body = ttk.Frame(dialog, padding=28)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="Đóng ca làm việc", font=self.header_font, bootstyle="primary").pack(anchor="w")
        ttk.Label(
            body,
            text=(
                f"Ca #{shift.get('id', '')} • Mở lúc {format_paid_at(shift.get('opened_at'))}\n"
                f"Tiền đầu ca: {format_money(shift.get('opening_cash', '0'))}"
            ),
            bootstyle="secondary",
            justify="left",
        ).pack(anchor="w", pady=(4, 16))
        closing_cash_var = ttk.StringVar(value="")
        note_var = ttk.StringVar(value="")
        error_var = ttk.StringVar(value="")
        ttk.Label(body, text="Tiền cuối ca thực đếm (đ)").pack(anchor="w")
        cash_entry = ttk.Entry(body, textvariable=closing_cash_var, width=36)
        cash_entry.pack(fill="x", pady=(4, 10))
        ttk.Label(body, text="Ghi chú (không bắt buộc)").pack(anchor="w")
        note_entry = ttk.Entry(body, textvariable=note_var, width=36)
        note_entry.pack(fill="x", pady=(4, 10))
        ttk.Label(
            body,
            textvariable=error_var,
            bootstyle="danger",
            wraplength=360,
            justify="left",
        ).pack(anchor="w")
        buttons = ttk.Frame(body)
        buttons.pack(fill="x", pady=(16, 0))
        confirm_button = ttk.Button(buttons, text="Xác nhận đóng ca", bootstyle="primary")
        confirm_button.pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(
            buttons,
            text="Huỷ",
            bootstyle="secondary-outline",
            command=dialog.destroy,
        ).pack(side="left", expand=True, fill="x", padx=(6, 0))

        def submit(event=None):
            raw = closing_cash_var.get().strip()
            if not raw:
                error_var.set("Vui lòng nhập tiền cuối ca.")
                return
            if not _valid_opening_cash(raw):
                error_var.set("Tiền cuối ca không hợp lệ.")
                return
            error_var.set("")
            confirm_button.configure(state="disabled")
            dialog.update_idletasks()
            try:
                closed = self.client.post(
                    f"shifts/{shift['id']}/close/",
                    {"closing_cash": raw, "note": note_var.get().strip()},
                )
            except ApiError as error:
                if error.status == 401:
                    self.client.logout()
                    dialog.destroy()
                    self.show_login(error.message)
                    return
                confirm_button.configure(state="normal")
                error_var.set(error.message)
                return
            except Exception as error:
                confirm_button.configure(state="normal")
                error_var.set(f"Không đóng được ca: {error}")
                return
            dialog.destroy()
            self.current_shift = None
            detail = ""
            if isinstance(closed, dict):
                if closed.get("expected_cash") is not None:
                    detail += f"\nTiền mặt dự kiến: {format_money(closed.get('expected_cash'))}"
                if closed.get("cash_difference") is not None:
                    detail += f"\nChênh lệch: {format_money(closed.get('cash_difference'))}"
            messagebox.showinfo(APP_TITLE, f"Đã đóng ca.{detail}", parent=self)
            self.show_shift_open()

        confirm_button.configure(command=submit)
        cash_entry.bind("<Return>", submit)
        note_entry.bind("<Return>", submit)
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        dialog.update_idletasks()
        dialog.place_window_center()
        dialog.deiconify()
        dialog.grab_set()
        cash_entry.focus_set()

    def _on_paid(self, order=None, *args, **kwargs):
        if self.history_view is not None and hasattr(self.history_view, "refresh"):
            try:
                self.history_view.refresh()
                if isinstance(order, dict) and order.get("id") is not None:
                    self.history_view.show_order(order["id"])
            except ApiError as error:
                messagebox.showwarning(
                    APP_TITLE,
                    f"Không tải được lịch sử đơn: {error.message}",
                    parent=self,
                )
        if self.reports_view is not None and hasattr(self.reports_view, "refresh"):
            self.reports_view.refresh()

    def _handle_logout(self):
        self.client.logout()
        self.show_login()

    def _start_session_watch(self):
        self._session_watch_id = self.after(800, self._watch_session)

    def _watch_session(self):
        self._session_watch_id = None
        if self.screen_name != "workspace":
            return
        if self.client.token is None:
            self.client.logout()
            self.show_login("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.")
            return
        self._start_session_watch()


def main():
    app = CafeApp()
    app.mainloop()


if __name__ == "__main__":
    main()