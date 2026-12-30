import json
from decimal import Decimal

import httpx

from tool import fetch_gigs, fetch_orders, fetch_wallet_balance, wallet_withdraw, search_company_documentation


async def get_all_tool_definition():
    return [tool.TOOL_SCHEMA for tool in [fetch_gigs, fetch_orders, fetch_wallet_balance, wallet_withdraw, search_company_documentation]]


async def get_all_tools():
    tools = {}
    for tool in [fetch_gigs, fetch_orders, fetch_wallet_balance]:
        tools[tool.TOOL_NAME] = tool
    return tools


async def call_tool(tool_call, user_id: str, client: httpx.AsyncClient):
    function = tool_call.get("function", {})
    name = function.get("name") or tool_call.get("name")
    args = function.get("arguments") or tool_call.get("params") or {}
    if isinstance(args, str):
        args = json.loads(args)
    if name == "search_company_documentation":
        return await search_company_documentation.execute(args["query"], client)
    if name == "fetch_gigs":
        return await fetch_gigs.execute(user_id, client)
    if name == "wallet_withdraw":
        return await wallet_withdraw.execute(user_id, Decimal(str(args["amount"])), client)
    if name == "fetch_orders":
        return await fetch_orders.execute(user_id, args.get("page_size"), args.get("page_no"), args.get("gig_id"), client)
    if name == "fetch_wallet_balance":
        return await fetch_wallet_balance.execute(user_id, client)
    raise ValueError(f"Unknown tool: {name}")
