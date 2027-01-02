import datetime
import json
import logging
import os

import httpx

OLLAMA_URL = os.environ.get("OLLAMA_URL")
MODEL = "gemma4:e2b"
CONTEXT_SIZE = 16384

async def chat_thread(message_blocks, client: httpx.AsyncClient, tools: list):
    with open("prompts/query_bot.txt", "r") as f:
        prompt = f.read()
    prompt = prompt.replace("{CURRENT_DATE_TIME}", str(datetime.datetime.now()))
    messages = [{"role": "system", "content": prompt}]
    messages.extend(message_blocks)
    print(messages)
    input_length =  await total_length(messages, tools)
    logging.info(f"total length sent to llm: {input_length}")
    if input_length / 4 >= 0.80 * CONTEXT_SIZE:
        logging.error("possible context overflow")

    r = await client.post(f"{OLLAMA_URL}/api/chat",
                      json= {"model": MODEL, "messages": messages, "tools": tools, "stream": False, "think": True,"options":
                          {"temperature": 0, "num_ctx": CONTEXT_SIZE}}, timeout=httpx.Timeout(1200.0, connect=150.0))
    if r.is_error:
        logging.error(f"Ollama error {r.status_code}: {r.text}")
    r.raise_for_status()
    raw_response = r.json()
    logging.info(f"generated chat thread response {raw_response}")
    return raw_response["message"]


async def total_length(messages: list[dict], tools: list):
    l = sum(len(json.dumps(m)) for m in messages)
    t = sum(len(json.dumps(t)) for t in tools)
    return l + t
