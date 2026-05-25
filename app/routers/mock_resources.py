# Stub endpoints that don't touch the DB — they only exercise require_permission().
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.core.dependencies import require_permission


router = APIRouter(tags=["mock"])


@router.get(
    "/products",
    dependencies=[Depends(require_permission("products", "read"))],
)
async def list_products() -> list[dict[str, Any]]:
    return [{"id": 1, "name": "Product A"}]


@router.post(
    "/products",
    dependencies=[Depends(require_permission("products", "create"))],
)
async def create_product() -> dict[str, Any]:
    return {"id": 2, "name": "New Product"}


@router.get(
    "/orders",
    dependencies=[Depends(require_permission("orders", "read"))],
)
async def list_orders() -> list[dict[str, Any]]:
    return [{"id": 1, "status": "pending"}]


@router.get(
    "/shops",
    dependencies=[Depends(require_permission("shops", "read"))],
)
async def list_shops() -> list[dict[str, Any]]:
    return [{"id": 1, "name": "Shop 1"}]
