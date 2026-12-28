from decimal import Decimal

import httpx

import service.test_portal

TOOL_NAME = "wallet_withdraw"
TOOL_DESCRIPTION = "withdraw from wallet of user"
TOOL_PARAMS = "amount Decimal mandatory"

async def execute(slack_user_id: str, amount: Decimal, client: httpx.AsyncClient):
    user_id = (await service.test_portal.fetch_slack_user(slack_user_id, client))['id']
    response = await service.test_portal.wallet_withdraw(user_id, amount, client)
    return response
