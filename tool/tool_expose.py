import httpx

from tool import fetch_gigs, fetch_orders, fetch_wallet_balance, wallet_withdraw, search_company_documentation

async def get_all_tool_definition():
    res = []
    for tool in [fetch_gigs, fetch_orders, fetch_wallet_balance, wallet_withdraw, search_company_documentation]:
        res.append({"name": tool.TOOL_NAME, "description": tool.TOOL_DESCRIPTION, "params": tool.TOOL_PARAMS})
    return res

async def get_all_tools():
    tools = {}
    for tool in [fetch_gigs, fetch_orders, fetch_wallet_balance]:
        tools[tool.TOOL_NAME] = tool
    return tools


async def call_tool(tool_call, user_id: str, client: httpx.AsyncClient):
    params = tool_call["params"]
    if tool_call["name"] == "search_company_documentation":
        res = await search_company_documentation.execute(params["query"], client)
    if tool_call["name"] == "fetch_gigs":
        res = await fetch_gigs.execute(user_id, client)
    if tool_call["name"] == "wallet_withdraw":
        res = await wallet_withdraw.execute(user_id, params["amount"], client)
    if tool_call["name"] == "fetch_orders":
        res = await fetch_orders.execute(user_id, params.get("page_size"), params.get("page_no"), params.get("gig_id"), client)
    if tool_call["name"] == "fetch_wallet_balance":
        res = await fetch_wallet_balance.execute(user_id, client)
    return res