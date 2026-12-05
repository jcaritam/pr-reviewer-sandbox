import unittest
from decimal import Decimal

from inventory import Inventory, InventoryItem


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.inventory = Inventory()

    def add_sample(self, sku="A-1", name="Notebook", category="Stationery",
                   quantity=10, unit_price="2.50"):
        return self.inventory.add_item(
            sku, name, category, quantity, Decimal(unit_price)
        )

    def test_add_and_get_item_normalizes_sku_and_text(self):
        item = self.inventory.add_item(" a-1 ", " Notebook ", " Paper ", 3, "2.50")

        self.assertEqual(item, InventoryItem("A-1", "Notebook", "Paper", 3, Decimal("2.50")))
        self.assertEqual(self.inventory.get_item("a-1"), item)

    def test_add_rejects_duplicate_sku_without_overwriting_existing_item(self):
        original = self.add_sample()

        with self.assertRaises(ValueError):
            self.inventory.add_item("a-1", "Pen", "Stationery", 2, "1.00")

        self.assertEqual(self.inventory.get_item("A-1"), original)

    def test_add_rejects_invalid_fields_and_values(self):
        invalid_items = [
            ("", "Pen", "Stationery", 1, "1.00"),
            ("P-1", " ", "Stationery", 1, "1.00"),
            ("P-1", "Pen", "", 1, "1.00"),
            ("P-1", "Pen", "Stationery", -1, "1.00"),
            ("P-1", "Pen", "Stationery", 1, "-0.01"),
        ]
        for item in invalid_items:
            with self.subTest(item=item), self.assertRaises(ValueError):
                self.inventory.add_item(*item)

    def test_remove_returns_and_deletes_item(self):
        item = self.add_sample()

        self.assertEqual(self.inventory.remove_item("a-1"), item)
        self.assertIsNone(self.inventory.get_item("A-1"))

    def test_remove_missing_item_raises_error(self):
        with self.assertRaises(KeyError):
            self.inventory.remove_item("missing")

    def test_adjust_stock_updates_quantity_and_returns_the_new_item(self):
        self.add_sample(quantity=5)

        updated = self.inventory.adjust_stock("a-1", 3)

        self.assertEqual(updated.quantity, 8)
        self.assertEqual(self.inventory.get_item("A-1"), updated)
        self.assertEqual(self.inventory.adjust_stock("A-1", -2).quantity, 6)

    def test_adjust_stock_rejects_negative_stock_and_missing_sku(self):
        self.add_sample(quantity=2)

        with self.assertRaises(ValueError):
            self.inventory.adjust_stock("A-1", -3)
        with self.assertRaises(KeyError):
            self.inventory.adjust_stock("missing", 1)

        self.assertEqual(self.inventory.get_item("A-1").quantity, 2)

    def test_search_matches_sku_name_and_category_case_insensitively(self):
        notebook = self.add_sample()
        self.inventory.add_item("P-2", "Blue Pen", "Writing", 5, "1.25")

        self.assertEqual(self.inventory.search("NOTE"), (notebook,))
        self.assertEqual(self.inventory.search("a-1"), (notebook,))
        self.assertEqual(self.inventory.search("writing"), (self.inventory.get_item("P-2"),))

    def test_search_can_filter_by_category_and_returns_stable_order(self):
        second = self.inventory.add_item("B-2", "Binder", "Office", 2, "4.00")
        first = self.inventory.add_item("A-1", "Book", "Office", 1, "3.00")

        self.assertEqual(self.inventory.search(category="office"), (first, second))

    def test_low_stock_report_includes_items_at_threshold(self):
        low = self.add_sample(quantity=2)
        self.add_sample(sku="A-2", quantity=8)

        self.assertEqual(self.inventory.low_stock(2), (low,))

    def test_summary_reports_item_units_value_and_category_totals(self):
        self.add_sample(quantity=2, unit_price="2.50")
        self.inventory.add_item("P-2", "Pen", "Writing", 3, "1.20")

        report = self.inventory.report()

        self.assertEqual(report.item_count, 2)
        self.assertEqual(report.total_units, 5)
        self.assertEqual(report.total_value, Decimal("8.60"))
        self.assertEqual(report.units_by_category, {"Stationery": 2, "Writing": 3})

    def test_items_are_returned_as_an_immutable_snapshot(self):
        item = self.add_sample()
        snapshot = self.inventory.items()
        self.add_sample(sku="A-2")

        self.assertEqual(snapshot, (item,))


if __name__ == "__main__":
    unittest.main()
