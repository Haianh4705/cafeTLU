import ttkbootstrap as ttkb

from api_client import ApiClient, ApiError
from invoice_pdf import format_paid_at

AUDIT_COLUMNS = (
    "id",
    "created_at",
    "actor_username",
    "action",
    "object_type",
    "object_id",
    "description",
)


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


class AuditView(ttkb.Frame):
    def __init__(self, parent, client: ApiClient):
        super().__init__(parent, padding=10)
        self.client = client
        self.logs = []
        self._heading_font = ttkb.nametofont("TkDefaultFont").copy()
        self._heading_font.configure(size=14, weight="bold")
        self._build()
        self.refresh()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        toolbar = ttkb.Frame(self)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        toolbar.columnconfigure(0, weight=1)
        ttkb.Label(toolbar, text="Nhật ký thao tác", font=self._heading_font).grid(
            row=0, column=0, sticky="w"
        )
        self.refresh_button = ttkb.Button(
            toolbar,
            text="Tải lại",
            bootstyle="secondary-outline",
            command=self.refresh,
        )
        self.refresh_button.grid(row=0, column=1, sticky="e")

        logs_frame = ttkb.Frame(self)
        logs_frame.grid(row=1, column=0, sticky="nsew")
        logs_frame.columnconfigure(0, weight=1)
        logs_frame.rowconfigure(0, weight=1)
        self.tree = ttkb.Treeview(
            logs_frame,
            columns=AUDIT_COLUMNS,
            show="headings",
            selectmode="browse",
            height=16,
        )
        for column, heading, width, anchor in (
            ("id", "ID", 45, "center"),
            ("created_at", "Thời gian", 125, "center"),
            ("actor_username", "Người thực hiện", 120, "w"),
            ("action", "Hành động", 120, "w"),
            ("object_type", "Đối tượng", 100, "w"),
            ("object_id", "ID đối tượng", 90, "center"),
            ("description", "Mô tả", 300, "w"),
        ):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, minwidth=40, anchor=anchor)
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.scroll = ttkb.Scrollbar(
            logs_frame, orient="vertical", command=self.tree.yview
        )
        self.scroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=self.scroll.set)

        self.message_var = ttkb.StringVar(master=self)
        self.message_label = ttkb.Label(
            self,
            textvariable=self.message_var,
            bootstyle="secondary",
            wraplength=900,
            justify="left",
        )
        self.message_label.grid(row=2, column=0, sticky="w", pady=(8, 0))

    def refresh(self):
        try:
            data = self.client.get("audit-logs/")
        except ApiError as error:
            self.logs = []
            self._render()
            _set_message(
                self.message_label,
                self.message_var,
                f"Không tải được nhật ký thao tác: {error.message}",
                tone="danger",
            )
            return False
        except Exception as error:
            self.logs = []
            self._render()
            _set_message(
                self.message_label,
                self.message_var,
                f"Không tải được nhật ký thao tác: {error}",
                tone="danger",
            )
            return False
        self.logs = [log for log in _as_list(data) if isinstance(log, dict)]
        self._render()
        _set_message(
            self.message_label,
            self.message_var,
            f"Đã tải {len(self.logs)} dòng nhật ký.",
            tone="success",
        )
        return True

    def _render(self):
        self.tree.delete(*self.tree.get_children())
        for index, log in enumerate(self.logs):
            self.tree.insert(
                "",
                "end",
                iid=str(log.get("id", f"row-{index}")),
                values=(
                    log.get("id", ""),
                    format_paid_at(log.get("created_at")),
                    log.get("actor_username") or "Hệ thống",
                    log.get("action", ""),
                    log.get("object_type", ""),
                    "" if log.get("object_id") is None else log.get("object_id"),
                    log.get("description", ""),
                ),
            )
