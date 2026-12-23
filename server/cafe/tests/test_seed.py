from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from cafe.models import Category, Ingredient, MenuItem, User


class SeedDataTests(TestCase):
    def seed(self):
        call_command("seed_data", stdout=StringIO())

    def test_creates_demo_data(self):
        self.seed()
        self.assertEqual(User.objects.count(), 4)
        self.assertEqual(Category.objects.count(), 4)
        self.assertEqual(MenuItem.objects.count(), 8)
        self.assertFalse(User.objects.get(username="nhanvienmoi").is_active)

    def test_second_run_creates_no_duplicates(self):
        self.seed()
        prices = dict(MenuItem.objects.values_list("name", "price"))
        self.seed()
        self.assertEqual(User.objects.count(), 4)
        self.assertEqual(Category.objects.count(), 4)
        self.assertEqual(MenuItem.objects.count(), 8)
        self.assertEqual(dict(MenuItem.objects.values_list("name", "price")), prices)

    def test_renaming_demo_item_does_not_duplicate_on_rerun(self):
        self.seed()
        MenuItem.objects.filter(name="Trà đào").update(name="Trà đào đặc biệt")
        self.seed()
        self.assertEqual(MenuItem.objects.count(), 8)
        self.assertFalse(MenuItem.objects.filter(name="Trà đào").exists())

    def test_price_edit_survives_rerun(self):
        self.seed()
        MenuItem.objects.filter(name="Trà đào").update(price="5000.00")
        self.seed()
        self.assertEqual(
            str(MenuItem.objects.get(name="Trà đào").price),
            "5000.00",
        )

    def test_creates_demo_ingredients(self):
        self.seed()
        self.assertEqual(Ingredient.objects.count(), 9)
        milk = Ingredient.objects.get(name="Sữa tươi")
        self.assertEqual(milk.unit, "ml")
        self.assertEqual(str(milk.current_stock), "1000.000")
        self.assertEqual(str(milk.min_stock), "200.000")

    def test_rerun_keeps_changed_stock(self):
        self.seed()
        Ingredient.objects.filter(name="Sữa tươi").update(current_stock="777.000")
        self.seed()
        self.assertEqual(Ingredient.objects.count(), 9)
        self.assertEqual(
            str(Ingredient.objects.get(name="Sữa tươi").current_stock),
            "777.000",
        )
