from contextlib import asynccontextmanager
from fastapi import FastAPI

from database import init_db
from routers import records


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="Personal Finance API",
    description="FastAPI + SQLite (no ORM) personal finance management REST API",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(records.router)


@app.get("/")
async def root():
    return {"status": "ok", "message": "Personal Finance API is running"}