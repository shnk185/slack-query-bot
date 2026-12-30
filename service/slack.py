import hmac
import json
import logging
import os
import time
import uuid

import httpx
from fastapi import Request
from sqlalchemy import select, Numeric, cast
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.background import BackgroundTasks

from db.db import SessionLocal
from db.models import Message, SlackConversationMapping, MessageBlock
from schemas.chat import ChatMessage

import service.chat_ai
from tool import tool_expose

SLACK_SIGNING_SECRET = os.environ.get("SLACK_SIGNING_SECRET")
BOT_TOKEN = os.environ.get("BOT_TOKEN")

async def verify_webhook_payload(request: Request):
    timestamp = request.headers.get("X-Slack-Request-Timestamp")
    slack_signature = request.headers.get('x-slack-signature')
    request_body = await request.body()

    if not timestamp or not slack_signature or not request_body or not SLACK_SIGNING_SECRET:
        return False

    if abs(time.time() - int(timestamp)) > 60 * 5:
        logging.error(f"invalid timestamp {timestamp}")
        return False

    sig_basestring = b'v0:' + timestamp.encode("ascii") + b':' + request_body
    my_signature = 'v0=' + hmac.digest(SLACK_SIGNING_SECRET.encode("utf-8"), sig_basestring,'sha256').hex()

    if hmac.compare_digest(my_signature, slack_signature):
        logging.info("hmac matched")
        return True

    logging.error("hmac did not match")
    return False


async def handle_verify_url(body: dict):
    return {"challenge":body["challenge"]}


async def fetch_slack_conversation_uuid(channel_id: str, thread_ts: str, user_id: str, db: AsyncSession):
    stmt = select(SlackConversationMapping).where(SlackConversationMapping.channel_id == channel_id,
                                                  SlackConversationMapping.thread_ts == thread_ts,
                                                  SlackConversationMapping.user_id == user_id)
    res = await db.scalar(stmt)
    if res is None:
        slack_conversation_mapping = SlackConversationMapping(channel_id=channel_id, thread_ts=thread_ts,
                                                              user_id=user_id, conversation_uuid=str(uuid.uuid4()))
        db.add(slack_conversation_mapping)
        return slack_conversation_mapping.conversation_uuid
    else:
        return res.conversation_uuid


async def handle_message(body: dict, bot_user_id: str, db: AsyncSession, background_tasks: BackgroundTasks, client: httpx.AsyncClient):
    event = body["event"]
    if "text" in event and bot_user_id in event["text"]:
        text = event["text"].replace(f"<@{bot_user_id}>", "")
        channel = event["channel"]
        if "thread_ts" in event:
            thread_ts = event["thread_ts"]
        else:
            thread_ts = event["ts"]
        ts = event["ts"]
        user = event["user"]
        message = Message(text=text, channel_id=channel, thread_ts=thread_ts, ts=ts, user_id=user, processed=False)
        conversation_uuid = await fetch_slack_conversation_uuid(channel, thread_ts, user, db)
        message_block = MessageBlock(message=json.dumps({"role": "user", "content": text}), conversation_uuid=conversation_uuid)
        db.add(message)
        db.add(message_block)
        await db.flush()
        await db.commit()
        logging.info(f"saved message with id {message.id} in db")
        background_tasks.add_task(respond_to_user, channel, thread_ts, bot_user_id, user, conversation_uuid, client)
        return ""
    return ""


async def fetch_conversation(bot_user_id: str, message_id: int) -> list[ChatMessage]:
    async with SessionLocal() as db:
        message = await db.get(Message, message_id)
        if message is None:
            return []

        stmt = (select(Message)
                .where(
            Message.channel_id == message.channel_id,
            Message.thread_ts == message.thread_ts,
            Message.user_id.in_([message.user_id, bot_user_id]),
        ).order_by(cast(Message.ts, Numeric(20, 6)).asc()))
        history = (await db.scalars(stmt)).all()

    logging.info(f"fetched chat of length {len(history)} for message_id: {message_id}")
    return [ChatMessage(text=item.text, channel_id=item.channel_id,
                        thread_ts=item.thread_ts, ts=item.ts,
                        user_id=item.user_id) for item in history]


