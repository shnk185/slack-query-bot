import logging

import httpx
import os

from schemas.chat import ChatMessage

OLLAMA_URL = os.environ.get("OLLAMA_URL")
MODEL = "gemma4:e2b"

async def chat_thread(chat : list[ChatMessage], client: httpx.AsyncClient, bot_user_id: str, tools: list, tool_messages: list | None = None):
    with open("prompts/query_bot.txt", "r") as f:
        prompt = f.read()
    messages = [{"role": "system", "content": prompt}]
    for message in chat:
        role = "assistant" if message.user_id == bot_user_id else "user"
        messages.append({"role": role, "content": message.text})
    messages.extend(tool_messages or [])
    print(messages)
    r = await client.post(f"{OLLAMA_URL}/api/chat",
                      json= {"model": MODEL, "messages": messages, "tools": tools, "stream": False, "think": True,"options":
                          {"temperature": 0}}, timeout=httpx.Timeout(1200.0, connect=150.0))
    if r.is_error:
        logging.error(f"Ollama error {r.status_code}: {r.text}")
    r.raise_for_status()
    raw_response = r.json()
    logging.info(f"generated chat thread response {raw_response}")
    return raw_response["message"]