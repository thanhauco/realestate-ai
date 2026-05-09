from __future__ import annotations

import json
import logging
from typing import Any

from sqlalchemy.orm import Session
from openai import AsyncOpenAI

from config import OPENAI_API_KEY, OPENAI_MODEL
from models.database import Property

logger = logging.getLogger(__name__)

FILTER_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_properties",
            "description": "Parse natural language into structured property search filters.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name to filter by."},
                    "state": {"type": "string", "description": "Two-letter state code."},
                    "min_price": {"type": "number", "description": "Minimum price."},
                    "max_price": {"type": "number", "description": "Maximum price."},
                    "bedrooms_min": {"type": "integer", "description": "Minimum bedrooms."},
                    "bathrooms_min": {"type": "number", "description": "Minimum bathrooms."},
                    "property_type": {
                        "type": "string",
                        "enum": ["single_family", "condo", "townhouse", "multi_family", "land"],
                    },
                    "sqft_min": {"type": "integer", "description": "Minimum square footage."},
                    "status": {
                        "type": "string",
                        "enum": ["active", "pending", "sold", "withdrawn"],
                    },
                },
            },
        },
    }
]

SYSTEM_PROMPT = """You are a real estate property search specialist. Parse the user's natural language
query into structured search filters by calling the search_properties function.
Extract any mentioned cities, price ranges, bedroom/bathroom counts, property types, and square footage requirements.
If the user doesn't mention a status filter, default to active listings only."""


def _format_property(p: Property) -> str:
    return (
        f"🏠 **{p.address}**\n"
        f"   {p.city}, {p.state} {p.zip_code}\n"
        f"   💰 ${p.price:,.0f} | 🛏 {p.bedrooms} bd | 🛁 {p.bathrooms} ba | 📐 {p.sqft:,} sqft\n"
        f"   Type: {p.property_type.replace('_', ' ').title()} | Status: {p.status.title()}\n"
        f"   Year Built: {p.year_built} | MLS#: {p.mls_number}\n"
        f"   {p.description[:150]}{'...' if len(p.description) > 150 else ''}\n"
        f"   Features: {', '.join(p.features) if p.features else 'N/A'}"
    )


def _format_comparison(properties: list[Property]) -> str:
    if not properties:
        return "No properties to compare."
    header = "| Feature | " + " | ".join(f"#{p.id}" for p in properties) + " |\n"
    header += "|---|" + "|".join(["---"] * len(properties)) + "|\n"
    rows = [
        ("Address", [p.address for p in properties]),
        ("City", [f"{p.city}, {p.state}" for p in properties]),
        ("Price", [f"${p.price:,.0f}" for p in properties]),
        ("Beds/Baths", [f"{p.bedrooms}bd/{p.bathrooms}ba" for p in properties]),
        ("Sqft", [f"{p.sqft:,}" for p in properties]),
        ("Year Built", [str(p.year_built) for p in properties]),
        ("Type", [p.property_type.replace("_", " ").title() for p in properties]),
        ("Status", [p.status.title() for p in properties]),
    ]
    for label, values in rows:
        header += f"| {label} | " + " | ".join(values) + " |\n"
    return header


