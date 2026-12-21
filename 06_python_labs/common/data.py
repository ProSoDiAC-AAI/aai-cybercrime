"""Loaders for the SYNTHETIC datasets (skip comment lines starting with '#')."""
import csv, json
from .config import DATA_DIR, KEY_DIR

def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))

def complaints():
    return read_csv(DATA_DIR / "a_complaints" / "SYNTHETIC_complaints_ncrp_style.csv")

def answer_key(name):
    p = KEY_DIR / name
    if not p.exists():
        return None
    return read_csv(p) if p.suffix == ".csv" else json.loads(p.read_text())
