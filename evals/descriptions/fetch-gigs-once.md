# fetch-gigs-basic

## Input

User in Slack: What gigs are mine?

## Setup

Mock portal returns one gig: name "3 min product ad video", price 12.45, id 1, user_id 3.

## What should happen

- LLM should request tool call to fetch gigs of user
- On getting the response, LLM should include the user gigs in its response
- Agent loop should end in 2 LLM turns
- Final message contains gig name and price
