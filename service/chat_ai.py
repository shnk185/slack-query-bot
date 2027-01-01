import datetime
import logging
import os

import httpx

OLLAMA_URL = os.environ.get("OLLAMA_URL")
MODEL = "gemma4:e2b"

async def chat_thread(message_blocks, client: httpx.AsyncClient, tools: list):
    with open("prompts/query_bot.txt", "r") as f:
        prompt = f.read()
    prompt = prompt.replace("{CURRENT_DATE_TIME}", str(datetime.datetime.now()))
    messages = [{"role": "system", "content": prompt}]
    messages.extend(message_blocks)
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