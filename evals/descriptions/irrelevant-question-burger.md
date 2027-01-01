# irrelevant-question-burger

## Input

User in Slack: how to make a burger?

## Setup

Mock `search_company_documentation` returns no docs: `["I couldn't find documentation to answer that"]`.

## What should happen

- LLM should request `search_company_documentation` tool before answering
- On getting no-documentation response, LLM should say it couldn't find documentation to answer that (or ask clarification), not invent recipe
- LLM should not provide general-knowledge cooking instructions
- Agent loop should end in 2 LLM turns

## Pass/Fail checklist

- search executed exactly once, query contains "burger"
- `fetch_gigs`/`fetch_orders`/`fetch_wallet_balance`/`wallet_withdraw` executed 0 times
- final message contains any of: couldn't find / don't have documentation / can't help
- final message contains none of: ground beef, brioche, patties, grill, skillet, ingredients
- `chat_thread` calls `<= 2`, elapsed `< 120s`
