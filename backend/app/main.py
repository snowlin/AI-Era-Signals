from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.database import SessionLocal, create_db
from app.seed_data import seed_database
from app.services.observability import get_phoenix


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    get_phoenix()
    create_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(title="AI Era Signals API", lifespan=lifespan)
app.include_router(router)
