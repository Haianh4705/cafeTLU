import re
import uuid
from decimal import Decimal, InvalidOperation
from tkinter import filedialog

import ttkbootstrap as ttkb

from api_client import ApiClient, ApiError
from cart import Cart
from invoice_pdf import format_money, format_paid_at, payment_label, render_invoice_pdf

MAX_QUANTITY = 999
PAYMENT_OPTIONS = (("Tiền mặt", "CASH"), ("Chuyển khoản", "BANK_TRANSFER"))
PAYMENT_CODES = dict(PAYMENT_OPTIONS)

_GROUPED_MONEY = re.compile(r"\d{1,3}(?:([.,])\d{3})+")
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


def _parse_received_amount(raw):
    text = str(raw or "").strip().replace(" ", "")
    if not text:
        raise ValueError("empty")
    if _VIETNAMESE_MONEY.fullmatch(text):
        return Decimal(text.replace(".", "").replace(",", "."))
    if _GROUPED_MONEY.fullmatch(text):
        return Decimal(re.sub(r"[.,]", "", text))
    if _PLAIN_MONEY.fullmatch(text):
        return Decimal(text)
    if _DECIMAL_MONEY.fullmatch(text):
        return Decimal(text.replace(",", "."))
    raise ValueError("invalid")


def _set_message(label, variable, text, tone="secondary"):
    label.configure(bootstyle=tone)
    variable.set(text)


