import logging
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import usage_log
from config import LLM_API_KEY, LLM_BASE_URL
from rag import REFUSAL, answer, is_relevant, search
from store import get_collection, get_model

log = logging.getLogger("api")
WEB_DIR = Path(__file__).parent / "web"
DIST_DIR = Path(__file__).parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app):
    get_model()  # load the embedding model once, not on the first request
    yield


app = FastAPI(title="Knowledge Assistant", lifespan=lifespan)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    doc_type: str | None = Field(default=None, pattern=r"^[a-z0-9_-]{1,30}$")


class Feedback(BaseModel):
    id: str = Field(pattern=r"^[0-9a-f]{32}$")
    rating: Literal["up", "down"]


def to_source(hit):
    return {"source": hit["source"], "section": hit["section"], "url": hit["url"],
            "snippet": hit["text"][:300]}


def log_query(query_id, body, hits, refused, started):
    # Only the question and the top source are stored, never the answer text.
    usage_log.write("queries.jsonl", {
        "id": query_id, "question": body.question, "doc_type": body.doc_type,
        "refused": refused, "top_source": hits[0]["source"] if hits else None,
        "latency_ms": round((time.perf_counter() - started) * 1000),
    })


@app.get("/health")
def health():
    return {"status": "ok", "chunks": get_collection().count()}


@app.post("/ask")
def ask(body: Question):
    if get_collection().count() == 0:
        raise HTTPException(503, "The index is empty. Run ingest.py first.")
    started, query_id = time.perf_counter(), uuid.uuid4().hex

    if not (LLM_API_KEY or LLM_BASE_URL):
        hits = search(body.question, doc_type=body.doc_type)
        log_query(query_id, body, hits, not is_relevant(hits), started)
        return {"id": query_id, "answer": None,
                "note": "No LLM configured, showing the matching passages only.",
                "sources": [to_source(h) for h in hits]}

    try:
        text, hits = answer(body.question, body.doc_type)
    except Exception as e:
        log.exception("LLM request failed")
        raise HTTPException(502, "The language model request failed.") from e
    log_query(query_id, body, hits, text == REFUSAL, started)
    return {"id": query_id, "answer": text, "note": None, "sources": [to_source(h) for h in hits]}


@app.post("/feedback")
def feedback(body: Feedback):
    usage_log.write("feedback.jsonl", {"id": body.id, "rating": body.rating})
    return {"status": "ok"}


if (DIST_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST_DIR / "assets"), name="assets")


@app.get("/")
def index():
    # Serve the React build when it exists, otherwise the plain HTML fallback.
    built = DIST_DIR / "index.html"
    return FileResponse(built if built.exists() else WEB_DIR / "index.html")
