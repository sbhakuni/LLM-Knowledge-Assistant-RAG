# LLM Knowledge Assistant (RAG)

An LLM-powered assistant that answers developer and production-support questions from technical documentation, runbooks, incident history and calculation-engine source code. It uses retrieval-augmented generation (RAG) with hybrid vector and keyword search, and ships as a FastAPI service with a React chat app that can be embedded in an existing internal platform.

> **Status:** working prototype, built on public documentation and a small fictional risk-calculation service. It is designed to run on a company's own docs and code, but it has not been deployed to real users.

## The problem
Engineers, QA and business users lose time searching wikis, runbooks and code to answer questions such as:
- "Why does the risk calculation service fail with a timeout error?"
- "How do I deploy the service to QA?"
- "Which table holds counterparty exposure data?"
- "Which filters exclude a trade from the exposure calculation, and how is the exposure derived?"

This project retrieves the relevant passages and has an LLM answer from them, so answers stay grounded in the team's own material, with the sources shown.

## How it works
```mermaid
flowchart LR
  A[Docs: runbooks, architecture, errors, postmortems] --> I[Incremental ingestion]
  B[Source code] --> I
  I --> D[(Chroma vector index)]
  Q[User question] --> S[Hybrid search: vectors + BM25]
  D --> S
  S --> L[LLM writes the answer from the retrieved passages]
  L --> R[Answer + sources]
  R --> UI[React chat app / REST API]
```
The LLM is never trained on your data. Knowledge lives in the index, so updating a document or a code file only means re-indexing that file.

## Key features
- **Hybrid retrieval:** dense embeddings for meaning plus BM25 for exact terms (error codes, table names, function names), merged with reciprocal rank fusion, with a per-source cap so one long document can't crowd out the rest.
- **Source code understanding:** Python files are split per function and method automatically (no manual labelling) and indexed with file and line ranges; config files are indexed too.
- **Incremental indexing:** file hashes decide what to re-index, so updates are quick and deleted files disappear from the index.
- **Grounded answers:** the prompt limits the model to the retrieved context and tells it to say when the documentation doesn't contain the answer. A relevance threshold on the best match skips the LLM entirely for out-of-scope questions, which saves cost and avoids made-up answers.
- **Embeddable chat and API:** a FastAPI service (`/ask`, `/health`) and a React and TypeScript chat app with a doc-type filter, expandable sources and example questions.
- **Private by design:** embeddings run locally, the LLM can be OpenAI or a local model through Ollama, and code is read in place, never copied.
- **Usage logging and feedback:** every question is logged locally (question, top source, refused or not, latency) and users can rate answers with thumbs up or down. `python report.py` lists the unanswered questions and downvoted answers, which shows where documentation is missing.

## Tech stack
Python, FastAPI, ChromaDB, sentence-transformers (`bge-small-en-v1.5`), rank-bm25, OpenAI-compatible LLM API (OpenAI or Ollama), React, TypeScript and Vite for the chat UI, BeautifulSoup and markdownify for the doc downloader.

## Example questions it handles
| Question | Answered from |
|---|---|
| Why does the risk calculation service fail with a timeout error? | Troubleshooting guide, error codes, postmortem |
| How do I deploy the service to QA? | Deployment runbook |
| Which table contains counterparty exposure data? | Database docs |
| How is potential future exposure calculated? | Source code |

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
python report.py                # usage report from the logs: unanswered questions, feedback
```

## Web chat and API
```bash
cd frontend && npm install && npm run build && cd ..   # build the React app once
uvicorn api:app --port 8000                            # then open http://localhost:8000
```
- `GET /` serves the React chat app, or a plain HTML fallback if the app isn't built. It can be embedded in another tool, for example in an iframe.
- `POST /ask` takes `{"question": "...", "doc_type": "runbooks"}` (`doc_type` optional) and returns the answer plus sources.
- `GET /health` reports the number of indexed chunks.
- `POST /feedback` takes `{"id": "<id from /ask>", "rating": "up" | "down"}`.
- Without an LLM configured, `/ask` returns the matching passages only.
- Logs are written to `storage/logs/` (git-ignored). They contain the questions users ask but never the answers, so treat them as potentially sensitive.

For UI development, run the API on port 8000 and `npm run dev` in `frontend/`; Vite proxies API calls to it.

## Updating docs
- Add your own Markdown files under `data/docs/<doc_type>/` (e.g. `runbooks/`, `troubleshooting/`).
- Add more public pages to `data/sources.json` and re-run `fetch_docs.py`.
- Run `ingest.py` again: unchanged files are skipped, edited or deleted files are re-indexed or removed.

## Indexing source code
Set `CODE_DIR` to your repo (e.g. `CODE_DIR=~/work/risk-engine python ingest.py`); the code is read in place, never copied.
Python files are split per function/method automatically (no labels needed); `.yml`, `.yaml`, `.properties` and `.sql` are split into line blocks.
Answers cite the file and line range. A small sample engine lives in `data/code/sample-risk-engine/`.

## Project layout
```
fetch_docs.py   download public docs listed in data/sources.json
ingest.py       chunk docs and code, embed, store in Chroma (incremental)
rag.py          hybrid retrieval, prompt, LLM call
api.py          FastAPI service: /ask, /feedback, /health, serves the chat app
usage_log.py    append-only JSONL logs for questions and feedback
report.py       usage report: refusal rate, unanswered questions, thumbs down
frontend/       React + TypeScript chat app (Vite)
web/index.html  plain HTML chat page, used if the React app isn't built
ask.py          command-line interface
eval.py         retrieval evaluation
data/docs/      documents by type (runbooks, errors, database, ...)
data/code/      sample risk-calculation engine
```

## Evaluation
`python eval.py` runs 17 questions against the index and checks that the right source file appears in the top 5 results. On the sample data, hybrid search reaches 100% Recall@5 with MRR 0.93, against 0.91 for vector-only. This is a small, self-written test set on sample documents, so treat it as a regression check, not a production accuracy figure.

It also checks the refusal threshold: 8 out-of-scope questions (`eval/out_of_scope.json`) must be refused and none of the 17 in-scope questions may be. The threshold (`MAX_DISTANCE` in `config.py`) was set from measured distances, so re-check it if you change the embedding model or the documents.

## Roadmap
- User roles and permission-aware retrieval.
- LLM-generated summaries and a call graph for large, convoluted calculation code.
- Run records, so the assistant can explain a specific result (filters and parameters used).
- Connectors for Confluence, Jira and Git; Docker and CI.
