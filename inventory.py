"""In-memory inventory management with search and stock reports."""

from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True, slots=True)
class InventoryItem:
    sku: str
    name: str
    category: str
    quantity: int
    unit_price: Decimal


@dataclass(frozen=True, slots=True)
class InventoryReport:
    item_count: int
    total_units: int
    total_value: Decimal
    units_by_category: Mapping[str, int]


def _required_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def _normalize_sku(sku: str) -> str:
    return _required_text(sku, "sku").upper()


def _validated_price(unit_price: Decimal | str | int | float) -> Decimal:
    try:
        price = Decimal(str(unit_price))
    except (InvalidOperation, TypeError, ValueError) as error:
        raise ValueError("unit_price must be a valid non-negative amount") from error
    if not price.is_finite() or price < 0:
        raise ValueError("unit_price must be a valid non-negative amount")
    return price


class Inventory:
    """Manage products by SKU while keeping callers' item values immutable."""

    def __init__(self) -> None:
        self._items: dict[str, InventoryItem] = {}

    def add_item(
        self,
        sku: str,
        name: str,
        category: str,
        quantity: int,
        unit_price: Decimal | str | int | float,
    ) -> InventoryItem:
        normalized_sku = _normalize_sku(sku)
        if normalized_sku in self._items:
            raise ValueError(f"SKU already exists: {normalized_sku}")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
            raise ValueError("quantity must be a non-negative integer")

        item = InventoryItem(
            sku=normalized_sku,
            name=_required_text(name, "name"),
            category=_required_text(category, "category"),
            quantity=quantity,
            unit_price=_validated_price(unit_price),
        )
        self._items[normalized_sku] = item
        return item

    def remove_item(self, sku: str) -> InventoryItem:
        normalized_sku = _normalize_sku(sku)
        try:
            return self._items.pop(normalized_sku)
        except KeyError:
            raise KeyError(f"SKU not found: {normalized_sku}") from None

    def adjust_stock(self, sku: str, change: int) -> InventoryItem:
        normalized_sku = _normalize_sku(sku)
        if isinstance(change, bool) or not isinstance(change, int):
            raise ValueError("change must be an integer")
        try:
            item = self._items[normalized_sku]
        except KeyError:
            raise KeyError(f"SKU not found: {normalized_sku}") from None

        quantity = item.quantity + change
        if quantity < 0:
            raise ValueError("stock cannot be reduced below zero")
        updated = replace(item, quantity=quantity)
        self._items[normalized_sku] = updated
        return updated

    def get_item(self, sku: str) -> InventoryItem | None:
        return self._items.get(_normalize_sku(sku))

    def items(self) -> tuple[InventoryItem, ...]:
        """Return a point-in-time snapshot ordered by SKU."""
        return tuple(self._items[sku] for sku in sorted(self._items))

    def search(
        self, query: str = "", category: str | None = None
    ) -> tuple[InventoryItem, ...]:
        search_text = query.strip().casefold()
        category_text = category.strip().casefold() if category is not None else None
        if category_text == "":
            category_text = None

        matches = []
        for item in self.items():
            text_matches = not search_text or any(
                search_text in value.casefold()
                for value in (item.sku, item.name, item.category)
            )
            category_matches = (
                category_text is None or item.category.casefold() == category_text
            )
            if text_matches and category_matches:
                matches.append(item)
        return tuple(matches)

    def low_stock(self, threshold: int = 5) -> tuple[InventoryItem, ...]:
        """Return products whose quantity is at or below the threshold."""
        if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 0:
            raise ValueError("threshold must be a non-negative integer")
        return tuple(item for item in self.items() if item.quantity <= threshold)

    def report(self) -> InventoryReport:
        """Summarize item count, stock units, value, and category quantities."""
        category_totals: dict[str, int] = {}
        total_units = 0
        total_value = Decimal("0")
        for item in self._items.values():
            total_units += item.quantity
            total_value += item.unit_price * item.quantity
            category_totals[item.category] = (
                category_totals.get(item.category, 0) + item.quantity
            )

        return InventoryReport(
            item_count=len(self._items),
            total_units=total_units,
            total_value=total_value,
            units_by_category=MappingProxyType(dict(sorted(category_totals.items()))),
        )
