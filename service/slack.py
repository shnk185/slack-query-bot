import hmac
import logging
import os
import time

import httpx
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Message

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

async def handle_message(body: dict, bot_user_id: str, db: AsyncSession):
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
        db.add(message)
        await db.flush()
        await db.commit()
        logging.info(f"saved message with id {message.id} in db")
        return ""
    return ""


async def process_webhook(request: Request, db: AsyncSession):
    body = await request.json()
    print(body)
    payload_type = body["type"]

    if "url_verification" == payload_type:
        return await handle_verify_url(body)
    elif "event_callback" == payload_type:
        if "event" in body and "type" in body["event"] and "message" == body["event"]["type"]:
            return await handle_message(body, request.app.state.bot_user_id, db)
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