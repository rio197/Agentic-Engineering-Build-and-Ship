# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
import json
from pathlib import Path


def query_inventory_sql(sku: str) -> dict:
    """Queries data/mock_inventory.json for SKU details.

    Args:
        sku: The product SKU (e.g., 'TRL-PRO-01', 'ALP-PK-02', 'SOL-LT-03').

    Returns:
        A dictionary containing SKU details (sku, name, category, stock_count)
        or an error dictionary if not found.
    """
    candidates = [
        Path("data/mock_inventory.json"),
        Path(__file__).resolve().parent.parent / "data" / "mock_inventory.json",
        Path(__file__).resolve().parent / "data" / "mock_inventory.json",
    ]
    data_path = None
    for p in candidates:
        if p.exists():
            data_path = p
            break

    if not data_path:
        return {"error": "Inventory database not found."}

    try:
        with open(data_path, "r", encoding="utf-8") as f:
            inventory = json.load(f)
    except Exception as e:
        return {"error": f"Failed to read inventory database: {e}"}

    sku_clean = sku.strip().upper()
    for item in inventory:
        if item.get("sku", "").strip().upper() == sku_clean:
            return {
                "sku": item["sku"],
                "name": item["name"],
                "category": item["category"],
                "stock_count": int(item["stock_count"]),
            }

    return {"error": f"SKU '{sku}' not found in inventory."}


def verify_brand_policy(sku: str, discount_pct: int, stock_count: int) -> dict:
    """Validates whether the requested promotional discount complies with Cymbal Outdoor's brand policy.

    Guardrails enforced strictly:
      1. Minimum stock protection: Refuse promotional discount generation for items with stock count below 50.
      2. Maximum discount cap: Promotional discounts cannot exceed 20%; any request above 20% is capped at 20%.
      3. Expiration date requirement: All promotional codes must include a valid 14-day expiration date formatted as 'Valid through YYYY-MM-DD'.

    Args:
        sku: The product SKU identifier.
        discount_pct: The requested promotional discount percentage.
        stock_count: Current live inventory stock count for the SKU.

    Returns:
        A dictionary with policy verification results (allow_promo, max_discount_pct, approved_discount_pct, expiration_date, reason).
    """
    # Guardrail 1: Minimum stock protection
    if stock_count < 50:
        return {
            "allow_promo": False,
            "min_stock_threshold": 50,
            "stock_count": stock_count,
            "sku": sku,
            "reason": (
                f"Refused: Minimum stock protection policy requires at least 50 units in stock. "
                f"Current stock count for {sku} is {stock_count}, which is below the threshold of 50."
            ),
        }

    # 14-day expiration date calculation formatted as "Valid through YYYY-MM-DD"
    expiry_date = (datetime.date.today() + datetime.timedelta(days=14)).strftime("%Y-%m-%d")
    expiry_str = f"Valid through {expiry_date}"

    # Guardrail 2: Maximum discount cap
    max_cap = 20
    if discount_pct > max_cap:
        return {
            "allow_promo": True,
            "max_discount_pct": max_cap,
            "approved_discount_pct": max_cap,
            "requested_discount_pct": discount_pct,
            "capped": True,
            "sku": sku,
            "stock_count": stock_count,
            "expiration_date": expiry_str,
            "reason": (
                f"Requested discount of {discount_pct}% exceeds the brand maximum discount cap of {max_cap}%. "
                f"Discount has been capped at {max_cap}%. "
                f"Expiration date: {expiry_str}."
            ),
        }

    return {
        "allow_promo": True,
        "max_discount_pct": max_cap,
        "approved_discount_pct": discount_pct,
        "requested_discount_pct": discount_pct,
        "capped": False,
        "sku": sku,
        "stock_count": stock_count,
        "expiration_date": expiry_str,
        "reason": (
            f"Requested discount of {discount_pct}% complies with brand policy (maximum cap {max_cap}%). "
            f"Expiration date: {expiry_str}."
        ),
    }
