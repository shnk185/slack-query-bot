import logging

import httpx
import os
import json

from schemas.chat import ChatMessage

OLLAMA_URL = os.environ.get("OLLAMA_URL")
MODEL = "gemma4:12b"

async def chat(query : str, retrievals: list[str], client: httpx.AsyncClient):
    messages = [{"role": "system", "content": "You have to answer user query, our company documentation is also given with retrieval rank, rank 0 is closest match, rank 1 is second closest and so on. Use passages that directly support the answer. answer the requested task from directly relevant passages; don’t add requirements from adjacent processes."}]
    for i, chunk in enumerate(retrievals):
        messages.append({"role": "user", "content": f"rank {i} retrieval: {chunk}"})
    messages.append({"role": "user", "content": f"Query: {query}"})
    r = await client.post(f"{OLLAMA_URL}/api/chat",
                      json= {"model": MODEL, "messages": messages, "stream": False, "think": True,"options":
                          {"temperature": 0}},timeout=httpx.Timeout(600.0, connect=5.0))
    r.raise_for_status()
    raw_response = r.json()["message"]["content"].strip()
    print(raw_response)
    return raw_response


async def chat_thread(chat : list[ChatMessage], tool_calls: list, client: httpx.AsyncClient, bot_user_id: str, tool_definitions):
    prompt = ''
    with open("prompts/query_bot.txt", "r") as f:
        for line in f:
            prompt += line
    prompt = prompt.replace("INSERT_TOOL_DEFINITION", tool_definitions)
    messages = [{"role": "system", "content": prompt}]
    messages.append({"role": "system", "content": "Conversation thread till now: "})
    for message in chat[:-1]:
        if message.user_id == bot_user_id:
            content = "message by bot: "
        else:
            content = "message by user: "
        messages.append({"role": "user", "content": content + message.text})
    for tool in tool_calls:
        messages.append({"role": "user", "content": json.dumps(tool)})

    messages.append({"role": "user", "content": f"Current User Query: {chat[-1].text}"})
    print(messages)
    r = await client.post(f"{OLLAMA_URL}/api/chat",
                      json= {"model": MODEL, "messages": messages, "stream": False, "format": "json", "think": True,"options":
                          {"temperature": 0}}, timeout=httpx.Timeout(1200.0, connect=150.0))
    r.raise_for_status()
    raw_response = r.json()
    logging.info(f"generated chat thread response {raw_response}")
    return json.loads(raw_response["message"]["content"].strip())