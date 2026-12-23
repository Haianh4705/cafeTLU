import os
import re
import shutil
import tempfile
import unittest
import zlib
from decimal import Decimal
from unittest import mock

from reportlab.pdfbase.pdfutils import asciiBase85Decode

import invoice_pdf
from cart import Cart
from invoice_pdf import (
    format_money,
    format_paid_at,
    payment_label,
    render_invoice_pdf,
)


def _pdf_streams(data):
    streams = []
    pattern = re.compile(rb"(\d+) 0 obj\r?\n<<(.*?)>>\s*stream\r?\n", re.S)
    for match in pattern.finditer(data):
        dictionary = match.group(2)
        start = match.end()
        end = data.find(b"endstream", start)
        if end == -1:
            continue
        raw = data[start:end]
        try:
            if b"/ASCII85Decode" in dictionary:
                raw = asciiBase85Decode(raw.strip())
            if b"/FlateDecode" in dictionary:
                raw = zlib.decompressobj().decompress(raw)
        except Exception:
            continue
        streams.append(raw)
    return streams


def _decode_pdf_literal(raw):
    result = bytearray()
    index = 0
    simple = {
        "n": 0x0A,
        "r": 0x0D,
        "t": 0x09,
        "b": 0x08,
        "f": 0x0C,
        "(": 0x28,
        ")": 0x29,
        "\\": 0x5C,
    }
    while index < len(raw):
        char = raw[index]
        if char == "\\":
            index += 1
            if index >= len(raw):
                break
            nxt = raw[index]
            if nxt in "01234567":
                octal = nxt
                index += 1
                while (
                    index < len(raw)
                    and len(octal) < 3
                    and raw[index] in "01234567"
                ):
                    octal += raw[index]
                    index += 1
                result.append(int(octal, 8) & 0xFF)
                continue
            result.append(simple.get(nxt, ord(nxt) & 0xFF))
        else:
            result.append(ord(char) & 0xFF)
        index += 1
    return bytes(result)


