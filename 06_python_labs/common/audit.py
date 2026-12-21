"""Append-only JSONL audit log: who/what/when for every AI-assisted step (supports human oversight)."""
import json, hashlib, datetime
from .config import OUTPUT_DIR

def sha256_text(t):
    return hashlib.sha256((t or "").encode()).hexdigest()

def log(step, actor, detail, output_text="", logfile="audit_log.jsonl"):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rec = {"time": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "step": step, "actor": actor,
           "detail": detail, "output_sha256": sha256_text(output_text)}
    with open(OUTPUT_DIR / logfile, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec
