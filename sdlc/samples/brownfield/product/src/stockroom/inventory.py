class InventoryError(ValueError):
    """Raised for invalid inventory operations."""


class Inventory:
    def __init__(self) -> None:
        self._items: dict[str, int] = {}

    def add(self, sku: str, quantity: int) -> int:
        if quantity <= 0:
            raise InventoryError("quantity must be positive")
        self._items[sku] = self._items.get(sku, 0) + quantity
        return self._items[sku]

    def remove(self, sku: str, quantity: int) -> int:
        if quantity <= 0:
            raise InventoryError("quantity must be positive")
        available = self._items.get(sku)
        if available is None:
            raise InventoryError(f"unknown item: {sku}")
        if quantity > available:
            raise InventoryError(f"insufficient stock for {sku}")
        self._items[sku] = available - quantity
        return self._items[sku]

    def quantity(self, sku: str) -> int:
        return self._items.get(sku, 0)
