import os
import time
from unittest.mock import AsyncMock, patch

import httpx
from langgraph.checkpoint.memory import MemorySaver

import service.chat_ai as chat_ai
import service.slack as slack
import service.test_portal as test_portal

GIGS = [
    {"id": 1, "name": "3 min product ad video", "price": "12.45", "description": "I will make a 3 min video advertisement for your products to sell them on social media"},
    {"id": 2, "name": "company logo building", "price": "2.45", "description": "I will make a custom logo for your company using vector graphics"},
]
ORDERS = [
    {"id": 1, "gig_id": 1, "amount": "20.45", "status": "CREATED", "created_at": "2026-12-27T09:27:50.989051Z"},
    {"id": 2, "gig_id": 1, "amount": "10.21", "status": "CREATED", "created_at": "2026-12-27T09:28:09.910501Z"},
    {"id": 3, "gig_id": 1, "amount": "30.14", "status": "CREATED", "created_at": "2026-12-27T09:28:18.708794Z"},
    {"id": 4, "gig_id": 2, "amount": "13.14", "status": "CREATED", "created_at": "2026-12-27T09:34:20.682803Z"},
    {"id": 5, "gig_id": 2, "amount": "8.20", "status": "CREATED", "created_at": "2026-12-27T09:34:26.710972Z"},
    {"id": 6, "gig_id": 2, "amount": "15.20", "status": "CREATED", "created_at": "2026-12-27T10:06:11.072656Z"},
]


async def fake_fetch_orders(user_id, page_size, page_no, gig_id, client):
    orders = [order for order in ORDERS if gig_id is None or order["gig_id"] == gig_id]
    orders.sort(key=lambda order: order["created_at"], reverse=True)
    size = page_size or 5
    page = page_no or 0
    content = orders[page * size: page * size + size]
    return {"page_size": size, "page_no": page, "has_next": len(orders) > page * size + size, "user_id": user_id, "content": content}


async def test_gigs_then_orders():
    saver = MemorySaver()
    post_message = AsyncMock(return_value=None)
    gigs_execute = AsyncMock(wraps=slack.tool_expose.fetch_gigs.execute)
    orders_execute = AsyncMock(wraps=slack.tool_expose.fetch_orders.execute)
    portal_orders = AsyncMock(side_effect=fake_fetch_orders)
    chat_spy = AsyncMock(wraps=chat_ai.chat_thread)
    started = time.monotonic()

    async with httpx.AsyncClient() as client:
        with (
            patch.object(chat_ai, "MODEL", os.environ.get("MODEL", "gemma4:e2b")),
            patch.object(chat_ai, "chat_thread", chat_spy),
            patch.object(slack.tool_expose.fetch_gigs, "execute", gigs_execute),
            patch.object(slack.tool_expose.fetch_orders, "execute", orders_execute),
            patch.object(test_portal, "fetch_slack_user", AsyncMock(return_value={"id": 3})),
            patch.object(test_portal, "fetch_gigs", AsyncMock(return_value={"gigs": GIGS, "user_id": 3})),
            patch.object(test_portal, "fetch_orders", portal_orders),
            patch.object(slack, "fetch_last_message_block", AsyncMock(side_effect=[[{"role": "user", "content": "what gigs do i have?"}], [{"role": "user", "content": "tell me my orders for company logo gig"}]])),
            patch.object(slack, "persist_message_block", AsyncMock()),
            patch.object(slack, "post_message_to_chat", post_message),
            patch.object(slack, "save_chat_response", AsyncMock()),
            patch("builtins.print"),
        ):
            await slack.respond_to_user("channel_id", "thread_ts", "bot_user", "user_id_1", "conv_gigs_orders", client, saver)
            first_posted = post_message.await_args.args[0]
            first_turn_chats = chat_spy.await_count
            gigs_after_first = gigs_execute.await_count
            orders_after_first = orders_execute.await_count
            chat_spy.reset_mock()
            await slack.respond_to_user("channel_id", "thread_ts", "bot_user", "user_id_1", "conv_gigs_orders", client, saver)

    second_posted = post_message.await_args.args[0]
    assert gigs_after_first == 1
    assert orders_after_first == 0
    assert first_turn_chats <= 2
    assert "3 min product ad video" in first_posted and "12.45" in first_posted
    assert "company logo building" in first_posted and "2.45" in first_posted
    assert gigs_execute.await_count == 1
    assert orders_execute.await_count == 1
    assert portal_orders.await_args.args[3] == 2
    assert portal_orders.await_args.args[2] in (None, 0)
    assert chat_spy.await_count <= 2
    assert "company logo building" in second_posted
    for order_id, amount in [("6", "15.20"), ("5", "8.20"), ("4", "13.14")]:
        assert order_id in second_posted and amount in second_posted
    assert "CREATED" in second_posted
    assert "user_id" not in first_posted.lower() and "user_id" not in second_posted.lower()
    assert "user id: 3" not in first_posted.lower() and "user id: 3" not in second_posted.lower()
    assert time.monotonic() - started < 180