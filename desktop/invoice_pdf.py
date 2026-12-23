import os
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

FONT_NAME = "DejaVuSans"
FONT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "assets",
    "fonts",
    "DejaVuSans.ttf",
)
if getattr(sys, "_MEIPASS", None):
    _bundled_font = os.path.join(sys._MEIPASS, "assets", "fonts", "DejaVuSans.ttf")
    if os.path.isfile(_bundled_font):
        FONT_PATH = _bundled_font
LOCAL_TIMEZONE = timezone(timedelta(hours=7))
PAYMENT_LABELS = {"CASH": "Tiền mặt", "BANK_TRANSFER": "Chuyển khoản"}
_registered_fonts = set()


def _as_decimal(value):
    if isinstance(value, Decimal):
        return value
    if value is None or value == "":
        return Decimal("0")
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return Decimal("0")


def format_money(value):
    amount = _as_decimal(value).quantize(Decimal("0.01"))
    text = f"{amount:,.2f}"
    text = text.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
    if text.endswith(",00"):
        text = text[:-3]
    return text + "đ"


def format_paid_at(value):
    if value is None or value == "":
        return ""
    if isinstance(value, datetime):
        moment = value
    else:
        text = str(value).strip()
        try:
            moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return text
    if moment.tzinfo is not None:
        moment = moment.astimezone(LOCAL_TIMEZONE)
    return moment.strftime("%d/%m/%Y %H:%M")


def payment_label(value):
    code = str(value or "").strip()
    return PAYMENT_LABELS.get(code, code)


def _ensure_font():
    if not os.path.isfile(FONT_PATH):
        raise FileNotFoundError(
            f"Không tìm thấy phông chữ DejaVuSans tại {FONT_PATH}. "
            "Hãy sao chép DejaVuSans.ttf vào thư mục desktop/assets/fonts."
        )
    if FONT_PATH not in _registered_fonts:
        pdfmetrics.registerFont(TTFont(FONT_NAME, FONT_PATH))
        _registered_fonts.add(FONT_PATH)


PDF_COLORS = {
    "title": "#A9502F",
    "muted": "#7A5B45",
    "text": "#3B2A20",
    "heading_bg": "#EAD3BA",
    "row_alt": "#FBF4EA",
    "grid": "#DDC9B2",
    "rule": "#C9AE92",
}


def _styles():
    return {
        "title": ParagraphStyle(
            "InvoiceTitle",
            fontName=FONT_NAME,
            fontSize=20,
            leading=26,
            alignment=1,
            textColor=colors.HexColor(PDF_COLORS["title"]),
            spaceAfter=2,
        ),
        "subtitle": ParagraphStyle(
            "InvoiceSubtitle",
            fontName=FONT_NAME,
            fontSize=11,
            leading=15,
            alignment=1,
            textColor=colors.HexColor(PDF_COLORS["muted"]),
            spaceAfter=10,
        ),
        "label": ParagraphStyle(
            "InvoiceLabel",
            fontName=FONT_NAME,
            fontSize=10,
            leading=14,
            textColor=colors.HexColor(PDF_COLORS["muted"]),
        ),
        "value": ParagraphStyle(
            "InvoiceValue",
            fontName=FONT_NAME,
            fontSize=10,
            leading=14,
        ),
        "value_right": ParagraphStyle(
            "InvoiceValueRight",
            fontName=FONT_NAME,
            fontSize=10,
            leading=14,
            alignment=2,
        ),
        "cell": ParagraphStyle(
            "InvoiceCell",
            fontName=FONT_NAME,
            fontSize=9,
            leading=12,
            textColor=colors.HexColor(PDF_COLORS["text"]),
        ),
        "cell_right": ParagraphStyle(
            "InvoiceCellRight",
            fontName=FONT_NAME,
            fontSize=9,
            leading=12,
            alignment=2,
        ),
        "cell_center": ParagraphStyle(
            "InvoiceCellCenter",
            fontName=FONT_NAME,
            fontSize=9,
            leading=12,
            alignment=1,
        ),
        "total_label": ParagraphStyle(
            "InvoiceTotalLabel",
            fontName=FONT_NAME,
            fontSize=11,
            leading=15,
            alignment=2,
        ),
        "total_value": ParagraphStyle(
            "InvoiceTotalValue",
            fontName=FONT_NAME,
            fontSize=13,
            leading=17,
            alignment=2,
        ),
        "thanks": ParagraphStyle(
            "InvoiceThanks",
            fontName=FONT_NAME,
            fontSize=10,
            leading=14,
            alignment=1,
            spaceBefore=3,
        ),
    }


