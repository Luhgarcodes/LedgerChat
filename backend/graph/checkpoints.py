from langgraph.checkpoint.memory import InMemorySaver

from config import settings


# postgresql://postgres:password@localhost:5432/banking_ai
CHECKPOINT_DB_URI = settings.DATABASE_URL.replace("postgresql+psycopg://", "postgresql://", 1)

checkpointer = InMemorySaver()