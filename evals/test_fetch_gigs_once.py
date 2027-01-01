import os
import time
from unittest.mock import AsyncMock, patch

import httpx
from langgraph.checkpoint.memory import MemorySaver

import service.chat_ai as chat_ai
import service.slack as slack
import service.test_portal as test_portal


async def test_fetch_gigs_once():
    history = [
        {
            "role":"user",
            "content": "what gigs are mine?"
        }
    ]
    post_message = AsyncMock(return_value=None)
    portal_fetch_gigs = AsyncMock(
        return_value={
            "gigs": [{"id": 1, "name": "3 min product ad video", "price": "12.45"}],
            "user_id": 3,
        }
    )
    execute_spy = AsyncMock(wraps=slack.tool_expose.fetch_gigs.execute)
    chat_spy = AsyncMock(wraps=chat_ai.chat_thread)
    started = time.monotonic()

    async with httpx.AsyncClient() as client:
        with (
            patch.object(chat_ai, "MODEL", os.environ.get("MODEL", "gemma4:e2b")),
            patch.object(chat_ai, "chat_thread", chat_spy),
            patch.object(slack.tool_expose.fetch_gigs, "execute", execute_spy),
            patch.object(test_portal, "fetch_slack_user", AsyncMock(return_value={"id": 3})),
            patch.object(test_portal, "fetch_gigs", portal_fetch_gigs),
            patch.object(slack, "fetch_last_message_block", AsyncMock(return_value=history)),
            patch.object(slack, "post_message_to_chat", post_message),
            patch.object(slack, "persist_message_block", AsyncMock()),
            patch.object(slack, "save_chat_response", AsyncMock()),
            patch("builtins.print"),
        ):
            await slack.respond_to_user("channel_id", "thread_ts", "bot_user", "user_id_1", "conv_id_1", client, MemorySaver())

    elapsed = time.monotonic() - started
    posted = post_message.await_args.args[0]
    print(posted)
    assert execute_spy.await_count == 1
    assert portal_fetch_gigs.await_count == 1
    assert portal_fetch_gigs.await_args.args[0] == 3
    assert chat_spy.await_count <= 2
    assert "3 min product ad video" in posted
    assert "12.45" in posted
    assert elapsed < 120
