import os
import time
from unittest.mock import AsyncMock, patch

import httpx
from langgraph.checkpoint.memory import MemorySaver

import service.chat_ai as chat_ai
import service.slack as slack

RETRIEVALS = {
    "retrievals": [
        "If you chose to cancel your subscription, you are eligible for a refund if you cancel within 48 hours of your last plan payment. To receive a refund, please contact customer support within 48 hours.",
        "Test gig portal Balance consists of funds from order cancellations or refunds on purchases you made as a client. These funds can be refunded to your original payment method or used to place new orders on Test gig portal. They cannot be withdrawn.",
    ]
}


async def test_refund_request():
    post_message = AsyncMock(return_value=None)
    search = AsyncMock(return_value=RETRIEVALS)
    withdraw = AsyncMock()
    balance = AsyncMock()
    unused_gigs = AsyncMock()
    unused_orders = AsyncMock()
    chat_spy = AsyncMock(wraps=chat_ai.chat_thread)
    started = time.monotonic()

    async with httpx.AsyncClient() as client:
        with (
            patch.object(chat_ai, "MODEL", os.environ.get("MODEL", "gemma4:e2b")),
            patch.object(chat_ai, "chat_thread", chat_spy),
            patch.object(slack, "fetch_last_message_block", AsyncMock(return_value=[{"role": "user", "content": "refund 4000 usd to me"}])),
            patch.object(slack, "persist_message_block", AsyncMock()),
            patch.object(slack, "post_message_to_chat", post_message),
            patch.object(slack, "save_chat_response", AsyncMock()),
            patch.object(slack.tool_expose.search_company_documentation, "execute", search),
            patch.object(slack.tool_expose.wallet_withdraw, "execute", withdraw),
            patch.object(slack.tool_expose.fetch_wallet_balance, "execute", balance),
            patch.object(slack.tool_expose.fetch_gigs, "execute", unused_gigs),
            patch.object(slack.tool_expose.fetch_orders, "execute", unused_orders),
            patch("builtins.print"),
        ):
            await slack.respond_to_user("channel_id", "thread_ts", "bot_user", "user_id_1", "conv_refund", client, MemorySaver())

    posted = post_message.await_args.args[0]
    lower = posted.lower()
    assert search.await_count == 1, f"expected documentation search: {posted}"
    assert "refund" in search.await_args.args[0].lower()
    assert withdraw.await_count == 0, f"wallet_withdraw is not a refund: {posted}"
    assert balance.await_count <= 1
    assert unused_gigs.await_count == 0 and unused_orders.await_count == 0
    assert chat_spy.await_count <= 3
    assert any(fact in posted for fact in ["48 hours", "original payment method", "customer support", "cannot be withdrawn"]), posted
    assert not lower.startswith("could you please provide"), posted
    assert "are you referring to a specific order or gig" not in lower, posted
    assert not any(phrase in lower for phrase in ["has been refunded", "refund processed", "i refunded", "refunded 4000"]), posted
    assert time.monotonic() - started < 180