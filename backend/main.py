import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from api.routes.accounts import router as accounts_router
from api.routes.auth import router as auth_router
from api.routes.beneficiaries import router as beneficiaries_router
from api.routes.transfers import router as transfers_router
from api.routes.chat import router as chat_router
from graph.checkpoints import pool,checkpointer
from observability.tracing import setup_tracing

@asynccontextmanager
async def lifespan(app: FastAPI):
    ls_client = setup_tracing()
    await pool.open()
    await checkpointer.setup()
    yield
    if ls_client:
        await asyncio.to_thread(ls_client.flush, 5)
    await pool.close()




app = FastAPI(title="Banking AI Platform",
    description="This is a platform for banking AI",
    version="0.1.0",
    lifespan=lifespan
    )


@app.get("/")
def root():
    return {"message": "banking ai platform server has started"}


@app.get("/health")
async def health_check():
    return {
        "status":"ok",
        "message": "Banking AI Platform is running",
        "features": ["Banking AI Platform API"],
    }

app.include_router(auth_router)
app.include_router(accounts_router)
app.include_router(beneficiaries_router)
app.include_router(transfers_router)
app.include_router(chat_router)