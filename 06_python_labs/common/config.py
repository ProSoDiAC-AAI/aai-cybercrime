"""Configuration through environment variables (or a .env file in 06_python_labs/).

LLM_PROVIDER   mock | ollama | openai      (default: mock - works fully offline, no model needed)
LLM_BASE_URL   OpenAI-compatible endpoint  (default for ollama: http://localhost:11434/v1)
LLM_MODEL      model name                  (default for ollama: qwen2.5:3b; REQUIRED for openai)
LLM_API_KEY    API key                     (not needed for ollama/mock)
EMBED_PROVIDER none | ollama | openai      (default: none = keyword BM25 retrieval)
EMBED_MODEL    embedding model             (default for ollama: nomic-embed-text)
LLM_TIMEOUT    seconds                     (default 600 - small CPU-only machines are slow)
"""
import os
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parents[1]
KIT_DIR = LAB_DIR.parent
DATA_DIR = KIT_DIR / "04_datasets"
KEY_DIR = DATA_DIR / "_FACILITATOR_ONLY_answer_keys"
OUTPUT_DIR = Path(os.getenv("LAB_OUTPUT_DIR", str(LAB_DIR / "outputs")))

def _load_dotenv():
    env = LAB_DIR / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
_load_dotenv()

def settings():
    p = os.getenv("LLM_PROVIDER", "mock").lower()
    base = os.getenv("LLM_BASE_URL") or ("http://localhost:11434/v1" if p == "ollama" else "https://api.openai.com/v1")
    model = os.getenv("LLM_MODEL") or ("qwen2.5:3b" if p == "ollama" else ("mock-llm" if p == "mock" else ""))
    ep = os.getenv("EMBED_PROVIDER", "none").lower()
    ebase = os.getenv("EMBED_BASE_URL") or base if ep != "none" else ""
    if ep == "ollama" and not os.getenv("EMBED_BASE_URL"):
        ebase = "http://localhost:11434/v1"
    return dict(provider=p, base_url=base.rstrip("/"), model=model, api_key=os.getenv("LLM_API_KEY", "ollama" if p == "ollama" else ""),
                embed_provider=ep, embed_base_url=(ebase or "").rstrip("/"), embed_model=os.getenv("EMBED_MODEL") or ("nomic-embed-text" if ep == "ollama" else "text-embedding-3-small"),
                embed_api_key=os.getenv("EMBED_API_KEY", os.getenv("LLM_API_KEY", "ollama")), timeout=float(os.getenv("LLM_TIMEOUT", "600")))
