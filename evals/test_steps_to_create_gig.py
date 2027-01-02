import os
import time
from unittest.mock import AsyncMock, patch

import httpx
from langgraph.checkpoint.memory import MemorySaver

import service.chat_ai as chat_ai
import service.slack as slack

async def test_steps_to_create_gig():
    post_message = AsyncMock(return_value=None)
    search = AsyncMock(wraps=slack.tool_expose.search_company_documentation.execute)
    other_tools = [AsyncMock() for _ in range(4)]
    chat_spy = AsyncMock(wraps=chat_ai.chat_thread)
    started = time.monotonic()

    async with httpx.AsyncClient() as client:
        with (
            patch.object(chat_ai, "MODEL", os.environ.get("MODEL", "gemma4:e2b")),
            patch.object(chat_ai, "chat_thread", chat_spy),
            patch.object(slack, "fetch_last_message_block", AsyncMock(return_value=[{"role": "user", "content": "tell me steps to create a gig"}])),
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
            await slack.respond_to_user("channel_id", "thread_ts", "bot_user", "user_id_1", "conv_gig_steps", client, MemorySaver())

    posted = post_message.await_args.args[0]
    lower = posted.lower().replace("&gt;", ">").replace("*", "")
    assert search.await_count == 1, posted
    assert "gig" in search.await_args.args[0].lower()
    assert sum(tool.await_count for tool in other_tools) == 0
    assert chat_spy.await_count <= 2, chat_spy.await_count
    assert "my business > gigs > create a new gig" in lower
    for token in ["step 1", "step 2", "step 3", "step 4", "step 5", "step 6",
                  "basic", "standard", "premium", "toggle", "1,200",
                  "required", "at least one image", "three images", "w-9", "phone verification"]:
        assert token in lower, f"missing {token} in: {posted}"
    assert time.monotonic() - started < 240