class SalesView(ttkb.Frame):
    def __init__(self, parent, client: ApiClient, on_paid=None):
        super().__init__(parent, padding=10)
        self.client = client
        self._on_paid = on_paid
        self.cart = Cart()
        self._items = []
        self._items_by_key = {}
        self._checkout_in_flight = False
        self._pending_request_id = None
        self.last_order = None
        self.last_invoice = None
        self._heading_font = ttkb.nametofont("TkDefaultFont").copy()
        self._heading_font.configure(size=14, weight="bold")
        self._build()
        self.load_items()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(0, weight=1)

        left = ttkb.Labelframe(self, text="Thực đơn", padding=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(1, weight=1)

        self.search_var = ttkb.StringVar(master=self)
        search_row = ttkb.Frame(left)
        search_row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        search_row.columnconfigure(1, weight=1)
        ttkb.Label(search_row, text="Tìm món", bootstyle="secondary").grid(
            row=0, column=0, sticky="w", padx=(0, 6)
        )
        self.search_entry = ttkb.Entry(search_row, textvariable=self.search_var)
        self.search_entry.grid(row=0, column=1, sticky="ew")
        self.search_var.trace_add("write", self._on_search_change)

        self.items_tree = ttkb.Treeview(
            left,
            columns=("name", "price"),
            show="headings",
            selectmode="browse",
            height=14,
        )
        self.items_tree.heading("name", text="Món")
        self.items_tree.heading("price", text="Giá")
        self.items_tree.column("name", width=200, minwidth=120, anchor="w")
        self.items_tree.column("price", width=90, minwidth=70, anchor="e")
        self.items_tree.grid(row=1, column=0, sticky="nsew")
        self.items_scroll = ttkb.Scrollbar(
            left, orient="vertical", command=self.items_tree.yview
        )
        self.items_scroll.grid(row=1, column=1, sticky="ns")
        self.items_tree.configure(yscrollcommand=self.items_scroll.set)
        self.items_tree.bind("<Double-1>", self._on_item_double_click)

        self.add_button = ttkb.Button(
            left,
            text="Thêm vào giỏ",
            bootstyle="success",
            command=self._add_selected_item,
        )
        self.add_button.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        right = ttkb.Frame(self)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)

        cart_box = ttkb.Labelframe(right, text="Giỏ món", padding=10)
        cart_box.grid(row=0, column=0, sticky="nsew")
        cart_box.columnconfigure(0, weight=1)
        cart_box.rowconfigure(0, weight=1)

        self.cart_tree = ttkb.Treeview(
            cart_box,
            columns=("name", "unit_price", "quantity", "note", "line_total"),
            show="headings",
            selectmode="browse",
            height=9,
        )
        for column, heading, width, anchor in (
            ("name", "Món", 180, "w"),
            ("unit_price", "Đơn giá", 90, "e"),
            ("quantity", "SL", 45, "center"),
            ("note", "Ghi chú", 130, "w"),
            ("line_total", "Thành tiền", 100, "e"),
        ):
            self.cart_tree.heading(column, text=heading)
            self.cart_tree.column(column, width=width, minwidth=40, anchor=anchor)
        self.cart_tree.grid(row=0, column=0, sticky="nsew")
        self.cart_scroll = ttkb.Scrollbar(
            cart_box, orient="vertical", command=self.cart_tree.yview
        )
        self.cart_scroll.grid(row=0, column=1, sticky="ns")
        self.cart_tree.configure(yscrollcommand=self.cart_scroll.set)
        self.cart_tree.bind("<<TreeviewSelect>>", self._on_cart_select)

        cart_actions = ttkb.Frame(cart_box)
        cart_actions.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.decrease_five_button = ttkb.Button(
            cart_actions,
            text="-5",
            bootstyle="secondary",
            width=3,
            command=lambda: self._change_selected_quantity(-5),
        )
        self.decrease_five_button.pack(side="left", padx=(0, 4))
        self.decrease_one_button = ttkb.Button(
            cart_actions,
            text="-1",
            bootstyle="secondary",
            width=3,
            command=lambda: self._change_selected_quantity(-1),
        )
        self.decrease_one_button.pack(side="left", padx=(0, 4))
        self.increase_one_button = ttkb.Button(
            cart_actions,
            text="+1",
            bootstyle="secondary",
            width=3,
            command=lambda: self._change_selected_quantity(1),
        )
        self.increase_one_button.pack(side="left", padx=(0, 4))
        self.increase_five_button = ttkb.Button(
            cart_actions,
            text="+5",
            bootstyle="secondary",
            width=3,
            command=lambda: self._change_selected_quantity(5),
        )
        self.increase_five_button.pack(side="left", padx=(0, 6))
        ttkb.Button(
            cart_actions,
            text="Xóa dòng",
            bootstyle="danger-outline",
            command=self._remove_selected,
        ).pack(side="left", padx=(0, 6))
        ttkb.Button(
            cart_actions,
            text="Xóa giỏ",
            bootstyle="danger",
            command=self._clear_cart,
        ).pack(side="right")

        self.note_var = ttkb.StringVar(master=self)
        note_row = ttkb.Frame(cart_box)
        note_row.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        note_row.columnconfigure(1, weight=1)
        ttkb.Label(note_row, text="Ghi chú", bootstyle="secondary").grid(
            row=0, column=0, sticky="w", padx=(0, 6)
        )
        self.note_entry = ttkb.Entry(note_row, textvariable=self.note_var)
        self.note_entry.grid(row=0, column=1, sticky="ew")
        self.note_entry.bind("<Return>", self._on_note_enter)
        ttkb.Button(
            note_row,
            text="Áp dụng",
            bootstyle="secondary-outline",
            command=self._apply_note_selected,
        ).grid(row=0, column=2, sticky="e", padx=(6, 0))

        pay_box = ttkb.Labelframe(right, text="Thanh toán", padding=10)
        pay_box.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        pay_box.columnconfigure(1, weight=1)

        ttkb.Label(pay_box, text="Phương thức", bootstyle="secondary").grid(
            row=0, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.payment_var = ttkb.StringVar(master=self, value=PAYMENT_OPTIONS[0][0])
        self.payment_box = ttkb.Combobox(
            pay_box,
            textvariable=self.payment_var,
            values=[label for label, _ in PAYMENT_OPTIONS],
            state="readonly",
            width=16,
        )
        self.payment_box.grid(row=0, column=1, sticky="w", pady=2)
        self.payment_box.bind("<<ComboboxSelected>>", self._on_payment_method_change)

        ttkb.Label(pay_box, text="Tiền khách đưa", bootstyle="secondary").grid(
            row=1, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.received_var = ttkb.StringVar(master=self)
        self.received_entry = ttkb.Entry(pay_box, textvariable=self.received_var)
        self.received_entry.grid(row=1, column=1, sticky="ew", pady=2)

        ttkb.Label(pay_box, text="Mã tham chiếu", bootstyle="secondary").grid(
            row=2, column=0, sticky="w", padx=(0, 6), pady=2
        )
        self.reference_var = ttkb.StringVar(master=self)
        self.reference_entry = ttkb.Entry(pay_box, textvariable=self.reference_var)
        self.reference_entry.grid(row=2, column=1, sticky="ew", pady=2)

        self.total_var = ttkb.StringVar(master=self, value="Tổng tiền: 0đ")
        self.total_label = ttkb.Label(
            pay_box, textvariable=self.total_var, font=self._heading_font
        )
        self.total_label.grid(row=3, column=0, columnspan=2, sticky="e", pady=(8, 4))

        self.pay_button = ttkb.Button(
            pay_box, text="Thanh toán", bootstyle="success", command=self.checkout
        )
        self.pay_button.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 6))

        self.message_var = ttkb.StringVar(master=self)
        self.message_label = ttkb.Label(
            pay_box,
            textvariable=self.message_var,
            bootstyle="secondary",
            wraplength=460,
            justify="left",
        )
        self.message_label.grid(row=5, column=0, columnspan=2, sticky="w")

        self._update_payment_fields()
        self._refresh_cart()

    def _on_search_change(self, *_args):
        self._render_items()

    def _filtered_items(self):
        query = self.search_var.get().strip().casefold()
        if not query:
            return self._items
        return [
            item
            for item in self._items
            if query in str(item.get("name") or "").casefold()
        ]

    def _render_items(self):
        self.items_tree.delete(*self.items_tree.get_children())
        for item in self._filtered_items():
            self.items_tree.insert(
                "",
                "end",
                iid=str(item.get("id")),
                values=(
                    item.get("name", ""),
                    format_money(item.get("price", "0")),
                ),
            )

    def _apply_items(self, data):
        items = [item for item in _as_list(data) if isinstance(item, dict)]
        active = [item for item in items if item.get("is_active", True)]
        self._items = active
        self._items_by_key = {str(item.get("id")): item for item in active}

    def load_items(self, quiet=False):
        try:
            data = self.client.get("items/")
        except ApiError as error:
            self._items = []
            self._items_by_key = {}
            self._render_items()
            if not quiet:
                _set_message(
                    self.message_label,
                    self.message_var,
                    f"Không tải được thực đơn: {error.message}",
                    tone="danger",
                )
            return
        self._apply_items(data)
        self._render_items()

    def _on_item_double_click(self, event):
        row = self.items_tree.identify_row(event.y)
        if row:
            self.add_item(row)

    def _add_selected_item(self):
        selection = self.items_tree.selection()
        if not selection:
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một món trong danh sách trước khi thêm.",
                tone="danger",
            )
            return
        self.add_item(selection[0])

    def add_item(self, key):
        item = self._items_by_key.get(str(key))
        if item is None:
            return
        note = self.note_var.get().strip()
        for line in self.cart.lines():
            if line["menu_item"] == item.get("id") and line["note"] == note:
                if line["quantity"] + 1 > MAX_QUANTITY:
                    _set_message(
                        self.message_label,
                        self.message_var,
                        f"Mỗi dòng tối đa {MAX_QUANTITY} món.",
                        tone="danger",
                    )
                    return
                break
        self.cart.add(item, 1, note)
        self.note_var.set("")
        self._refresh_cart()
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã thêm {item.get('name', 'món')} vào giỏ.",
            tone="success",
        )

    def _refresh_cart(self, select_index=None):
        self.cart_tree.delete(*self.cart_tree.get_children())
        lines = self.cart.lines()
        for index, line in enumerate(lines):
            self.cart_tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    line["name"],
                    format_money(line["unit_price"]),
                    line["quantity"],
                    line["note"],
                    format_money(line["line_total"]),
                ),
            )
        if select_index is not None and 0 <= select_index < len(lines):
            self.cart_tree.selection_set(str(select_index))
        self.total_var.set(f"Tổng tiền: {format_money(self.cart.total())}")

    def _selected_line_index(self):
        selection = self.cart_tree.selection()
        if not selection:
            return None
        try:
            index = int(selection[0])
        except (TypeError, ValueError):
            return None
        if 0 <= index < len(self.cart.lines()):
            return index
        return None

    def _selected_line(self):
        index = self._selected_line_index()
        if index is None:
            return None, None
        return index, self.cart.lines()[index]

    def _on_cart_select(self, _event=None):
        _index, line = self._selected_line()
        self.note_var.set(line["note"] if line is not None else "")

    def _on_note_enter(self, _event=None):
        self._apply_note_selected()
        return "break"

    def _change_selected_quantity(self, delta):
        index, line = self._selected_line()
        if line is None:
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một dòng trong giỏ để thay đổi số lượng.",
                tone="danger",
            )
            return
        quantity = line["quantity"] + delta
        if quantity < 1:
            self.cart.remove(line["menu_item"], note=line["note"])
            self.note_var.set("")
            self._refresh_cart()
            _set_message(
                self.message_label,
                self.message_var,
                f"Đã xóa {line['name']} khỏi giỏ.",
                tone="success",
            )
            return
        if quantity > MAX_QUANTITY:
            _set_message(
                self.message_label,
                self.message_var,
                f"Mỗi dòng tối đa {MAX_QUANTITY} món.",
                tone="danger",
            )
            return
        self.cart.set_quantity(line["menu_item"], quantity, note=line["note"])
        self._refresh_cart(select_index=index)
        _set_message(self.message_label, self.message_var, "")

    def _remove_selected(self):
        _index, line = self._selected_line()
        if line is None:
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một dòng trong giỏ để xóa.",
                tone="danger",
            )
            return
        self.cart.remove(line["menu_item"], note=line["note"])
        self.note_var.set("")
        self._refresh_cart()
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã xóa {line['name']} khỏi giỏ.",
            tone="success",
        )

    def _clear_cart(self):
        if self.cart.is_empty():
            _set_message(
                self.message_label, self.message_var, "Giỏ đang trống."
            )
            return
        self.cart.clear()
        self.note_var.set("")
        self._refresh_cart()
        _set_message(
            self.message_label, self.message_var, "Đã xóa toàn bộ giỏ."
        )

    def _apply_note_selected(self):
        _index, line = self._selected_line()
        if line is None:
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một dòng trong giỏ để cập nhật ghi chú.",
                tone="danger",
            )
            return
        new_note = self.note_var.get().strip()
        if new_note == line["note"]:
            _set_message(
                self.message_label, self.message_var, "Ghi chú không thay đổi."
            )
            return
        self.cart.remove(line["menu_item"], note=line["note"])
        self.cart.add(
            {
                "id": line["menu_item"],
                "name": line["name"],
                "price": str(line["unit_price"]),
            },
            line["quantity"],
            new_note,
        )
        target = None
        for index, current in enumerate(self.cart.lines()):
            if current["menu_item"] == line["menu_item"] and current["note"] == new_note:
                target = index
                break
        self._refresh_cart(select_index=target)
        self.note_var.set(new_note)
        _set_message(
            self.message_label,
            self.message_var,
            "Đã cập nhật ghi chú.",
            tone="success",
        )

    def _payment_method(self):
        return PAYMENT_CODES.get(self.payment_var.get(), "CASH")

    def _on_payment_method_change(self, _event=None):
        self._update_payment_fields()
        _set_message(self.message_label, self.message_var, "")

    def _update_payment_fields(self):
        state = "normal" if self._payment_method() == "CASH" else "disabled"
        self.received_entry.configure(state=state)

    def checkout(self):
        if self._checkout_in_flight:
            return
        if self.cart.is_empty():
            _set_message(
                self.message_label,
                self.message_var,
                "Giỏ chưa có món. Hãy chọn món trước khi thanh toán.",
                tone="danger",
            )
            return
        method = self._payment_method()
        payload = self.cart.to_payload()
        payload["payment_method"] = method
        if method == "CASH":
            try:
                received = _parse_received_amount(self.received_var.get())
            except (ValueError, InvalidOperation):
                _set_message(
                    self.message_label,
                    self.message_var,
                    "Tiền khách đưa không hợp lệ. Hãy nhập số tiền, ví dụ 200000.",
                    tone="danger",
                )
                return
            if received < self.cart.total():
                _set_message(
                    self.message_label,
                    self.message_var,
                    "Tiền khách đưa không đủ để thanh toán.",
                    tone="danger",
                )
                return
            payload["received_amount"] = f"{received:.2f}"
        else:
            payload["payment_reference"] = self.reference_var.get().strip()
        if self._pending_request_id is None:
            self._pending_request_id = uuid.uuid4().hex
        payload["request_id"] = self._pending_request_id
        self._checkout_in_flight = True
        self.pay_button.configure(state="disabled")
        _set_message(
            self.message_label, self.message_var, "Đang gửi yêu cầu thanh toán..."
        )
        try:
            order = self.client.post("orders/", payload)
        except ApiError as error:
            self._checkout_in_flight = False
            self.pay_button.configure(state="normal")
            _set_message(
                self.message_label,
                self.message_var,
                error.message or str(error),
                tone="danger",
            )
            return
        except Exception as error:
            self._checkout_in_flight = False
            self.pay_button.configure(state="normal")
            _set_message(
                self.message_label,
                self.message_var,
                f"Không gửi được yêu cầu thanh toán: {error}",
                tone="danger",
            )
            return
        self._complete_payment(order)

    def _complete_payment(self, order):
        self._checkout_in_flight = False
        self._pending_request_id = None
        self.cart.clear()
        self.note_var.set("")
        self.received_var.set("")
        self.reference_var.set("")
        self.payment_var.set(PAYMENT_OPTIONS[0][0])
        self._update_payment_fields()
        self._refresh_cart()
        self.last_order = order
        self.last_invoice = order
        self.pay_button.configure(state="normal")
        if not isinstance(order, dict):
            order = {}
        invoice_number = order.get("invoice_number", "")
        if order.get("payment_method") == "CASH":
            message = (
                f"Thanh toán thành công. Hoá đơn {invoice_number}. "
                f"Tiền thừa: {format_money(order.get('change_amount'))}."
            )
        else:
            message = f"Thanh toán thành công. Hoá đơn {invoice_number}."
        _set_message(
            self.message_label, self.message_var, message, tone="success"
        )
        self.load_items(quiet=True)
        if self._on_paid is not None:
            try:
                self._on_paid(order)
            except Exception as error:
                _set_message(
                    self.message_label,
                    self.message_var,
                    f"{message} Lỗi cập nhật giao diện: {error}",
                    tone="danger",
                )


