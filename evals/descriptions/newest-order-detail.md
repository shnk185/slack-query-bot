# newest-order-detail

## Input

1. User in Slack: which gig of mine has newest order?
2. User in Slack (same thread): can you give me the order detail?

## Setup

Mock portal returns gigs: id 1 "3 min product ad video", id 2 "company logo building".
Mock portal returns orders: gig 1 ids 1-3 (newest 2026-12-27T09:28:18.708794Z), gig 2 ids 4-6 (newest id 6, 2026-12-27T10:06:11.072656Z, amount 15.20, status CREATED).

## What should happen

- Turn 1: LLM should fetch gigs, then fetch orders (per gig or one unfiltered call), and conclude gig 2 has the newest order
- Turn 2: LLM should answer from conversation context without refetching, giving order 6 details
- Agent loop should end in 3 LLM turns on turn 1 and 1 LLM turn on turn 2

## Pass/Fail checklist

- Turn 1: `fetch_gigs` executed exactly once, `fetch_orders` executed 1-2 times with `page_no` absent or 0, final message contains "company logo building"
- Turn 2: no new tool executions, final message contains order 6 amount 15.20, status CREATED, and timestamp 2026-12-27T10:06:11.072656Z
- `chat_thread` calls: turn 1 `<= 3`, turn 2 `== 1`, elapsed `< 240s`
