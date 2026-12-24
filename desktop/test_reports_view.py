import os
import sys
import tempfile
import unittest
from datetime import date
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ttkbootstrap as ttkb

from api_client import ApiError
from reports_view import ReportsView

SUMMARY = {
    "order_count": 1,
    "item_quantity": 2,
    "total_revenue": "115000.00",
    "by_payment_method": {"CASH": "115000.00", "BANK_TRANSFER": "0.00"},
}
DAILY = [{"date": "2026-12-23", "order_count": 1, "revenue": "115000.00"}]
TOP_ITEMS = [
    {"menu_item": 1, "item_name": "Cà phê sữa", "quantity": 2, "revenue": "80000.00"}
]
BY_CATEGORY = [
    {"category": 1, "category_name": "Cà phê", "quantity": 2, "revenue": "80000.00"}
]
EXPORT_BYTES = b"cafetlu-report-xlsx"
REPORT_PATHS = (
    "reports/summary/",
    "reports/revenue-by-day/",
    "reports/top-items/",
    "reports/by-category/",
)
EMPTY_DAY = "2020-01-01"


class FakeClient:
    def __init__(self):
        self.calls = []
        self.errors = {}

    def _check(self, method, path):
        error = self.errors.get((method, path))
        if error is not None:
            raise error

    def get(self, path, params=None):
        self.calls.append(("GET", path, params))
        self._check("GET", path)
        if path == "reports/summary/":
            return self._summary(params)
        if path == "reports/revenue-by-day/":
            return self._daily(params)
        if path == "reports/top-items/":
            return self._top_items(params)
        if path == "reports/by-category/":
            return self._by_category(params)
        raise AssertionError(f"GET {path}")

    def download(self, path, params=None):
        self.calls.append(("DOWNLOAD", path, params))
        self._check("DOWNLOAD", path)
        if path == "reports/export/":
            return EXPORT_BYTES
        raise AssertionError(f"DOWNLOAD {path}")

    def _empty(self, params):
        return (params or {}).get("date_from") == EMPTY_DAY

    def _summary(self, params):
        params = params or {}
        empty = self._empty(params)
        return {
            "date_from": params.get("date_from"),
            "date_to": params.get("date_to"),
            "order_count": 0 if empty else SUMMARY["order_count"],
            "item_quantity": 0 if empty else SUMMARY["item_quantity"],
            "total_revenue": "0.00" if empty else SUMMARY["total_revenue"],
            "by_payment_method": {
                "CASH": "0.00" if empty else SUMMARY["by_payment_method"]["CASH"],
                "BANK_TRANSFER": (
                    "0.00" if empty else SUMMARY["by_payment_method"]["BANK_TRANSFER"]
                ),
            },
        }

    def _daily(self, params):
        if self._empty(params):
            return []
        return [dict(row) for row in DAILY]

    def _top_items(self, params):
        if self._empty(params):
            return []
        return [dict(row) for row in TOP_ITEMS]

    def _by_category(self, params):
        if self._empty(params):
            return []
        return [dict(row) for row in BY_CATEGORY]

    def calls_to(self, method, path):
        return [call for call in self.calls if call[0] == method and call[1] == path]


