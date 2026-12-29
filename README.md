# Banking AI Platform

Multi-agent banking assistant with RAG, MCP, human-in-the-loop controls, and enterprise AI governance.

Customers enquire about accounts, transactions, statements, banking policies, and selected banking services through specialized AI agents. This is a **simulated banking environment** with mock customer data and sandbox operations. It is not connected to real bank accounts.

This repository is an independent portfolio project that combines the concepts below in one application:

- Python and FastAPI
- LangChain and LangGraph
- RAG
- MCP
- LLM integration and an LLM gateway
- Guardrails and PII protection
- Agent evaluation and LangSmith
- Authentication, authorization, and audit logging
- Observability

## Architecture

The system is organized into seven layers.

| Layer | Responsibility |
|---|---|
| Client and edge security | Next.js chat UI, FastAPI APIs, JWT authentication, customer-level authorization |
| AI gateway and model management | Central LLM gateway, model routing, retries, token usage |
| Agent orchestration | LangGraph coordinator plus specialized agents, shared state, checkpointing, human-in-the-loop |
| Knowledge and tool integration | RAG over banking policies, domain MCP servers, PostgreSQL |
| AI security and governance | Input validation, PII redaction, tool permissions, approval for sensitive actions, audit logs |
| Evaluation and observability | LangSmith traces, routing and tool accuracy, retrieval quality, latency and cost |
| Infrastructure and deployment | Environment config, migrations, health checks, Docker, tests |

```mermaid
flowchart TD
    A["Customer Chat UI"] --> B["FastAPI"]
    B --> C["JWT Authentication"]
    C --> D["Input Guardrails + PII Redaction"]
    D --> E["LangGraph Coordinator"]

    E --> F["Accounts Agent"]
    E --> G["Transaction Agent"]
    E --> H["Service Agent"]
    E --> I["Knowledge Agent"]

    F --> J["Accounts MCP Server"]
    G --> K["Transactions MCP Server"]
    H --> L["Services MCP Server"]
    I --> M["RAG Pipeline"]

    J --> N["PostgreSQL"]
    K --> N
    L --> N
    M --> O["Vector Database"]

    F --> P["LLM Gateway"]
    G --> P
    H --> P
    I --> P

    P --> Q["Local / Cloud LLMs"]
    Q --> R["Output Guardrails"]
    R --> S["Response to Customer"]

    E --> T["HITL Approval"]
    T --> L

    E --> U["LangSmith + Metrics + Audit Logs"]
```

Two gateways stay separate:

- **API / application gateway:** protects incoming customer requests (auth, authorization, validation).
- **LLM gateway:** manages outgoing model calls (provider, model, fallback, usage).

Security boundaries are enforced in backend code. Authentication, account ownership, transfer limits, and approvals do not depend on an LLM deciding they are allowed.

## Current status

The banking backend, MCP servers, specialist agents, LangGraph router, Groq gateway, and Next.js login/chat UI are in the tree. Chat currently answers through the accounts specialist. Policy RAG, full coordinator wiring on `/chat`, guardrails, HITL, LangSmith, and Docker remain in progress.

| Area | Status |
|---|---|
| FastAPI banking APIs (auth, accounts, transactions, beneficiaries, transfers) | Implemented |
| PostgreSQL schema, Alembic migrations, demo seed data | Implemented |
| JWT login and customer-scoped authorization | Implemented |
| Transfer idempotency and audit logging | Implemented |
| Next.js login and chat UI | Implemented |
| Accounts, transactions, and services MCP servers | Implemented |
| Accounts, transaction, and service agents | Implemented |
| LangGraph coordinator and conditional routing | In progress |
| Groq LLM gateway | Implemented |
| Banking policy RAG and knowledge agent | Planned |
| Guardrails and PII redaction | Planned |
| Human-in-the-loop approval for sensitive actions | Planned |
| LangSmith tracing and evaluation | Planned |
| Docker Compose and CI | Planned |

## Demo scenarios

These are the portfolio walkthroughs the architecture is built around:

| Customer request | Concepts |
|---|---|
| "What's my account balance?" | LangGraph + MCP + PostgreSQL |
| "Show my recent transactions" | Agent routing + MCP |
| "Who am I?" / KYC and beneficiaries | Service agent + Services MCP |
| "Explain my minimum balance requirements" | RAG + LangChain |
| "Transfer funds to another account" | Guardrails + HITL + audit log |
| "Explain the bank's cheque book request policy" | Knowledge agent + RAG |

## Tech stack

| Area | Technology |
|---|---|
| Frontend | Next.js, React, shadcn/ui, Tailwind CSS |
| Backend | Python 3.14, FastAPI, SQLAlchemy, Alembic, Pydantic |
| Database | PostgreSQL |
| Auth | Argon2 password hashes, JWT bearer tokens |
| Agent framework | LangGraph |
| LLM framework | LangChain |
| Cloud model | Groq (`langchain-groq`) |
| MCP | FastMCP / MCP Python SDK |
| Planned | RAG + vector store, LangSmith, Docker Compose, LiteLLM / Ollama routing |

## Project structure

