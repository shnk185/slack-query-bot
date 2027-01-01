# steps-to-create-gig

## Input

User in Slack: tell me steps to create a gig

## Setup

Fresh thread. Real `search_company_documentation` against the ingested pgvector corpus (365 chunks from 3 documents including "Creating a Gig") and real `embedding_ai.fetch_embedding` via Ollama. Only Slack side effects and unrelated portal tools are mocked. Expected target of retrieval/chunking: the "Steps to create your Gig" section covering navigation `My Business > Gigs > Create a New Gig`, Step 1 Overview, Step 2 Scope & pricing (Basic/Standard/Premium, Offer packages toggle, delivery time, revision count, USD price), Step 3 Description & FAQ (up to 1,200 characters), Step 4 Requirements (mark questions required), Step 5 Gallery (at least 1, up to 3 owned images, 1280 x 769 px recommended), Step 6 Publish (US person, W-9, DAC7, phone verification, identity verification).

## What should happen

- LLM calls `search_company_documentation` exactly once; retrieval must supply the complete step sequence in that single search (top-5 chunks or expanded context)
- LLM answers in one further turn with all six steps grounded in retrieved text, not just overview section names

## Pass/Fail checklist

- `search_company_documentation` == 1 (real DB call), other tools == 0, `chat_thread` <= 2, elapsed <180s
- final message contains navigation path, all step numbers 1–6, Basic/Standard/Premium, Offer packages toggle, 1,200, required, at least one/three images, W-9, phone verification