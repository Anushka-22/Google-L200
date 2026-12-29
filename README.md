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

- **Tool & Interface Design (`app/tools.py`):** Strict Pydantic input/output schemas, descriptive tool names, full docstrings, and guided error recovery messages.
- **Context & Memory (`app/agent.py`, `app/runner.py`, `app/memory.py`):** Constitutional system instructions, `EventsCompactionConfig`, persistent `DatabaseSessionService` + SQLite preference store, and async background memory consolidation.
- **Orchestration & Logic (`app/agent.py`, `app/callbacks.py`):** Coordinator + specialist sub-agents, strategic Flash/Pro model routing, prompt-injection/budget guardrails, and Human-in-the-Loop (HITL) booking confirmation.
- **Observability & Tracing (`app/telemetry.py`, `app/callbacks.py`):** Structured JSON logging, before/after tool intent-vs-outcome logging, OpenTelemetry distributed tracing, and regex PII redaction.
- **Infrastructure & CI/CD (`tests/`, `deployment/terraform/`, `.github/workflows/ci.yaml`):**
  - Golden dataset evaluation harness: `tests/test_eval_harness.py`, `tests/golden.test.json`, `tests/eval_dataset.json`, `tests/eval_config.yaml`.
  - Terraform IaC: `deployment/terraform/main.tf`, `deployment/terraform/variables.tf`, `deployment/terraform/outputs.tf` (enables APIs, provisions Secret Manager, Service Account, and Cloud Run v2 service).
  - Secret Manager + env injection (`.env.example`, `.gitignore` excludes `.env`).

## Quick Start & Agent CLI Workflow

```bash
# 1. Install dependencies
make install

# 2. Configure environment (never commit .env)
export GOOGLE_API_KEY="your-api-key"   # or use gcloud auth application-default login

# 3. Run unit tests, golden evaluation harness, and linter
make lint && make test

# 4. Run locally with agents-cli playground or evaluate with agents-cli
make playground
make eval

# 5. Validate Terraform IaC
make tf-plan
```
