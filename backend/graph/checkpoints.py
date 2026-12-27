from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from config import settings

CHECKPOINT_DB_URI = settings.DATABASE_URL.replace(
    "postgresql+psycopg://", "postgresql://", 1
)

pool = AsyncConnectionPool(
    conninfo=CHECKPOINT_DB_URI,
    min_size=1,
    max_size=10,
    open=False,
    kwargs={
        "autocommit": True,
        "prepare_threshold": 0,
        "row_factory": dict_row,
    },
)

checkpointer = AsyncPostgresSaver(pool)