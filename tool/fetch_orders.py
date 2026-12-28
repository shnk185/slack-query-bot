import httpx

import service.test_portal

TOOL_NAME = "fetch_orders"
TOOL_DESCRIPTION = "fetch orders of user"
TOOL_PARAMS = "page_size int optional, page_no int optional, gig_id int optional"

async def execute(slack_user_id: str, page_size: int | None, page_no: int | None, gig_id: int | None, client: httpx.AsyncClient):
    user_id = (await service.test_portal.fetch_slack_user(slack_user_id, client))['id']
    response = await service.test_portal.fetch_orders(user_id, page_size, page_no, gig_id, client)
    return response