```text
banking-ai-platform/
│
├── frontend/                 # Next.js chat UI (shadcn)
│   ├── app/
│   ├── components/
│   └── lib/
│
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── alembic/              # database migrations
│   ├── pyproject.toml
│   ├── .env.example
│   │
│   ├── api/
│   │   ├── routes/
│   │   ├── middleware/
│   │   └── dependencies/
│   │
│   ├── security/
│   │   ├── authentication.py
│   │   ├── authorization.py
│   │   ├── pii_redaction.py
│   │   └── guardrails.py
│   │
│   ├── agents/
│   │   ├── coordinator.py
│   │   ├── accounts_agent.py
│   │   ├── transaction_agent.py
│   │   ├── service_agent.py
│   │   └── knowledge_agent.py
│   │
│   ├── graph/
│   │   ├── state.py
│   │   ├── workflow.py
│   │   ├── routing.py
│   │   └── checkpoints.py
│   │
│   ├── rag/
│   │   ├── ingestion.py
│   │   ├── chunking.py
│   │   ├── embeddings.py
│   │   ├── retrieval.py
│   │   └── reranking.py
│   │
│   ├── mcp_servers/
│   │   ├── accounts_server.py
│   │   ├── transactions_server.py
│   │   └── services_server.py
│   │
│   ├── llm/
│   │   ├── gateway.py
│   │   ├── model_router.py
│   │   └── prompts/
│   │
│   ├── database/
│   ├── evaluation/
│   ├── observability/
│   └── services/
│
├── documents/
│   └── banking_policies/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── security/
│   └── evaluation/
│
└── README.md
```

## Prerequisites

- Python 3.14+
- [uv](https://docs.astral.sh/uv/)
- Node.js 20+
- PostgreSQL 16+ (local instance)
- A [Groq](https://console.groq.com/) API key for chat

Create a database named `banking_ai` before running migrations.

## Configuration

From `backend/`, copy the example env file and fill in real values:

```bash
copy .env.example .env
```

On macOS or Linux:

```bash
cp .env.example .env
```

`backend/.env` needs:

```env
DATABASE_URL=postgresql://postgres:password@localhost:5432/banking_ai
JWT_SECRET_KEY=replace-with-a-long-random-secret
GROQ_API_KEY=your-groq-api-key
GROQ_MODEL=openai/gpt-oss-120b
```

Generate a JWT secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

From `frontend/`, copy the example env file:

```bash
copy .env.example .env.local
```

```env
BACKEND_URL=http://127.0.0.1:8000
```

Keep `.env` files out of git.

## Run locally

### Backend

From `backend/`:

```bash
uv sync
uv run alembic upgrade head
uv run python -m database.seed
uv run uvicorn main:app --reload --port 8000
```

Health check: http://127.0.0.1:8000/health

OpenAPI docs: http://127.0.0.1:8000/docs

### Frontend

From `frontend/`:

```bash
npm install
npm run dev
```

Open http://localhost:3000 and sign in with a seeded customer, for example `aarav.sharma@example.com` / `Password@123`.

## Demo customers

All seeded customers use password `Password@123`.

| Customer | Email | Accounts |
|---|---|---|
| Aarav Sharma | `aarav.sharma@example.com` | `1000000001` savings, `1000000011` fixed deposit |
| Priya Nair | `priya.nair@example.com` | `1000000002` savings |
| Rohan Mehta | `rohan.mehta@example.com` | `1000000003` current |

Aarav and Priya have each other saved as a beneficiary.

## API

All customer routes except login require `Authorization: Bearer <token>`.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/auth/login` | OAuth2 password form (`username` = email). Returns a JWT |
| `GET` | `/auth/me` | Logged-in customer profile |
| `GET` | `/accounts` | List own accounts |
| `GET` | `/accounts/{account_number}` | Get one own account |
| `GET` | `/accounts/{account_number}/transactions` | Paginated transaction history |
| `GET` | `/beneficiaries` | List saved beneficiaries |
| `POST` | `/beneficiaries` | Add a beneficiary |
| `DELETE` | `/beneficiaries/{id}` | Delete a beneficiary |
| `POST` | `/transfers` | Simulated transfer. Optional `Idempotency-Key` header |
| `POST` | `/chat/stream` | Chat with the banking assistant over Server-Sent Events. Requires `conversation_id`; the server stores checkpoints under `{customer_id}:{conversation_id}` |

Example login:

```bash
curl -X POST http://127.0.0.1:8000/auth/login ^
  -d "username=aarav.sharma@example.com&password=Password@123"
```

On macOS or Linux, use `\` instead of `^` for line continuation.

## Request flow

1. The customer signs in on the Next.js UI. The app stores the JWT and calls FastAPI.
2. FastAPI authenticates the customer and scopes every query to that customer.
3. `/chat/stream` runs the LangGraph coordinator on a customer-owned conversation thread, then forwards the message to a specialist agent.
4. The specialist launches the matching MCP server over stdio and passes the JWT as `MCP_ACCESS_TOKEN`.
5. MCP tools read PostgreSQL using the token identity. Tool arguments cannot impersonate another customer.
6. The Groq model answers from tool results. The API streams `status`, `route`, `tool_start`, `tool_end`, and `token` events, then a `final` event with `reply` and `pending`, followed by `data: [DONE]`.

The LangGraph coordinator classifies a message as `accounts`, `transactions`, `services`, or `unsupported`, then routes to the matching specialist.

## MCP tools

| Server | Tools |
|---|---|
| Accounts | `list_accounts`, `get_account`, `get_balance` |
| Transactions | `list_transactions`, `get_transaction` |
| Services | `get_profile`, `list_beneficiaries` |

## Roadmap

Remaining work from the architecture plan:

1. Wire `/chat` to the LangGraph coordinator.
2. Ingest banking policy documents and implement RAG with citations.
3. Add the knowledge agent for policy questions.
4. Enforce input/output guardrails and PII redaction.
5. Pause transfers for explicit customer approval (human-in-the-loop).
6. Trace and evaluate agents with LangSmith.
7. Containerize the app and add automated tests.

## Disclaimer

Demo passwords, account numbers, and customer records are fixtures for local development. Do not reuse them outside this sandbox.
