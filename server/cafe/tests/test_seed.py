from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from cafe.models import Category, MenuItem, User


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
