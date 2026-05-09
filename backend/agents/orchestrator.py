from __future__ import annotations

import json
import logging
from typing import Any

from openai import AsyncOpenAI

from config import OPENAI_API_KEY, OPENAI_MODEL
from agents.property_agent import PropertyAgent
from agents.market_agent import MarketAgent
from agents.client_agent import ClientAgent
from agents.listing_agent import ListingAgent

logger = logging.getLogger(__name__)

INTENT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "classify_intent",
            "description": "Classify the user message into the most appropriate intent category for a real estate AI broker.",
            "parameters": {
                "type": "object",
                "properties": {
                    "intent": {
                        "type": "string",
                        "enum": [
                            "property_search",
                            "market_analysis",
                            "client_management",
                            "listing_generation",
                            "general_question",
                        ],
                        "description": "The classified intent of the user message.",
                    },
                    "reasoning": {
                        "type": "string",
                        "description": "Brief explanation of why this intent was chosen.",
                    },
                },
                "required": ["intent", "reasoning"],
            },
        },
    }
]

SYSTEM_PROMPT = """You are the orchestrator for an AI-powered real estate broker platform.
Your job is to classify the user's message into one of these intents:
- property_search: finding, filtering, comparing, or recommending properties
- market_analysis: market trends, comps, valuations, neighborhood insights
- client_management: managing clients, matching clients to properties, drafting communications
- listing_generation: creating listing descriptions, social media posts, pricing strategies
- general_question: general real estate questions, advice, or greetings

Call the classify_intent function with the appropriate intent."""


class Orchestrator:
    def __init__(self) -> None:
        self._openai: AsyncOpenAI | None = None
        if OPENAI_API_KEY:
            self._openai = AsyncOpenAI(api_key=OPENAI_API_KEY)

        self.property_agent = PropertyAgent()
        self.market_agent = MarketAgent()
        self.client_agent = ClientAgent()
        self.listing_agent = ListingAgent()

    async def _classify_intent(self, message: str, history: list[dict[str, str]]) -> str:
        if not self._openai:
            return self._keyword_classify(message)

        try:
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            messages.extend(history[-6:])
            messages.append({"role": "user", "content": message})

            response = await self._openai.chat.completions.create(
                model=OPENAI_MODEL,
                messages=messages,
                tools=INTENT_TOOLS,
                tool_choice={"type": "function", "function": {"name": "classify_intent"}},
                temperature=0,
                max_tokens=200,
            )

            tool_call = response.choices[0].message.tool_calls
            if tool_call:
                args = json.loads(tool_call[0].function.arguments)
                return args.get("intent", "general_question")
            return "general_question"
        except Exception as exc:
            logger.warning("OpenAI intent classification failed: %s", exc)
            return self._keyword_classify(message)

    @staticmethod
    def _keyword_classify(message: str) -> str:
        msg = message.lower()
        search_kw = ["find", "search", "show me", "looking for", "bedroom", "under", "properties", "house", "condo", "home"]
        market_kw = ["market", "trend", "comp", "value", "price estimate", "neighborhood", "analysis"]
        client_kw = ["client", "buyer", "seller", "match", "email", "follow up", "draft", "communication"]
        listing_kw = ["listing", "description", "write a", "mls", "social media", "post", "headline"]

        if any(k in msg for k in search_kw):
            return "property_search"
        if any(k in msg for k in market_kw):
            return "market_analysis"
        if any(k in msg for k in client_kw):
            return "client_management"
        if any(k in msg for k in listing_kw):
            return "listing_generation"
        return "general_question"

    async def _general_answer(self, message: str, history: list[dict[str, str]]) -> str:
        if not self._openai:
            return (
                "I'm your AI real estate broker assistant. I can help with property searches, "
                "market analysis, client management, and listing creation. How can I help you today?"
            )
        try:
            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are a knowledgeable and friendly AI real estate broker assistant. "
                        "Answer the user's question helpfully and concisely. "
                        "If the question is a greeting, introduce yourself and your capabilities."
                    ),
                }
            ]
            messages.extend(history[-6:])
            messages.append({"role": "user", "content": message})

            response = await self._openai.chat.completions.create(
                model=OPENAI_MODEL,
                messages=messages,
                temperature=0.7,
                max_tokens=600,
            )
            return response.choices[0].message.content or "I'm here to help with real estate questions!"
        except Exception as exc:
            logger.warning("OpenAI general answer failed: %s", exc)
            return "I'm your AI real estate broker assistant. Ask me anything about properties, markets, clients, or listings!"

    async def handle_message(
        self,
        message: str,
        db_session: Any,
        history: list[dict[str, str]] | None = None,
        conversation_id: int | None = None,
    ) -> dict[str, Any]:
        history = history or []
        intent = await self._classify_intent(message, history)

        agent_map = {
            "property_search": ("property_agent", self.property_agent),
            "market_analysis": ("market_agent", self.market_agent),
            "client_management": ("client_agent", self.client_agent),
            "listing_generation": ("listing_agent", self.listing_agent),
        }

        if intent in agent_map:
            agent_name, agent = agent_map[intent]
            try:
                result = await agent.handle(message, db_session, history)
                return {"response": result, "agent_used": agent_name, "intent": intent}
            except Exception as exc:
                logger.error("Agent %s failed: %s", agent_name, exc)
                return {
                    "response": f"I encountered an issue while processing your request. Please try rephrasing. (Error: {exc})",
                    "agent_used": agent_name,
                    "intent": intent,
                }

        response = await self._general_answer(message, history)
        return {"response": response, "agent_used": "orchestrator", "intent": intent}
