import logging

import httpx
import os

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


async def chat_thread(chat : list[ChatMessage], retrievals: list[str], client: httpx.AsyncClient, bot_user_id: str):
    messages = [{"role": "system", "content": "You have to answer current user query, our company documentation is also given with retrieval rank, rank 0 is closest match, rank 1 is second closest and so on. Use passages that directly support the answer. answer the requested task from directly relevant passages; don’t add requirements from adjacent processes."}]
    for i, chunk in enumerate(retrievals):
        messages.append({"role": "user", "content": f"rank {i} retrieval: {chunk}"})
    messages.append({"role": "system", "content": "Conversation thread till now: "})
    for message in chat[:-1]:
        if message.user_id == bot_user_id:
            content = "message by bot: "
        else:
            content = "message by user: "
        messages.append({"role": "user", "content": content + message.text})

    messages.append({"role": "user", "content": f"Current User Query: {chat[-1].text}"})
    r = await client.post(f"{OLLAMA_URL}/api/chat",
                      json= {"model": MODEL, "messages": messages, "stream": False, "think": True,"options":
                          {"temperature": 0}},timeout=httpx.Timeout(600.0, connect=5.0))
    r.raise_for_status()
    raw_response = r.json()["message"]["content"].strip()
    logging.info(f"generated chat thread response {raw_response}")
    return raw_response