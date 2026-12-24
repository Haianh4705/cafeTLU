from tkinter import messagebox

import ttkbootstrap as ttkb

from api_client import ApiClient, ApiError

USER_COLUMNS = ("id", "username", "full_name", "role", "is_active", "email", "phone")
ROLES = ("ADMIN", "MANAGER", "STAFF")
ROLE_LABELS = {"ADMIN": "ADMIN", "MANAGER": "QUẢN LÝ", "STAFF": "NHÂN VIÊN"}
ACTIVE_STATUS = "Đang hoạt động"
INACTIVE_STATUS = "Chưa duyệt hoặc bị khoá"
ALL_ROLES = "Tất cả vai trò"
ALL_STATUSES = "Tất cả trạng thái"
ROLE_OPTIONS = (ALL_ROLES,) + ROLES
STATUS_OPTIONS = (ALL_STATUSES, ACTIVE_STATUS, INACTIVE_STATUS)
DEFAULT_ROLE = "STAFF"
SELECT_USER_MESSAGE = "Chọn một tài khoản trong danh sách trước."


def _as_list(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("results", "items", "data"):
            value = data.get(key)
            if isinstance(value, list):
                return value
    return []


def _set_message(label, variable, text, tone="secondary"):
    label.configure(bootstyle=tone)
    variable.set(text)


def _role_label(role):
    code = str(role or "").strip()
    return ROLE_LABELS.get(code, code)


def _status_label(active):
    return ACTIVE_STATUS if active else INACTIVE_STATUS


def _active_flag(value):
    if isinstance(value, bool):
        return value
    return str(value or "").strip().casefold() in ("1", "true")


class UsersView(ttkb.Frame):
    def __init__(self, parent, client: ApiClient):
        super().__init__(parent, padding=10)
        self.client = client
        self.users = []
        self.selected_user_id = None
        self._heading_font = ttkb.nametofont("TkDefaultFont").copy()
        self._heading_font.configure(size=14, weight="bold")
        self._build()
        self.refresh()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        toolbar = ttkb.Frame(self)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        toolbar.columnconfigure(0, weight=1)
        ttkb.Label(toolbar, text="Tài khoản", font=self._heading_font).grid(
            row=0, column=0, sticky="w"
        )

        filters = ttkb.Frame(toolbar)
        filters.grid(row=0, column=1, sticky="e")
        self.search_var = ttkb.StringVar(master=self)
        self.role_filter_var = ttkb.StringVar(master=self, value=ALL_ROLES)
        self.status_filter_var = ttkb.StringVar(master=self, value=ALL_STATUSES)
        ttkb.Label(filters, text="Tìm kiếm", bootstyle="secondary").grid(
            row=0, column=0, sticky="w", padx=(0, 4)
        )
        self.search_entry = ttkb.Entry(filters, textvariable=self.search_var, width=22)
        self.search_entry.grid(row=0, column=1, sticky="w", padx=(0, 10))
        self.role_filter_box = ttkb.Combobox(
            filters,
            textvariable=self.role_filter_var,
            values=list(ROLE_OPTIONS),
            state="readonly",
            width=16,
        )
        self.role_filter_box.grid(row=0, column=2, sticky="w", padx=(0, 10))
        self.status_filter_box = ttkb.Combobox(
            filters,
            textvariable=self.status_filter_var,
            values=list(STATUS_OPTIONS),
            state="readonly",
            width=24,
        )
        self.status_filter_box.grid(row=0, column=3, sticky="w")
        self.search_var.trace_add("write", self._on_filter_change)
        self.role_filter_box.bind("<<ComboboxSelected>>", self._on_filter_change)
        self.status_filter_box.bind("<<ComboboxSelected>>", self._on_filter_change)

        form = ttkb.Labelframe(self, text="Thông tin tài khoản", padding=10)
        form.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        self.username_var = ttkb.StringVar(master=self)
        self.password_var = ttkb.StringVar(master=self)
        self.full_name_var = ttkb.StringVar(master=self)
        self.email_var = ttkb.StringVar(master=self)
        self.phone_var = ttkb.StringVar(master=self)
        self.role_var = ttkb.StringVar(master=self, value=DEFAULT_ROLE)
        self.is_active_var = ttkb.StringVar(master=self, value="1")

        ttkb.Label(form, text="Tên đăng nhập", bootstyle="secondary").grid(
            row=0, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.username_entry = ttkb.Entry(form, textvariable=self.username_var)
        self.username_entry.grid(row=0, column=1, sticky="ew", pady=2)
        ttkb.Label(form, text="Mật khẩu", bootstyle="secondary").grid(
            row=0, column=2, sticky="w", padx=(10, 6), pady=2
        )
        self.password_entry = ttkb.Entry(
            form, textvariable=self.password_var, show="•"
        )
        self.password_entry.grid(row=0, column=3, sticky="ew", pady=2)
        ttkb.Label(form, text="Họ tên", bootstyle="secondary").grid(
            row=1, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.full_name_entry = ttkb.Entry(form, textvariable=self.full_name_var)
        self.full_name_entry.grid(row=1, column=1, sticky="ew", pady=2)
        ttkb.Label(form, text="Email", bootstyle="secondary").grid(
            row=1, column=2, sticky="w", padx=(10, 6), pady=2
        )
        self.email_entry = ttkb.Entry(form, textvariable=self.email_var)
        self.email_entry.grid(row=1, column=3, sticky="ew", pady=2)
        ttkb.Label(form, text="Điện thoại", bootstyle="secondary").grid(
            row=2, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.phone_entry = ttkb.Entry(form, textvariable=self.phone_var)
        self.phone_entry.grid(row=2, column=1, sticky="ew", pady=2)
        ttkb.Label(form, text="Vai trò", bootstyle="secondary").grid(
            row=2, column=2, sticky="w", padx=(10, 6), pady=2
        )
        self.role_box = ttkb.Combobox(
            form,
            textvariable=self.role_var,
            values=list(ROLES),
            state="readonly",
            width=14,
        )
        self.role_box.grid(row=2, column=3, sticky="w", pady=2)
        self.active_check = ttkb.Checkbutton(
            form,
            text="Đang hoạt động",
            variable=self.is_active_var,
            onvalue="1",
            offvalue="",
            bootstyle="round-toggle",
        )
        self.active_check.grid(row=2, column=4, sticky="w", padx=(10, 0), pady=2)

        actions = ttkb.Frame(form)
        actions.grid(row=3, column=0, columnspan=5, sticky="ew", pady=(8, 0))
        self.create_button = ttkb.Button(
            actions,
            text="Thêm tài khoản",
            bootstyle="success",
            command=self._create_from_form,
        )
        self.create_button.pack(side="left", padx=(0, 6))
        self.save_button = ttkb.Button(
            actions,
            text="Lưu thay đổi",
            bootstyle="secondary",
            command=self._save_from_form,
        )
        self.save_button.pack(side="left", padx=(0, 6))
        self.toggle_active_button = ttkb.Button(
            actions,
            text="Duyệt/Khoá",
            bootstyle="secondary-outline",
            command=self._toggle_selected_active,
        )
        self.toggle_active_button.pack(side="left", padx=(0, 6))
        self.reset_password_button = ttkb.Button(
            actions,
            text="Đặt lại mật khẩu",
            bootstyle="warning-outline",
            command=self._reset_selected_password,
        )
        self.reset_password_button.pack(side="left", padx=(0, 6))
        self.delete_button = ttkb.Button(
            actions,
            text="Xoá tài khoản",
            bootstyle="danger-outline",
            command=self._delete_selected_user,
        )
        self.delete_button.pack(side="left")

        tree_frame = ttkb.Frame(self)
        tree_frame.grid(row=2, column=0, sticky="nsew")
        tree_frame.columnconfigure(0, weight=1)
        tree_frame.rowconfigure(0, weight=1)
        self.tree = ttkb.Treeview(
            tree_frame,
            columns=USER_COLUMNS,
            show="headings",
            selectmode="browse",
            height=12,
        )
        for column, heading, width, anchor in (
            ("id", "ID", 45, "center"),
            ("username", "Tên đăng nhập", 130, "w"),
            ("full_name", "Họ tên", 190, "w"),
            ("role", "Vai trò", 100, "center"),
            ("is_active", "Trạng thái", 170, "center"),
            ("email", "Email", 190, "w"),
            ("phone", "Điện thoại", 110, "w"),
        ):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, minwidth=40, anchor=anchor)
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree_scroll = ttkb.Scrollbar(
            tree_frame, orient="vertical", command=self.tree.yview
        )
        self.tree_scroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=self.tree_scroll.set)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        self.message_var = ttkb.StringVar(master=self)
        self.message_label = ttkb.Label(
            self,
            textvariable=self.message_var,
            bootstyle="secondary",
            wraplength=1000,
            justify="left",
        )
        self.message_label.grid(row=3, column=0, sticky="w", pady=(8, 0))

    def refresh(self):
        try:
            data = self.client.get("users/")
        except ApiError as error:
            self.users = []
            self._render()
            _set_message(
                self.message_label,
                self.message_var,
                f"Không tải được tài khoản: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            self.users = []
            self._render()
            _set_message(
                self.message_label,
                self.message_var,
                f"Không tải được tài khoản: {error}",
                tone="danger",
            )
            return False
        self.users = [user for user in _as_list(data) if isinstance(user, dict)]
        self._render()
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã tải {len(self.users)} tài khoản.",
            tone="success",
        )
        return True

    def create_user(
        self, username, password, role=DEFAULT_ROLE, full_name="", email="", phone=""
    ):
        username = str(username or "").strip()
        password = str(password or "")
        role = str(role or "").strip()
        if not username or not password:
            _set_message(
                self.message_label,
                self.message_var,
                "Vui lòng nhập tên đăng nhập và mật khẩu.",
                tone="danger",
            )
            return False
        if role not in ROLES:
            _set_message(
                self.message_label,
                self.message_var,
                "Vai trò không hợp lệ.",
                tone="danger",
            )
            return False
        payload = {
            "username": username,
            "password": password,
            "full_name": str(full_name or "").strip(),
            "email": str(email or "").strip(),
            "phone": str(phone or "").strip(),
            "role": role,
            "is_active": _active_flag(self.is_active_var.get()),
        }
        try:
            self.client.post("users/", payload)
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không thêm được tài khoản: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không thêm được tài khoản: {error}",
                tone="danger",
            )
            return False
        self._clear_form()
        if not self.refresh():
            return True
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã thêm tài khoản {username}.",
            tone="success",
        )
        return True

    def update_user(self, user_id, data):
        if user_id is None or str(user_id).strip() == "":
            _set_message(
                self.message_label,
                self.message_var,
                f"{SELECT_USER_MESSAGE} Không có gì để lưu.",
                tone="danger",
            )
            return False
        payload = dict(data or {})
        if not payload:
            _set_message(
                self.message_label,
                self.message_var,
                "Không có thông tin cần cập nhật.",
                tone="danger",
            )
            return False
        if "role" in payload and str(payload.get("role") or "") not in ROLES:
            _set_message(
                self.message_label,
                self.message_var,
                "Vai trò không hợp lệ.",
                tone="danger",
            )
            return False
        if "is_active" in payload:
            payload["is_active"] = _active_flag(payload["is_active"])
        try:
            self.client.patch(f"users/{user_id}/", payload)
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không lưu được tài khoản: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không lưu được tài khoản: {error}",
                tone="danger",
            )
            return False
        self.password_var.set("")
        if not self.refresh():
            return True
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã cập nhật tài khoản {self._user_label(user_id)}.",
            tone="success",
        )
        return True

    def set_user_active(self, user_id, active):
        if user_id is None or str(user_id).strip() == "":
            _set_message(
                self.message_label,
                self.message_var,
                f"{SELECT_USER_MESSAGE} Không có gì để đổi trạng thái.",
                tone="danger",
            )
            return False
        try:
            self.client.patch(f"users/{user_id}/", {"is_active": _active_flag(active)})
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không đổi được trạng thái tài khoản: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không đổi được trạng thái tài khoản: {error}",
                tone="danger",
            )
            return False
        if not self.refresh():
            return True
        label = self._user_label(user_id)
        if active:
            message = f"Đã duyệt tài khoản {label}."
        else:
            message = f"Đã khoá tài khoản {label}."
        _set_message(
            self.message_label, self.message_var, message, tone="success"
        )
        return True

    def reset_password(self, user_id, password):
        if user_id is None or str(user_id).strip() == "":
            _set_message(
                self.message_label,
                self.message_var,
                f"{SELECT_USER_MESSAGE} Không có gì để đặt lại mật khẩu.",
                tone="danger",
            )
            return False
        password = str(password or "")
        if not password:
            _set_message(
                self.message_label,
                self.message_var,
                "Mật khẩu mới không được để trống.",
                tone="danger",
            )
            return False
        try:
            self.client.post(
                f"users/{user_id}/reset-password/", {"password": password}
            )
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không đặt lại được mật khẩu: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không đặt lại được mật khẩu: {error}",
                tone="danger",
            )
            return False
        self.password_var.set("")
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã đặt lại mật khẩu cho tài khoản {self._user_label(user_id)}.",
            tone="success",
        )
        return True

    def delete_user(self, user_id):
        if user_id is None or str(user_id).strip() == "":
            _set_message(
                self.message_label,
                self.message_var,
                f"{SELECT_USER_MESSAGE} Không có gì để xoá.",
                tone="danger",
            )
            return False
        label = self._user_label(user_id)
        try:
            self.client.delete(f"users/{user_id}/")
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không xoá được tài khoản: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không xoá được tài khoản: {error}",
                tone="danger",
            )
            return False
        if str(self.selected_user_id) == str(user_id):
            self.selected_user_id = None
            self._clear_form()
        if not self.refresh():
            return True
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã xoá tài khoản {label}.",
            tone="success",
        )
        return True

    def _render(self):
        self.tree.delete(*self.tree.get_children())
        for index, user in enumerate(self._visible_users()):
            iid = str(user.get("id")) if user.get("id") not in (None, "") else ""
            if not iid or iid in self.tree.get_children():
                iid = f"row-{index}"
            self.tree.insert(
                "",
                "end",
                iid=iid,
                values=(
                    user.get("id", ""),
                    user.get("username", ""),
                    user.get("full_name", ""),
                    _role_label(user.get("role")),
                    _status_label(bool(user.get("is_active"))),
                    user.get("email", ""),
                    user.get("phone", ""),
                ),
            )
        self._restore_selection()

    def _visible_users(self):
        query = self.search_var.get().strip().casefold()
        role = self.role_filter_var.get()
        status = self.status_filter_var.get()
        visible = []
        for user in self.users:
            if role and role != ALL_ROLES and str(user.get("role") or "") != role:
                continue
            active = bool(user.get("is_active"))
            if status == ACTIVE_STATUS and not active:
                continue
            if status == INACTIVE_STATUS and active:
                continue
            if query:
                haystack = " ".join(
                    str(user.get(key) or "")
                    for key in ("username", "full_name", "email", "phone")
                ).casefold()
                if query not in haystack:
                    continue
            visible.append(user)
        return visible

    def _restore_selection(self):
        if self.selected_user_id is not None:
            key = str(self.selected_user_id)
            if key in self.tree.get_children():
                self.tree.selection_set(key)
            else:
                self.selected_user_id = None
        self._sync_toggle_button()

    def _user_by_id(self, user_id):
        for user in self.users:
            if str(user.get("id")) == str(user_id):
                return user
        return None

    def _user_label(self, user_id):
        user = self._user_by_id(user_id)
        if user is not None and user.get("username"):
            return str(user.get("username"))
        return f"#{user_id}"

    def _sync_toggle_button(self):
        user = (
            self._user_by_id(self.selected_user_id)
            if self.selected_user_id is not None
            else None
        )
        if user is None:
            self.toggle_active_button.configure(
                text="Duyệt/Khoá", bootstyle="secondary-outline"
            )
        elif bool(user.get("is_active")):
            self.toggle_active_button.configure(
                text="Khoá tài khoản", bootstyle="danger-outline"
            )
        else:
            self.toggle_active_button.configure(
                text="Duyệt tài khoản", bootstyle="success-outline"
            )

    def _clear_form(self):
        self.username_var.set("")
        self.password_var.set("")
        self.full_name_var.set("")
        self.email_var.set("")
        self.phone_var.set("")
        self.role_var.set(DEFAULT_ROLE)
        self.is_active_var.set("1")

    def _on_filter_change(self, *_args):
        self._render()

    def _on_select(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return
        user = self._user_by_id(selection[0])
        if user is None:
            return
        self.selected_user_id = user.get("id")
        self.username_var.set(str(user.get("username") or ""))
        self.password_var.set("")
        self.full_name_var.set(str(user.get("full_name") or ""))
        self.email_var.set(str(user.get("email") or ""))
        self.phone_var.set(str(user.get("phone") or ""))
        role = str(user.get("role") or "")
        if role in ROLES:
            self.role_var.set(role)
        self.is_active_var.set("1" if bool(user.get("is_active")) else "")
        self._sync_toggle_button()

    def _create_from_form(self):
        self.create_user(
            self.username_var.get(),
            self.password_var.get(),
            self.role_var.get(),
            self.full_name_var.get(),
            self.email_var.get(),
            self.phone_var.get(),
        )

    def _save_from_form(self):
        if self.selected_user_id is None:
            _set_message(
                self.message_label,
                self.message_var,
                f"{SELECT_USER_MESSAGE} Không có gì để lưu.",
                tone="danger",
            )
            return
        username = self.username_var.get().strip()
        if not username:
            _set_message(
                self.message_label,
                self.message_var,
                "Tên đăng nhập không được để trống.",
                tone="danger",
            )
            return
        data = {
            "username": username,
            "full_name": self.full_name_var.get().strip(),
            "email": self.email_var.get().strip(),
            "phone": self.phone_var.get().strip(),
            "role": self.role_var.get(),
            "is_active": _active_flag(self.is_active_var.get()),
        }
        password = self.password_var.get()
        if password:
            data["password"] = password
        self.update_user(self.selected_user_id, data)

    def _toggle_selected_active(self):
        if self.selected_user_id is None:
            _set_message(
                self.message_label,
                self.message_var,
                f"{SELECT_USER_MESSAGE} Không có gì để đổi trạng thái.",
                tone="danger",
            )
            return
        user = self._user_by_id(self.selected_user_id)
        if user is None:
            _set_message(
                self.message_label,
                self.message_var,
                f"{SELECT_USER_MESSAGE} Không có gì để đổi trạng thái.",
                tone="danger",
            )
            return
        if not bool(user.get("is_active")):
            self.set_user_active(self.selected_user_id, True)
            return
        label = self._user_label(self.selected_user_id)
        if not messagebox.askyesno(
            "Khoá tài khoản",
            f"Khoá tài khoản {label}?",
            parent=self,
        ):
            return
        self.set_user_active(self.selected_user_id, False)

    def _reset_selected_password(self):
        if self.selected_user_id is None:
            _set_message(
                self.message_label,
                self.message_var,
                f"{SELECT_USER_MESSAGE} Không có gì để đặt lại mật khẩu.",
                tone="danger",
            )
            return
        self.reset_password(self.selected_user_id, self.password_var.get())

    def _delete_selected_user(self):
        if self.selected_user_id is None:
            _set_message(
                self.message_label,
                self.message_var,
                f"{SELECT_USER_MESSAGE} Không có gì để xoá.",
                tone="danger",
            )
            return
        label = self._user_label(self.selected_user_id)
        if not messagebox.askyesno(
            "Xoá tài khoản",
            f"Xoá tài khoản {label}? Thao tác này không hoàn tác được.",
            parent=self,
        ):
            return
        self.delete_user(self.selected_user_id)