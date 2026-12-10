import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from stockroom import Inventory, InventoryError  # noqa: E402


class InventoryTest(unittest.TestCase):
    def test_add_and_remove_stock(self):
        inventory = Inventory()
        self.assertEqual(inventory.add("SKU-1", 5), 5)
        self.assertEqual(inventory.remove("SKU-1", 2), 3)
        self.assertEqual(inventory.quantity("SKU-1"), 3)

    def test_rejects_invalid_operations(self):
        inventory = Inventory()
        with self.assertRaises(InventoryError):
            inventory.add("SKU-1", 0)
        with self.assertRaises(InventoryError):
            inventory.remove("SKU-2", 1)
        inventory.add("SKU-1", 1)
        with self.assertRaises(InventoryError):
            inventory.remove("SKU-1", 2)


if __name__ == "__main__":
    unittest.main()
