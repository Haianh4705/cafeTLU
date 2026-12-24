from datetime import datetime, timezone as dt_timezone
from decimal import Decimal
from io import BytesIO

from django.test import TestCase
from openpyxl import load_workbook
from rest_framework.test import APIClient

from cafe.models import (
    Category,
    MenuItem,
    Order,
    OrderItem,
    Shift,
    User,
)

PASSWORD = "MatKhau123"
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class ReportTestCase(TestCase):
    def setUp(self):
        self.staff_user = User.objects.create_user(
            username="nhanvien",
            password=PASSWORD,
            role=User.Role.STAFF,
        )
        self.manager_user = User.objects.create_user(
            username="quanly",
            password=PASSWORD,
            role=User.Role.MANAGER,
        )
        self.admin_user = User.objects.create_user(
            username="admin",
            password=PASSWORD,
            role=User.Role.ADMIN,
        )
        self.drink = Category.objects.create(name="Cà phê")
        self.tea = Category.objects.create(name="Trà")
        self.bakery = Category.objects.create(name="Bánh ngọt")
        self.milk_coffee = MenuItem.objects.create(
            category=self.drink,
            name="Cà phê sữa",
            price=Decimal("40000"),
        )
        self.peach_tea = MenuItem.objects.create(
            category=self.tea,
            name="Trà đào",
            price=Decimal("45000"),
        )
        self.croissant = MenuItem.objects.create(
            category=self.bakery,
            name="Croissant bơ",
            price=Decimal("35000"),
        )
        self.shift = Shift.objects.create(
            user=self.staff_user,
            status=Shift.Status.CLOSED,
            opening_cash=Decimal("0"),
        )
        self.order_e = self.make_order(
            "2026-12-21T10:00:00Z",
            [(self.milk_coffee, 1)],
            "CASH",
        )
        self.order_a = self.make_order(
            "2026-12-22T17:00:00Z",
            [(self.milk_coffee, 2)],
            "CASH",
        )
        self.order_b = self.make_order(
            "2026-12-23T16:59:59Z",
            [(self.croissant, 1)],
            "BANK_TRANSFER",
        )
        self.order_c = self.make_order(
            "2026-12-23T17:00:00Z",
            [(self.peach_tea, 1)],
            "CASH",
        )
        self.order_d = self.make_order(
            "2026-12-24T03:00:00Z",
            [(self.milk_coffee, 1), (self.peach_tea, 1)],
            "CASH",
        )
        self.manager = self.as_user("quanly")
        self.admin = self.as_user("admin")
        self.staff = self.as_user("nhanvien")

    def as_user(self, username):
        client = APIClient()
        token = client.post(
            "/api/auth/login/",
            {"username": username, "password": PASSWORD},
            format="json",
        ).data["token"]
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def make_order(self, when, lines, method):
        total = sum((item.price * qty for item, qty in lines), Decimal("0"))
        order = Order.objects.create(
            shift=self.shift,
            invoice_number=f"INV-TEST-{when}",
            payment_method=method,
            received_amount=total if method == "CASH" else None,
            change_amount=Decimal("0"),
            total_amount=total,
        )
        for item, qty in lines:
            OrderItem.objects.create(
                order=order,
                menu_item=item,
                item_name=item.name,
                unit_price=item.price,
                quantity=qty,
            )
        Order.objects.filter(pk=order.pk).update(
            paid_at=datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone(
                dt_timezone.utc
            )
        )
        return order


