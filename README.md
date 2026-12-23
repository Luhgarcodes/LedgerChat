banking-ai-platform/
│
├── frontend/
│   └── Next.js chat UI (shadcn)
│
├── backend/
│   ├── main.py
│   ├── config.py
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
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md

## Run locally

Backend (from `backend/`):

```bash
uvicorn main:app --reload --port 8000
```

Frontend (from `frontend/`):

```bash
npm install
npm run dev
```

Open http://localhost:3000 and sign in with a seeded customer, for example `aarav.sharma@example.com` / `Password@123`.