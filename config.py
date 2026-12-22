import os

from dotenv import load_dotenv

load_dotenv()

DOCS_DIR = "data/docs"
# Point CODE_DIR at your real repo (outside this one) so no code is copied or committed
CODE_DIR = os.getenv("CODE_DIR", "data/code")
CODE_EXTS = {".py", ".sql", ".properties", ".yml", ".yaml"}
CODE_SKIP_DIRS = {".git", "node_modules", "target", "build", "dist", ".venv", "__pycache__", ".idea"}
MAX_CODE_LINES = 60
MAX_CODE_FILE_BYTES = 500_000
SOURCES_FILE = "data/sources.json"
CHROMA_DIR = "storage/chroma"
LOG_DIR = "storage/logs"
COLLECTION = "knowledge_base"
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
TOP_K = 5
CANDIDATES = 20
MAX_PER_SOURCE = 2
# Best-match cosine distance above this means nothing relevant was found (in-scope max 0.29, out-of-scope min 0.38)
MAX_DISTANCE = 0.33
MAX_CHUNK_CHARS = 1500

LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_BASE_URL = os.getenv("LLM_BASE_URL")
LLM_API_KEY = os.getenv("LLM_API_KEY")
