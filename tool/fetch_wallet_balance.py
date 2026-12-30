import httpx

import service.test_portal

TOOL_NAME = "fetch_wallet_balance"
TOOL_DESCRIPTION = "fetch wallet balance of user"
TOOL_PARAMS = "None"

async def execute(slack_user_id: str, client: httpx.AsyncClient):
    user_id = (await service.test_portal.fetch_slack_user(slack_user_id, client))['id']
    response = await service.test_portal.fetch_wallet_balance(user_id, client)
    return response

TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": TOOL_NAME,
        "description": TOOL_DESCRIPTION,
        "parameters": {"type": "object", "properties": {}}
    }
}