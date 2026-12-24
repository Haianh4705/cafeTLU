from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from cafe.models import (
    AuditLog,
    Ingredient,
    MenuItem,
    Order,
    Shift,
    StockMovement,
    User,
)


class SeedDemoTests(TestCase):
    def test_seed_demo_is_idempotent_and_resettable(self):
        out1 = StringIO()
        call_command("seed_demo", stdout=out1)

        counts_first = (
            User.objects.count(),
            MenuItem.objects.count(),
            Ingredient.objects.count(),
            Shift.objects.count(),
            Order.objects.count(),
            StockMovement.objects.count(),
            AuditLog.objects.count(),
        )
        self.assertGreaterEqual(Shift.objects.count(), 28)
        self.assertGreater(Order.objects.count(), 200)
        self.assertTrue(MenuItem.objects.filter(is_active=False).exists())
        self.assertEqual(
            Ingredient.objects.filter(is_active=True, current_stock__lt=0).count(),
            0,
        )
        low_stock_count = sum(
            1
            for ing in Ingredient.objects.filter(is_active=True)
            if ing.current_stock < ing.min_stock
        )
        self.assertGreaterEqual(low_stock_count, 2)

        for shift in Shift.objects.all():
            cash_total = sum(
                (o.total_amount for o in shift.orders.filter(payment_method="CASH")),
                Decimal("0"),
            )
            self.assertEqual(shift.expected_cash, shift.opening_cash + cash_total)
            self.assertEqual(shift.closing_cash, shift.expected_cash + shift.cash_difference)

        for order in Order.objects.filter(payment_method="CASH"):
            self.assertEqual(order.received_amount, order.total_amount)
            self.assertEqual(order.change_amount, Decimal("0"))

        for log in AuditLog.objects.all():
            self.assertNotIn("CafeTLU@2026", log.description)
            self.assertNotIn("pbkdf2", log.description)

        # Running a second time creates nothing new.
        out2 = StringIO()
        call_command("seed_demo", stdout=out2)
        self.assertEqual(
            (
                User.objects.count(),
                MenuItem.objects.count(),
                Ingredient.objects.count(),
                Shift.objects.count(),
                Order.objects.count(),
                StockMovement.objects.count(),
                AuditLog.objects.count(),
            ),
            counts_first,
        )

        # Running with --reset recreates cleanly.
        out3 = StringIO()
        call_command("seed_demo", "--reset", stdout=out3)
        self.assertEqual(Order.objects.count(), counts_first[4])
        self.assertEqual(Shift.objects.count(), counts_first[3])
