import re
from datetime import date
from tkinter import filedialog

import matplotlib

matplotlib.use("TkAgg")

import ttkbootstrap as ttkb
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from api_client import ApiClient, ApiError
from invoice_pdf import format_money
from warm_theme import PALETTE

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SUMMARY_COLUMNS = ("metric", "value")
DAILY_COLUMNS = ("date", "order_count", "revenue")
TOP_COLUMNS = ("item_name", "quantity", "revenue")
CATEGORY_COLUMNS = ("category_name", "quantity", "revenue")
CHART_SIZE = (7, 2.6)
CHART_WIDTH = 480
CHART_HEIGHT = 230
EMPTY_CHART_MESSAGE = "Chưa có doanh thu trong khoảng ngày."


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


def _today():
    return date.today().isoformat()


def _valid_date(text):
    if not DATE_PATTERN.fullmatch(text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _date_params(date_from, date_to):
    params = {}
    if date_from:
        params["date_from"] = date_from
    if date_to:
        params["date_to"] = date_to
    return params


def _short_date(value):
    text = str(value or "")
    if len(text) == 10 and text[4] == "-":
        return f"{text[8:10]}/{text[5:7]}"
    return text


def _axis_money(value, _position=None):
    return f"{value:,.0f}".replace(",", ".")


def _money_value(value):
    try:
        return float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return 0.0


def _count(row, key):
    value = row.get(key)
    return "" if value is None else value


def _safe_iid(tree, value, index):
    iid = str(value) if value not in (None, "") else ""
    if not iid or iid in tree.get_children():
        return f"row-{index}"
    return iid


class ReportsView(ttkb.Frame):
    def __init__(self, parent, client: ApiClient):
        super().__init__(parent, padding=10)
        self.client = client
        self.summary = {}
        self.daily = []
        self.top_items = []
        self.by_category = []
        self.last_export_path = None
        self._heading_font = ttkb.nametofont("TkDefaultFont").copy()
        self._heading_font.configure(size=14, weight="bold")
        self._value_font = ttkb.nametofont("TkDefaultFont").copy()
        self._value_font.configure(size=12, weight="bold")
        self._build()
        self.refresh()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        toolbar = ttkb.Frame(self)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        toolbar.columnconfigure(0, weight=1)
        ttkb.Label(
            toolbar, text="Báo cáo doanh thu", font=self._heading_font
        ).grid(row=0, column=0, sticky="w")

        filters = ttkb.Frame(toolbar)
        filters.grid(row=0, column=1, sticky="e")
        self.date_from_var = ttkb.StringVar(master=self, value=_today())
        self.date_to_var = ttkb.StringVar(master=self, value=_today())
        ttkb.Label(filters, text="Từ ngày", bootstyle="secondary").grid(
            row=0, column=0, sticky="w", padx=(0, 4)
        )
        self.date_from_entry = ttkb.Entry(
            filters, textvariable=self.date_from_var, width=12
        )
        self.date_from_entry.grid(row=0, column=1, sticky="w", padx=(0, 8))
        ttkb.Label(filters, text="Đến ngày", bootstyle="secondary").grid(
            row=0, column=2, sticky="w", padx=(0, 4)
        )
        self.date_to_entry = ttkb.Entry(filters, textvariable=self.date_to_var, width=12)
        self.date_to_entry.grid(row=0, column=3, sticky="w", padx=(0, 10))
        self.load_button = ttkb.Button(
            filters,
            text="Xem báo cáo",
            bootstyle="primary",
            command=self._load_from_form,
        )
        self.load_button.grid(row=0, column=4, padx=(0, 6))
        self.export_button = ttkb.Button(
            filters,
            text="Xuất Excel",
            bootstyle="success",
            command=self._export_from_dialog,
        )
        self.export_button.grid(row=0, column=5, padx=(0, 6))
        self.refresh_button = ttkb.Button(
            filters,
            text="Tải lại",
            bootstyle="secondary-outline",
            command=self.refresh,
        )
        self.refresh_button.grid(row=0, column=6)
        for entry in (self.date_from_entry, self.date_to_entry):
            entry.bind("<Return>", self._on_filter_enter)

        stats = ttkb.Frame(self)
        stats.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self.order_count_var = ttkb.StringVar(master=self, value="0")
        self.total_revenue_var = ttkb.StringVar(master=self, value=format_money("0"))
        self.cash_var = ttkb.StringVar(master=self, value=format_money("0"))
        self.transfer_var = ttkb.StringVar(master=self, value=format_money("0"))
        self.item_quantity_var = ttkb.StringVar(master=self, value="0")
        for index, (caption, variable) in enumerate(
            (
                ("Số đơn", self.order_count_var),
                ("Tổng doanh thu", self.total_revenue_var),
                ("Tiền mặt", self.cash_var),
                ("Chuyển khoản", self.transfer_var),
                ("Tổng số lượng món", self.item_quantity_var),
            )
        ):
            stats.columnconfigure(index, weight=1, uniform="stats")
            cell = ttkb.Frame(stats)
            cell.grid(row=0, column=index, sticky="w")
            ttkb.Label(cell, text=caption, bootstyle="secondary").pack(anchor="w")
            ttkb.Label(cell, textvariable=variable, font=self._value_font).pack(
                anchor="w"
            )

        body = ttkb.Frame(self)
        body.grid(row=2, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        left = ttkb.Frame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(1, weight=1)

        chart_frame = ttkb.Labelframe(
            left, text="Biểu đồ doanh thu theo ngày", padding=6
        )
        chart_frame.grid(row=0, column=0, sticky="ew")
        chart_frame.columnconfigure(0, weight=1)
        self.chart_figure = Figure(figsize=CHART_SIZE, dpi=100)
        self.chart_axes = self.chart_figure.add_subplot(111)
        self.chart_canvas = FigureCanvasTkAgg(self.chart_figure, master=chart_frame)
        self.chart_widget = self.chart_canvas.get_tk_widget()
        self.chart_widget.configure(width=CHART_WIDTH, height=CHART_HEIGHT)
        self.chart_widget.grid(row=0, column=0, sticky="ew")
        self.chart_widget.bind("<Destroy>", self._cancel_chart_idle_draw, add="+")

        daily_frame = ttkb.Labelframe(left, text="Doanh thu theo ngày", padding=6)
        daily_frame.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        daily_frame.columnconfigure(0, weight=1)
        daily_frame.rowconfigure(0, weight=1)
        self.daily_tree = ttkb.Treeview(
            daily_frame,
            columns=DAILY_COLUMNS,
            show="headings",
            selectmode="browse",
            height=6,
        )
        for column, heading, width, anchor in (
            ("date", "Ngày", 120, "center"),
            ("order_count", "Số đơn", 80, "center"),
            ("revenue", "Doanh thu", 140, "e"),
        ):
            self.daily_tree.heading(column, text=heading)
            self.daily_tree.column(column, width=width, minwidth=40, anchor=anchor)
        self.daily_tree.grid(row=0, column=0, sticky="nsew")
        self.daily_scroll = ttkb.Scrollbar(
            daily_frame, orient="vertical", command=self.daily_tree.yview
        )
        self.daily_scroll.grid(row=0, column=1, sticky="ns")
        self.daily_tree.configure(yscrollcommand=self.daily_scroll.set)

        right = ttkb.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)
        right.rowconfigure(2, weight=1)

        summary_frame = ttkb.Labelframe(right, text="Tổng hợp", padding=6)
        summary_frame.grid(row=0, column=0, sticky="ew")
        summary_frame.columnconfigure(0, weight=1)
        self.summary_tree = ttkb.Treeview(
            summary_frame,
            columns=SUMMARY_COLUMNS,
            show="headings",
            selectmode="none",
            height=5,
        )
        for column, heading, width, anchor in (
            ("metric", "Chỉ tiêu", 200, "w"),
            ("value", "Giá trị", 200, "e"),
        ):
            self.summary_tree.heading(column, text=heading)
            self.summary_tree.column(column, width=width, minwidth=60, anchor=anchor)
        self.summary_tree.grid(row=0, column=0, sticky="nsew")

        top_frame = ttkb.Labelframe(right, text="Top món bán chạy", padding=6)
        top_frame.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        top_frame.columnconfigure(0, weight=1)
        top_frame.rowconfigure(0, weight=1)
        self.top_tree = ttkb.Treeview(
            top_frame,
            columns=TOP_COLUMNS,
            show="headings",
            selectmode="browse",
            height=4,
        )
        for column, heading, width, anchor in (
            ("item_name", "Món", 210, "w"),
            ("quantity", "Số lượng", 80, "center"),
            ("revenue", "Doanh thu", 130, "e"),
        ):
            self.top_tree.heading(column, text=heading)
            self.top_tree.column(column, width=width, minwidth=40, anchor=anchor)
        self.top_tree.grid(row=0, column=0, sticky="nsew")
        self.top_scroll = ttkb.Scrollbar(
            top_frame, orient="vertical", command=self.top_tree.yview
        )
        self.top_scroll.grid(row=0, column=1, sticky="ns")
        self.top_tree.configure(yscrollcommand=self.top_scroll.set)

        category_frame = ttkb.Labelframe(
            right, text="Doanh thu theo loại", padding=6
        )
        category_frame.grid(row=2, column=0, sticky="nsew", pady=(8, 0))
        category_frame.columnconfigure(0, weight=1)
        category_frame.rowconfigure(0, weight=1)
        self.category_tree = ttkb.Treeview(
            category_frame,
            columns=CATEGORY_COLUMNS,
            show="headings",
            selectmode="browse",
            height=4,
        )
        for column, heading, width, anchor in (
            ("category_name", "Loại", 190, "w"),
            ("quantity", "Số lượng", 80, "center"),
            ("revenue", "Doanh thu", 130, "e"),
        ):
            self.category_tree.heading(column, text=heading)
            self.category_tree.column(column, width=width, minwidth=40, anchor=anchor)
        self.category_tree.grid(row=0, column=0, sticky="nsew")
        self.category_scroll = ttkb.Scrollbar(
            category_frame, orient="vertical", command=self.category_tree.yview
        )
        self.category_scroll.grid(row=0, column=1, sticky="ns")
        self.category_tree.configure(yscrollcommand=self.category_scroll.set)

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
        return self.load_report()

    def load_report(self, date_from=None, date_to=None):
        if date_from is None:
            date_from = self.date_from_var.get()
        if date_to is None:
            date_to = self.date_to_var.get()
        date_from = str(date_from or "").strip()
        date_to = str(date_to or "").strip()
        for value in (date_from, date_to):
            if value and not _valid_date(value):
                _set_message(
                    self.message_label,
                    self.message_var,
                    "Ngày phải có dạng YYYY-MM-DD.",
                    tone="danger",
                )
                return False
        if date_from and date_to and date_from > date_to:
            _set_message(
                self.message_label,
                self.message_var,
                "Từ ngày phải nhỏ hơn hoặc bằng Đến ngày.",
                tone="danger",
            )
            return False
        self.date_from_var.set(date_from)
        self.date_to_var.set(date_to)
        params = _date_params(date_from, date_to) or None
        try:
            summary = self.client.get("reports/summary/", params)
            daily = self.client.get("reports/revenue-by-day/", params)
            top_items = self.client.get("reports/top-items/", params)
            by_category = self.client.get("reports/by-category/", params)
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không tải được báo cáo: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không tải được báo cáo: {error}",
                tone="danger",
            )
            return False
        self.summary = summary if isinstance(summary, dict) else {}
        self.daily = [row for row in _as_list(daily) if isinstance(row, dict)]
        self.top_items = [row for row in _as_list(top_items) if isinstance(row, dict)]
        self.by_category = [
            row for row in _as_list(by_category) if isinstance(row, dict)
        ]
        self._render()
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã tải báo cáo: {self.order_count_var.get()} đơn, "
            f"doanh thu {self.total_revenue_var.get()}.",
            tone="success",
        )
        return True

    def _cancel_chart_idle_draw(self, _event=None):
        idle_id = getattr(self.chart_canvas, "_idle_draw_id", None)
        if idle_id:
            try:
                self.chart_widget.after_cancel(idle_id)
            except Exception:
                pass
            self.chart_canvas._idle_draw_id = None

    def _validate_dates(self, date_from, date_to):
        for value in (date_from, date_to):
            if value and not _valid_date(value):
                _set_message(
                    self.message_label,
                    self.message_var,
                    "Ngày phải có dạng YYYY-MM-DD.",
                    tone="danger",
                )
                return False
        if date_from and date_to and date_from > date_to:
            _set_message(
                self.message_label,
                self.message_var,
                "Từ ngày phải nhỏ hơn hoặc bằng Đến ngày.",
                tone="danger",
            )
            return False
        return True

    def export_excel(self, path):
        if not path:
            _set_message(
                self.message_label,
                self.message_var,
                "Chưa chọn nơi lưu tệp Excel.",
                tone="danger",
            )
            return False
        date_from = self.date_from_var.get().strip()
        date_to = self.date_to_var.get().strip()
        if not self._validate_dates(date_from, date_to):
            return False
        params = _date_params(date_from, date_to) or None
        try:
            content = self.client.download("reports/export/", params)
        except ApiError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không xuất được Excel: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không xuất được Excel: {error}",
                tone="danger",
            )
            return False
        if not isinstance(content, (bytes, bytearray)):
            _set_message(
                self.message_label,
                self.message_var,
                "Không xuất được Excel: máy chủ không trả về tệp.",
                tone="danger",
            )
            return False
        try:
            with open(path, "wb") as handle:
                handle.write(bytes(content))
        except OSError as error:
            _set_message(
                self.message_label,
                self.message_var,
                f"Không ghi được tệp Excel: {error}",
                tone="danger",
            )
            return False
        self.last_export_path = path
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã xuất Excel: {path}",
            tone="success",
        )
        return True

    def _load_from_form(self):
        self.load_report()

    def _on_filter_enter(self, _event=None):
        self.load_report()
        return "break"

    def _export_filename(self):
        summary = self.summary if isinstance(self.summary, dict) else {}
        if not summary:
            return "cafetlu-report.xlsx"
        start = summary.get("date_from") or "all"
        end = summary.get("date_to") or "all"
        return f"cafetlu-report-{start}-{end}.xlsx"

    def _export_from_dialog(self):
        date_from = self.date_from_var.get().strip()
        date_to = self.date_to_var.get().strip()
        if not self._validate_dates(date_from, date_to):
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Xuất báo cáo Excel",
            defaultextension=".xlsx",
            initialfile=self._export_filename(),
            filetypes=[("Tệp Excel", "*.xlsx"), ("Tất cả tệp", "*.*")],
        )
        if not path:
            return
        self.export_excel(path)

    def _render(self):
        self._render_summary()
        self._render_daily()
        self._render_top()
        self._render_category()
        self._render_chart()

    def _render_summary(self):
        summary = self.summary if isinstance(self.summary, dict) else {}
        payments = summary.get("by_payment_method")
        if not isinstance(payments, dict):
            payments = {}
        order_count = summary.get("order_count")
        item_quantity = summary.get("item_quantity")
        self.order_count_var.set("0" if order_count is None else str(order_count))
        self.item_quantity_var.set("0" if item_quantity is None else str(item_quantity))
        self.total_revenue_var.set(format_money(summary.get("total_revenue") or "0"))
        self.cash_var.set(format_money(payments.get("CASH") or "0"))
        self.transfer_var.set(format_money(payments.get("BANK_TRANSFER") or "0"))
        self.summary_tree.delete(*self.summary_tree.get_children())
        for key, label, value in (
            ("order_count", "Số đơn", self.order_count_var.get()),
            ("total_revenue", "Tổng doanh thu", self.total_revenue_var.get()),
            ("cash", "Tiền mặt", self.cash_var.get()),
            ("bank_transfer", "Chuyển khoản", self.transfer_var.get()),
            ("item_quantity", "Tổng số lượng món", self.item_quantity_var.get()),
        ):
            self.summary_tree.insert("", "end", iid=key, values=(label, value))

    def _render_daily(self):
        self.daily_tree.delete(*self.daily_tree.get_children())
        for index, row in enumerate(self.daily):
            day = str(row.get("date") or "")
            self.daily_tree.insert(
                "",
                "end",
                iid=_safe_iid(self.daily_tree, day, index),
                values=(
                    day,
                    _count(row, "order_count"),
                    format_money(row.get("revenue") or "0"),
                ),
            )

    def _render_top(self):
        self.top_tree.delete(*self.top_tree.get_children())
        for index, row in enumerate(self.top_items):
            self.top_tree.insert(
                "",
                "end",
                iid=_safe_iid(self.top_tree, row.get("menu_item"), index),
                values=(
                    row.get("item_name", ""),
                    _count(row, "quantity"),
                    format_money(row.get("revenue") or "0"),
                ),
            )

    def _render_category(self):
        self.category_tree.delete(*self.category_tree.get_children())
        for index, row in enumerate(self.by_category):
            self.category_tree.insert(
                "",
                "end",
                iid=_safe_iid(self.category_tree, row.get("category"), index),
                values=(
                    row.get("category_name", ""),
                    _count(row, "quantity"),
                    format_money(row.get("revenue") or "0"),
                ),
            )

    def _render_chart(self):
        axes = self.chart_axes
        axes.clear()
        values = [_money_value(row.get("revenue")) for row in self.daily]
        axes.set_title("Doanh thu theo ngày (đồng)", fontsize=10)
        axes.set_xlabel("Ngày", fontsize=9)
        axes.set_ylabel("Doanh thu", fontsize=9)
        axes.tick_params(axis="y", labelsize=8)
        axes.yaxis.set_major_formatter(FuncFormatter(_axis_money))
        axes.spines["top"].set_visible(False)
        axes.spines["right"].set_visible(False)
        if values:
            positions = list(range(len(values)))
            dates = [str(row.get("date") or "") for row in self.daily]
            try:
                bar_color = self.winfo_toplevel().style.colors.secondary
            except AttributeError:
                bar_color = PALETTE["secondary"]
            axes.bar(positions, values, color=bar_color)
            axes.set_xticks(positions)
            axes.set_xticklabels(
                [_short_date(value) for value in dates],
                fontsize=8,
                rotation=45 if len(values) > 8 else 0,
            )
            axes.margins(x=0.02)
        else:
            axes.text(
                0.5,
                0.5,
                EMPTY_CHART_MESSAGE,
                ha="center",
                va="center",
                transform=axes.transAxes,
                fontsize=9,
            )
        self.chart_figure.tight_layout()
        self.chart_canvas.draw_idle()