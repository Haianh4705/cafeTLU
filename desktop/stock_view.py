from decimal import Decimal, InvalidOperation

import ttkbootstrap as ttkb

from api_client import ApiClient, ApiError
from invoice_pdf import format_paid_at

INGREDIENT_COLUMNS = ("id", "name", "unit", "current_stock", "min_stock", "low_stock", "is_active")
REASON_OPTIONS = (
    "Nhập hàng",
    "Hao hụt",
    "Kiểm kê",
    "Hết hạn",
    "Sai số",
)
MOVEMENT_COLUMNS = ("created_at", "delta", "reason", "created_by")


def _as_list(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("results", "items", "data"):
            value = data.get(key)
            if isinstance(value, list):
                return value
    return []


def _parse_stock(raw):
    text = str(raw or "").strip().replace(" ", "").replace(",", ".")
    if not text:
        return None
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    if not value.is_finite():
        return None
    return value


def _set_message(label, variable, text, tone="secondary"):
    label.configure(bootstyle=tone)
    variable.set(text)


def _low_stock_label(value):
    if value is True:
        return "Cảnh báo dưới ngưỡng"
    if value is False:
        return "Đủ tồn"
    return "Không"


def _active_label(value):
    return "Đang dùng" if value else "Ngừng dùng"


def _format_delta(value, unit=""):
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.001"))
    except (InvalidOperation, ValueError):
        return str(value or "")
    text = f"{amount:+.3f}"
    unit_text = str(unit or "").strip()
    if unit_text:
        text = f"{text} {unit_text}"
    return text


class StockView(ttkb.Frame):
    def __init__(self, parent, client: ApiClient):
        super().__init__(parent, padding=10)
        self.client = client
        self.ingredients = []
        self.movements = []
        self.selected_id = None
        self._heading_font = ttkb.nametofont("TkDefaultFont").copy()
        self._heading_font.configure(size=14, weight="bold")
        self._build()
        self.refresh()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=3)
        self.rowconfigure(4, weight=2)

        toolbar = ttkb.Frame(self)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        toolbar.columnconfigure(0, weight=1)
        ttkb.Label(toolbar, text="Kho nguyên liệu", font=self._heading_font).grid(
            row=0, column=0, sticky="w"
        )
        self.refresh_button = ttkb.Button(
            toolbar,
            text="Tải lại",
            bootstyle="secondary-outline",
            command=self.refresh,
        )
        self.refresh_button.grid(row=0, column=1, sticky="e")

        ingredients_frame = ttkb.Frame(self)
        ingredients_frame.grid(row=1, column=0, sticky="nsew")
        ingredients_frame.columnconfigure(0, weight=1)
        ingredients_frame.rowconfigure(0, weight=1)
        self.ingredients_tree = ttkb.Treeview(
            ingredients_frame,
            columns=INGREDIENT_COLUMNS,
            show="headings",
            selectmode="browse",
            height=8,
        )
        for column, heading, width, anchor in (
            ("id", "ID", 45, "center"),
            ("name", "Nguyên liệu", 180, "w"),
            ("unit", "Đơn vị", 80, "w"),
            ("current_stock", "Tồn hiện tại", 110, "e"),
            ("min_stock", "Ngưỡng tối thiểu", 120, "e"),
            ("low_stock", "Cảnh báo", 150, "w"),
            ("is_active", "Trạng thái", 95, "center"),
        ):
            self.ingredients_tree.heading(column, text=heading)
            self.ingredients_tree.column(column, width=width, minwidth=40, anchor=anchor)
        self.ingredients_tree.tag_configure("danger", foreground="#A33A31")
        self.ingredients_tree.grid(row=0, column=0, sticky="nsew")
        self.ingredients_scroll = ttkb.Scrollbar(
            ingredients_frame, orient="vertical", command=self.ingredients_tree.yview
        )
        self.ingredients_scroll.grid(row=0, column=1, sticky="ns")
        self.ingredients_tree.configure(yscrollcommand=self.ingredients_scroll.set)
        self.ingredients_tree.bind("<<TreeviewSelect>>", self._on_ingredient_select)

        form = ttkb.Frame(self)
        form.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        form.columnconfigure(1, weight=1)
        form.columnconfigure(4, weight=1)

        self.name_var = ttkb.StringVar(master=self)
        self.unit_var = ttkb.StringVar(master=self)
        self.min_stock_var = ttkb.StringVar(master=self)

        ttkb.Label(form, text="Nguyên liệu", bootstyle="secondary").grid(
            row=0, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.name_entry = ttkb.Entry(form, textvariable=self.name_var)
        self.name_entry.grid(row=0, column=1, columnspan=2, sticky="ew", pady=2)
        ttkb.Label(form, text="Đơn vị", bootstyle="secondary").grid(
            row=0, column=3, sticky="w", padx=(10, 6), pady=2
        )
        self.unit_entry = ttkb.Entry(form, textvariable=self.unit_var)
        self.unit_entry.grid(row=0, column=4, sticky="ew", pady=2)
        ttkb.Label(form, text="Ngưỡng tối thiểu", bootstyle="secondary").grid(
            row=0, column=5, sticky="w", padx=(10, 6), pady=2
        )
        self.min_stock_entry = ttkb.Entry(form, textvariable=self.min_stock_var, width=14)
        self.min_stock_entry.grid(row=0, column=6, sticky="e", pady=2)

        actions = ttkb.Frame(self)
        actions.grid(row=3, column=0, sticky="ew", pady=(6, 0))
        self.add_button = ttkb.Button(
            actions,
            text="Thêm",
            bootstyle="success",
            command=self._create_from_form,
        )
        self.add_button.pack(side="left", padx=(0, 6))
        self.update_button = ttkb.Button(
            actions,
            text="Sửa",
            bootstyle="secondary",
            command=self._update_selected,
        )
        self.update_button.pack(side="left", padx=(0, 6))
        self.toggle_active_button = ttkb.Button(
            actions,
            text="Ngừng dùng",
            bootstyle="danger-outline",
            command=self._toggle_selected_active,
        )
        self.toggle_active_button.pack(side="left")

        adjust_box = ttkb.Labelframe(self, text="Điều chỉnh tồn", padding=10)
        adjust_box.grid(row=4, column=0, sticky="nsew", pady=(10, 0))
        adjust_box.columnconfigure(1, weight=1)
        adjust_box.rowconfigure(2, weight=1)

        self.new_stock_var = ttkb.StringVar(master=self)
        self.reason_var = ttkb.StringVar(master=self)

        ttkb.Label(adjust_box, text="Tồn mới", bootstyle="secondary").grid(
            row=0, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.new_stock_entry = ttkb.Entry(adjust_box, textvariable=self.new_stock_var)
        self.new_stock_entry.grid(row=0, column=1, sticky="ew", pady=2)
        ttkb.Label(adjust_box, text="Lý do", bootstyle="secondary").grid(
            row=0, column=2, sticky="w", padx=(10, 6), pady=2
        )
        self.reason_entry = ttkb.Combobox(
            adjust_box,
            textvariable=self.reason_var,
            values=list(REASON_OPTIONS),
        )
        self.reason_entry.grid(row=0, column=3, sticky="ew", pady=2)
        self.adjust_button = ttkb.Button(
            adjust_box,
            text="Điều chỉnh tồn",
            bootstyle="primary",
            command=self._adjust_from_form,
        )
        self.adjust_button.grid(row=0, column=4, sticky="e", padx=(10, 0), pady=2)

        ttkb.Label(adjust_box, text="Lịch sử điều chỉnh", bootstyle="secondary").grid(
            row=1, column=0, columnspan=5, sticky="w", pady=(8, 4)
        )
        movements_frame = ttkb.Frame(adjust_box)
        movements_frame.grid(row=2, column=0, columnspan=5, sticky="nsew")
        movements_frame.columnconfigure(0, weight=1)
        movements_frame.rowconfigure(0, weight=1)
        self.movements_tree = ttkb.Treeview(
            movements_frame,
            columns=MOVEMENT_COLUMNS,
            show="headings",
            selectmode="browse",
            height=6,
        )
        for column, heading, width, anchor in (
            ("created_at", "Thời gian", 125, "center"),
            ("delta", "Thay đổi", 130, "e"),
            ("reason", "Lý do", 320, "w"),
            ("created_by", "Người thực hiện", 150, "w"),
        ):
            self.movements_tree.heading(column, text=heading)
            self.movements_tree.column(column, width=width, minwidth=60, anchor=anchor)
        self.movements_tree.grid(row=0, column=0, sticky="nsew")
        self.movements_scroll = ttkb.Scrollbar(
            movements_frame, orient="vertical", command=self.movements_tree.yview
        )
        self.movements_scroll.grid(row=0, column=1, sticky="ns")
        self.movements_tree.configure(yscrollcommand=self.movements_scroll.set)

        self.message_var = ttkb.StringVar(master=self)
        self.message_label = ttkb.Label(
            self,
            textvariable=self.message_var,
            bootstyle="secondary",
            wraplength=900,
            justify="left",
        )
        self.message_label.grid(row=5, column=0, sticky="w", pady=(8, 0))

    def refresh(self):
        keep = self.selected_id
        try:
            data = self.client.get("ingredients/")
        except ApiError as error:
            self.ingredients = []
            self._render_ingredients()
            _set_message(
                self.message_label,
                self.message_var,
                f"Không tải được nguyên liệu: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            self.ingredients = []
            self._render_ingredients()
            _set_message(
                self.message_label,
                self.message_var,
                f"Không tải được nguyên liệu: {error}",
                tone="danger",
            )
            return False
        self.ingredients = [
            ingredient for ingredient in _as_list(data) if isinstance(ingredient, dict)
        ]
        self._render_ingredients()
        self._restore_selection(keep)
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã tải {len(self.ingredients)} nguyên liệu.",
            tone="success",
        )
        return True

    def _render_ingredients(self):
        self.ingredients_tree.delete(*self.ingredients_tree.get_children())
        for ingredient in self.ingredients:
            tags = ("danger",) if ingredient.get("low_stock") is True else ()
            self.ingredients_tree.insert(
                "",
                "end",
                iid=str(ingredient.get("id")),
                values=(
                    ingredient.get("id"),
                    ingredient.get("name", ""),
                    ingredient.get("unit", ""),
                    ingredient.get("current_stock", ""),
                    ingredient.get("min_stock", ""),
                    _low_stock_label(ingredient.get("low_stock")),
                    _active_label(bool(ingredient.get("is_active", True))),
                ),
                tags=tags,
            )

    def _restore_selection(self, keep):
        if keep is None:
            self._sync_toggle_button()
            return
        key = str(keep)
        if key in self.ingredients_tree.get_children():
            self.ingredients_tree.selection_set(key)
        else:
            self.selected_id = None
        self._sync_toggle_button()

    def _ingredient_by_id(self, ingredient_id):
        for ingredient in self.ingredients:
            if str(ingredient.get("id")) == str(ingredient_id):
                return ingredient
        return None

    def _ingredient_label(self, ingredient_id):
        ingredient = self._ingredient_by_id(ingredient_id)
        if ingredient is not None and ingredient.get("name"):
            return str(ingredient.get("name"))
        return f"#{ingredient_id}"

    def _ingredient_unit(self, ingredient_id):
        ingredient = self._ingredient_by_id(ingredient_id)
        if ingredient is None:
            return ""
        return str(ingredient.get("unit") or "")

    def _on_ingredient_select(self, _event=None):
        selection = self.ingredients_tree.selection()
        if not selection:
            return
        ingredient = self._ingredient_by_id(selection[0])
        if ingredient is None:
            return
        self.selected_id = ingredient.get("id")
        self.name_var.set(str(ingredient.get("name") or ""))
        self.unit_var.set(str(ingredient.get("unit") or ""))
        self.min_stock_var.set(str(ingredient.get("min_stock") or ""))
        self.new_stock_var.set(str(ingredient.get("current_stock") or ""))
        self._sync_toggle_button()
        self.load_movements(self.selected_id)

    def _sync_toggle_button(self):
        ingredient = (
            self._ingredient_by_id(self.selected_id) if self.selected_id else None
        )
        if ingredient is not None and not bool(ingredient.get("is_active", True)):
            self.toggle_active_button.configure(
                text="Dùng lại", bootstyle="secondary-outline"
            )
        else:
            self.toggle_active_button.configure(
                text="Ngừng dùng", bootstyle="danger-outline"
            )

    def _create_from_form(self):
        self.create_ingredient(
            self.name_var.get(), self.unit_var.get(), self.min_stock_var.get()
        )

    def _update_selected(self):
        if self.selected_id is None:
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một nguyên liệu trong danh sách trước khi sửa.",
                tone="danger",
            )
            return
        data = {
            "name": self.name_var.get().strip(),
            "unit": self.unit_var.get().strip(),
            "min_stock": self.min_stock_var.get().strip(),
        }
        self.update_ingredient(self.selected_id, data)

    def _toggle_selected_active(self):
        if self.selected_id is None:
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một nguyên liệu trong danh sách trước khi đổi trạng thái.",
                tone="danger",
            )
            return
        ingredient = self._ingredient_by_id(self.selected_id)
        active = not bool((ingredient or {}).get("is_active", True))
        self.set_ingredient_active(self.selected_id, active)

    def _adjust_from_form(self):
        self.adjust(self.selected_id, self.new_stock_var.get(), self.reason_var.get())

    def create_ingredient(self, name, unit, min_stock):
        name = str(name or "").strip()
        if not name:
            _set_message(
                self.message_label,
                self.message_var,
                "Tên nguyên liệu không được để trống.",
                tone="danger",
            )
            return False
        value = _parse_stock(min_stock)
        if value is None or value < 0:
            _set_message(
                self.message_label,
                self.message_var,
                "Ngưỡng tối thiểu phải là số không âm.",
                tone="danger",
            )
            return False
        try:
            self.client.post(
                "ingredients/",
                {
                    "name": name,
                    "unit": str(unit or "").strip(),
                    "min_stock": f"{value:.3f}",
                },
            )
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không thêm được nguyên liệu: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không thêm được nguyên liệu: {error}",
                tone="danger",
            )
            return False
        self.name_var.set("")
        self.unit_var.set("")
        self.min_stock_var.set("")
        self.refresh()
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã thêm nguyên liệu {name}.",
            tone="success",
        )
        return True

    def update_ingredient(self, ingredient_id, data):
        if ingredient_id is None or str(ingredient_id).strip() == "":
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một nguyên liệu trong danh sách trước khi sửa.",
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
        if "name" in payload:
            name = str(payload["name"] or "").strip()
            if not name:
                _set_message(
                    self.message_label,
                    self.message_var,
                    "Tên nguyên liệu không được để trống.",
                    tone="danger",
                )
                return False
            payload["name"] = name
        if "min_stock" in payload:
            value = _parse_stock(payload["min_stock"])
            if value is None or value < 0:
                _set_message(
                    self.message_label,
                    self.message_var,
                    "Ngưỡng tối thiểu phải là số không âm.",
                    tone="danger",
                )
                return False
            payload["min_stock"] = f"{value:.3f}"
        if "unit" in payload:
            payload["unit"] = str(payload["unit"] or "").strip()
        try:
            self.client.patch(f"ingredients/{ingredient_id}/", payload)
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không sửa được nguyên liệu: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không sửa được nguyên liệu: {error}",
                tone="danger",
            )
            return False
        self.refresh()
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã cập nhật nguyên liệu {self._ingredient_label(ingredient_id)}.",
            tone="success",
        )
        return True

    def set_ingredient_active(self, ingredient_id, active):
        if ingredient_id is None or str(ingredient_id).strip() == "":
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một nguyên liệu trong danh sách trước khi đổi trạng thái.",
                tone="danger",
            )
            return False
        label = self._ingredient_label(ingredient_id)
        try:
            self.client.patch(
                f"ingredients/{ingredient_id}/", {"is_active": bool(active)}
            )
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không đổi được trạng thái nguyên liệu: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không đổi được trạng thái nguyên liệu: {error}",
                tone="danger",
            )
            return False
        self.refresh()
        if active:
            message = f"Đã dùng lại nguyên liệu {label}."
        else:
            message = f"Đã ngừng dùng nguyên liệu {label}."
        _set_message(self.message_label, self.message_var, message, tone="success")
        return True

    def adjust(self, ingredient_id, new_stock, reason):
        if ingredient_id is None or str(ingredient_id).strip() == "":
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một nguyên liệu trong danh sách trước khi điều chỉnh tồn.",
                tone="danger",
            )
            return False
        reason = str(reason or "").strip()
        if not reason:
            _set_message(
                self.message_label,
                self.message_var,
                "Cần lý do điều chỉnh.",
                tone="danger",
            )
            return False
        value = _parse_stock(new_stock)
        if value is None or value < 0:
            _set_message(
                self.message_label,
                self.message_var,
                "Tồn mới phải là số không âm.",
                tone="danger",
            )
            return False
        payload = {"new_stock": f"{value:.3f}", "reason": reason}
        try:
            updated = self.client.post(f"ingredients/{ingredient_id}/adjust/", payload)
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không điều chỉnh được tồn: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không điều chỉnh được tồn: {error}",
                tone="danger",
            )
            return False
        if not isinstance(updated, dict):
            updated = {}
        unit = str(updated.get("unit") or self._ingredient_unit(ingredient_id))
        current = str(updated.get("current_stock") or f"{value:.3f}")
        label = self._ingredient_label(ingredient_id)
        message = f"Đã điều chỉnh tồn {label} thành {current} {unit}.".strip()
        if updated.get("low_stock") is True:
            message = f"{message} Dưới ngưỡng tối thiểu."
        elif updated.get("low_stock") is False:
            message = f"{message} Đủ tồn."
        self.reason_var.set("")
        self.refresh()
        self.load_movements(ingredient_id)
        self.new_stock_var.set(current)
        _set_message(self.message_label, self.message_var, message, tone="success")
        return True

    def load_movements(self, ingredient_id):
        if ingredient_id is None or str(ingredient_id).strip() == "":
            return False
        self.selected_id = ingredient_id
        try:
            data = self.client.get(f"ingredients/{ingredient_id}/movements/")
        except ApiError as error:
            self.movements = []
            self._render_movements()
            _set_message(
                self.message_label,
                self.message_var,
                f"Không tải được lịch sử tồn: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            self.movements = []
            self._render_movements()
            _set_message(
                self.message_label,
                self.message_var,
                f"Không tải được lịch sử tồn: {error}",
                tone="danger",
            )
            return False
        self.movements = [
            movement for movement in _as_list(data) if isinstance(movement, dict)
        ]
        self._render_movements()
        return True

    def _render_movements(self):
        self.movements_tree.delete(*self.movements_tree.get_children())
        unit = self._ingredient_unit(self.selected_id)
        for index, movement in enumerate(self.movements):
            self.movements_tree.insert(
                "",
                "end",
                iid=str(movement.get("id", f"row-{index}")),
                values=(
                    format_paid_at(movement.get("created_at")),
                    _format_delta(movement.get("delta"), unit),
                    movement.get("reason", ""),
                    movement.get("created_by_username") or "",
                ),
            )