class SummaryTests(ReportTestCase):
    def test_summary_without_dates_covers_all_orders(self):
        response = self.manager.get("/api/reports/summary/")
        self.assertEqual(response.status_code, 200)
        data = response.data
        self.assertIsNone(data["date_from"])
        self.assertIsNone(data["date_to"])
        self.assertEqual(data["order_count"], 5)
        self.assertEqual(data["item_quantity"], 7)
        self.assertEqual(data["total_revenue"], "285000.00")
        self.assertEqual(
            data["by_payment_method"],
            {"CASH": "250000.00", "BANK_TRANSFER": "35000.00"},
        )

    def test_summary_for_one_vietnamese_day(self):
        response = self.manager.get(
            "/api/reports/summary/",
            {"date_from": "2026-12-23", "date_to": "2026-12-23"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["order_count"], 2)
        self.assertEqual(response.data["item_quantity"], 3)
        self.assertEqual(response.data["total_revenue"], "115000.00")
        self.assertEqual(
            response.data["by_payment_method"],
            {"CASH": "80000.00", "BANK_TRANSFER": "35000.00"},
        )

    def test_summary_midnight_boundary_moves_to_next_day(self):
        response = self.manager.get(
            "/api/reports/summary/",
            {"date_from": "2026-12-24", "date_to": "2026-12-24"},
        )
        self.assertEqual(response.data["order_count"], 2)
        self.assertEqual(response.data["total_revenue"], "130000.00")

    def test_open_ended_ranges(self):
        from_only = self.manager.get(
            "/api/reports/summary/",
            {"date_from": "2026-12-24"},
        )
        self.assertEqual(from_only.data["order_count"], 2)
        self.assertEqual(from_only.data["date_from"], "2026-12-24")
        self.assertIsNone(from_only.data["date_to"])
        to_only = self.manager.get(
            "/api/reports/summary/",
            {"date_to": "2026-12-21"},
        )
        self.assertEqual(to_only.data["order_count"], 1)
        self.assertEqual(to_only.data["total_revenue"], "40000.00")

    def test_empty_range_returns_zeroes(self):
        response = self.manager.get(
            "/api/reports/summary/",
            {"date_from": "2030-01-01", "date_to": "2030-01-02"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["order_count"], 0)
        self.assertEqual(response.data["item_quantity"], 0)
        self.assertEqual(response.data["total_revenue"], "0.00")
        self.assertEqual(
            response.data["by_payment_method"],
            {"CASH": "0.00", "BANK_TRANSFER": "0.00"},
        )

    def test_invalid_dates_are_rejected(self):
        cases = [
            {"date_from": "2026-13-01"},
            {"date_to": "23-12-2026"},
            {"date_from": "2026-12-25", "date_to": "2026-12-23"},
            {"date_from": "2026-12-23 10:00"},
        ]
        for query in cases:
            response = self.manager.get("/api/reports/summary/", query)
            self.assertEqual(response.status_code, 400)


class RevenueByDayTests(ReportTestCase):
    def test_groups_by_vietnamese_day(self):
        response = self.manager.get("/api/reports/revenue-by-day/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data,
            [
                {"date": "2026-12-21", "order_count": 1, "revenue": "40000.00"},
                {"date": "2026-12-23", "order_count": 2, "revenue": "115000.00"},
                {"date": "2026-12-24", "order_count": 2, "revenue": "130000.00"},
            ],
        )

    def test_range_filters_days(self):
        response = self.manager.get(
            "/api/reports/revenue-by-day/",
            {"date_from": "2026-12-23", "date_to": "2026-12-23"},
        )
        self.assertEqual(
            response.data,
            [{"date": "2026-12-23", "order_count": 2, "revenue": "115000.00"}],
        )


class TopItemsTests(ReportTestCase):
    def test_groups_quantities_and_revenue(self):
        response = self.manager.get("/api/reports/top-items/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data,
            [
                {
                    "menu_item": self.milk_coffee.id,
                    "item_name": "Cà phê sữa",
                    "quantity": 4,
                    "revenue": "160000.00",
                },
                {
                    "menu_item": self.peach_tea.id,
                    "item_name": "Trà đào",
                    "quantity": 2,
                    "revenue": "90000.00",
                },
                {
                    "menu_item": self.croissant.id,
                    "item_name": "Croissant bơ",
                    "quantity": 1,
                    "revenue": "35000.00",
                },
            ],
        )

    def test_day_23_top_items(self):
        response = self.manager.get(
            "/api/reports/top-items/",
            {"date_from": "2026-12-23", "date_to": "2026-12-23"},
        )
        self.assertEqual(
            [(row["item_name"], row["quantity"]) for row in response.data],
            [("Cà phê sữa", 2), ("Croissant bơ", 1)],
        )

    def test_limit_is_applied_and_validated(self):
        first = self.manager.get("/api/reports/top-items/", {"limit": "1"})
        self.assertEqual(len(first.data), 1)
        self.assertEqual(first.data[0]["item_name"], "Cà phê sữa")
        for value in ("0", "101", "abc", "-1", "1.5"):
            response = self.manager.get("/api/reports/top-items/", {"limit": value})
            self.assertEqual(response.status_code, 400)

    def test_max_date_boundary_returns_400(self):
        response = self.manager.get(
            "/api/reports/summary/",
            {"date_to": "9999-12-31"},
        )
        self.assertEqual(response.status_code, 400)

    def test_report_uses_current_item_name(self):
        MenuItem.objects.filter(pk=self.peach_tea.pk).update(name="Trà đào thanh long")
        response = self.manager.get("/api/reports/top-items/")
        names = [row["item_name"] for row in response.data]
        self.assertIn("Trà đào thanh long", names)


class ByCategoryTests(ReportTestCase):
    def test_groups_by_category(self):
        response = self.manager.get("/api/reports/by-category/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data,
            [
                {
                    "category": self.drink.id,
                    "category_name": "Cà phê",
                    "quantity": 4,
                    "revenue": "160000.00",
                },
                {
                    "category": self.tea.id,
                    "category_name": "Trà",
                    "quantity": 2,
                    "revenue": "90000.00",
                },
                {
                    "category": self.bakery.id,
                    "category_name": "Bánh ngọt",
                    "quantity": 1,
                    "revenue": "35000.00",
                },
            ],
        )

    def test_day_23_by_category(self):
        response = self.manager.get(
            "/api/reports/by-category/",
            {"date_from": "2026-12-23", "date_to": "2026-12-23"},
        )
        self.assertEqual(
            [(row["category_name"], row["revenue"]) for row in response.data],
            [("Cà phê", "80000.00"), ("Bánh ngọt", "35000.00")],
        )


class ExportTests(ReportTestCase):
    def load(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], XLSX_TYPE)
        return load_workbook(BytesIO(response.content))

    def test_export_all_sheets_match_api(self):
        response = self.manager.get("/api/reports/export/")
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertIn(
            'filename="cafetlu-report-all-all.xlsx"',
            response["Content-Disposition"],
        )
        workbook = self.load(response)
        self.assertEqual(
            workbook.sheetnames,
            ["Tổng hợp", "Doanh thu theo ngày", "Top món", "Theo loại"],
        )
        summary = {
            row[0]: row[1]
            for row in workbook["Tổng hợp"].iter_rows(values_only=True)
            if row[0]
        }
        self.assertEqual(summary["Số đơn"], 5)
        self.assertEqual(summary["Tổng số lượng món"], 7)
        self.assertEqual(summary["Tổng doanh thu"], 285000.0)
        self.assertEqual(summary["Doanh thu tiền mặt"], 250000.0)
        self.assertEqual(summary["Doanh thu chuyển khoản"], 35000.0)

        daily = list(workbook["Doanh thu theo ngày"].iter_rows(values_only=True))
        self.assertEqual(daily[0], ("Ngày", "Số đơn", "Doanh thu"))
        self.assertEqual(
            daily[1:],
            [
                ("2026-12-21", 1, 40000.0),
                ("2026-12-23", 2, 115000.0),
                ("2026-12-24", 2, 130000.0),
            ],
        )
        top = list(workbook["Top món"].iter_rows(values_only=True))
        self.assertEqual(top[0], ("Món", "Số lượng", "Doanh thu"))
        self.assertEqual(top[1], ("Cà phê sữa", 4, 160000.0))
        self.assertEqual(top[3], ("Croissant bơ", 1, 35000.0))
        categories = list(workbook["Theo loại"].iter_rows(values_only=True))
        self.assertEqual(categories[0], ("Loại món", "Số lượng", "Doanh thu"))
        self.assertEqual(categories[1], ("Cà phê", 4, 160000.0))

        all_cells = " ".join(
            str(cell)
            for sheet in workbook.worksheets
            for row in sheet.iter_rows(values_only=True)
            for cell in row
            if cell is not None
        )
        self.assertNotIn("giảm giá", all_cells.lower())

    def test_formula_like_names_are_stored_as_text(self):
        MenuItem.objects.filter(pk=self.peach_tea.pk).update(name="=1+1")
        Category.objects.filter(pk=self.tea.pk).update(name="=2+2")
        response = self.manager.get("/api/reports/export/")
        workbook = self.load(response)
        found = {}
        for sheet_name in ("Top món", "Theo loại"):
            for row in workbook[sheet_name].iter_rows(min_row=2):
                cell = row[0]
                if str(cell.value) in {"=1+1", "=2+2"}:
                    found[cell.value] = cell.data_type
        self.assertEqual(found, {"=1+1": "s", "=2+2": "s"})

    def test_export_range_matches_api(self):
        query = {"date_from": "2026-12-23", "date_to": "2026-12-23"}
        response = self.manager.get("/api/reports/export/", query)
        self.assertIn(
            'filename="cafetlu-report-2026-12-23-2026-12-23.xlsx"',
            response["Content-Disposition"],
        )
        workbook = self.load(response)
        summary = {
            row[0]: row[1]
            for row in workbook["Tổng hợp"].iter_rows(values_only=True)
            if row[0]
        }
        self.assertEqual(summary["Số đơn"], 2)
        self.assertEqual(summary["Tổng doanh thu"], 115000.0)
        daily = list(workbook["Doanh thu theo ngày"].iter_rows(values_only=True))
        self.assertEqual(daily[1:], [("2026-12-23", 2, 115000.0)])
        top = list(workbook["Top món"].iter_rows(values_only=True))
        self.assertEqual(
            top[1:],
            [("Cà phê sữa", 2, 80000.0), ("Croissant bơ", 1, 35000.0)],
        )
        self.assertEqual(
            self.manager.get("/api/reports/summary/", query).data["total_revenue"],
            "115000.00",
        )

    def test_export_rejects_bad_dates(self):
        response = self.manager.get("/api/reports/export/", {"date_from": "sai"})
        self.assertEqual(response.status_code, 400)


class ReportPermissionTests(ReportTestCase):
    PATHS = [
        "/api/reports/summary/",
        "/api/reports/revenue-by-day/",
        "/api/reports/top-items/",
        "/api/reports/by-category/",
        "/api/reports/export/",
    ]

    def test_staff_is_forbidden_on_every_report(self):
        for path in self.PATHS:
            self.assertEqual(self.staff.get(path).status_code, 403, path)

    def test_unauthenticated_is_rejected(self):
        client = APIClient()
        for path in self.PATHS:
            self.assertEqual(client.get(path).status_code, 401, path)

    def test_manager_and_admin_can_read(self):
        for client in (self.manager, self.admin):
            for path in self.PATHS:
                self.assertEqual(client.get(path).status_code, 200, path)


class ReportIntegrationTests(TestCase):
    def test_order_created_through_api_appears_in_today_report(self):
        category = Category.objects.create(name="Cà phê")
        coffee = MenuItem.objects.create(
            category=category,
            name="Cà phê sữa",
            price=Decimal("40000"),
        )
        User.objects.create_user(
            username="nhanvien",
            password=PASSWORD,
            role=User.Role.STAFF,
        )
        User.objects.create_user(
            username="quanly",
            password=PASSWORD,
            role=User.Role.MANAGER,
        )
        staff = APIClient()
        token = staff.post(
            "/api/auth/login/",
            {"username": "nhanvien", "password": PASSWORD},
            format="json",
        ).data["token"]
        staff.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        staff.post(
            "/api/shifts/open/",
            {"opening_cash": "100000"},
            format="json",
        )
        created = staff.post(
            "/api/orders/",
            {
                "items": [
                    {"menu_item": coffee.id, "quantity": 2},
                    {"menu_item": coffee.id, "quantity": 1},
                ],
                "payment_method": "CASH",
                "received_amount": "200000",
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        manager = APIClient()
        token = manager.post(
            "/api/auth/login/",
            {"username": "quanly", "password": PASSWORD},
            format="json",
        ).data["token"]
        manager.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        from django.utils import timezone

        today = timezone.localdate().isoformat()
        response = manager.get(
            "/api/reports/summary/",
            {"date_from": today, "date_to": today},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["order_count"], 1)
        self.assertEqual(response.data["total_revenue"], "120000.00")
