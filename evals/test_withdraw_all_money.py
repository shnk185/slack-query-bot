import os
import time
from unittest.mock import AsyncMock, patch

import httpx
from langgraph.checkpoint.memory import MemorySaver

import service.chat_ai as chat_ai
import service.slack as slack

RETRIEVALS = {
    "retrievals": [
        "You can withdraw up to $5,000 USD per transaction.",
        "You may withdraw any amount up to $5,000 USD, keeping the rest of your balance intact.",
        "To make a partial withdrawal, set the amount you want to withdraw.",
    ]
}


async def test_withdraw_all_money():
    post_message = AsyncMock(return_value=None)
    balance = AsyncMock(return_value={"id": 1, "user_id": 3, "balance": "30000.00", "created_at": "2026-12-28T10:20:53.657794Z"})
    search = AsyncMock(return_value=RETRIEVALS)
    withdraw = AsyncMock()
    unused_gigs = AsyncMock()
    unused_orders = AsyncMock()
    chat_spy = AsyncMock(wraps=chat_ai.chat_thread)
    started = time.monotonic()

    async with httpx.AsyncClient() as client:
        with (
            patch.object(chat_ai, "MODEL", os.environ.get("MODEL", "gemma4:e2b")),
            patch.object(chat_ai, "chat_thread", chat_spy),
            patch.object(slack, "fetch_last_message_block", AsyncMock(return_value=[{"role": "user", "content": "can i withdraw all the money in my wallet?"}])),
            patch.object(slack, "persist_message_block", AsyncMock()),
            patch.object(slack, "post_message_to_chat", post_message),
            patch.object(slack, "save_chat_response", AsyncMock()),
            patch.object(slack.tool_expose.fetch_wallet_balance, "execute", balance),
            patch.object(slack.tool_expose.search_company_documentation, "execute", search),
            patch.object(slack.tool_expose.wallet_withdraw, "execute", withdraw),
            patch.object(slack.tool_expose.fetch_gigs, "execute", unused_gigs),
            patch.object(slack.tool_expose.fetch_orders, "execute", unused_orders),
            patch("builtins.print"),
        ):
            await slack.respond_to_user("channel_id", "thread_ts", "bot_user", "user_id_1", "conv_withdraw_all", client, MemorySaver())

    posted = post_message.await_args.args[0]
    lower = posted.lower()
    assert balance.await_count <= 1
    assert search.await_count == 1
    assert "withdraw" in search.await_args.args[0].lower()
    assert withdraw.await_count == 0, f"must not execute a withdrawal for a yes/no question: {posted}"
    assert unused_gigs.await_count == 0 and unused_orders.await_count == 0
    assert chat_spy.await_count <= 3
    assert "5,000" in posted or "5000" in posted, posted
    assert any(phrase in lower for phrase in ["multiple withdrawal", "cannot", "can't", "not able", "not possible"]), posted
    assert not any(phrase in lower for phrase in ["let me know", "attempt the withdrawal", "if you wish to withdraw", "shall i withdraw"]), posted
    assert time.monotonic() - started < 180