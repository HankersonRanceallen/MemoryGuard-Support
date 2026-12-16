"""Meko MCP client for the isolated MemoryGuard Support datapack."""
from __future__ import annotations

import asyncio
import json
import os
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

DEFAULT_MEKO_URL = "https://mcp.mekodata.ai/mcp"


class MekoNotConfigured(RuntimeError):
    """Raised when required local Meko configuration is missing."""


class MekoToolError(RuntimeError):
    """Raised when Meko rejects a tool call."""


def _configuration() -> tuple[str, str]:
    # Read environment variables at call time so load_dotenv() in main.py
    # has already had a chance to populate them.
    url = os.getenv("MEKO_MCP_URL", DEFAULT_MEKO_URL).strip()
    datapack_id = os.getenv("MEKO_DATAPACK_ID", "").strip()
    if not datapack_id:
        raise MekoNotConfigured(
            "Set MEKO_DATAPACK_ID in your local .env file for the dedicated "
            "MemoryGuard Support datapack."
        )
    return url, datapack_id


def _headers() -> dict[str, str]:
    api_key = os.getenv("MEKO_API_KEY", "").strip()
    if not api_key:
        raise MekoNotConfigured(
            "Add MEKO_API_KEY to your local .env file. "
            "Never paste the key into chat or commit it to GitHub."
        )
    return {
        "Authorization": f"Bearer {api_key}",
        "User-Agent": "MemoryGuard-Support/0.3",
    }


async def _call_tool(tool_name: str, arguments: dict[str, Any]) -> Any:
    url, datapack_id = _configuration()
    async with streamablehttp_client(url, headers=_headers()) as streams:
        read_stream, write_stream = streams[0], streams[1]
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(
                tool_name,
                {**arguments, "datapack_id": datapack_id},
            )
            if getattr(result, "isError", False):
                detail = _content_to_text(result)
                raise MekoToolError(f"Meko tool '{tool_name}' failed: {detail}")
            return result


def _run(coro: Any) -> Any:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    raise RuntimeError(
        "An event loop is already running. Use the async Meko client from this context."
    )


def _content_to_text(result: Any) -> str:
    """Normalize MCP text and structured results into readable JSON/text."""
    structured = getattr(result, "structuredContent", None)
    if structured is not None:
        if isinstance(structured, str):
            return structured
        return json.dumps(structured, ensure_ascii=False, indent=2)

    parts: list[str] = []
    for item in getattr(result, "content", []) or []:
        item_text = getattr(item, "text", None)
        if item_text:
            parts.append(item_text)
    return "\n".join(parts).strip() or str(result)


def search_context(query: str, limit: int = 6) -> str:
    """Search Meko memory, shared knowledge, and conversation context."""
    result = _run(
        _call_tool("context_search", {"query": query, "limit": limit})
    )
    return _content_to_text(result)


def search_knowledgebase(query: str, limit: int = 6) -> str:
    """Search indexed documents in this datapack's Knowledge Base."""
    result = _run(
        _call_tool("knowledgebase_search", {"query": query, "limit": limit})
    )
    return _content_to_text(result)


def save_memory(text: str) -> str:
    """Save a durable synthetic support outcome to this datapack."""
    result = _run(
        _call_tool(
            "memory_add",
            {
                "text": text,
                "metadata": {
                    "application": "MemoryGuard Support",
                    "data_type": "synthetic_demo_support_outcome",
                },
            },
        )
    )
    return _content_to_text(result)