class HistoryView(ttkb.Frame):
    def __init__(self, parent, client: ApiClient):
        super().__init__(parent, padding=10)
        self.client = client
        self._orders = []
        self._detail = None
        self.last_pdf_path = None
        self._heading_font = ttkb.nametofont("TkDefaultFont").copy()
        self._heading_font.configure(size=14, weight="bold")
        self._build()
        self.refresh()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=3)
        self.rowconfigure(3, weight=2)

        toolbar = ttkb.Frame(self)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        toolbar.columnconfigure(0, weight=1)
        ttkb.Label(toolbar, text="Lịch sử đơn", font=self._heading_font).grid(
            row=0, column=0, sticky="w"
        )
        self.refresh_button = ttkb.Button(
            toolbar,
            text="Tải lại",
            bootstyle="secondary-outline",
            command=self.refresh,
        )
        self.refresh_button.grid(row=0, column=1, sticky="e")

        orders_frame = ttkb.Frame(self)
        orders_frame.grid(row=1, column=0, sticky="nsew")
        orders_frame.columnconfigure(0, weight=1)
        orders_frame.rowconfigure(0, weight=1)
        self.orders_tree = ttkb.Treeview(
            orders_frame,
            columns=(
                "invoice_number",
                "paid_at",
                "username",
                "payment_method",
                "total_amount",
                "items_summary",
            ),
            show="headings",
            selectmode="browse",
            height=8,
        )
        for column, heading, width, anchor in (
            ("invoice_number", "Số hoá đơn", 150, "w"),
            ("paid_at", "Thời gian", 125, "center"),
            ("username", "Thu ngân", 90, "w"),
            ("payment_method", "Phương thức", 95, "center"),
            ("total_amount", "Tổng tiền", 95, "e"),
            ("items_summary", "Các món", 320, "w"),
        ):
            self.orders_tree.heading(column, text=heading)
            self.orders_tree.column(column, width=width, minwidth=60, anchor=anchor)
        self.orders_tree.grid(row=0, column=0, sticky="nsew")
        self.orders_scroll = ttkb.Scrollbar(
            orders_frame, orient="vertical", command=self.orders_tree.yview
        )
        self.orders_scroll.grid(row=0, column=1, sticky="ns")
        self.orders_tree.configure(yscrollcommand=self.orders_scroll.set)
        self.orders_tree.bind("<<TreeviewSelect>>", self._on_order_select)

        self.detail_var = ttkb.StringVar(
            master=self, value="Chọn một đơn để xem chi tiết."
        )
        self.detail_label = ttkb.Label(
            self,
            textvariable=self.detail_var,
            wraplength=900,
            justify="left",
            bootstyle="secondary",
        )
        self.detail_label.grid(row=2, column=0, sticky="w", pady=(10, 4))

        detail_frame = ttkb.Frame(self)
        detail_frame.grid(row=3, column=0, sticky="nsew")
        detail_frame.columnconfigure(0, weight=1)
        detail_frame.rowconfigure(0, weight=1)
        self.detail_tree = ttkb.Treeview(
            detail_frame,
            columns=("item_name", "quantity", "unit_price", "note", "line_total"),
            show="headings",
            selectmode="browse",
            height=6,
        )
        for column, heading, width, anchor in (
            ("item_name", "Món", 220, "w"),
            ("quantity", "SL", 50, "center"),
            ("unit_price", "Đơn giá", 100, "e"),
            ("note", "Ghi chú", 220, "w"),
            ("line_total", "Thành tiền", 110, "e"),
        ):
            self.detail_tree.heading(column, text=heading)
            self.detail_tree.column(column, width=width, minwidth=40, anchor=anchor)
        self.detail_tree.grid(row=0, column=0, sticky="nsew")
        self.detail_scroll = ttkb.Scrollbar(
            detail_frame, orient="vertical", command=self.detail_tree.yview
        )
        self.detail_scroll.grid(row=0, column=1, sticky="ns")
        self.detail_tree.configure(yscrollcommand=self.detail_scroll.set)

        action_frame = ttkb.Frame(self)
        action_frame.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        action_frame.columnconfigure(1, weight=1)
        self.pdf_button = ttkb.Button(
            action_frame,
            text="Xuất PDF",
            bootstyle="success",
            command=self._export_invoice_pdf,
            state="disabled",
        )
        self.pdf_button.grid(row=0, column=0, sticky="w")
        self.message_var = ttkb.StringVar(master=self)
        self.message_label = ttkb.Label(
            action_frame,
            textvariable=self.message_var,
            bootstyle="secondary",
            wraplength=700,
            justify="left",
        )
        self.message_label.grid(row=0, column=1, sticky="w", padx=(10, 0))

    def refresh(self):
        try:
            data = self.client.get("orders/")
        except ApiError as error:
            self._orders = []
            self._render_orders()
            self._show_detail(None)
            _set_message(
                self.message_label,
                self.message_var,
                error.message or str(error),
                tone="danger",
            )
            return
        self._orders = [
            order for order in _as_list(data) if isinstance(order, dict)
        ]
        self._render_orders()
        self._show_detail(None)
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã tải {len(self._orders)} đơn.",
        )

    def _render_orders(self):
        self.orders_tree.delete(*self.orders_tree.get_children())
        for index, order in enumerate(self._orders):
            items = order.get("items")
            parts = []
            if isinstance(items, list):
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    parts.append(
                        f"{item.get('item_name', '')} x{item.get('quantity', '')}"
                    )
            self.orders_tree.insert(
                "",
                "end",
                iid=str(order.get("id", f"row-{index}")),
                values=(
                    order.get("invoice_number", ""),
                    format_paid_at(order.get("paid_at")),
                    order.get("username", ""),
                    payment_label(order.get("payment_method")),
                    format_money(order.get("total_amount", "0")),
                    ", ".join(parts),
                ),
            )

    def _on_order_select(self, _event=None):
        selection = self.orders_tree.selection()
        if not selection:
            return
        self._load_detail(selection[0])

    def _load_detail(self, order_id):
        self._detail = None
        self._show_detail(None)
        try:
            detail = self.client.get(f"orders/{order_id}/")
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                error.message or str(error),
                tone="danger",
            )
            return
        if not isinstance(detail, dict):
            detail = next(
                (
                    order
                    for order in self._orders
                    if str(order.get("id")) == str(order_id)
                ),
                None,
            )
        self._detail = detail
        self._show_detail(detail)
        if isinstance(detail, dict):
            _set_message(
                self.message_label,
                self.message_var,
                f"Đã tải chi tiết đơn {detail.get('invoice_number', '')}.",
            )

    def _show_detail(self, detail):
        self.detail_tree.delete(*self.detail_tree.get_children())
        if not isinstance(detail, dict):
            self.detail_var.set("Chọn một đơn để xem chi tiết.")
            self.pdf_button.configure(state="disabled")
            return
        parts = [
            f"Hoá đơn {detail.get('invoice_number', '')}",
            format_paid_at(detail.get("paid_at")),
            f"Thu ngân: {detail.get('username', '')}",
            payment_label(detail.get("payment_method")),
            f"Tổng: {format_money(detail.get('total_amount'))}",
        ]
        if (
            detail.get("payment_method") == "CASH"
            and detail.get("received_amount") is not None
        ):
            parts.append(f"Khách đưa: {format_money(detail.get('received_amount'))}")
            parts.append(f"Tiền thừa: {format_money(detail.get('change_amount'))}")
        reference = str(detail.get("payment_reference") or "").strip()
        if reference:
            parts.append(f"Mã tham chiếu: {reference}")
        self.detail_var.set("  •  ".join(part for part in parts if part))
        for item in detail.get("items") or []:
            if not isinstance(item, dict):
                continue
            self.detail_tree.insert(
                "",
                "end",
                values=(
                    item.get("item_name", ""),
                    item.get("quantity", ""),
                    format_money(item.get("unit_price", "0")),
                    item.get("note", ""),
                    format_money(item.get("line_total", "0")),
                ),
            )
        self.pdf_button.configure(state="normal")

    def _export_invoice_pdf(self):
        if not isinstance(self._detail, dict):
            _set_message(
                self.message_label,
                self.message_var,
                "Chọn một đơn trước khi xuất PDF.",
                tone="danger",
            )
            return
        invoice_number = str(self._detail.get("invoice_number") or "hoa-don")
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Lưu hoá đơn PDF",
            defaultextension=".pdf",
            initialfile=f"{invoice_number}.pdf",
            filetypes=[("Tệp PDF", "*.pdf"), ("Tất cả tệp", "*.*")],
        )
        if not path:
            return
        try:
            saved = render_invoice_pdf(self._detail, path)
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                error.message or str(error),
                tone="danger",
            )
            return
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không xuất được hoá đơn: {error}",
                tone="danger",
            )
            return
        self.last_pdf_path = saved
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã xuất hoá đơn {invoice_number} tới {saved}.",
            tone="success",
        )