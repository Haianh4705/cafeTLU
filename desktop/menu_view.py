import re
from decimal import Decimal, InvalidOperation

import ttkbootstrap as ttkb

from api_client import ApiClient, ApiError
from invoice_pdf import format_money

ALL_CATEGORIES = "Tất cả loại"
CATEGORY_COLUMNS = ("id", "name", "description")
ITEM_COLUMNS = ("id", "name", "category_name", "price", "unit", "is_active")

_GROUPED_MONEY = re.compile(r"\d{1,3}(?:(?:\.\d{3})+|(?:,\d{3})+)")
_VIETNAMESE_MONEY = re.compile(r"\d{1,3}(?:\.\d{3})+,\d{1,2}")
_PLAIN_MONEY = re.compile(r"\d+")
_DECIMAL_MONEY = re.compile(r"\d+[.,]\d{1,2}")


def _as_list(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("results", "items", "data"):
            value = data.get(key)
            if isinstance(value, list):
                return value
    return []


def _parse_price(raw):
    text = str(raw or "").strip().replace(" ", "")
    if not text:
        return None
    try:
        if _VIETNAMESE_MONEY.fullmatch(text):
            return Decimal(text.replace(".", "").replace(",", "."))
        if _GROUPED_MONEY.fullmatch(text):
            return Decimal(re.sub(r"[.,]", "", text))
        if _PLAIN_MONEY.fullmatch(text):
            return Decimal(text)
        if _DECIMAL_MONEY.fullmatch(text):
            return Decimal(text.replace(",", "."))
    except InvalidOperation:
        return None
    return None


def _set_message(label, variable, text, tone="secondary"):
    label.configure(bootstyle=tone)
    variable.set(text)


def _status_label(active):
    return "Đang bán" if active else "Ngừng bán"


def _as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return value


class MenuView(ttkb.Frame):
    def __init__(self, parent, client: ApiClient):
        super().__init__(parent, padding=10)
        self.client = client
        self.categories = []
        self.items = []
        self.selected_category_id = None
        self.selected_item_id = None
        self._category_ids = {}
        self._heading_font = ttkb.nametofont("TkDefaultFont").copy()
        self._heading_font.configure(size=14, weight="bold")
        self._build()
        self.refresh()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(0, weight=1)

        left = ttkb.Labelframe(self, text="Loại món", padding=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.columnconfigure(1, weight=1)
        left.rowconfigure(2, weight=1)

        self.category_name_var = ttkb.StringVar(master=self)
        self.category_description_var = ttkb.StringVar(master=self)

        ttkb.Label(left, text="Tên loại", bootstyle="secondary").grid(
            row=0, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.category_name_entry = ttkb.Entry(
            left, textvariable=self.category_name_var
        )
        self.category_name_entry.grid(row=0, column=1, sticky="ew", pady=2)

        ttkb.Label(left, text="Mô tả", bootstyle="secondary").grid(
            row=1, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.category_description_entry = ttkb.Entry(
            left, textvariable=self.category_description_var
        )
        self.category_description_entry.grid(row=1, column=1, sticky="ew", pady=2)

        category_frame = ttkb.Frame(left)
        category_frame.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(6, 0))
        category_frame.columnconfigure(0, weight=1)
        category_frame.rowconfigure(0, weight=1)
        self.categories_tree = ttkb.Treeview(
            category_frame,
            columns=CATEGORY_COLUMNS,
            show="headings",
            selectmode="browse",
            height=9,
        )
        for column, heading, width, anchor in (
            ("id", "ID", 45, "center"),
            ("name", "Loại", 130, "w"),
            ("description", "Mô tả", 150, "w"),
        ):
            self.categories_tree.heading(column, text=heading)
            self.categories_tree.column(column, width=width, minwidth=40, anchor=anchor)
        self.categories_tree.grid(row=0, column=0, sticky="nsew")
        self.categories_scroll = ttkb.Scrollbar(
            category_frame, orient="vertical", command=self.categories_tree.yview
        )
        self.categories_scroll.grid(row=0, column=1, sticky="ns")
        self.categories_tree.configure(yscrollcommand=self.categories_scroll.set)
        self.categories_tree.bind("<<TreeviewSelect>>", self._on_category_select)

        category_actions = ttkb.Frame(left)
        category_actions.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.add_category_button = ttkb.Button(
            category_actions,
            text="Thêm loại",
            bootstyle="success",
            command=self._create_category_from_form,
        )
        self.add_category_button.pack(side="left", padx=(0, 6))
        self.delete_category_button = ttkb.Button(
            category_actions,
            text="Xoá loại",
            bootstyle="danger-outline",
            command=self._delete_selected_category,
        )
        self.delete_category_button.pack(side="left")

        right = ttkb.Labelframe(self, text="Món", padding=10)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(3, weight=1)

        search_row = ttkb.Frame(right)
        search_row.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        search_row.columnconfigure(1, weight=1)
        ttkb.Label(search_row, text="Tìm món", bootstyle="secondary").grid(
            row=0, column=0, sticky="w", padx=(0, 6)
        )
        self.search_var = ttkb.StringVar(master=self)
        self.search_entry = ttkb.Entry(search_row, textvariable=self.search_var)
        self.search_entry.grid(row=0, column=1, sticky="ew")
        self.search_entry.bind("<Return>", self._on_search_enter)
        self.filter_category_var = ttkb.StringVar(master=self, value=ALL_CATEGORIES)
        self.filter_category_box = ttkb.Combobox(
            search_row,
            textvariable=self.filter_category_var,
            values=[ALL_CATEGORIES],
            state="readonly",
            width=16,
        )
        self.filter_category_box.grid(row=0, column=2, sticky="w", padx=(6, 0))
        self.filter_category_box.bind("<<ComboboxSelected>>", self._on_filter_change)
        self.search_button = ttkb.Button(
            search_row,
            text="Tìm",
            bootstyle="secondary-outline",
            width=6,
            command=self.search,
        )
        self.search_button.grid(row=0, column=3, sticky="w", padx=(6, 0))

        form = ttkb.Frame(right)
        form.grid(row=1, column=0, sticky="ew")
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        self.item_name_var = ttkb.StringVar(master=self)
        self.item_price_var = ttkb.StringVar(master=self)
        self.item_unit_var = ttkb.StringVar(master=self)
        self.item_category_var = ttkb.StringVar(master=self)
        self.item_description_var = ttkb.StringVar(master=self)

        ttkb.Label(form, text="Tên món", bootstyle="secondary").grid(
            row=0, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.item_name_entry = ttkb.Entry(form, textvariable=self.item_name_var)
        self.item_name_entry.grid(row=0, column=1, sticky="ew", pady=2)
        ttkb.Label(form, text="Giá", bootstyle="secondary").grid(
            row=0, column=2, sticky="w", padx=(10, 6), pady=2
        )
        self.item_price_entry = ttkb.Entry(form, textvariable=self.item_price_var, width=14)
        self.item_price_entry.grid(row=0, column=3, sticky="ew", pady=2)

        ttkb.Label(form, text="Đơn vị", bootstyle="secondary").grid(
            row=1, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.item_unit_entry = ttkb.Entry(form, textvariable=self.item_unit_var)
        self.item_unit_entry.grid(row=1, column=1, sticky="ew", pady=2)
        ttkb.Label(form, text="Loại", bootstyle="secondary").grid(
            row=1, column=2, sticky="w", padx=(10, 6), pady=2
        )
        self.item_category_box = ttkb.Combobox(
            form,
            textvariable=self.item_category_var,
            values=[],
            state="readonly",
            width=14,
        )
        self.item_category_box.grid(row=1, column=3, sticky="ew", pady=2)

        ttkb.Label(form, text="Mô tả", bootstyle="secondary").grid(
            row=2, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.item_description_entry = ttkb.Entry(
            form, textvariable=self.item_description_var
        )
        self.item_description_entry.grid(
            row=2, column=1, columnspan=3, sticky="ew", pady=2
        )

        item_actions = ttkb.Frame(right)
        item_actions.grid(row=2, column=0, sticky="ew", pady=(6, 6))
        self.add_item_button = ttkb.Button(
            item_actions,
            text="Thêm món",
            bootstyle="success",
            command=self._create_item_from_form,
        )
        self.add_item_button.pack(side="left", padx=(0, 6))
        self.update_item_button = ttkb.Button(
            item_actions,
            text="Sửa giá/tên",
            bootstyle="secondary",
            command=self._update_selected_item,
        )
        self.update_item_button.pack(side="left", padx=(0, 6))
        self.toggle_active_button = ttkb.Button(
            item_actions,
            text="Ngừng bán",
            bootstyle="danger-outline",
            command=self._toggle_selected_active,
        )
        self.toggle_active_button.pack(side="left")

        item_frame = ttkb.Frame(right)
        item_frame.grid(row=3, column=0, sticky="nsew")
        item_frame.columnconfigure(0, weight=1)
        item_frame.rowconfigure(0, weight=1)
        self.items_tree = ttkb.Treeview(
            item_frame,
            columns=ITEM_COLUMNS,
            show="headings",
            selectmode="browse",
            height=12,
        )
        for column, heading, width, anchor in (
            ("id", "ID", 45, "center"),
            ("name", "Món", 170, "w"),
            ("category_name", "Loại", 100, "w"),
            ("price", "Giá", 95, "e"),
            ("unit", "Đơn vị", 70, "w"),
            ("is_active", "Trạng thái", 90, "center"),
        ):
            self.items_tree.heading(column, text=heading)
            self.items_tree.column(column, width=width, minwidth=40, anchor=anchor)
        self.items_tree.grid(row=0, column=0, sticky="nsew")
        self.items_scroll = ttkb.Scrollbar(
            item_frame, orient="vertical", command=self.items_tree.yview
        )
        self.items_scroll.grid(row=0, column=1, sticky="ns")
        self.items_tree.configure(yscrollcommand=self.items_scroll.set)
        self.items_tree.bind("<<TreeviewSelect>>", self._on_item_select)

        self.message_var = ttkb.StringVar(master=self)
        self.message_label = ttkb.Label(
            self,
            textvariable=self.message_var,
            bootstyle="secondary",
            wraplength=900,
            justify="left",
        )
        self.message_label.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def refresh(self):
        categories_error = self._load_categories()
        items_error = self._load_items()
        if categories_error is None and items_error is None:
            _set_message(
                self.message_label,
                self.message_var,
                f"Đã tải {len(self.categories)} loại và {len(self.items)} món.",
                tone="success",
            )
            return True
        _set_message(
            self.message_label,
            self.message_var,
            categories_error or items_error,
            tone="danger",
        )
        return False

    def _reload(self):
        self._load_categories()
        self._load_items(self._item_params())

    def _load_categories(self):
        try:
            data = self.client.get("categories/")
        except ApiError as error:
            self.categories = []
            self._render_categories()
            return f"Không tải được loại món: {error.message}"
        except Exception as error:
            self.categories = []
            self._render_categories()
            return f"Không tải được loại món: {error}"
        self.categories = [
            category for category in _as_list(data) if isinstance(category, dict)
        ]
        self._render_categories()
        return None

    def _load_items(self, params=None):
        try:
            data = self.client.get("items/", params or None)
        except ApiError as error:
            self.items = []
            self._render_items()
            return f"Không tải được thực đơn: {error.message}"
        except Exception as error:
            self.items = []
            self._render_items()
            return f"Không tải được thực đơn: {error}"
        self.items = [item for item in _as_list(data) if isinstance(item, dict)]
        self._render_items()
        return None

    def _render_categories(self):
        self.categories_tree.delete(*self.categories_tree.get_children())
        self._category_ids = {}
        for category in self.categories:
            category_id = category.get("id")
            self.categories_tree.insert(
                "",
                "end",
                iid=str(category_id),
                values=(
                    category_id,
                    category.get("name", ""),
                    category.get("description", ""),
                ),
            )
            name = str(category.get("name") or "")
            if name:
                self._category_ids[name] = category_id
        names = list(self._category_ids.keys())
        self.item_category_box.configure(values=names)
        self.filter_category_box.configure(values=[ALL_CATEGORIES] + names)
        if names:
            if self.item_category_var.get() not in names:
                self.item_category_var.set(names[0])
        else:
            self.item_category_var.set("")
        if self.filter_category_var.get() not in [ALL_CATEGORIES] + names:
            self.filter_category_var.set(ALL_CATEGORIES)

    def _render_items(self):
        self.items_tree.delete(*self.items_tree.get_children())
        for item in self.items:
            self.items_tree.insert(
                "",
                "end",
                iid=str(item.get("id")),
                values=(
                    item.get("id"),
                    item.get("name", ""),
                    item.get("category_name", ""),
                    format_money(item.get("price", "0")),
                    item.get("unit", ""),
                    _status_label(bool(item.get("is_active", True))),
                ),
            )
        self._restore_item_selection()

    def _restore_item_selection(self):
        if self.selected_item_id is None:
            self._sync_toggle_button()
            return
        key = str(self.selected_item_id)
        if key in self.items_tree.get_children():
            self.items_tree.selection_set(key)
        else:
            self.selected_item_id = None
        self._sync_toggle_button()

    def _item_by_id(self, item_id):
        for item in self.items:
            if str(item.get("id")) == str(item_id):
                return item
        return None

    def _item_label(self, item_id):
        item = self._item_by_id(item_id)
        if item is not None and item.get("name"):
            return str(item.get("name"))
        return f"#{item_id}"

    def _category_label(self, category_id):
        for category in self.categories:
            if str(category.get("id")) == str(category_id):
                return str(category.get("name") or "")
        return ""

    def _item_params(self):
        params = {}
        query = self.search_var.get().strip()
        if query:
            params["q"] = query
        category = self.filter_category_var.get()
        if category and category != ALL_CATEGORIES:
            category_id = self._category_ids.get(category)
            if category_id is not None:
                params["category"] = category_id
        return params

    def search(self):
        params = self._item_params()
        error = self._load_items(params)
        if error is not None:
            _set_message(
                self.message_label,
                self.message_var,
                error,
                tone="danger",
            )
            return
        if params:
            _set_message(
                self.message_label,
                self.message_var,
                f"Tìm thấy {len(self.items)} món.",
            )
        else:
            _set_message(
                self.message_label,
                self.message_var,
                f"Đã tải {len(self.items)} món.",
            )

    def _on_search_enter(self, _event=None):
        self.search()
        return "break"

    def _on_filter_change(self, _event=None):
        self.search()

    def _on_category_select(self, _event=None):
        selection = self.categories_tree.selection()
        if not selection:
            return
        self.selected_category_id = selection[0]
        category = next(
            (
                entry
                for entry in self.categories
                if str(entry.get("id")) == selection[0]
            ),
            None,
        )
        if category is None:
            return
        self.category_name_var.set(str(category.get("name") or ""))
        self.category_description_var.set(str(category.get("description") or ""))
        name = str(category.get("name") or "")
        if name in self._category_ids:
            self.item_category_var.set(name)

    def _on_item_select(self, _event=None):
        selection = self.items_tree.selection()
        if not selection:
            return
        item = self._item_by_id(selection[0])
        if item is None:
            return
        self.selected_item_id = item.get("id")
        self.item_name_var.set(str(item.get("name") or ""))
        self.item_price_var.set(str(item.get("price") or ""))
        self.item_unit_var.set(str(item.get("unit") or ""))
        self.item_description_var.set(str(item.get("description") or ""))
        category_name = str(item.get("category_name") or "")
        if category_name:
            self.item_category_var.set(category_name)
        self._sync_toggle_button()

    def _sync_toggle_button(self):
        item = self._item_by_id(self.selected_item_id) if self.selected_item_id else None
        if item is not None and not bool(item.get("is_active", True)):
            self.toggle_active_button.configure(text="Bán lại", bootstyle="secondary-outline")
        else:
            self.toggle_active_button.configure(text="Ngừng bán", bootstyle="danger-outline")

    def _create_category_from_form(self):
        self.create_category(
            self.category_name_var.get(),
            self.category_description_var.get(),
        )

    def _delete_selected_category(self):
        if self.selected_category_id is None:
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một loại trong danh sách trước khi xoá.",
                tone="danger",
            )
            return
        self.delete_category(self.selected_category_id)

    def _create_item_from_form(self):
        self.create_item(
            self._category_ids.get(self.item_category_var.get()),
            self.item_name_var.get(),
            self.item_price_var.get(),
            self.item_unit_var.get(),
            self.item_description_var.get(),
        )

    def _update_selected_item(self):
        if self.selected_item_id is None:
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một món trong danh sách trước khi sửa.",
                tone="danger",
            )
            return
        data = {
            "name": self.item_name_var.get().strip(),
            "price": self.item_price_var.get().strip(),
            "unit": self.item_unit_var.get().strip(),
            "description": self.item_description_var.get().strip(),
        }
        category_id = self._category_ids.get(self.item_category_var.get())
        if category_id is not None:
            data["category"] = category_id
        self.update_item(self.selected_item_id, data)

    def _toggle_selected_active(self):
        if self.selected_item_id is None:
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một món trong danh sách trước khi đổi trạng thái.",
                tone="danger",
            )
            return
        item = self._item_by_id(self.selected_item_id)
        active = not bool((item or {}).get("is_active", True))
        self.set_item_active(self.selected_item_id, active)

    def create_category(self, name, description=""):
        name = str(name or "").strip()
        if not name:
            _set_message(
                self.message_label,
                self.message_var,
                "Tên loại không được để trống.",
                tone="danger",
            )
            return False
        try:
            self.client.post(
                "categories/",
                {"name": name, "description": str(description or "").strip()},
            )
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không thêm được loại: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không thêm được loại: {error}",
                tone="danger",
            )
            return False
        self.category_name_var.set("")
        self.category_description_var.set("")
        self._reload()
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã thêm loại {name}.",
            tone="success",
        )
        return True

    def delete_category(self, category_id):
        if category_id is None or str(category_id).strip() == "":
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một loại trong danh sách trước khi xoá.",
                tone="danger",
            )
            return False
        label = self._category_label(category_id) or f"#{category_id}"
        try:
            self.client.delete(f"categories/{category_id}/")
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không xoá được loại: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không xoá được loại: {error}",
                tone="danger",
            )
            return False
        if str(self.selected_category_id) == str(category_id):
            self.selected_category_id = None
            self.category_name_var.set("")
            self.category_description_var.set("")
        self._reload()
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã xoá loại {label}.",
            tone="success",
        )
        return True

    def create_item(self, category_id, name, price, unit="", description=""):
        name = str(name or "").strip()
        if category_id is None or str(category_id).strip() == "":
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn loại món cho món mới.",
                tone="danger",
            )
            return False
        if not name:
            _set_message(
                self.message_label,
                self.message_var,
                "Tên món không được để trống.",
                tone="danger",
            )
            return False
        value = _parse_price(price)
        if value is None or value <= 0:
            _set_message(
                self.message_label,
                self.message_var,
                "Giá phải là số lớn hơn 0.",
                tone="danger",
            )
            return False
        payload = {
            "category": _as_int(category_id),
            "name": name,
            "price": f"{value:.2f}",
            "unit": str(unit or "").strip(),
            "description": str(description or "").strip(),
        }
        try:
            self.client.post("items/", payload)
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không thêm được món: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không thêm được món: {error}",
                tone="danger",
            )
            return False
        self.item_name_var.set("")
        self.item_price_var.set("")
        self.item_unit_var.set("")
        self.item_description_var.set("")
        self._reload()
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã thêm món {name} giá {format_money(value)}.",
            tone="success",
        )
        return True

    def update_item(self, item_id, data):
        if item_id is None or str(item_id).strip() == "":
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một món trong danh sách trước khi sửa.",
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
        if "price" in payload:
            value = _parse_price(payload["price"])
            if value is None or value <= 0:
                _set_message(
                    self.message_label,
                    self.message_var,
                    "Giá phải là số lớn hơn 0.",
                    tone="danger",
                )
                return False
            payload["price"] = f"{value:.2f}"
        if "name" in payload:
            name = str(payload["name"] or "").strip()
            if not name:
                _set_message(
                    self.message_label,
                    self.message_var,
                    "Tên món không được để trống.",
                    tone="danger",
                )
                return False
            payload["name"] = name
        if "category" in payload:
            payload["category"] = _as_int(payload["category"])
        try:
            self.client.patch(f"items/{item_id}/", payload)
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không sửa được món: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không sửa được món: {error}",
                tone="danger",
            )
            return False
        self._reload()
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã cập nhật món {self._item_label(item_id)}.",
            tone="success",
        )
        return True

    def set_item_active(self, item_id, active):
        if item_id is None or str(item_id).strip() == "":
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một món trong danh sách trước khi đổi trạng thái.",
                tone="danger",
            )
            return False
        label = self._item_label(item_id)
        try:
            self.client.patch(f"items/{item_id}/", {"is_active": bool(active)})
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không đổi được trạng thái món: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không đổi được trạng thái món: {error}",
                tone="danger",
            )
            return False
        self._reload()
        if active:
            message = f"Đã mở bán lại món {label}."
        else:
            message = f"Đã ngừng bán món {label}."
        _set_message(
            self.message_label, self.message_var, message, tone="success"
        )
        return True
