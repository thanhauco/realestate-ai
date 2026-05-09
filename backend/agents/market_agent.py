from __future__ import annotations

import json
import logging
import random
from typing import Any

from sqlalchemy.orm import Session
from sqlalchemy import func
from openai import AsyncOpenAI

from config import OPENAI_API_KEY, OPENAI_MODEL
from models.database import Property

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a senior real estate market analyst AI. Provide insightful, data-driven
market analysis, comparable property assessments, and valuation estimates.
Use the provided data to support your analysis. Be specific with numbers and trends.
Format your response with clear sections and bullet points."""


class MarketAgent:
    def __init__(self) -> None:
        self._openai: AsyncOpenAI | None = None
        if OPENAI_API_KEY:
            self._openai = AsyncOpenAI(api_key=OPENAI_API_KEY)

    def _get_market_stats(self, db: Session, city: str | None = None) -> dict[str, Any]:
        q = db.query(Property)
        if city:
            q = q.filter(Property.city.ilike(f"%{city}%"))

        properties = q.all()
        if not properties:
            return {"error": "No properties found for analysis."}

        prices = [p.price for p in properties]
        sqft_list = [p.sqft for p in properties if p.sqft > 0]
        active = [p for p in properties if p.status == "active"]
        sold = [p for p in properties if p.status == "sold"]
        pending = [p for p in properties if p.status == "pending"]

        stats = {
            "total_listings": len(properties),
            "active": len(active),
            "pending": len(pending),
            "sold": len(sold),
            "avg_price": sum(prices) / len(prices) if prices else 0,
            "median_price": sorted(prices)[len(prices) // 2] if prices else 0,
            "min_price": min(prices) if prices else 0,
            "max_price": max(prices) if prices else 0,
            "avg_sqft": sum(sqft_list) / len(sqft_list) if sqft_list else 0,
            "avg_price_per_sqft": (
                sum(p.price / p.sqft for p in properties if p.sqft > 0) / len(sqft_list)
                if sqft_list
                else 0
            ),
            "property_types": {},
            "cities": {},
        }

        for p in properties:
            pt = p.property_type
            stats["property_types"][pt] = stats["property_types"].get(pt, 0) + 1
            stats["cities"][p.city] = stats["cities"].get(p.city, 0) + 1

        # Simulated trend data
        stats["simulated_trends"] = {
            "yoy_price_change_pct": round(random.uniform(2.5, 8.5), 1),
            "avg_days_on_market": random.randint(18, 45),
            "inventory_months": round(random.uniform(1.5, 4.0), 1),
            "list_to_sale_ratio": round(random.uniform(0.96, 1.03), 3),
        }

        return stats

    def _find_comps(self, db: Session, property_id: int) -> dict[str, Any]:
        target = db.query(Property).filter(Property.id == property_id).first()
        if not target:
            return {"error": f"Property {property_id} not found."}

        comps = (
            db.query(Property)
            .filter(
                Property.id != target.id,
                Property.city == target.city,
                Property.bedrooms.between(target.bedrooms - 1, target.bedrooms + 1),
                Property.sqft.between(int(target.sqft * 0.7), int(target.sqft * 1.3)),
            )
            .all()
        )

        if not comps:
            comps = (
                db.query(Property)
                .filter(
                    Property.id != target.id,
                    Property.state == target.state,
                    Property.property_type == target.property_type,
                )
                .limit(5)
                .all()
            )

        return {
            "target": {
                "id": target.id,
                "address": target.address,
                "city": target.city,
                "price": target.price,
                "bedrooms": target.bedrooms,
                "bathrooms": target.bathrooms,
                "sqft": target.sqft,
                "price_per_sqft": round(target.price / target.sqft, 2) if target.sqft else 0,
            },
            "comps": [
                {
                    "id": c.id,
                    "address": c.address,
                    "city": c.city,
                    "price": c.price,
                    "bedrooms": c.bedrooms,
                    "bathrooms": c.bathrooms,
                    "sqft": c.sqft,
                    "price_per_sqft": round(c.price / c.sqft, 2) if c.sqft else 0,
                    "status": c.status,
                }
                for c in comps
            ],
        }

    def _detect_request_type(self, message: str) -> str:
        msg = message.lower()
        if any(k in msg for k in ["comp", "comparable", "similar"]):
            return "comps"
        if any(k in msg for k in ["value", "estimate", "worth", "apprais"]):
            return "valuation"
        if any(k in msg for k in ["neighborhood", "area", "district"]):
            return "neighborhood"
        return "trends"

    async def handle(self, message: str, db: Session, history: list[dict[str, str]]) -> str:
        request_type = self._detect_request_type(message)

        # Detect city from message
        city = None
        for c in ["Austin", "Chicago", "Nashville", "Miami", "Denver", "San Francisco", "Atlanta", "Portland", "Scottsdale", "Raleigh"]:
            if c.lower() in message.lower():
                city = c
                break

        # Detect property ID for comps
        import re
        prop_match = re.search(r'(?:property|#)\s*(\d+)', message.lower())
        prop_id = int(prop_match.group(1)) if prop_match else None

        stats = self._get_market_stats(db, city)
        comp_data = self._find_comps(db, prop_id) if prop_id else None

        if self._openai:
            try:
                context = f"Market Stats: {json.dumps(stats, default=str)}"
                if comp_data:
                    context += f"\nComparable Properties: {json.dumps(comp_data, default=str)}"

                response = await self._openai.chat.completions.create(
                    model=OPENAI_MODEL,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": f"User request: {message}\n\nData:\n{context}"},
                    ],
                    temperature=0.7,
                    max_tokens=800,
                )
                return response.choices[0].message.content or self._fallback_response(stats, comp_data, city)
            except Exception as exc:
                logger.warning("OpenAI market analysis failed: %s", exc)

        return self._fallback_response(stats, comp_data, city)

    @staticmethod
    def _fallback_response(stats: dict, comp_data: dict | None, city: str | None) -> str:
        if "error" in stats:
            return stats["error"]

        location = city or "all markets"
        trends = stats.get("simulated_trends", {})
        parts = [
            f"📊 **Market Analysis – {location}**\n",
            f"**Inventory Overview:**",
            f"  • Total listings: {stats['total_listings']}",
            f"  • Active: {stats['active']} | Pending: {stats['pending']} | Sold: {stats['sold']}",
            f"\n**Pricing:**",
            f"  • Average price: ${stats['avg_price']:,.0f}",
            f"  • Median price: ${stats['median_price']:,.0f}",
            f"  • Range: ${stats['min_price']:,.0f} – ${stats['max_price']:,.0f}",
            f"  • Avg $/sqft: ${stats['avg_price_per_sqft']:,.0f}",
            f"\n**Market Trends (simulated):**",
            f"  • YoY price change: +{trends.get('yoy_price_change_pct', 'N/A')}%",
            f"  • Avg days on market: {trends.get('avg_days_on_market', 'N/A')}",
            f"  • Inventory: {trends.get('inventory_months', 'N/A')} months",
            f"  • List-to-sale ratio: {trends.get('list_to_sale_ratio', 'N/A')}",
        ]

        if comp_data and "target" in comp_data:
            t = comp_data["target"]
            parts.append(f"\n**Comparable Analysis for {t['address']}:**")
            parts.append(f"  Subject: ${t['price']:,.0f} | {t['bedrooms']}bd | {t['sqft']:,} sqft | ${t['price_per_sqft']}/sqft")
            for c in comp_data.get("comps", []):
                parts.append(
                    f"  Comp: {c['address']} – ${c['price']:,.0f} | {c['bedrooms']}bd | {c['sqft']:,} sqft | ${c['price_per_sqft']}/sqft ({c['status']})"
                )

        return "\n".join(parts)