class PropertyAgent:
    def __init__(self) -> None:
        self._openai: AsyncOpenAI | None = None
        if OPENAI_API_KEY:
            self._openai = AsyncOpenAI(api_key=OPENAI_API_KEY)

    async def _parse_filters(self, message: str) -> dict[str, Any]:
        if not self._openai:
            return self._keyword_parse(message)
        try:
            response = await self._openai.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": message},
                ],
                tools=FILTER_TOOLS,
                tool_choice={"type": "function", "function": {"name": "search_properties"}},
                temperature=0,
                max_tokens=300,
            )
            tc = response.choices[0].message.tool_calls
            if tc:
                return json.loads(tc[0].function.arguments)
            return {}
        except Exception as exc:
            logger.warning("OpenAI filter parse failed: %s", exc)
            return self._keyword_parse(message)

    @staticmethod
    def _keyword_parse(message: str) -> dict[str, Any]:
        filters: dict[str, Any] = {}
        msg = message.lower()

        cities = ["austin", "chicago", "nashville", "miami", "denver", "san francisco", "atlanta", "portland", "scottsdale", "raleigh"]
        for c in cities:
            if c in msg:
                filters["city"] = c.title()
                break

        types = {"condo": "condo", "townhouse": "townhouse", "single family": "single_family", "land": "land", "multi family": "multi_family"}
        for k, v in types.items():
            if k in msg:
                filters["property_type"] = v
                break

        import re
        price_under = re.search(r'under\s*\$?([\d,]+)', msg)
        if price_under:
            filters["max_price"] = float(price_under.group(1).replace(",", ""))
        price_range = re.search(r'\$?([\d,]+)\s*(?:to|-)\s*\$?([\d,]+)', msg)
        if price_range:
            filters["min_price"] = float(price_range.group(1).replace(",", ""))
            filters["max_price"] = float(price_range.group(2).replace(",", ""))

        beds = re.search(r'(\d+)\s*(?:bed|br|bedroom)', msg)
        if beds:
            filters["bedrooms_min"] = int(beds.group(1))

        baths = re.search(r'(\d+\.?\d*)\s*(?:bath|ba|bathroom)', msg)
        if baths:
            filters["bathrooms_min"] = float(baths.group(1))

        return filters

    def _query_properties(self, db: Session, filters: dict[str, Any]) -> list[Property]:
        q = db.query(Property)
        if "city" in filters:
            q = q.filter(Property.city.ilike(f"%{filters['city']}%"))
        if "state" in filters:
            q = q.filter(Property.state == filters["state"].upper())
        if "min_price" in filters:
            q = q.filter(Property.price >= filters["min_price"])
        if "max_price" in filters:
            q = q.filter(Property.price <= filters["max_price"])
        if "bedrooms_min" in filters:
            q = q.filter(Property.bedrooms >= filters["bedrooms_min"])
        if "bathrooms_min" in filters:
            q = q.filter(Property.bathrooms >= filters["bathrooms_min"])
        if "property_type" in filters:
            q = q.filter(Property.property_type == filters["property_type"])
        if "sqft_min" in filters:
            q = q.filter(Property.sqft >= filters["sqft_min"])
        if "status" in filters:
            q = q.filter(Property.status == filters["status"])
        else:
            q = q.filter(Property.status == "active")
        return q.order_by(Property.price.asc()).all()

    async def _generate_summary(self, message: str, properties: list[Property], filters: dict) -> str:
        if not self._openai or not properties:
            return ""
        try:
            prop_data = [
                {"address": p.address, "city": p.city, "price": p.price, "beds": p.bedrooms, "baths": p.bathrooms, "sqft": p.sqft}
                for p in properties[:8]
            ]
            response = await self._openai.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful real estate agent. Provide a brief, friendly summary of the search results. Highlight the best matches and any notable features.",
                    },
                    {
                        "role": "user",
                        "content": f"User asked: {message}\nFilters applied: {json.dumps(filters)}\nResults: {json.dumps(prop_data)}",
                    },
                ],
                temperature=0.7,
                max_tokens=300,
            )
            return response.choices[0].message.content or ""
        except Exception:
            return ""

    async def handle(self, message: str, db: Session, history: list[dict[str, str]]) -> str:
        filters = await self._parse_filters(message)
        properties = self._query_properties(db, filters)

        if not properties:
            all_active = db.query(Property).filter(Property.status == "active").all()
            if filters and all_active:
                parts = [f"No properties matched your specific criteria ({filters}). Here are all active listings:\n"]
                parts.extend(_format_property(p) for p in all_active)
                return "\n\n".join(parts)
            return "No properties found matching your criteria. Try broadening your search or ask me to show all listings."

        summary = await self._generate_summary(message, properties, filters)
        parts = []
        if summary:
            parts.append(summary)
        parts.append(f"**Found {len(properties)} matching properties:**\n")
        parts.extend(_format_property(p) for p in properties)
        return "\n\n".join(parts)
