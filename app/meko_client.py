
"""Minimal Meko MCP client for MemoryGuard Support.

Uses the official MCP Python SDK over Streamable HTTP. The datapack ID is
explicitly configured so calls target only the dedicated MemoryGuard datapack.
"""
from __future__ import annotations

import os
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

MEKO_URL = os.getenv("MEKO_MCP_URL", "https://mcp.mekodata.ai/mcp")
MEKO_DATAPACK_ID = os.getenv("MEKO_DATAPACK_ID", "")


class MekoNotConfigured(RuntimeError):
    pass


def _headers() -> dict[str, str]:
    api_key = os.getenv("MEKO_API_KEY", "").strip()
    if not api_key:
        raise MekoNotConfigured(
            "Meko is not connected yet. Add MEKO_API_KEY to your local .env file."
        )
    return {
        "Authorization": f"Bearer {api_key}",
        "User-Agent": "MemoryGuard-Support/0.1",
    }


async def _call_tool(tool_name: str, arguments: dict[str, Any]) -> Any:
    if not MEKO_DATAPACK_ID:
        raise MekoNotConfigured(
            "Set MEKO_DATAPACK_ID in .env to your MemoryGuard Support datapack ID."
        )
    headers = _headers()
    async with streamablehttp_client(MEKO_URL, headers=headers) as streams:
        read_stream, write_stream = streams[0], streams[1]
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(
                tool_name,
                {**arguments, "datapack_id": MEKO_DATAPACK_ID},
            )
            if getattr(result, "isError", False):
                raise RuntimeError(f"Meko tool {tool_name} returned an error.")
            return result


def _run(coro):
    import asyncio
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    raise RuntimeError(
        "An event loop is already running. Call the async Meko function directly."
    )


def _content_to_text(result: Any) -> str:
    parts = []
    for item in getattr(result, "content", []) or []:
        if getattr(item, "text", None):
            parts.append(item.text)
    return "\n".join(parts).strip() or str(result)


def search_context(query: str) -> str:
    """Search memories, shared knowledge, and saved conversations in this datapack."""
    result = _run(_call_tool("context_search", {"query": query, "limit": 6}))
    return _content_to_text(result)


def save_memory(text: str) -> str:
    """Save a concise, synthetic support outcome as a Meko memory."""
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