def _parse_to_unicode(streams):
    mapping = {}
    code_bytes = 1
    for raw in streams:
        if b"beginbfchar" not in raw:
            continue
        text = raw.decode("latin-1")
        codespace = re.search(
            r"begincodespacerange\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", text
        )
        if codespace:
            code_bytes = max(1, len(codespace.group(1)) // 2)
        for block in re.findall(r"beginbfchar(.*?)endbfchar", text, re.S):
            for source, target in re.findall(
                r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block
            ):
                chars = "".join(
                    chr(int(target[i : i + 4], 16))
                    for i in range(0, len(target), 4)
                )
                mapping[int(source, 16)] = chars
        break
    return mapping, code_bytes


def _pdf_text(path):
    with open(path, "rb") as handle:
        data = handle.read()
    streams = _pdf_streams(data)
    mapping, code_bytes = _parse_to_unicode(streams)
    pieces = []
    for raw in streams:
        if b"BT" not in raw or b"Tj" not in raw:
            continue
        content = raw.decode("latin-1")
        for match in re.finditer(r"\((?:\\.|[^\\()])*\)\s*Tj", content):
            literal = match.group(0)
            literal = literal[: literal.rfind(")")]
            decoded = _decode_pdf_literal(literal[1:])
            codes = []
            if code_bytes == 1:
                codes = list(decoded)
            else:
                for index in range(0, len(decoded) - 1, 2):
                    codes.append((decoded[index] << 8) | decoded[index + 1])
            pieces.append("".join(mapping.get(code, "\ufffd") for code in codes))
    return "\n".join(pieces)


def _page_count(data):
    return len(re.findall(rb"/Type\s*/Page\b", data))


class CartTests(unittest.TestCase):
    def setUp(self):
        self.coffee = {"id": 1, "name": "Cà phê sữa", "price": "40000.00"}
        self.croissant = {"id": 5, "name": "Croissant bơ", "price": "35000.00"}

    def test_new_cart_is_empty(self):
        cart = Cart()
        self.assertTrue(cart.is_empty())
        self.assertEqual(cart.lines(), [])
        self.assertEqual(cart.total(), Decimal("0"))
        self.assertEqual(cart.to_payload(), {"items": []})

    def test_add_builds_line_with_decimal_money(self):
        cart = Cart()
        cart.add(self.coffee, 2)
        lines = cart.lines()
        self.assertEqual(len(lines), 1)
        line = lines[0]
        self.assertEqual(
            set(line),
            {
                "menu_item",
                "name",
                "unit_price",
                "quantity",
                "note",
                "line_total",
            },
        )
        self.assertEqual(line["menu_item"], 1)
        self.assertEqual(line["name"], "Cà phê sữa")
        self.assertEqual(line["unit_price"], Decimal("40000.00"))
        self.assertEqual(line["quantity"], 2)
        self.assertEqual(line["note"], "")
        self.assertEqual(line["line_total"], Decimal("80000.00"))
        self.assertIsInstance(line["unit_price"], Decimal)
        self.assertIsInstance(line["line_total"], Decimal)
        self.assertFalse(cart.is_empty())
        self.assertEqual(cart.total(), Decimal("80000.00"))

    def test_add_default_quantity_is_one(self):
        cart = Cart()
        cart.add(self.coffee)
        self.assertEqual(cart.lines()[0]["quantity"], 1)
        self.assertEqual(cart.total(), Decimal("40000.00"))

    def test_total_of_two_items(self):
        cart = Cart()
        cart.add(self.coffee, 2)
        cart.add(self.croissant, 1)
        self.assertEqual(len(cart.lines()), 2)
        self.assertEqual(cart.total(), Decimal("115000.00"))

    def test_add_merges_existing_line_with_same_note(self):
        cart = Cart()
        cart.add(self.coffee, 1, "ít đá")
        cart.add(self.coffee, 2, "ít đá")
        lines = cart.lines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["quantity"], 3)
        self.assertEqual(lines[0]["note"], "ít đá")
        self.assertEqual(lines[0]["line_total"], Decimal("120000.00"))
        self.assertEqual(cart.to_payload()["items"], [
            {"menu_item": 1, "quantity": 3, "note": "ít đá"}
        ])

    def test_add_strips_note_before_merging(self):
        cart = Cart()
        cart.add(self.coffee, 1, "  ít đá  ")
        cart.add(self.coffee, 1, "ít đá")
        lines = cart.lines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["note"], "ít đá")
        self.assertEqual(lines[0]["quantity"], 2)

    def test_add_different_note_keeps_separate_lines(self):
        cart = Cart()
        cart.add(self.coffee, 1, "")
        cart.add(self.coffee, 1, "ít đá")
        cart.add(self.croissant, 1, "")
        lines = cart.lines()
        self.assertEqual(len(lines), 3)
        self.assertEqual([line["menu_item"] for line in lines], [1, 1, 5])
        self.assertEqual([line["note"] for line in lines], ["", "ít đá", ""])
        self.assertEqual(cart.total(), Decimal("115000.00"))

    def test_insertion_order_is_stable(self):
        cart = Cart()
        cart.add(self.croissant, 1)
        cart.add(self.coffee, 1)
        cart.add(self.coffee, 1, "ít đá")
        cart.add(self.croissant, 1)
        names = [line["name"] for line in cart.lines()]
        self.assertEqual(names, ["Croissant bơ", "Cà phê sữa", "Cà phê sữa"])
        self.assertEqual(
            [(line["menu_item"], line["note"]) for line in cart.lines()],
            [(5, ""), (1, ""), (1, "ít đá")],
        )

    def test_add_rejects_quantity_below_one(self):
        cart = Cart()
        with self.assertRaises(ValueError):
            cart.add(self.coffee, 0)
        with self.assertRaises(ValueError):
            cart.add(self.coffee, -2)
        self.assertTrue(cart.is_empty())

    def test_set_quantity_updates_line_and_total(self):
        cart = Cart()
        cart.add(self.coffee, 2)
        cart.add(self.croissant, 1)
        cart.set_quantity(1, 3)
        lines = cart.lines()
        self.assertEqual(lines[0]["quantity"], 3)
        self.assertEqual(lines[0]["line_total"], Decimal("120000.00"))
        self.assertEqual(cart.total(), Decimal("155000.00"))

    def test_set_quantity_targets_single_line_when_note_given(self):
        cart = Cart()
        cart.add(self.coffee, 1, "")
        cart.add(self.coffee, 1, "ít đá")
        cart.set_quantity(1, 4, "ít đá")
        lines = cart.lines()
        self.assertEqual([line["quantity"] for line in lines], [1, 4])
        self.assertEqual(
            [line["line_total"] for line in lines],
            [Decimal("40000.00"), Decimal("160000.00")],
        )

    def test_set_quantity_without_note_targets_first_matching_line(self):
        cart = Cart()
        cart.add(self.coffee, 1, "")
        cart.add(self.coffee, 1, "ít đá")
        cart.set_quantity(1, 2)
        lines = cart.lines()
        self.assertEqual([line["quantity"] for line in lines], [2, 1])

    def test_set_quantity_below_one_removes_line(self):
        cart = Cart()
        cart.add(self.coffee, 2)
        cart.add(self.croissant, 1)
        cart.set_quantity(1, 0)
        lines = cart.lines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["menu_item"], 5)
        self.assertEqual(cart.total(), Decimal("35000.00"))
        cart.set_quantity(5, -3)
        self.assertTrue(cart.is_empty())
        self.assertEqual(cart.total(), Decimal("0"))

    def test_set_quantity_for_unknown_item_is_ignored(self):
        cart = Cart()
        cart.add(self.coffee, 2)
        cart.set_quantity(999, 5)
        cart.set_quantity(5, 0)
        lines = cart.lines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["quantity"], 2)
        self.assertEqual(cart.total(), Decimal("80000.00"))

    def test_remove_single_line(self):
        cart = Cart()
        cart.add(self.coffee, 2)
        cart.add(self.croissant, 1)
        cart.remove(1)
        lines = cart.lines()
        self.assertEqual([line["menu_item"] for line in lines], [5])
        self.assertEqual(cart.total(), Decimal("35000.00"))

    def test_remove_with_note_keeps_other_note_lines(self):
        cart = Cart()
        cart.add(self.coffee, 1, "")
        cart.add(self.coffee, 2, "ít đá")
        cart.add(self.croissant, 1, "")
        cart.remove(1, "ít đá")
        lines = cart.lines()
        self.assertEqual(
            [(line["menu_item"], line["note"], line["quantity"]) for line in lines],
            [(1, "", 1), (5, "", 1)],
        )

    def test_remove_without_note_removes_all_lines_of_item(self):
        cart = Cart()
        cart.add(self.coffee, 1, "")
        cart.add(self.coffee, 1, "ít đá")
        cart.add(self.croissant, 1, "")
        cart.remove(1)
        self.assertEqual([line["menu_item"] for line in cart.lines()], [5])

    def test_remove_unknown_item_is_ignored(self):
        cart = Cart()
        cart.add(self.coffee, 1)
        cart.remove(999)
        cart.remove(1, "không có")
        self.assertEqual(cart.total(), Decimal("40000.00"))

    def test_to_payload_only_sends_required_fields(self):
        cart = Cart()
        cart.add(self.coffee, 2, "ít đá")
        cart.add(self.croissant, 1)
        self.assertEqual(
            cart.to_payload(),
            {
                "items": [
                    {"menu_item": 1, "quantity": 2, "note": "ít đá"},
                    {"menu_item": 5, "quantity": 1, "note": ""},
                ]
            },
        )

    def test_lines_returns_snapshots(self):
        cart = Cart()
        cart.add(self.coffee, 2)
        snapshot = cart.lines()
        snapshot[0]["quantity"] = 99
        snapshot[0]["line_total"] = Decimal("0")
        snapshot.clear()
        lines = cart.lines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["quantity"], 2)
        self.assertEqual(lines[0]["line_total"], Decimal("80000.00"))
        self.assertEqual(cart.total(), Decimal("80000.00"))

    def test_clear_empties_cart(self):
        cart = Cart()
        cart.add(self.coffee, 2)
        cart.add(self.croissant, 1)
        cart.clear()
        self.assertTrue(cart.is_empty())
        self.assertEqual(cart.lines(), [])
        self.assertEqual(cart.total(), Decimal("0"))
        self.assertEqual(cart.to_payload(), {"items": []})
        cart.add(self.coffee, 1)
        self.assertEqual(cart.total(), Decimal("40000.00"))


class InvoicePdfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="cafetlu-invoice-")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def cash_order(self):
        return {
            "id": 7,
            "invoice_number": "INV-20261223-000001",
            "shift": 3,
            "username": "staff",
            "payment_method": "CASH",
            "received_amount": "115000.00",
            "change_amount": "0.00",
            "payment_reference": "",
            "total_amount": "115000.00",
            "paid_at": "2026-12-23T18:05:00.000000+07:00",
            "items": [
                {
                    "id": 11,
                    "menu_item": 1,
                    "item_name": "Cà phê sữa",
                    "unit_price": "40000.00",
                    "quantity": 2,
                    "note": "ít đá",
                    "line_total": "80000.00",
                },
                {
                    "id": 12,
                    "menu_item": 5,
                    "item_name": "Croissant bơ",
                    "unit_price": "35000.00",
                    "quantity": 1,
                    "note": "",
                    "line_total": "35000.00",
                },
            ],
        }

    def bank_order(self):
        return {
            "id": 8,
            "invoice_number": "INV-20261223-000002",
            "shift": 3,
            "username": "staff",
            "payment_method": "BANK_TRANSFER",
            "received_amount": None,
            "change_amount": "0.00",
            "payment_reference": "FT261223000123",
            "total_amount": "115000.00",
            "paid_at": "2026-12-23T18:09:00.000000+07:00",
            "items": [
                {
                    "id": 13,
                    "menu_item": 2,
                    "item_name": "Trà đào cam sả",
                    "unit_price": "45000.00",
                    "quantity": 2,
                    "note": "ít đường",
                    "line_total": "90000.00",
                },
                {
                    "id": 14,
                    "menu_item": 6,
                    "item_name": "Bánh mì que",
                    "unit_price": "25000.00",
                    "quantity": 1,
                    "note": "",
                    "line_total": "25000.00",
                },
            ],
        }

    def test_renders_cash_invoice_with_vietnamese_diacritics(self):
        path = os.path.join(self.temp_dir, "cash.pdf")
        returned = render_invoice_pdf(self.cash_order(), path)
        self.assertEqual(returned, path)
        self.assertTrue(os.path.isfile(path))
        with open(path, "rb") as handle:
            data = handle.read()
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertEqual(_page_count(data), 1)
        self.assertIn(b"DejaVuSans", data)
        text = _pdf_text(path)
        for expected in (
            "HÓA ĐƠN CAFE TLU",
            "INV-20261223-000001",
            "23/12/2026 18:05",
            "Thu ngân",
            "staff",
            "Tiền mặt",
            "Cà phê sữa",
            "2",
            "40.000đ",
            "ít đá",
            "80.000đ",
            "Croissant bơ",
            "35.000đ",
            "TỔNG CỘNG",
            "115.000đ",
            "Cảm ơn quý khách đã ghé Cafe TLU!",
        ):
            self.assertIn(expected, text)
        self.assertNotIn("Chuyển khoản", text)
        self.assertNotIn("Mã tham chiếu", text)
        self.assertNotIn("Tiền khách đưa", text)
        self.assertNotIn("Tiền thừa", text)

    def test_legacy_cash_order_with_change_still_shows_change(self):
        order = self.cash_order()
        order["received_amount"] = "200000.00"
        order["change_amount"] = "85000.00"
        path = os.path.join(self.temp_dir, "legacy.pdf")
        render_invoice_pdf(order, path)
        text = _pdf_text(path)
        self.assertIn("Tiền thừa", text)
        self.assertIn("85.000đ", text)
        self.assertNotIn("Tiền khách đưa", text)

    def test_renders_bank_transfer_invoice_with_reference(self):
        path = os.path.join(self.temp_dir, "bank.pdf")
        returned = render_invoice_pdf(self.bank_order(), path)
        self.assertEqual(returned, path)
        self.assertTrue(os.path.isfile(path))
        with open(path, "rb") as handle:
            data = handle.read()
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertEqual(_page_count(data), 1)
        text = _pdf_text(path)
        for expected in (
            "HÓA ĐƠN CAFE TLU",
            "INV-20261223-000002",
            "23/12/2026 18:09",
            "Chuyển khoản",
            "Trà đào cam sả",
            "90.000đ",
            "Bánh mì que",
            "25.000đ",
            "115.000đ",
            "Mã tham chiếu",
            "FT261223000123",
            "Cảm ơn quý khách đã ghé Cafe TLU!",
        ):
            self.assertIn(expected, text)
        self.assertNotIn("Tiền khách đưa", text)
        self.assertNotIn("Tiền thừa", text)
        self.assertNotIn("Tiền mặt", text)

    def test_returns_unicode_paid_at_in_local_time(self):
        self.assertEqual(
            format_paid_at("2026-12-23T18:05:00+07:00"), "23/12/2026 18:05"
        )
        self.assertEqual(format_paid_at("2026-12-23T11:05:00Z"), "23/12/2026 18:05")
        self.assertEqual(format_paid_at("2026-12-23T11:05:00+00:00"), "23/12/2026 18:05")
        self.assertEqual(format_paid_at("2026-12-23T18:05:00"), "23/12/2026 18:05")
        self.assertEqual(format_paid_at(""), "")
        self.assertEqual(format_paid_at(None), "")

    def test_money_format_uses_dots_and_dong_sign(self):
        self.assertEqual(format_money("115000.00"), "115.000đ")
        self.assertEqual(format_money(Decimal("200000.00")), "200.000đ")
        self.assertEqual(format_money("85000.00"), "85.000đ")
        self.assertEqual(format_money("115000.50"), "115.000,50đ")
        self.assertEqual(format_money("1234567.00"), "1.234.567đ")
        self.assertEqual(format_money(0), "0đ")
        self.assertEqual(format_money(None), "0đ")

    def test_payment_method_labels(self):
        self.assertEqual(payment_label("CASH"), "Tiền mặt")
        self.assertEqual(payment_label("BANK_TRANSFER"), "Chuyển khoản")
        self.assertEqual(payment_label("OTHER"), "OTHER")
        self.assertEqual(payment_label(None), "")

    def test_missing_font_raises_clear_file_not_found(self):
        missing = os.path.join(self.temp_dir, "khong-co-font", "DejaVuSans.ttf")
        path = os.path.join(self.temp_dir, "missing-font.pdf")
        with mock.patch.object(invoice_pdf, "FONT_PATH", missing):
            with self.assertRaises(FileNotFoundError) as context:
                render_invoice_pdf(self.cash_order(), path)
        self.assertIn("DejaVuSans", str(context.exception))
        self.assertIn(missing, str(context.exception))
        self.assertFalse(os.path.exists(path))

    def test_font_asset_exists_and_path_is_relative_to_module(self):
        expected = os.path.join(
            os.path.dirname(os.path.abspath(invoice_pdf.__file__)),
            "assets",
            "fonts",
            "DejaVuSans.ttf",
        )
        self.assertEqual(os.path.abspath(invoice_pdf.FONT_PATH), expected)
        self.assertTrue(os.path.isfile(invoice_pdf.FONT_PATH))
        self.assertGreater(os.path.getsize(invoice_pdf.FONT_PATH), 100000)

    def test_renders_order_without_items_without_error(self):
        order = self.cash_order()
        order["items"] = []
        order["total_amount"] = "0.00"
        order["received_amount"] = "0.00"
        order["change_amount"] = "0.00"
        path = os.path.join(self.temp_dir, "empty.pdf")
        returned = render_invoice_pdf(order, path)
        self.assertEqual(returned, path)
        with open(path, "rb") as handle:
            data = handle.read()
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertEqual(_page_count(data), 1)
        text = _pdf_text(path)
        self.assertIn("HÓA ĐƠN CAFE TLU", text)
        self.assertIn("0đ", text)


if __name__ == "__main__":
    unittest.main()