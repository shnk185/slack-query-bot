import os
from decimal import Decimal

import httpx
from tenacity import AsyncRetrying, stop_after_attempt, wait_exponential_jitter, retry_if_exception

TEST_PORTAL_URL = os.environ.get("TEST_PORTAL_URL")

def _is_transient(exc: Exception):
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code == 429 or exc.response.status_code >= 500
    return isinstance(exc, (httpx.NetworkError, httpx.TimeoutException))


async def fetch_slack_user(slack_user_id: str, client: httpx.AsyncClient):
    async for attempt in AsyncRetrying(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=0.5, max=10),
                                       retry=retry_if_exception(_is_transient), reraise=True):
        with attempt:
            r = await client.get(f"{TEST_PORTAL_URL}/api/users/slack/{slack_user_id}",
                                timeout=httpx.Timeout(600.0, connect=5.0))
            r.raise_for_status()
            res = r.json()
            return res
    return None


async def fetch_gigs(user_id: int, client: httpx.AsyncClient):
    async for attempt in AsyncRetrying(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=0.5, max=10),
                                       retry=retry_if_exception(_is_transient), reraise=True):
        with attempt:
            r = await client.get(f"{TEST_PORTAL_URL}/api/gigs", headers={"user-id": str(user_id)},
                                timeout=httpx.Timeout(600.0, connect=5.0))
            r.raise_for_status()
            res = r.json()
            return res
    return None


async def fetch_orders(user_id: int, page_size: int | None, page_no: int | None, gig_id: int | None, client: httpx.AsyncClient):
    async for attempt in AsyncRetrying(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=0.5, max=10),
                                       retry=retry_if_exception(_is_transient), reraise=True):
        with attempt:
            params = {}
            if page_size is not None:
                params["page_size"] = page_size
            if page_no is not None:
                params["page_number"] = page_no
            if gig_id is not None:
                params["gig_id"] = gig_id

            r = await client.get(f"{TEST_PORTAL_URL}/api/orders", params=params, headers={"user-id": str(user_id)},
                                 timeout=httpx.Timeout(600.0, connect=5.0))
            r.raise_for_status()
            res = r.json()
            return res
    return None


async def fetch_wallet_balance(user_id: int, client: httpx.AsyncClient):
    async for attempt in AsyncRetrying(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=0.5, max=10),
                                       retry=retry_if_exception(_is_transient), reraise=True):
        with attempt:
            r = await client.get(f"{TEST_PORTAL_URL}/api/wallet", headers={"user-id": str(user_id)},
                                 timeout=httpx.Timeout(600.0, connect=5.0))
            r.raise_for_status()
            res = r.json()
            return res
    return None


async def wallet_withdraw(user_id: int, idempotency_key: str, amount: Decimal, client: httpx.AsyncClient):
    async for attempt in AsyncRetrying(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=0.5, max=10),
                                       retry=retry_if_exception(_is_transient), reraise=True):
        with attempt:
            r = await client.post(f"{TEST_PORTAL_URL}/api/wallet", headers={"user-id": str(user_id),
                                "idempotency-key": idempotency_key}, json={"amount": amount},
                                  timeout=httpx.Timeout(600.0, connect=5.0))
            r.raise_for_status()
            vector = r.json()
            return vector
    return None