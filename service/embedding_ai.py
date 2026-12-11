import httpx
import os

OLLAMA_URL = os.environ.get("OLLAMA_URL")
MODEL = "embeddinggemma-2:740m"


async def fetch_embedding(text: str, client: httpx.AsyncClient):
    r = await client.post("/api/embed",
                      json= {"model": MODEL, "input": text},)
    r.raise_for_status()
    vector = r.json()["embeddings"][0]
    return vector

