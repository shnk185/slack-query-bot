import json
import operator

from langgraph.types import Checkpointer, RetryPolicy
from typing_extensions import TypedDict
from typing import Annotated

import httpx
from langgraph.constants import END, START
from langgraph.graph import StateGraph

import service.chat_ai
from tool import tool_expose


class AgentState(TypedDict):
    messages: Annotated[list[dict], operator.add]
    seen: dict
    rounds: int

async def build_agent_graph(client: httpx.AsyncClient, tools: list[dict], user_id: str, conversation_uuid: str, persist_block, checkpointer: Checkpointer):
    async def llm_node(state: AgentState):
        response = await service.chat_ai.chat_thread(state["messages"], client, tools)
        await persist_block(conversation_uuid, json.dumps(response))
        return {"messages": [response], "rounds": state["rounds"] + 1}

    async def tool_node(state: AgentState):
        calls = state["messages"][-1].get("tool_calls") or []
        message_blocks = []
        seen = dict(state["seen"])
        for call in calls:
            function = call["function"]
            name = function["name"]
            key = json.dumps({"name": name, "arguments": function.get("arguments") or {}}, sort_keys=True)
            if key not in seen:
                seen[key] = await tool_expose.call_tool(call, user_id, client)
            tool_message_block = {"role": "tool", "tool_name": name, "content": json.dumps(seen[key], default=str)}
            await persist_block(conversation_uuid, json.dumps(tool_message_block))
            message_blocks.append(tool_message_block)
        return {"messages": message_blocks, "seen": seen}

    def route(state: AgentState):
        last = state["messages"][-1]
        if last.get("tool_calls") and state["rounds"] < 5:
            return "tools"
        return END

    graph = StateGraph(AgentState)
    graph.add_node("llm", llm_node, retry_policy=RetryPolicy(max_attempts=3))
    graph.add_node("tools", tool_node)
    graph.add_edge(START, "llm")
    graph.add_conditional_edges("llm", route, {"tools": "tools", END: END})
    graph.add_edge("tools", "llm")
    return graph.compile(checkpointer=checkpointer)
