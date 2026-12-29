# Travel & Budget Concierge Agent (Synthetic ADK-Python Project)

A synthetic multi-agent travel and budget planning assistant built with **Google Agent Development Kit (ADK)** for the **AI in 5 Days** assessment.

## Architecture

```text
User Query
   │
   ▼
Coordinator Agent (gemini-2.5-pro)
   ├──► Research Agent (gemini-2.5-flash)  ──► search_synthetic_flights / search_synthetic_hotels
   ├──► Planner Agent (gemini-2.5-pro)     ──► budget-checked itinerary synthesis
   └──► Booking Agent (gemini-2.5-flash)   ──► book_travel_package (HITL confirmation required)
```

## Key Capabilities & Rubric Alignment

- **Tool & Interface Design:** Strict Pydantic input/output schemas, descriptive tool names, full docstrings, and guided error recovery messages.
- **Context & Memory:** Constitutional system instructions, event history compaction, persistent SQLite/DB session storage, and async background preference memory consolidation.
- **Orchestration & Logic:** Coordinator + specialist sub-agents, strategic Flash/Pro model routing, policy/budget guardrails, and Human-in-the-Loop (HITL) booking confirmation.
- **Observability & Tracing:** Structured JSON logging, before/after tool intent-vs-outcome logging, OpenTelemetry distributed tracing, and regex PII redaction.
- **Infrastructure & CI/CD:** `pytest` unit tests + golden evaluation dataset (`tests/eval_dataset.json`), Terraform IaC (`deployment/terraform/main.tf`), GitHub Actions CI, and Secret Manager secret injection (no hardcoded keys).

## Quick Start

```bash
# 1. Install dependencies
make install

# 2. Configure environment (never commit .env)
export GOOGLE_API_KEY="your-api-key"   # or use gcloud auth application-default login

# 3. Run unit tests & linter
make lint && make test

# 4. Run locally with agents-cli playground
make playground
```
