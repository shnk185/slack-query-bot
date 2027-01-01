import os

import httpx
from tenacity import AsyncRetrying, wait_exponential_jitter, stop_after_attempt, retry_if_exception

OLLAMA_URL = os.environ.get("OLLAMA_URL")
MODEL = "embeddinggemma-2:740m"

def _is_transient(exc: Exception):
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code == 429 or exc.response.status_code >= 500
    return isinstance(exc, (httpx.NetworkError, httpx.TimeoutException))


async def fetch_embedding(text: str, client: httpx.AsyncClient):
    async for attempt in AsyncRetrying(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=0.5, max=10),
                                       retry=retry_if_exception(_is_transient), reraise=True):
        with attempt:
            r = await client.post(f"{OLLAMA_URL}/api/embed",
                              json= {"model": MODEL, "input": text},timeout=httpx.Timeout(600.0, connect=5.0))
            r.raise_for_status()
            vector = r.json()["embeddings"][0]
            return vector

