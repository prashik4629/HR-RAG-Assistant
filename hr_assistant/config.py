"""Central configuration for the HR RAG Assistant."""

import os
from dotenv import load_dotenv

load_dotenv()


# ==============================
# LOCAL CONFIGURATION
# ==============================

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

LOCAL_DATA_DIR = os.getenv(
    "LOCAL_DATA_DIR", "./data"
)

QDRANT_LOCAL_PATH = os.getenv(
    "QDRANT_LOCAL_PATH", "./qdrant_db"
)


# ==============================
# QDRANT COLLECTIONS
# ==============================

QDRANT_COLLECTION_NAME = os.getenv(
    "QDRANT_COLLECTION_NAME", "hr_policies"
)

QDRANT_NOISY_COLLECTION_NAME = os.getenv(
    "QDRANT_NOISY_COLLECTION_NAME",
    "hr_policies_noisy_demo",
)


# ==============================
# AI MODELS
# ==============================

LLM_MODEL_NAME = os.getenv(
    "LLM_MODEL_NAME", "openai/gpt-oss-120b"
)

EMBEDDING_MODEL_NAME = os.getenv(
    "EMBEDDING_MODEL_NAME", "BAAI/bge-small-en-v1.5"
)

RERANKER_MODEL_NAME = os.getenv(
    "RERANKER_MODEL_NAME",
    "Xenova/ms-marco-MiniLM-L-6-v2",
)


# ==============================
# DOCUMENT CHUNKING
# ==============================

CHUNK_SIZE = 500
CHUNK_OVERLAP = 60


# ==============================
# RETRIEVAL
# ==============================

TOP_K_RESULTS = 5
RERANK_CANDIDATE_K = 12


# ==============================
# LANGSMITH TRACING
# ==============================

LANGSMITH_TRACING = os.getenv(
    "LANGSMITH_TRACING", "false"
)

LANGSMITH_ENDPOINT = os.getenv(
    "LANGSMITH_ENDPOINT",
    "https://api.smith.langchain.com",
)

LANGSMITH_API_KEY = os.getenv("LANGSMITH_API_KEY")

LANGSMITH_PROJECT = os.getenv(
    "LANGSMITH_PROJECT", "hr-policy-assistant"
)


# ==============================
# SEMANTIC CACHE
# ==============================

CACHE_ENABLED = True
CACHE_SIMILARITY_THRESHOLD = 0.90
CACHE_TTL_SECONDS = 3600
CACHE_MAX_ENTRIES = 500


# ==============================
# LLM ROUTING AND FALLBACK
# ==============================

FALLBACK_ENABLED = True

FALLBACK_MODEL_NAME = os.getenv(
    "FALLBACK_MODEL_NAME", "openai/gpt-oss-20b"
)

LLM_MAX_RETRIES = 1
LLM_TIMEOUT_SECONDS = 30


# ==============================
# LOCAL MONITORING
# ==============================

MONITORING_ENABLED = True

MONITORING_LOG_DIR = os.getenv(
    "MONITORING_LOG_DIR", "./logs"
)

MONITORING_LOG_FILE = "metrics.jsonl"


# ==============================
# AUTHENTICATION
# ==============================

AUTH_ENABLED = True

AUTH_USERNAME = os.getenv("AUTH_USERNAME", "")

AUTH_PASSWORD_HASH = os.getenv(
    "AUTH_PASSWORD_HASH", ""
)

AUTH_PASSWORD_SALT = os.getenv(
    "AUTH_PASSWORD_SALT", ""
)

AUTH_HASH_ITERATIONS = 600_000

AUTH_MAX_LOGIN_ATTEMPTS = 5

AUTH_LOCKOUT_SECONDS = 60


# ==============================
# CONFIGURATION VALIDATION
# ==============================

def check_api_keys() -> None:
    """Validate required API credentials."""

    if not GROQ_API_KEY:
        raise ValueError(
            "Missing GROQ_API_KEY in .env"
        )