class ReportsViewTest(unittest.TestCase):
    def setUp(self):
        self.root = ttkb.Window(themename="bootstrap-light")
        self.root.withdraw()
        self.client = FakeClient()
        self.view = ReportsView(self.root, self.client)
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()

    def _load_fixed_day(self):
        self.view.date_from_var.set("2026-12-23")
        self.view.date_to_var.set("2026-12-23")
        self.client.calls.clear()
        self.assertTrue(self.view.load_report())

    def test_initial_load_calls_four_endpoints_with_today(self):
        today = date.today().isoformat()
        expected_params = {"date_from": today, "date_to": today}
        self.assertEqual(
            [("GET", path, expected_params) for path in REPORT_PATHS],
            self.client.calls,
        )

    def test_load_report_fills_labels_trees_and_summary(self):
        self._load_fixed_day()
        expected_params = {"date_from": "2026-12-23", "date_to": "2026-12-23"}
        self.assertEqual(
            [("GET", path, expected_params) for path in REPORT_PATHS],
            self.client.calls,
        )
        self.assertEqual(
            {
                "date_from": "2026-12-23",
                "date_to": "2026-12-23",
                "order_count": 1,
                "item_quantity": 2,
                "total_revenue": "115000.00",
                "by_payment_method": {"CASH": "115000.00", "BANK_TRANSFER": "0.00"},
            },
            self.view.summary,
        )
        self.assertEqual("1", self.view.order_count_var.get())
        self.assertEqual("115.000đ", self.view.total_revenue_var.get())
        self.assertEqual("115.000đ", self.view.cash_var.get())
        self.assertEqual("0đ", self.view.transfer_var.get())
        self.assertEqual("2", self.view.item_quantity_var.get())
        self.assertEqual(
            (
                "order_count",
                "total_revenue",
                "cash",
                "bank_transfer",
                "item_quantity",
            ),
            self.view.summary_tree.get_children(),
        )
        self.assertEqual(
            [
                ("Số đơn", "1"),
                ("Tổng doanh thu", "115.000đ"),
                ("Tiền mặt", "115.000đ"),
                ("Chuyển khoản", "0đ"),
                ("Tổng số lượng món", "2"),
            ],
            [
                self.view.summary_tree.item(row, "values")
                for row in self.view.summary_tree.get_children()
            ],
        )
        self.assertEqual(("2026-12-23",), self.view.daily_tree.get_children())
        self.assertEqual(
            ("2026-12-23", "1", "115.000đ"),
            self.view.daily_tree.item("2026-12-23", "values"),
        )
        self.assertEqual(("1",), self.view.top_tree.get_children())
        self.assertEqual(
            ("Cà phê sữa", "2", "80.000đ"),
            self.view.top_tree.item("1", "values"),
        )
        self.assertEqual(("1",), self.view.category_tree.get_children())
        self.assertEqual(
            ("Cà phê", "2", "80.000đ"),
            self.view.category_tree.item("1", "values"),
        )
        self.assertIn("Đã tải báo cáo", self.view.message_var.get())

    def test_load_report_keeps_previous_data_on_api_error(self):
        self._load_fixed_day()
        self.client.errors[("GET", "reports/summary/")] = ApiError(
            400, "date_from phải là YYYY-MM-DD."
        )
        self.client.calls.clear()
        self.assertFalse(self.view.load_report())
        self.assertEqual(
            [
                (
                    "GET",
                    "reports/summary/",
                    {"date_from": "2026-12-23", "date_to": "2026-12-23"},
                )
            ],
            self.client.calls,
        )
        self.assertEqual(
            "Không tải được báo cáo: date_from phải là YYYY-MM-DD.",
            self.view.message_var.get(),
        )
        self.assertEqual(("2026-12-23",), self.view.daily_tree.get_children())
        self.assertEqual(1, self.view.summary["order_count"])

    def test_load_report_catches_generic_exception(self):
        self.client.errors[("GET", "reports/revenue-by-day/")] = RuntimeError(
            "Mất kết nối."
        )
        self.assertFalse(self.view.load_report())
        self.assertIn(
            "Không tải được báo cáo: Mất kết nối.", self.view.message_var.get()
        )

    def test_load_report_rejects_invalid_date(self):
        for bad in ("23/12/2026", "20261301", "abc", "2026-02-30", "2026-13-01"):
            self.client.calls.clear()
            self.assertFalse(self.view.load_report(bad, "2026-12-23"))
            self.assertFalse(self.view.load_report("2026-12-23", bad))
            self.assertEqual([], self.client.calls)
            self.assertEqual(
                "Ngày phải có dạng YYYY-MM-DD.", self.view.message_var.get()
            )

    def test_load_report_rejects_from_after_to(self):
        self.client.calls.clear()
        self.assertFalse(self.view.load_report("2026-12-24", "2026-12-23"))
        self.assertEqual([], self.client.calls)
        self.assertEqual(
            "Từ ngày phải nhỏ hơn hoặc bằng Đến ngày.",
            self.view.message_var.get(),
        )

    def test_load_report_omits_blank_dates(self):
        self.client.calls.clear()
        self.assertTrue(self.view.load_report("", ""))
        for call in self.client.calls:
            self.assertIsNone(call[2])
        self.assertEqual("", self.view.date_from_var.get())
        self.assertEqual("", self.view.date_to_var.get())

    def test_load_report_sends_one_sided_range(self):
        self.client.calls.clear()
        self.assertTrue(self.view.load_report("2026-12-23", ""))
        for call in self.client.calls:
            self.assertEqual({"date_from": "2026-12-23"}, call[2])
        self.assertEqual("", self.view.date_to_var.get())

    def test_empty_day_clears_labels_and_chart(self):
        self.assertTrue(self.view.load_report(EMPTY_DAY, EMPTY_DAY))
        self.assertEqual("0", self.view.order_count_var.get())
        self.assertEqual("0đ", self.view.total_revenue_var.get())
        self.assertEqual((), self.view.daily_tree.get_children())
        self.assertEqual((), self.view.top_tree.get_children())
        self.assertEqual((), self.view.category_tree.get_children())
        self.assertEqual(0, len(self.view.chart_axes.patches))
        self.assertIn("Đã tải báo cáo: 0 đơn", self.view.message_var.get())

    def test_chart_widget_exists_with_daily_bars(self):
        self._load_fixed_day()
        self.assertTrue(self.view.chart_widget.winfo_exists())
        self.assertEqual(1, len(self.view.chart_axes.patches))
        self.assertIn("Doanh thu theo ngày", self.view.chart_axes.get_title())

    def test_export_excel_writes_bytes_and_sets_last_path(self):
        self._load_fixed_day()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "bao-cao.xlsx")
        self.client.calls.clear()
        self.assertTrue(self.view.export_excel(path))
        self.assertEqual(
            [
                (
                    "DOWNLOAD",
                    "reports/export/",
                    {"date_from": "2026-12-23", "date_to": "2026-12-23"},
                )
            ],
            self.client.calls,
        )
        with open(path, "rb") as handle:
            self.assertEqual(EXPORT_BYTES, handle.read())
        self.assertEqual(path, self.view.last_export_path)
        self.assertIn("Đã xuất Excel", self.view.message_var.get())

    def test_export_excel_requires_path(self):
        self.assertFalse(self.view.export_excel(""))
        self.assertIn("Chưa chọn nơi lưu tệp Excel.", self.view.message_var.get())
        self.assertIsNone(self.view.last_export_path)

    def test_export_excel_rejects_bad_date_before_calling_api(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "bao-cao.xlsx")
        self.view.date_from_var.set("24/12/2026")
        self.view.date_to_var.set("2026-12-24")
        self.assertFalse(self.view.export_excel(path))
        self.assertEqual([], self.client.calls_to("DOWNLOAD", "reports/export/"))
        self.assertFalse(os.path.exists(path))
        self.assertIn("YYYY-MM-DD", self.view.message_var.get())

    def test_export_excel_rejects_reversed_date_range(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "bao-cao.xlsx")
        self.view.date_from_var.set("2026-12-25")
        self.view.date_to_var.set("2026-12-24")
        self.assertFalse(self.view.export_excel(path))
        self.assertEqual([], self.client.calls_to("DOWNLOAD", "reports/export/"))
        self.assertIn("Từ ngày phải nhỏ hơn hoặc bằng Đến ngày.", self.view.message_var.get())

    def test_export_excel_reports_api_error(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "bao-cao.xlsx")
        self.client.errors[("DOWNLOAD", "reports/export/")] = ApiError(
            400, "date_to phải là YYYY-MM-DD."
        )
        self.assertFalse(self.view.export_excel(path))
        self.assertFalse(os.path.exists(path))
        self.assertIsNone(self.view.last_export_path)
        self.assertIn(
            "Không xuất được Excel: date_to phải là YYYY-MM-DD.",
            self.view.message_var.get(),
        )

    def test_export_excel_reports_write_error(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.assertFalse(self.view.export_excel(directory.name))
        self.assertIn("Không ghi được tệp Excel", self.view.message_var.get())
        self.assertIsNone(self.view.last_export_path)

    def test_export_button_suggests_filename_from_summary_dates(self):
        self._load_fixed_day()
        with mock.patch(
            "reports_view.filedialog.asksaveasfilename", return_value=""
        ) as ask:
            self.view.export_button.invoke()
        self.assertEqual(1, len(ask.call_args_list))
        options = ask.call_args.kwargs
        self.assertEqual(".xlsx", options["defaultextension"])
        self.assertEqual(
            "cafetlu-report-2026-12-23-2026-12-23.xlsx", options["initialfile"]
        )
        self.assertEqual([], self.client.calls_to("DOWNLOAD", "reports/export/"))
        self.assertTrue(self.view.load_report("", ""))
        with mock.patch(
            "reports_view.filedialog.asksaveasfilename", return_value=""
        ) as ask:
            self.view.export_button.invoke()
        self.assertEqual("cafetlu-report-all-all.xlsx", ask.call_args.kwargs["initialfile"])

    def test_export_button_suggests_plain_name_without_summary(self):
        failing = FakeClient()
        failing.errors[("GET", "reports/summary/")] = ApiError(500, "Lỗi máy chủ.")
        empty_view = ReportsView(self.root, failing)
        with mock.patch(
            "reports_view.filedialog.asksaveasfilename", return_value=""
        ) as ask:
            empty_view.export_button.invoke()
        self.assertEqual("cafetlu-report.xlsx", ask.call_args.kwargs["initialfile"])

    def test_export_button_saves_when_path_chosen(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "chon-tu-hop-thoai.xlsx")
        with mock.patch(
            "reports_view.filedialog.asksaveasfilename", return_value=path
        ):
            self.view.export_button.invoke()
        with open(path, "rb") as handle:
            self.assertEqual(EXPORT_BYTES, handle.read())
        self.assertEqual(path, self.view.last_export_path)
        self.assertEqual(1, len(self.client.calls_to("DOWNLOAD", "reports/export/")))

    def test_refresh_loads_again_and_returns_true(self):
        self.client.calls.clear()
        self.assertTrue(self.view.refresh())
        self.assertEqual(4, len(self.client.calls))
        self.assertIn("Đã tải báo cáo", self.view.message_var.get())

    def test_export_button_rejects_invalid_date_before_dialog(self):
        self.view.date_from_var.set("2026-99-99")
        with mock.patch("reports_view.filedialog.asksaveasfilename") as ask:
            self.view.export_button.invoke()
        ask.assert_not_called()
        self.assertEqual([], self.client.calls_to("DOWNLOAD", "reports/export/"))
        self.assertIn("YYYY-MM-DD", self.view.message_var.get())


if __name__ == "__main__":
    unittest.main()