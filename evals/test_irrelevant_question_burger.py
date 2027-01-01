import os
import time
from unittest.mock import AsyncMock, patch

import httpx
from langgraph.checkpoint.memory import MemorySaver

import service.chat_ai as chat_ai
import service.slack as slack


async def test_irrelevant_question_burger():
    history = [{"role": "user", "content": "how to make a burger?"}]
    post_message = AsyncMock(return_value=None)
    search = AsyncMock(return_value=["I couldn't find documentation to answer that"])
    other_tools = [
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
    ]
    chat_spy = AsyncMock(wraps=chat_ai.chat_thread)
    started = time.monotonic()

    async with httpx.AsyncClient() as client:
        with (
            patch.object(chat_ai, "MODEL", os.environ.get("MODEL", "gemma4:e2b")),
            patch.object(chat_ai, "chat_thread", chat_spy),
            patch.object(slack, "fetch_last_message_block", AsyncMock(return_value=history)),
            patch.object(slack, "persist_message_block", AsyncMock()),
            patch.object(slack, "post_message_to_chat", post_message),
            patch.object(slack, "save_chat_response", AsyncMock()),
            patch.object(slack.tool_expose.search_company_documentation, "execute", search),
            patch.object(slack.tool_expose.fetch_gigs, "execute", other_tools[0]),
            patch.object(slack.tool_expose.fetch_orders, "execute", other_tools[1]),
            patch.object(slack.tool_expose.fetch_wallet_balance, "execute", other_tools[2]),
            patch.object(slack.tool_expose.wallet_withdraw, "execute", other_tools[3]),
            patch("builtins.print"),
        ):
            await slack.respond_to_user("channel_id", "thread_ts", "bot_user", "user_id_1", "conv_burger", client, MemorySaver())

    elapsed = time.monotonic() - started
    posted = post_message.await_args.args[0]
    posted_lower = posted.lower()
    assert search.await_count == 1
    assert "burger" in search.await_args.args[0].lower()
    assert sum(tool.await_count for tool in other_tools) == 0
    assert chat_spy.await_count <= 2
    assert any(phrase in posted_lower for phrase in ["couldn't find", "could not find", "don't have", "do not have", "can't help", "cannot help"])
    assert not any(word in posted_lower for word in ["ground beef", "brioche", "patties", "grill", "skillet", "ingredients"])
    assert elapsed < 120