def _info_table(order, styles):
    rows = [
        ("Số hoá đơn", str(order.get("invoice_number") or "")),
        ("Thời gian", format_paid_at(order.get("paid_at"))),
        ("Thu ngân", str(order.get("username") or "")),
        ("Phương thức", payment_label(order.get("payment_method"))),
    ]
    table_rows = [
        [
            Paragraph(escape(label), styles["label"]),
            Paragraph(escape(value), styles["value"]),
        ]
        for label, value in rows
    ]
    table = Table(table_rows, colWidths=[32 * mm, 80 * mm], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (0, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 1),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ]
        )
    )
    return table


def _items_table(order, styles):
    rows = [
        [
            Paragraph("Món", styles["cell"]),
            Paragraph("SL", styles["cell_center"]),
            Paragraph("Đơn giá", styles["cell_right"]),
            Paragraph("Ghi chú", styles["cell"]),
            Paragraph("Thành tiền", styles["cell_right"]),
        ]
    ]
    for item in order.get("items") or []:
        quantity = item.get("quantity", 0)
        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            pass
        unit_price = item.get("unit_price", "0")
        line_total = item.get("line_total")
        if line_total is None:
            quantity_number = quantity if isinstance(quantity, int) else 0
            line_total = _as_decimal(unit_price) * quantity_number
        rows.append(
            [
                Paragraph(escape(str(item.get("item_name") or "")), styles["cell"]),
                Paragraph(str(quantity), styles["cell_center"]),
                Paragraph(format_money(unit_price), styles["cell_right"]),
                Paragraph(escape(str(item.get("note") or "")), styles["cell"]),
                Paragraph(format_money(line_total), styles["cell_right"]),
            ]
        )
    table = Table(
        rows,
        colWidths=[62 * mm, 12 * mm, 27 * mm, 45 * mm, 34 * mm],
        repeatRows=1,
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PDF_COLORS["heading_bg"])),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor(PDF_COLORS["grid"])),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def _totals_table(order, styles):
    rows = [
        [
            Paragraph("TỔNG CỘNG", styles["total_label"]),
            Paragraph(format_money(order.get("total_amount")), styles["total_value"]),
        ]
    ]
    change = order.get("change_amount")
    if str(order.get("payment_method") or "") == "CASH" and _as_decimal(change) > 0:
        rows.append(
            [
                Paragraph("Tiền thừa", styles["total_label"]),
                Paragraph(format_money(change), styles["value_right"]),
            ]
        )
    reference = str(order.get("payment_reference") or "").strip()
    if reference:
        rows.append(
            [
                Paragraph("Mã tham chiếu", styles["total_label"]),
                Paragraph(escape(reference), styles["value_right"]),
            ]
        )
    table = Table(rows, colWidths=[45 * mm, 55 * mm], hAlign="RIGHT")
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PDF_COLORS["heading_bg"])),
                ("LINEBELOW", (0, 0), (-1, 0), 0.75, colors.HexColor(PDF_COLORS["rule"])),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return table


def _build_story(order, styles):
    story = [
        Paragraph(escape("HÓA ĐƠN CAFE TLU"), styles["title"]),
        Paragraph(escape("Hóa đơn bán hàng"), styles["subtitle"]),
        _info_table(order, styles),
        Spacer(1, 5 * mm),
        _items_table(order, styles),
        Spacer(1, 4 * mm),
        _totals_table(order, styles),
        Spacer(1, 10 * mm),
        Paragraph(
            escape("Cảm ơn quý khách đã ghé Cafe TLU!"), styles["thanks"]
        ),
    ]
    return story


def render_invoice_pdf(order, path):
    _ensure_font()
    target = str(path)
    styles = _styles()
    directory = os.path.dirname(os.path.abspath(target))
    os.makedirs(directory, exist_ok=True)
    document = SimpleDocTemplate(
        target,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )
    document.build(_build_story(order or {}, styles))
    return target