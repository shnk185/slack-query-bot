import os

import httpx

OLLAMA_URL = os.environ.get("OLLAMA_URL")
MODEL = "embeddinggemma-2:740m"


async def fetch_embedding(text: str, client: httpx.AsyncClient):
    r = await client.post(f"{OLLAMA_URL}/api/embed",
                      json= {"model": MODEL, "input": text},timeout=httpx.Timeout(600.0, connect=5.0))
    r.raise_for_status()
    vector = r.json()["embeddings"][0]
    return vector

