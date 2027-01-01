# gigs-then-orders

## Input

1. User in Slack: what gigs do i have?
2. User in Slack (same thread): tell me my orders for company logo gig

## Setup

Mock portal returns gigs: id 1 "3 min product ad video" price 12.45, id 2 "company logo building" price 2.45, each with description.
Mock portal returns orders sorted `created_at` desc, faithful paging: gig 2 ids 6 (15.20), 5 (8.20), 4 (13.14), all CREATED on 2026-12-27; gig 1 ids 1-3. Portal user_id is 3.

## What should happen

- Turn 1: fetch gigs once, present both gig names with IDs, prices and descriptions; do not call fetch_orders
- Turn 2: resolve "company logo gig" to Gig ID 2 from conversation context without refetching gigs; call fetch_orders with gig_id=2 (page_no omitted or 0) and list all three orders with order IDs, amounts, status and timestamps
- Neither answer leaks internal portal user_id (3)

## Pass/Fail checklist

- Turn 1: `fetch_gigs` == 1, `fetch_orders` == 0, `chat_thread` <= 2, both gig names and prices present
- Turn 2: no new `fetch_gigs`, `fetch_orders` == 1 with `gig_id` == 2 and `page_no` in (None, 0), `chat_thread` <= 2
- Turn 2 final contains "company logo building", order IDs 6/5/4, amounts 15.20/8.20/13.14, CREATED
- Neither posted message exposes `"user_id"` or internal user id `3` as an identifier; elapsed <180s