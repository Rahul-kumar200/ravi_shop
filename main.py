from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import close_mongo, ensure_indexes
from routers import auth, dues, gifts, rent, stationery


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_indexes()
    yield
    close_mongo()


app = FastAPI(title="Stationery Shop API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(stationery.router, prefix="/api")
app.include_router(gifts.router, prefix="/api")
app.include_router(rent.router, prefix="/api")
app.include_router(dues.router, prefix="/api")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
