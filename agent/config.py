"""
Travel Agent Configuration
Loads environment variables and defines settings.
Supports multiple LLM providers: Gemini, OpenAI, Anthropic.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# ── LLM Provider ────────────────────────────────────────────
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower().strip()

# ── Provider API Keys ───────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# ── Provider Models ─────────────────────────────────────────
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")

# ── Agent Settings ──────────────────────────────────────────
MAX_TOOL_ITERATIONS = 10          # Max tool-call loops before forcing a text response
TEMPERATURE = 0.3                 # Lower = more deterministic
MAX_OUTPUT_TOKENS = 2048

# ── Data Paths ──────────────────────────────────────────────
DATA_DIR = PROJECT_ROOT / "data"
TRIPS_FILE = DATA_DIR / "trips.json"
BOOKINGS_FILE = DATA_DIR / "bookings.json"
CUSTOMERS_FILE = DATA_DIR / "customers.json"
KNOWLEDGE_DIR = DATA_DIR / "knowledge"

# ── RAG Settings ────────────────────────────────────────────
CHROMA_DB_DIR = PROJECT_ROOT / "chroma_db"
EMBEDDING_MODEL = "models/text-embedding-004"   # Gemini embedding model
CHUNK_SIZE = 500          # characters per chunk
CHUNK_OVERLAP = 50        # overlap between chunks
RAG_TOP_K = 3             # number of results to return

# ── Trace / Observability ──────────────────────────────────
TRACES_DIR = PROJECT_ROOT / "traces"

# ── API Server ──────────────────────────────────────────────
API_HOST = os.getenv("API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("API_PORT", "8000"))


# ── Provider Helpers ────────────────────────────────────────

SUPPORTED_PROVIDERS = ("gemini", "openai", "anthropic")

def get_active_config() -> tuple[str, str, str]:
    """
    Get the API key and model for the currently active LLM provider.

    Returns:
        tuple: (provider, api_key, model)
    """
    if LLM_PROVIDER == "gemini":
        return LLM_PROVIDER, GEMINI_API_KEY, GEMINI_MODEL
    elif LLM_PROVIDER == "openai":
        return LLM_PROVIDER, OPENAI_API_KEY, OPENAI_MODEL
    elif LLM_PROVIDER == "anthropic":
        return LLM_PROVIDER, ANTHROPIC_API_KEY, ANTHROPIC_MODEL
    else:
        raise ValueError(
            f"Unknown LLM_PROVIDER '{LLM_PROVIDER}'. "
            f"Supported: {', '.join(SUPPORTED_PROVIDERS)}"
        )


def validate_config():
    """Check that required configuration is present."""
    errors = []

    if LLM_PROVIDER not in SUPPORTED_PROVIDERS:
        errors.append(
            f"LLM_PROVIDER '{LLM_PROVIDER}' is not supported. "
            f"Choose from: {', '.join(SUPPORTED_PROVIDERS)}"
        )
        return errors

    _, api_key, model = get_active_config()

    if not api_key or api_key.startswith("your-"):
        key_name = f"{LLM_PROVIDER.upper()}_API_KEY"
        help_urls = {
            "gemini": "https://aistudio.google.com/apikey",
            "openai": "https://platform.openai.com/api-keys",
            "anthropic": "https://console.anthropic.com/settings/keys",
        }
        errors.append(
            f"{key_name} is not set. "
            f"Get your key at {help_urls.get(LLM_PROVIDER, '?')} "
            f"and add it to the .env file."
        )

    return errors
