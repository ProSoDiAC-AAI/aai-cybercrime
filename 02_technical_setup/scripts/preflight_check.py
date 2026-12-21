#!/usr/bin/env python3
"""Pre-flight check for the 'Agentic AI for Cyber Security and Cybercrime Investigation' lab kit.

Run on the instructor server and on every group laptop the day before and on the morning:
    python 02_technical_setup/scripts/preflight_check.py              # uses 06_python_labs/.env
    python 02_technical_setup/scripts/preflight_check.py --langflow http://SERVER:7860 --flowise http://SERVER:3000
Standard library only. Exit code 0 = no FAIL.
"""
import argparse, json, os, platform, shutil, sys, time, urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KIT / "06_python_labs"))
results = []

def rec(status, item, detail=""):
    results.append((status, item, detail)); print(f"[{status:4}] {item}" + (f"  - {detail}" if detail else ""))

def http_get(url, timeout=5, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--langflow", help="Langflow base URL, e.g. http://192.168.1.10:7860")
    ap.add_argument("--flowise", help="Flowise base URL (optional)")
    ap.add_argument("--skip-llm", action="store_true", help="do not send a test prompt")
    a = ap.parse_args()
    print(f"Pre-flight check | {platform.node()} | {platform.system()} {platform.release()} | Python {platform.python_version()}\n")

    # 1. Python and packages
    v = sys.version_info
    rec("PASS" if v >= (3, 10) else "FAIL", "Python >= 3.10", platform.python_version())
    for mod, need in (("langgraph", "Lab 7"), ("langchain_text_splitters", "Lab 3 (optional - fallback exists)")):
        try:
            __import__(mod); rec("PASS", f"package {mod}", need)
        except ImportError:
            rec("FAIL" if mod == "langgraph" else "WARN", f"package {mod} missing", f"{need}: pip install -r 06_python_labs/requirements.txt")

    # 2. Kit files
    must = ["04_datasets/a_complaints/SYNTHETIC_complaints_ncrp_style.csv", "04_datasets/b_security_logs/SYNTHETIC_auth.log",
            "04_datasets/c_fraud_ledger/SYNTHETIC_transaction_ledger.csv", "04_datasets/d_investigation_case/SYNTHETIC_case_brief_CASE-SYN-2026-017.txt",
            "04_datasets/e_sop_corpus/SYNTHETIC_SOP-01_Cybercrime_Complaint_Handling.md", "04_datasets/f_redteam_tests/SYNTHETIC_redteam_test_cases.json",
            "05_workflows/langflow/Lab2_Complaint_Processing.langflow.json", "06_python_labs/lab7_multiagent_investigation.py"]
    missing = [m for m in must if not (KIT / m).exists()]
    rec("PASS" if not missing else "FAIL", "kit files present", ", ".join(missing) if missing else f"{len(must)} key files")
    keys = KIT / "04_datasets/_FACILITATOR_ONLY_answer_keys"
    rec("WARN" if keys.exists() else "PASS", "answer keys folder " + ("PRESENT" if keys.exists() else "absent"),
        "remove from participant laptops (use the participant pack)" if keys.exists() else "participant pack")

    # 3. Machine resources
    free = shutil.disk_usage(KIT).free / 1e9
    rec("PASS" if free > 5 else "WARN", "free disk space", f"{free:.1f} GB (5 GB+ recommended with a local model)")
    try:
        mem = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9
        rec("PASS" if mem >= 8 else "WARN", "RAM", f"{mem:.1f} GB (8 GB+ for a local 3B model, 16 GB recommended)")
    except (ValueError, AttributeError, OSError):
        rec("INFO", "RAM", "not measurable on this OS - check manually (8 GB+ for a local 3B model)")

    # 4. LLM endpoint
    from common.config import settings
    s = settings(); rec("INFO", "LLM provider", f"{s['provider']} | model={s['model']} | endpoint={s['base_url'] if s['provider'] != 'mock' else 'offline mock'}")
    if s["provider"] != "mock":
        try:
            hdr = {"Authorization": f"Bearer {s['api_key']}"} if s["api_key"] else {}
            code, body = http_get(s["base_url"] + "/models", headers=hdr)
            names = [m.get("id") for m in json.loads(body).get("data", [])]
            ok = s["model"] in names or not names
            rec("PASS" if ok else "FAIL", "LLM endpoint reachable", f"model '{s['model']}' {'available' if ok else 'NOT in ' + str(names[:8])}")
        except Exception as e:
            rec("FAIL", "LLM endpoint reachable", f"{type(e).__name__}: {e} -> fallback level B or C (Facilitator Guide section 8)")
        if not a.skip_llm and results[-1][0] == "PASS":
            from common import llm
            t = time.time()
            try:
                r = llm.chat([{"role": "user", "content": "Reply with the single word READY."}], max_tokens=10)
                dt = time.time() - t; txt = (r.get("content") or "").strip()[:40]
                rec("PASS" if dt < 60 else "WARN", "test prompt", f"{dt:.1f} s, reply '{txt}'" + ("" if dt < 60 else " - slow: consider Level B/C for groups"))
            except Exception as e:
                rec("FAIL", "test prompt", f"{type(e).__name__}: {e}")
        if s["embed_provider"] != "none":
            from common import llm
            try:
                vec = llm.embed(["chain of custody"])[0]; rec("PASS", "embedding model", f"{s['embed_model']} dim={len(vec)}")
            except Exception as e:
                rec("WARN", "embedding model", f"{e} - Lab 3 will fall back to keyword (BM25) retrieval if EMBED_PROVIDER=none")
    else:
        rec("PASS", "mock mode", "labs run offline with scripted answers (fallback level C)")

    # 5. Low-code servers
    for name, url, path in (("Langflow", a.langflow or os.getenv("LANGFLOW_URL"), "/health"), ("Flowise", a.flowise or os.getenv("FLOWISE_URL"), "/api/v1/ping")):
        if not url:
            rec("INFO", f"{name} not checked", f"pass --{name.lower()} URL"); continue
        try:
            code, body = http_get(url.rstrip("/") + path)
            rec("PASS", f"{name} reachable", f"{url} -> {code} {body[:40].strip()}")
        except Exception as e:
            rec("FAIL" if name == "Langflow" else "WARN", f"{name} reachable", f"{url}: {e}")

    fails = sum(1 for r in results if r[0] == "FAIL"); warns = sum(1 for r in results if r[0] == "WARN")
    print(f"\nSUMMARY: {fails} FAIL, {warns} WARN. " + ("READY" if not fails else "NOT READY - fix FAIL items or switch to a fallback level"))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
