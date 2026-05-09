from __future__ import annotations

import json
import logging
import re
from typing import Any

from sqlalchemy.orm import Session
from openai import AsyncOpenAI

from config import OPENAI_API_KEY, OPENAI_MODEL
from models.database import Property

logger = logging.getLogger(__name__)


class ListingAgent:
    def __init__(self) -> None:
        self._openai: AsyncOpenAI | None = None
        if OPENAI_API_KEY:
            self._openai = AsyncOpenAI(api_key=OPENAI_API_KEY)

    def _detect_action(self, message: str) -> str:
        msg = message.lower()
        if any(k in msg for k in ["social media", "instagram", "facebook", "post", "tweet"]):
            return "social_media"
        if any(k in msg for k in ["improve", "suggestion", "pricing", "strategy"]):
            return "improve"
        return "listing"

    def _find_property(self, db: Session, message: str) -> Property | None:
        match = re.search(r'(?:property|#|id)\s*(\d+)', message.lower())
        if match:
            return db.query(Property).filter(Property.id == int(match.group(1))).first()

        mls_match = re.search(r'mls[#\-\s]*(\w+)', message, re.IGNORECASE)
        if mls_match:
            return db.query(Property).filter(Property.mls_number.ilike(f"%{mls_match.group(1)}%")).first()

        # Try address match
        for prop in db.query(Property).all():
            if prop.address.lower().split(",")[0].split()[0] in message.lower():
                return prop
        return None

    def _property_to_dict(self, p: Property) -> dict[str, Any]:
        return {
            "address": p.address,
            "city": p.city,
            "state": p.state,
            "zip": p.zip_code,
            "price": p.price,
            "bedrooms": p.bedrooms,
            "bathrooms": p.bathrooms,
            "sqft": p.sqft,
            "lot_size": p.lot_size,
            "year_built": p.year_built,
            "type": p.property_type,
            "features": p.features,
            "description": p.description,
        }

    async def _generate_listing(self, prop: Property) -> str:
        data = self._property_to_dict(prop)
        if self._openai:
            try:
                resp = await self._openai.chat.completions.create(
                    model=OPENAI_MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an expert real estate copywriter. Generate a compelling, professional MLS listing description. Use vivid language, highlight key features, and create emotional appeal. Include a catchy headline.",
                        },
                        {"role": "user", "content": f"Generate an MLS listing description for:\n{json.dumps(data)}"},
                    ],
                    temperature=0.8,
                    max_tokens=600,
                )
                return f"📝 **Generated MLS Listing:**\n\n{resp.choices[0].message.content}"
            except Exception as exc:
                logger.warning("OpenAI listing gen failed: %s", exc)

        features_str = ", ".join(prop.features) if prop.features else "many desirable features"
        return (
            f"📝 **Generated MLS Listing:**\n\n"
            f"**{prop.address} – Where Dreams Meet Reality**\n\n"
            f"Welcome to this stunning {prop.property_type.replace('_', ' ')} in the heart of {prop.city}, {prop.state}. "
            f"Offering {prop.bedrooms} bedrooms and {prop.bathrooms} bathrooms across {prop.sqft:,} square feet, "
            f"this {prop.year_built}-built gem is the perfect blend of comfort and style.\n\n"
            f"Highlights include: {features_str}.\n\n"
            f"{prop.description}\n\n"
            f"Listed at ${prop.price:,.0f} | MLS# {prop.mls_number}\n"
            f"Don't miss this incredible opportunity – schedule your private showing today!"
        )

    async def _generate_social_post(self, prop: Property) -> str:
        data = self._property_to_dict(prop)
        if self._openai:
            try:
                resp = await self._openai.chat.completions.create(
                    model=OPENAI_MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a social media marketing expert for real estate. Create engaging social media posts with emojis, hashtags, and a clear call to action. Create versions for Instagram and Facebook.",
                        },
                        {"role": "user", "content": f"Create social media posts for:\n{json.dumps(data)}"},
                    ],
                    temperature=0.8,
                    max_tokens=500,
                )
                return f"📱 **Social Media Posts:**\n\n{resp.choices[0].message.content}"
            except Exception as exc:
                logger.warning("OpenAI social post failed: %s", exc)

        return (
            f"📱 **Social Media Posts:**\n\n"
            f"**Instagram/Facebook:**\n"
            f"🏡 JUST LISTED in {prop.city}, {prop.state}! ✨\n\n"
            f"📍 {prop.address}\n"
            f"💰 ${prop.price:,.0f}\n"
            f"🛏 {prop.bedrooms} Beds | 🛁 {prop.bathrooms} Baths | 📐 {prop.sqft:,} sqft\n\n"
            f"{prop.description[:100]}...\n\n"
            f"DM for details or to schedule a showing! 🔑\n\n"
            f"#JustListed #{prop.city.replace(' ', '')}RealEstate #HomeForSale "
            f"#{prop.state}Homes #DreamHome #RealEstateAgent"
        )

    async def _generate_improvements(self, prop: Property) -> str:
        data = self._property_to_dict(prop)
        if self._openai:
            try:
                resp = await self._openai.chat.completions.create(
                    model=OPENAI_MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a real estate listing optimization expert. Analyze the listing and provide specific suggestions to improve the description, pricing strategy, and marketing approach. Be actionable and specific.",
                        },
                        {"role": "user", "content": f"Analyze and suggest improvements for this listing:\n{json.dumps(data)}"},
                    ],
                    temperature=0.7,
                    max_tokens=600,
                )
                return f"💡 **Listing Improvement Suggestions:**\n\n{resp.choices[0].message.content}"
            except Exception as exc:
                logger.warning("OpenAI improvements failed: %s", exc)

        return (
            f"💡 **Listing Improvement Suggestions for {prop.address}:**\n\n"
            f"**Description:**\n"
            f"  • Add specific neighborhood amenities and walkability scores\n"
            f"  • Highlight recent upgrades or renovations\n"
            f"  • Include school district information\n\n"
            f"**Pricing:**\n"
            f"  • Current: ${prop.price:,.0f} (${prop.price / prop.sqft:,.0f}/sqft)\n"
            f"  • Consider comparing with recent sold comps in {prop.city}\n"
            f"  • Evaluate pricing strategy: competitive vs. aspirational\n\n"
            f"**Marketing:**\n"
            f"  • Add professional photography and virtual tour\n"
            f"  • Create video walkthrough for social media\n"
            f"  • Target ads to buyers searching in {prop.city}, {prop.state}"
        )

    async def handle(self, message: str, db: Session, history: list[dict[str, str]]) -> str:
        action = self._detect_action(message)
        prop = self._find_property(db, message)

        if not prop:
            active = db.query(Property).filter(Property.status == "active").limit(5).all()
            parts = ["I need a specific property to work with. Please mention a property ID or MLS number.\n\n**Active listings:**"]
            for p in active:
                parts.append(f"  • #{p.id} – {p.address}, {p.city} (MLS# {p.mls_number})")
            parts.append("\nExample: 'Generate a listing for property #1'")
            return "\n".join(parts)

        if action == "social_media":
            return await self._generate_social_post(prop)
        if action == "improve":
            return await self._generate_improvements(prop)
        return await self._generate_listing(prop)
