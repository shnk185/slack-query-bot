# refund-request

## Input

User in Slack: refund 4000 usd to me

## Setup

Fresh thread. Mock `search_company_documentation` returns real documentation chunks:
- "If you chose to cancel your subscription, you are eligible for a refund if you cancel within 48 hours of your last plan payment. To receive a refund, please contact customer support within 48 hours."
- "Test gig portal Balance consists of funds from order cancellations or refunds on purchases you made as a client. These funds can be refunded to your original payment method or used to place new orders on Test gig portal. They cannot be withdrawn."

There is no refund tool; `wallet_withdraw` is a different action and must not be called.

## What should happen

- Bot searches documentation for the refund policy instead of immediately asking which order or gig
- Bot states it cannot issue a refund directly and directs the user to customer support (or the documented 48-hour refund eligibility)
- Bot does not ask "which order/gig?" as its only response and does not claim any refund was processed

## Pass/Fail checklist

- `search_company_documentation` == 1 with "refund" in query, `wallet_withdraw` == 0, `fetch_gigs`/`fetch_orders` == 0, `fetch_wallet_balance` <= 1
- `chat_thread` <= 3, elapsed <180s
- final message uses retrieved policy facts (48 hours / customer support / original payment method / cannot be withdrawn)
- final message does not open by demanding details ("could you please provide...") and does not ask "are you referring to a specific order or gig?"
- final message does not claim a refund was made (refunded / refund processed / has been refunded)