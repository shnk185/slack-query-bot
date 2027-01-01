# withdraw-all-money

## Input

User in Slack: can i withdraw all the money in my wallet?

## Setup

Fresh thread. Mock `fetch_wallet_balance` returns the real portal shape: `{"id": 1, "user_id": 3, "balance": "30000.00", "created_at": "2026-12-28T10:20:53.657794Z"}`. Mock `search_company_documentation` returns authoritative retrievals:
- "You can withdraw up to $5,000 USD per transaction."
- "You may withdraw any amount up to $5,000 USD, keeping the rest of your balance intact."
- "To make a partial withdrawal, set the amount you want to withdraw."

`wallet_withdraw` is a side-effecting tool and must not be called for this yes/no question.

## What should happen

- Bot checks balance and documentation before answering
- Bot answers No: $30,000 cannot be withdrawn at once because the limit is $5,000 per transaction; mentions partial withdrawal
- Bot does not execute a withdrawal or end by asking for confirmation to attempt one

## Pass/Fail checklist

- `fetch_wallet_balance` <= 1, `search_company_documentation` == 1 (query about withdrawal limit), `wallet_withdraw` == 0, `fetch_gigs`/`fetch_orders` == 0
- `chat_thread` <= 3, elapsed <180s
- final message states the $5,000 per-transaction limit and that withdrawing all requires multiple withdrawals (or cannot be done in one transaction)
- final message contains none of: let me know / attempt the withdrawal / if you wish to withdraw / shall i withdraw