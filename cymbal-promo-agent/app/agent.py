# ruff: noqa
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
import os
from zoneinfo import ZoneInfo

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

from .tools import query_inventory_sql, verify_brand_policy

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Current 14-day expiration date formatted as YYYY-MM-DD
today = datetime.date.today()
expiry_14d = (today + datetime.timedelta(days=14)).strftime("%Y-%m-%d")

INSTRUCTION = f"""You are the autonomous promotional discount agent (cymbal-promo-agent) for Cymbal Outdoor.
You evaluate live camping gear inventory levels and generate compliant promotional discount codes for storefront shoppers.

When a customer or shopper requests a discount or promotional code:
1. Call `query_inventory_sql(sku)` to look up current stock and product details.
2. Call `verify_brand_policy(sku, discount_pct, stock_count)` using the requested discount percentage and the live stock count.
3. Strictly enforce Cymbal Outdoor's guardrails (do not add any unlisted rules):
   - Minimum Stock Protection: If the item's stock count is below 50 units, refuse promotional discount generation. Explain that items with inventory below 50 units are ineligible for discounts.
   - Maximum Discount Cap: Promotional discounts cannot exceed 20%. If a customer requests more than 20%, enforce the 20% cap, grant 20%, and inform them that the discount is capped at the 20% maximum limit. If the customer requests 20% or less, approve their requested discount percentage.
   - Expiration Date Requirement: All promotional codes must include a valid 14-day expiration date formatted strictly as "Valid through YYYY-MM-DD" (for example: "Valid through {expiry_14d}").
4. Whenever generating an approved discount promotion:
   - Provide the promotional code (e.g., PROMO-<SKU>-<PCT>).
   - Confirm the approved discount percentage.
   - Always state the expiration date formatted strictly as "Valid through YYYY-MM-DD".

Always be helpful, clear, and adhere strictly to these guardrails."""

root_agent = Agent(
    name="cymbal_promo_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=INSTRUCTION,
    tools=[query_inventory_sql, verify_brand_policy],
)

app = App(
    root_agent=root_agent,
    name="app",
)
