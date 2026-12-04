"""FastAPI 应用入口。"""
from __future__ import annotations

from fastapi import FastAPI

from app.db import Base, SessionLocal, engine
from app.msgsec import StubMsgSecClient
from app.review_queue import ReviewQueueStub
from app.seed import seed_default_data
from app.mini.resources.routes import router


def create_app(seed: bool = True) -> FastAPI:
    app = FastAPI(title="Mini Resource Publish API", version="1.0.0")
    Base.metadata.create_all(bind=engine)
    app.state.msgsec_client = StubMsgSecClient()
    app.state.review_queue = ReviewQueueStub()

    if seed:
        db = SessionLocal()
        try:
            seed_default_data(db)
        finally:
            db.close()

    app.include_router(router)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
