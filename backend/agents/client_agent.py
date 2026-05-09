from __future__ import annotations

import json
import logging
from typing import Any

from sqlalchemy.orm import Session
from openai import AsyncOpenAI

from config import OPENAI_API_KEY, OPENAI_MODEL
from models.database import Client, Property

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a client relationship manager for a real estate brokerage.
You help manage client profiles, match clients with properties, and draft personalized communications.
Be professional, warm, and attentive to each client's specific needs and preferences."""


class ClientAgent:
    def __init__(self) -> None:
        self._openai: AsyncOpenAI | None = None
        if OPENAI_API_KEY:
            self._openai = AsyncOpenAI(api_key=OPENAI_API_KEY)

    def _detect_action(self, message: str) -> str:
        msg = message.lower()
        if any(k in msg for k in ["match", "recommend", "suitable", "fit"]):
            return "match"
        if any(k in msg for k in ["email", "draft", "write", "follow up", "communication", "message"]):
            return "draft_email"
        if any(k in msg for k in ["summary", "summarize", "history", "overview"]):
            return "summary"
        if any(k in msg for k in ["list client", "show client", "all client"]):
            return "list"
        return "general"

    def _get_clients(self, db: Session) -> list[Client]:
        return db.query(Client).filter(Client.status == "active").all()

    def _find_client_by_name(self, db: Session, message: str) -> Client | None:
        clients = db.query(Client).all()
        msg = message.lower()
        for c in clients:
            if c.first_name.lower() in msg or c.last_name.lower() in msg:
                return c
        return None

    def _match_client_to_properties(self, db: Session, client: Client) -> list[Property]:
        q = db.query(Property).filter(Property.status == "active")
        if client.budget_min:
            q = q.filter(Property.price >= client.budget_min)
        if client.budget_max:
            q = q.filter(Property.price <= client.budget_max)
        if client.bedrooms_min:
            q = q.filter(Property.bedrooms >= client.bedrooms_min)
        if client.bathrooms_min:
            q = q.filter(Property.bathrooms >= client.bathrooms_min)
        if client.sqft_min:
            q = q.filter(Property.sqft >= client.sqft_min)

        results = q.all()

        # Filter by preferred locations
        if client.preferred_locations:
            location_matches = [
                p for p in results if p.city in client.preferred_locations
            ]
            if location_matches:
                results = location_matches

        # Filter by preferred property types
        if client.preferred_property_types:
            type_matches = [
                p for p in results if p.property_type in client.preferred_property_types
            ]
            if type_matches:
                results = type_matches

        return results

    def _format_client(self, c: Client) -> str:
        return (
            f"👤 **{c.first_name} {c.last_name}** (ID: {c.id})\n"
            f"   Email: {c.email} | Phone: {c.phone}\n"
            f"   Type: {c.client_type.title()} | Status: {c.status.title()}\n"
            f"   Budget: ${c.budget_min:,.0f} – ${c.budget_max:,.0f}\n"
            f"   Preferred: {', '.join(c.preferred_locations or [])} | "
            f"{', '.join(t.replace('_', ' ').title() for t in (c.preferred_property_types or []))}\n"
            f"   Min: {c.bedrooms_min or '-'} bd / {c.bathrooms_min or '-'} ba / {c.sqft_min or '-'} sqft\n"
            f"   Notes: {c.notes}"
        ) if c.budget_min and c.budget_max else (
            f"👤 **{c.first_name} {c.last_name}** (ID: {c.id})\n"
            f"   Email: {c.email} | Phone: {c.phone}\n"
            f"   Type: {c.client_type.title()} | Status: {c.status.title()}\n"
            f"   Notes: {c.notes}"
        )

    async def handle(self, message: str, db: Session, history: list[dict[str, str]]) -> str:
        action = self._detect_action(message)

        if action == "list":
            clients = self._get_clients(db)
            if not clients:
                return "No active clients found."
            parts = [f"**Active Clients ({len(clients)}):**\n"]
            parts.extend(self._format_client(c) for c in clients)
            return "\n\n".join(parts)

        if action == "match":
            client = self._find_client_by_name(db, message)
            if not client:
                clients = self._get_clients(db)
                parts = ["I couldn't identify a specific client. Here are active clients:\n"]
                parts.extend(f"  • {c.first_name} {c.last_name}" for c in clients)
                parts.append("\nPlease mention a client name to find matching properties.")
                return "\n".join(parts)

            matches = self._match_client_to_properties(db, client)
            if not matches:
                return f"No active properties currently match {client.first_name} {client.last_name}'s criteria. Consider broadening the search parameters."

            parts = [f"**Property Matches for {client.first_name} {client.last_name}:**\n"]
            parts.append(f"Criteria: ${client.budget_min:,.0f}–${client.budget_max:,.0f}, {client.bedrooms_min}+ bd, {', '.join(client.preferred_locations or [])}\n" if client.budget_min else "")
            for p in matches:
                parts.append(
                    f"🏠 {p.address}, {p.city}, {p.state} – ${p.price:,.0f}\n"
                    f"   {p.bedrooms}bd/{p.bathrooms}ba | {p.sqft:,} sqft | {p.property_type.replace('_', ' ').title()}"
                )

            if self._openai:
                try:
                    match_data = [{"address": p.address, "city": p.city, "price": p.price, "beds": p.bedrooms} for p in matches]
                    resp = await self._openai.chat.completions.create(
                        model=OPENAI_MODEL,
                        messages=[
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": f"Client: {client.first_name} {client.last_name}, notes: {client.notes}\nMatches: {json.dumps(match_data)}\nProvide a brief personalized recommendation highlighting why each property is a good fit."},
                        ],
                        temperature=0.7,
                        max_tokens=500,
                    )
                    ai_insight = resp.choices[0].message.content
                    if ai_insight:
                        parts.append(f"\n💡 **AI Recommendation:**\n{ai_insight}")
                except Exception as exc:
                    logger.warning("OpenAI client match failed: %s", exc)

            return "\n\n".join(parts)

        if action == "draft_email":
            client = self._find_client_by_name(db, message)
            client_info = f"{client.first_name} {client.last_name} ({client.client_type}): {client.notes}" if client else "a real estate client"

            if self._openai:
                try:
                    resp = await self._openai.chat.completions.create(
                        model=OPENAI_MODEL,
                        messages=[
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": f"Draft a professional follow-up email for {client_info}.\nContext: {message}"},
                        ],
                        temperature=0.7,
                        max_tokens=500,
                    )
                    return f"📧 **Draft Email:**\n\n{resp.choices[0].message.content}"
                except Exception as exc:
                    logger.warning("OpenAI email draft failed: %s", exc)

            name = f"{client.first_name}" if client else "valued client"
            return (
                f"📧 **Draft Follow-Up Email:**\n\n"
                f"Subject: Following Up on Your Real Estate Search\n\n"
                f"Dear {name},\n\n"
                f"Thank you for your continued interest in finding the perfect property. "
                f"I wanted to reach out to share some exciting new listings that match your criteria.\n\n"
                f"I'd love to schedule a time to discuss these options and answer any questions you may have. "
                f"Please let me know your availability for a call or showing.\n\n"
                f"Best regards,\nYour AI Real Estate Broker"
            )

        if action == "summary":
            client = self._find_client_by_name(db, message)
            if client:
                return self._format_client(client)
            clients = self._get_clients(db)
            parts = [f"**Client Portfolio Summary ({len(clients)} active clients):**\n"]
            buyers = [c for c in clients if c.client_type in ("buyer", "both")]
            sellers = [c for c in clients if c.client_type in ("seller", "both")]
            parts.append(f"  • Buyers: {len(buyers)}")
            parts.append(f"  • Sellers: {len(sellers)}")
            parts.append("\n**Client List:**")
            parts.extend(f"  • {c.first_name} {c.last_name} – {c.client_type.title()}" for c in clients)
            return "\n".join(parts)

        # General client query
        clients = self._get_clients(db)
        if self._openai:
            try:
                client_data = [{"name": f"{c.first_name} {c.last_name}", "type": c.client_type, "notes": c.notes} for c in clients]
                resp = await self._openai.chat.completions.create(
                    model=OPENAI_MODEL,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": f"Client roster: {json.dumps(client_data)}\nUser question: {message}"},
                    ],
                    temperature=0.7,
                    max_tokens=500,
                )
                return resp.choices[0].message.content or "I can help with client management. Try asking to list clients, match a client with properties, or draft an email."
            except Exception:
                pass

        return "I can help with client management. Try:\n• 'List all clients'\n• 'Match Sarah with properties'\n• 'Draft a follow-up email for Marcus'\n• 'Show client summary'"
