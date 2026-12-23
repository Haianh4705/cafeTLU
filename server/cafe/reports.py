import re
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.db.models import Prefetch
from openpyxl import Workbook
from rest_framework.exceptions import ValidationError

from .models import Order, OrderItem

VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
MONEY_FORMAT = "#,##0.00"
DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")


def _parse_local_date(raw, field):
    if raw is None or raw == "":
        return None
    if not DATE_PATTERN.fullmatch(raw):
        raise ValidationError(
            {field: f"Ngày {field} không hợp lệ, cần dạng YYYY-MM-DD."}
        )
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ValidationError(
            {field: f"Ngày {field} không hợp lệ, cần dạng YYYY-MM-DD."}
        )


def _local_midnight(day):
    return datetime.combine(day, time.min, tzinfo=VN_TZ)


def get_date_range(query_params):
    start_date = _parse_local_date(query_params.get("date_from"), "date_from")
    end_date = _parse_local_date(query_params.get("date_to"), "date_to")
    if start_date is not None and end_date is not None and start_date > end_date:
        raise ValidationError({"date_from": "date_from phải trước hoặc bằng date_to."})
    start_utc = _local_midnight(start_date) if start_date is not None else None
    end_utc = (
        _local_midnight(end_date + timedelta(days=1))
        if end_date is not None
        else None
    )
    return start_date, end_date, start_utc, end_utc


def get_orders(start_utc, end_utc):
    orders = Order.objects.prefetch_related(
        Prefetch(
            "items",
            queryset=OrderItem.objects.select_related("menu_item__category"),
        )
    )
    if start_utc is not None:
        orders = orders.filter(paid_at__gte=start_utc)
    if end_utc is not None:
        orders = orders.filter(paid_at__lt=end_utc)
    return orders.order_by("paid_at", "id")


def money(value):
    if value is None:
        value = Decimal("0")
    return f"{value:.2f}"


def summary_data(start_date, end_date, orders):
    order_list = list(orders)
    total_revenue = Decimal("0")
    item_quantity = 0
    by_payment_method = {
        Order.PaymentMethod.CASH: Decimal("0"),
        Order.PaymentMethod.BANK_TRANSFER: Decimal("0"),
    }
    for order in order_list:
        total_revenue += order.total_amount
        by_payment_method[order.payment_method] = (
            by_payment_method.get(order.payment_method, Decimal("0"))
            + order.total_amount
        )
        item_quantity += sum(item.quantity for item in order.items.all())
    return {
        "date_from": start_date.isoformat() if start_date is not None else None,
        "date_to": end_date.isoformat() if end_date is not None else None,
        "order_count": len(order_list),
        "item_quantity": item_quantity,
        "total_revenue": money(total_revenue),
        "by_payment_method": {
            method: money(value) for method, value in by_payment_method.items()
        },
    }


def daily_data(orders):
    days = {}
    for order in orders:
        day = order.paid_at.astimezone(VN_TZ).date()
        entry = days.setdefault(
            day,
            {"order_count": 0, "revenue": Decimal("0")},
        )
        entry["order_count"] += 1
        entry["revenue"] += order.total_amount
    return [
        {
            "date": day.isoformat(),
            "order_count": entry["order_count"],
            "revenue": money(entry["revenue"]),
        }
        for day, entry in sorted(days.items())
    ]


def top_items_data(orders):
    items = {}
    for order in orders:
        for item in order.items.all():
            entry = items.setdefault(
                item.menu_item_id,
                {
                    "item_name": item.menu_item.name,
                    "quantity": 0,
                    "revenue": Decimal("0"),
                },
            )
            entry["quantity"] += item.quantity
            entry["revenue"] += item.unit_price * item.quantity
    rows = sorted(
        items.items(),
        key=lambda pair: (
            -pair[1]["quantity"],
            -pair[1]["revenue"],
            pair[1]["item_name"],
        ),
    )
    return [
        {
            "menu_item": menu_item_id,
            "item_name": entry["item_name"],
            "quantity": entry["quantity"],
            "revenue": money(entry["revenue"]),
        }
        for menu_item_id, entry in rows
    ]


def by_category_data(orders):
    categories = {}
    for order in orders:
        for item in order.items.all():
            category = item.menu_item.category
            entry = categories.setdefault(
                category.id,
                {
                    "category_name": category.name,
                    "quantity": 0,
                    "revenue": Decimal("0"),
                },
            )
            entry["quantity"] += item.quantity
            entry["revenue"] += item.unit_price * item.quantity
    rows = sorted(
        categories.items(),
        key=lambda pair: (-pair[1]["revenue"], pair[1]["category_name"]),
    )
    return [
        {
            "category": category_id,
            "category_name": entry["category_name"],
            "quantity": entry["quantity"],
            "revenue": money(entry["revenue"]),
        }
        for category_id, entry in rows
    ]


def build_workbook(start_date, end_date, orders):
    order_list = list(orders)
    summary = summary_data(start_date, end_date, order_list)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Tổng hợp"
    summary_rows = [
        ["Từ ngày", summary["date_from"] or "Tất cả", None],
        ["Đến ngày", summary["date_to"] or "Tất cả", None],
        ["Số đơn", summary["order_count"], None],
        ["Tổng số lượng món", summary["item_quantity"], None],
        ["Tổng doanh thu", float(summary["total_revenue"]), MONEY_FORMAT],
        [
            "Doanh thu tiền mặt",
            float(summary["by_payment_method"]["CASH"]),
            MONEY_FORMAT,
        ],
        [
            "Doanh thu chuyển khoản",
            float(summary["by_payment_method"]["BANK_TRANSFER"]),
            MONEY_FORMAT,
        ],
    ]
    for row in summary_rows:
        sheet.append(row[:2])
        if row[2] is not None:
            sheet.cell(row=sheet.max_row, column=2).number_format = row[2]

    sheet = workbook.create_sheet("Doanh thu theo ngày")
    sheet.append(["Ngày", "Số đơn", "Doanh thu"])
    for row in daily_data(order_list):
        sheet.append([row["date"], row["order_count"], float(row["revenue"])])
        sheet.cell(row=sheet.max_row, column=3).number_format = MONEY_FORMAT

    sheet = workbook.create_sheet("Top món")
    sheet.append(["Món", "Số lượng", "Doanh thu"])
    for row in top_items_data(order_list):
        sheet.append([row["item_name"], row["quantity"], float(row["revenue"])])
        sheet.cell(row=sheet.max_row, column=1).data_type = "s"
        sheet.cell(row=sheet.max_row, column=3).number_format = MONEY_FORMAT

    sheet = workbook.create_sheet("Theo loại")
    sheet.append(["Loại món", "Số lượng", "Doanh thu"])
    for row in by_category_data(order_list):
        sheet.append([row["category_name"], row["quantity"], float(row["revenue"])])
        sheet.cell(row=sheet.max_row, column=1).data_type = "s"
        sheet.cell(row=sheet.max_row, column=3).number_format = MONEY_FORMAT

    return workbook
