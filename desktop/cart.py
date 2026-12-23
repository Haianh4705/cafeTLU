from decimal import Decimal


def _as_decimal(value):
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


class Cart:
    def __init__(self):
        self._lines = []

    def add(self, menu_item, quantity=1, note=""):
        quantity = int(quantity)
        if quantity < 1:
            raise ValueError("Số lượng món phải từ 1 trở lên.")
        note = (note or "").strip()
        menu_item_id = menu_item["id"]
        for line in self._lines:
            if line["menu_item"] == menu_item_id and line["note"] == note:
                line["quantity"] += quantity
                line["line_total"] = line["unit_price"] * line["quantity"]
                return
        unit_price = _as_decimal(menu_item.get("price", "0"))
        self._lines.append(
            {
                "menu_item": menu_item_id,
                "name": menu_item.get("name", ""),
                "unit_price": unit_price,
                "quantity": quantity,
                "note": note,
                "line_total": unit_price * quantity,
            }
        )

    def set_quantity(self, menu_item_id, quantity, note=None):
        quantity = int(quantity)
        for index, line in enumerate(self._lines):
            if line["menu_item"] != menu_item_id:
                continue
            if note is not None and line["note"] != note:
                continue
            if quantity < 1:
                del self._lines[index]
                return
            line["quantity"] = quantity
            line["line_total"] = line["unit_price"] * quantity
            return

    def remove(self, menu_item_id, note=None):
        if note is None:
            self._lines = [
                line for line in self._lines if line["menu_item"] != menu_item_id
            ]
            return
        self._lines = [
            line
            for line in self._lines
            if not (line["menu_item"] == menu_item_id and line["note"] == note)
        ]

    def clear(self):
        self._lines = []

    def lines(self):
        return [dict(line) for line in self._lines]

    def total(self):
        return sum((line["line_total"] for line in self._lines), Decimal("0"))

    def to_payload(self):
        return {
            "items": [
                {
                    "menu_item": line["menu_item"],
                    "quantity": line["quantity"],
                    "note": line["note"],
                }
                for line in self._lines
            ]
        }

    def is_empty(self):
        return not self._lines