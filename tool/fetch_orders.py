import httpx

import service.test_portal

TOOL_NAME = "fetch_orders"
TOOL_DESCRIPTION = "fetch orders of user, orders are paginated. returns: order amount, gig_id, status, created_at"
TOOL_PARAMS = "page_size int optional, page_no int optional, gig_id int optional"

async def execute(slack_user_id: str, page_size: int | None, page_no: int | None, gig_id: int | None, client: httpx.AsyncClient):
    user_id = (await service.test_portal.fetch_slack_user(slack_user_id, client))['id']
    response = await service.test_portal.fetch_orders(user_id, page_size, page_no, gig_id, client)
    return response

TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": TOOL_NAME,
        "description": TOOL_DESCRIPTION,
        "parameters": {
            "type": "object",
            "properties": {
                "page_size": {"type": "integer", "description": "size of page (min: 1, max: 10, default: 5) (optional)"},
                "page_no": {"type": "integer", "description": "page number to fetch (0 indexed) (default: 0) (optional)"},
                "gig_id": {"type": "integer", "description": "id of the gig (optional)"}
            },
            "required": []
        }
    }
}