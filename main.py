from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base
import models  # noqa: F401 — ensures all models are registered before create_all
from routers import auth, trades, portfolio

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Paper Trading API",
    description="Simulated stock trading backend — practice without real money.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(trades.router)
app.include_router(portfolio.router)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "message": "Paper Trading API is running"}
