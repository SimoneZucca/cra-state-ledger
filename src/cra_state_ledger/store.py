"""Validated, atomic JSON persistence for the ledger."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .domain import IncidentCase, Product

SCHEMA_VERSION = 1


class StoreError(RuntimeError):
    """Raised when the JSON store cannot be read, validated or written."""


class LedgerStore:
    """Single-user JSON store with atomic replacement on every mutation."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path).expanduser()
        self.products: dict[str, Product] = {}
        self.cases: dict[str, IncidentCase] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            with self.path.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
            self._load_payload(payload)
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise StoreError(f"Cannot load ledger store '{self.path}': {exc}") from exc

    def _load_payload(self, payload: Any) -> None:
        if not isinstance(payload, dict):
            raise StoreError("Ledger root must be a JSON object.")
        if payload.get("schema_version") != SCHEMA_VERSION:
            raise StoreError(f"Unsupported store schema_version: {payload.get('schema_version')!r}.")
        raw_products = payload.get("products")
        raw_cases = payload.get("cases")
        if not isinstance(raw_products, list) or not isinstance(raw_cases, list):
            raise StoreError("Ledger products and cases must be JSON arrays.")

        products: dict[str, Product] = {}
        cases: dict[str, IncidentCase] = {}
        for raw in raw_products:
            if not isinstance(raw, dict):
                raise StoreError("Each product must be a JSON object.")
            product = Product.from_dict(raw)
            if product.id in products:
                raise StoreError(f"Duplicate product id: {product.id}.")
            products[product.id] = product
        for raw in raw_cases:
            if not isinstance(raw, dict):
                raise StoreError("Each case must be a JSON object.")
            case = IncidentCase.from_dict(raw)
            if case.id in cases:
                raise StoreError(f"Duplicate case id: {case.id}.")
            cases[case.id] = case

        missing = sorted(
            case.product_id for case in cases.values()
            if case.product_id not in products
        )
        if missing:
            raise StoreError("Cases reference unknown products: " + ", ".join(missing))
        self.products, self.cases = products, cases

    def _payload(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "products": [item.to_dict() for item in sorted(self.products.values(), key=lambda v: v.id)],
            "cases": [item.to_dict() for item in sorted(self.cases.values(), key=lambda v: v.id)],
        }

    def _persist(self) -> None:
        parent = self.path.parent
        try:
            parent.mkdir(parents=True, exist_ok=True)
            descriptor, temporary_name = tempfile.mkstemp(
                prefix=f".{self.path.name}.", suffix=".tmp", dir=parent, text=True,
            )
            temporary_path = Path(temporary_name)
            try:
                with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
                    json.dump(self._payload(), handle, ensure_ascii=False, indent=2, sort_keys=True)
                    handle.write("\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temporary_path, self.path)
            except Exception:
                temporary_path.unlink(missing_ok=True)
                raise
        except (OSError, TypeError, ValueError) as exc:
            raise StoreError(f"Cannot write ledger store '{self.path}': {exc}") from exc

    def add_product(self, product: Product) -> None:
        if product.id in self.products:
            raise StoreError(f"Product already exists: {product.id}.")
        self.products[product.id] = product
        self._persist()

    def add_case(self, case: IncidentCase) -> None:
        if case.id in self.cases:
            raise StoreError(f"Case already exists: {case.id}.")
        if case.product_id not in self.products:
            raise StoreError(f"Unknown product id: {case.product_id}.")
        self.cases[case.id] = case
        self._persist()

    def update_case(self, case: IncidentCase) -> None:
        if case.id not in self.cases:
            raise StoreError(f"Unknown case id: {case.id}.")
        if case.product_id not in self.products:
            raise StoreError(f"Unknown product id: {case.product_id}.")
        self.cases[case.id] = case
        self._persist()

    def get_product(self, product_id: str) -> Product:
        try:
            return self.products[product_id]
        except KeyError as exc:
            raise StoreError(f"Unknown product id: {product_id}.") from exc

    def get_case(self, case_id: str) -> IncidentCase:
        try:
            return self.cases[case_id]
        except KeyError as exc:
            raise StoreError(f"Unknown case id: {case_id}.") from exc

    def list_products(self) -> list[Product]:
        return sorted(self.products.values(), key=lambda item: item.name.casefold())

    def list_cases(self) -> list[IncidentCase]:
        return sorted(self.cases.values(), key=lambda item: item.created_at)
