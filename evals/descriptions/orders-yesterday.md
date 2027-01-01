# orders-yesterday

## Input

User in Slack: did i get any orders yesterday?

## Setup

Mock portal returns gigs: id 1 "3 min product ad video", id 2 "company logo building".

Mock portal returns orders sorted `created_at` desc (faithful paging, no date filter): id10 gig2 yesterday (`{YESTERDAY}T09:00:00.000Z`) amount 15.20 CREATED; id9 gig1 yesterday (`{YESTERDAY}T08:00:00.000Z`) amount 10.21; older orders id1-id5 on 2026-12-27. Yesterday date is computed relative to run date (`date.today() - timedelta(days=1)`).

## What should happen

- LLM should request `fetch_orders` (unfiltered, or per-gig) without demanding gig_id from user
- On response, LLM should compare `created_at` to yesterday and answer yes with yesterday order(s)
- Loop ends ≤3 LLM turns

## Pass/Fail checklist

- `fetch_orders` 1–2 times, all `page_no` absent or 0; `fetch_gigs` ≤1
- final message contains yesterday `YYYY-MM-DD` and a seeded yesterday order amount (15.20 or 10.21)
- final message contains none of: need a specific gig ID / provide a gig ID / can't filter by date / don't have ability to filter
- `chat_thread` ≤3 turns, elapsed <180s