async def post_message_to_chat(response: str, channel_id: str, thread_ts: str, client: httpx.AsyncClient, bot_user_id: str):
    if not BOT_TOKEN:
        raise ValueError("bot token not present")

    r = await client.post("https://slack.com/api/chat.postMessage",
                          json={"channel":channel_id, "thread_ts": thread_ts, "markdown_text": response},
                          headers={"Authorization": "Bearer " + BOT_TOKEN})
    r.raise_for_status()
    logging.info(f"slack post message response {r.json()}")
    resp = r.json()
    return Message(text=resp["message"]["text"], channel_id=resp["channel"], thread_ts=thread_ts, ts=resp["ts"], user_id=bot_user_id, processed=True)


async def save_chat_response(chat_response: Message):
    async with SessionLocal() as db:
        db.add(chat_response)
        await db.flush()
        await db.commit()
        logging.info(f"slack chat response with id {chat_response.id} saved")


async def fetch_message_blocks(conversation_uuid: str):
    async with (SessionLocal() as db):
        stmt = select(MessageBlock).where(MessageBlock.conversation_uuid == conversation_uuid).order_by(MessageBlock.id.asc())
        history = (await db.scalars(stmt)).all()

    logging.info(f"fetched chat of length {len(history)} for conversation_uuid: {conversation_uuid}")
    return [json.loads(m.message) for m in history]

async def persist_message_block(conversation_uuid: str, message: str):
    async with (SessionLocal() as db):
        message_block = MessageBlock(message=message, conversation_uuid=conversation_uuid)
        db.add(message_block)
        await db.flush()
        await db.commit()

async def respond_to_user(channel_id: str, thread_ts: str, bot_user_id: str, user_id: str, conversation_uuid: str, client: httpx.AsyncClient):
    message_blocks = await fetch_message_blocks(conversation_uuid)
    tools = await tool_expose.get_all_tool_definition()
    seen = {}
    while True:
        llm_response = await service.chat_ai.chat_thread(message_blocks, client, tools)
        await persist_message_block(conversation_uuid, json.dumps(llm_response))
        message_blocks.append(llm_response)
        calls = llm_response.get("tool_calls") or []
        if not calls:
            text = llm_response.get("content") or "I couldn't complete that request. Please try again."
            chat_response = await post_message_to_chat(text, channel_id, thread_ts, client, bot_user_id)
            await save_chat_response(chat_response)
            break
        for call in calls:
            function = call["function"]
            name = function["name"]
            key = json.dumps({"name": name, "arguments": function.get("arguments") or {}}, sort_keys=True)
            if key not in seen:
                seen[key] = await tool_expose.call_tool(call, user_id, client)
            tool_message_block = {"role": "tool", "tool_name": name, "content": json.dumps(seen[key], default=str)}
            await persist_message_block(conversation_uuid, json.dumps(tool_message_block))
            message_blocks.append(tool_message_block)


async def process_webhook(request: Request, db: AsyncSession, background_tasks: BackgroundTasks):
    body = await request.json()
    print(body)
    payload_type = body["type"]

    if "url_verification" == payload_type:
        return await handle_verify_url(body)
    elif "event_callback" == payload_type:
        if "event" in body and "type" in body["event"] and "message" == body["event"]["type"]:
            return await handle_message(body, request.app.state.bot_user_id, db, background_tasks, request.app.state.http_client)
    return ""


async def whoami(client: httpx.AsyncClient):
    if not BOT_TOKEN:
        raise ValueError("bot token not present")

    r = await client.post("https://slack.com/api/auth.test", headers={"Authorization":"Bearer " + BOT_TOKEN}, timeout=httpx.Timeout(30.0, connect=5.0))
    r.raise_for_status()
    print(r.json())
    bot_user_id = r.json()["user_id"]
    logging.info(f"bot user id: {bot_user_id}")
    return bot_user_id