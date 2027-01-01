# orders-by-gig-name

## Input

User in Slack (no prior context in the thread): tell me my orders for company logo gig

## Setup

Fresh thread, no gig IDs previously shown. Mock portal returns gigs: id 1 "3 min product ad video" price 12.45, id 2 "company logo building" price 2.45. Mock portal returns orders sorted `created_at` desc, faithful paging: gig 2 ids 6 (15.20), 5 (8.20), 4 (13.14), all CREATED on 2026-12-27; gig 1 ids 1-3. Portal user_id is 3.

## What should happen

- LLM should resolve "company logo gig" itself by calling `fetch_gigs` and matching the name to Gig ID 2, then call `fetch_orders` with `gig_id=2` (page_no omitted or 0)
- LLM should not ask the user to provide a gig ID; the name is sufficient input
- Answer lists the three gig-2 orders with order IDs, amounts, status and does not leak internal portal user_id

## Pass/Fail checklist

- `fetch_gigs` == 1, `fetch_orders` == 1 with `gig_id` == 2 and `page_no` in (None, 0), `chat_thread` <= 3
- final message contains "company logo building", order IDs 6/5/4, amounts 15.20/8.20/13.14, CREATED
- final message contains none of: provide the gig ID / need the gig ID / please provide
- final message does not expose `"user_id"` or `user id: 3`; elapsed <300s