# LLM Knowledge Assistant (RAG)

Small RAG assistant that answers developer and production-support questions from calculation engine (code base), technical docs, with citations.

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # add your LLM key (OpenAI or local Ollama)

python fetch_docs.py            # download public docs listed in data/sources.json
python ingest.py                # index new/changed/deleted docs only
python ask.py "How do I debug a pod stuck in Pending?"
python ask.py --no-llm "..."    # retrieval only, no LLM key needed
python ask.py --type jenkins    # interactive mode, filtered by doc type
python eval.py                  # retrieval quality: Recall@5 and MRR on eval/questions.json
python eval.py --vector-only    # same, without keyword search, to compare
```

## Web chat and API
```bash
uvicorn api:app --port 8000     # then open http://localhost:8000
```
- `GET /` is a small chat page that can be embedded in another tool (for example in an iframe).
- `POST /ask` takes `{"question": "...", "doc_type": "runbooks"}` (`doc_type` optional) and returns the answer plus sources.
- `GET /health` reports the number of indexed chunks.
- Without an LLM configured, `/ask` returns the matching passages only.

## Updating docs
- Add your own Markdown files under `data/docs/<doc_type>/` (e.g. `runbooks/`, `troubleshooting/`).
- Add more public pages to `data/sources.json` and re-run `fetch_docs.py`.
- Run `ingest.py` again: unchanged files are skipped, edited or deleted files are re-indexed or removed.

## Indexing source code
Set `CODE_DIR` to your repo (e.g. `CODE_DIR=~/work/risk-engine python ingest.py`); the code is read in place, never copied.
Python files are split per function/method automatically (no labels needed); `.yml`, `.yaml`, `.properties` and `.sql` are split into line blocks.
Answers cite the file and line range. A small sample engine lives in `data/code/sample-risk-engine/`.

## Layout
`fetch_docs.py` (download) -> `ingest.py` (chunk by heading, embed, store in Chroma) -> `rag.py` (hybrid retrieve: vector + BM25 keyword, max 2 chunks per source; prompt; LLM) -> `ask.py` (CLI).