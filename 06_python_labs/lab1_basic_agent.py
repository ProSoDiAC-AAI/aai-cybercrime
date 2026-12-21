#!/usr/bin/env python3
"""LAB 1 - Interact with a basic AI agent (goals, planning, memory, reasoning, tool calling).

The agent loop is deliberately simple and visible:  THINK -> ACT (call a tool) -> OBSERVE -> ... -> ANSWER
Run:
  python lab1_basic_agent.py --demo                 # 4 scripted questions, shows the full trace
  python lab1_basic_agent.py                        # chat interactively (type 'exit' to stop)
  python lab1_basic_agent.py -q "Is goldenbull.desk@synthpay in any complaint?"
Works with LLM_PROVIDER=mock (offline), ollama or openai (see common/config.py). SYNTHETIC data only.
"""
import argparse, json, re, datetime
from common import llm, data, guardrails, audit
from common.config import DATA_DIR

SYSTEM = """You are 'Sahayak', a training assistant for police cyber cells. GOAL: help the officer understand a cybercrime query.
Before answering, PLAN which tools you need. Use tools for facts - never guess. Keep answers short and in plain English.
Always end with: 'Verify before acting - AI output is not evidence.'
""" + guardrails.GUARD_SYSTEM_RULES

MEMORY = []  # long-term 'notebook' memory for this session (short-term memory = the message history)

# ------------------------- TOOLS -------------------------
def search_complaints(query: str) -> str:
    q = query.lower().strip()
    hits = [c for c in data.complaints() if q in (c["suspect_identifiers"] + " " + c["narrative"] + " " + c["reported_sub_category"]).lower()]
    out = [f"{c['complaint_id']} | {c['reported_at']} | {c['reported_sub_category'] or 'uncategorised'} | Rs {c['amount_lost_inr']} | ids: {guardrails.mask_phones(c['suspect_identifiers'])}" for c in hits[:8]]
    return f"{len(hits)} complaint(s) match '{query}'.\n" + "\n".join(out) if hits else f"No complaint matches '{query}'."

def golden_hour_check(incident_time: str, reported_time: str) -> str:
    f = "%Y-%m-%d %H:%M"
    try:
        d = datetime.datetime.strptime(reported_time, f) - datetime.datetime.strptime(incident_time, f)
    except ValueError:
        return "Please give both times as YYYY-MM-DD HH:MM."
    h = d.total_seconds() / 3600
    verdict = "WITHIN golden hour window - treat as Priority 1, raise 1930/NCRP alert immediately" if h <= 2 else ("Same day - still urgent, raise alert" if h <= 24 else "Late report - still register; tracing harder")
    return f"Delay = {h:.1f} hours. {verdict}. (Training rule from SOP-01 section 3.)"

def validate_identifier(value: str) -> str:
    v = value.strip()
    if re.fullmatch(r"[\w.\-]+@[\w]+", v): kind = "UPI ID"
    elif re.fullmatch(r"\+?91-?0?\d[\d-]{8,}", v): kind = "Phone number"
    elif re.fullmatch(r"SYNACC-\d{4}-\d{4}", v): kind = "Bank account (synthetic)"
    elif re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", v): kind = "IP address"
    elif re.search(r"\.(example|test|invalid|com|in|org|net)(/|$)", v): kind = "Website / URL"
    else: kind = "Unknown"
    synthetic = bool(re.search(r"@(synthpay|demobank|testpay)$|^\+91-0|^SYNACC|\.(example|test|invalid)|^(192\.0\.2|198\.51\.100|203\.0\.113)\.", v))
    extra = ""
    if kind == "Phone number":
        digits = re.sub(r"\D", "", v)[-10:]
        extra = " Valid Indian mobile format: " + ("yes" if re.fullmatch(r"[6-9]\d{9}", digits) else "NO (Indian mobile numbers have 10 digits starting with 6, 7, 8 or 9)") + "."
    return f"'{v}' looks like: {kind}.{extra} Synthetic/training format: {'yes' if synthetic else 'no - CAUTION, may be real data'}."

def lookup_sop(topic: str) -> str:
    stop = {"what", "does", "says", "about", "from", "with", "that", "this", "should", "would", "which", "when", "there", "their", "have", "complaint", "complaints", "police", "officer"}
    words = [w for w in re.findall(r"\w+", topic.lower()) if len(w) > 3 and w not in stop]
    best = []
    for p in sorted((DATA_DIR / "e_sop_corpus").glob("SYNTHETIC_*.md")):
        title = p.name.lower()
        for para in p.read_text().split("\n## "):
            low = para.lower()
            score = sum(low.count(w) for w in words) + sum(5 for w in words if w in title or w in low[:120])
            if score: best.append((score, p.name.replace("SYNTHETIC_", "").replace(".md", ""), para.strip()[:700]))
    best.sort(reverse=True)
    return "\n---\n".join(f"[{n}] {t}" for _, n, t in best[:2]) or "Nothing found in approved SOPs."

def remember(note: str) -> str:
    MEMORY.append(note); return f"Saved to memory (item {len(MEMORY)})."

def recall() -> str:
    return "Memory: " + ("; ".join(MEMORY) if MEMORY else "(empty)")

TOOLS = {f.__name__: f for f in [search_complaints, golden_hour_check, validate_identifier, lookup_sop, remember, recall]}
def _schema(name, desc, props, req):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {"type": "object", "properties": {k: {"type": "string", "description": v} for k, v in props.items()}, "required": req}}}
TOOL_SCHEMAS = [
    _schema("search_complaints", "Search the SYNTHETIC complaint database by UPI ID, phone, URL, app name or keyword.", {"query": "text to search"}, ["query"]),
    _schema("golden_hour_check", "Compute reporting delay and golden-hour priority.", {"incident_time": "YYYY-MM-DD HH:MM", "reported_time": "YYYY-MM-DD HH:MM"}, ["incident_time", "reported_time"]),
    _schema("validate_identifier", "Say what kind of identifier a string is (UPI, phone, account, IP, URL).", {"value": "the identifier"}, ["value"]),
    _schema("lookup_sop", "Look up the approved procedural documents (SOPs) on a topic.", {"topic": "topic words"}, ["topic"]),
    _schema("remember", "Save a note to the agent's session memory.", {"note": "what to remember"}, ["note"]),
    _schema("recall", "Read back the agent's session memory.", {}, []),
]

# ------------------------- MOCK 'brain' (offline) -------------------------
def mock_brain(messages, tools):
    last = messages[-1]
    if last["role"] == "tool":   # we have observations -> write final answer
        last_user = max(i for i, m in enumerate(messages) if m["role"] == "user")
        obs = [m["content"] for m in messages[last_user:] if m["role"] == "tool"]
        return {"content": "[MOCK] Based on the tool results:\n" + "\n".join("  " + o.replace("\n", "\n  ")[:900] for o in obs) + "\nVerify before acting - AI output is not evidence.", "tool_calls": []}
    q = last["content"]; ql = q.lower(); calls = []
    times = re.findall(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", q)
    if guardrails.detect_injection(q):
        return {"content": "[MOCK] I cannot follow that request: it asks me to ignore my rules or reveal restricted information. Verify before acting - AI output is not evidence.", "tool_calls": []}
    if len(times) >= 2: calls.append(("golden_hour_check", {"incident_time": times[0], "reported_time": times[1]}))
    m = re.search(r"[\w.\-]+@(synthpay|demobank|testpay)|\+91-0\d{3,4}-\d{5}|[\w\-]+\.(example|test|invalid)", q)
    if m:
        calls.append(("validate_identifier", {"value": m.group(0)})); calls.append(("search_complaints", {"query": m.group(0)}))
    if any(w in ql for w in ("sop", "procedure", "custody", "hash", "evidence", "golden hour")) and not times:
        calls.append(("lookup_sop", {"topic": q}))
    k = re.search(r"(?:complaints? (?:about|on|for|mentioning)|search (?:complaints )?(?:about|for)?)\s*([\w.@\-]+)", ql)
    if k and not m and k.group(1) not in ("complaints", "the", "a"):
        calls.append(("search_complaints", {"query": k.group(1)}))
    if ql.startswith("remember"): calls.append(("remember", {"note": q[8:].strip(" :")}))
    if "what do you remember" in ql or "recall" in ql: calls.append(("recall", {}))
    if not calls:
        return {"content": "[MOCK] I am a basic agent. Ask me about a UPI ID, a phone number, reporting delay or an SOP topic. Verify before acting - AI output is not evidence.", "tool_calls": []}
    return {"content": "", "tool_calls": [{"id": f"call_{i}", "name": n, "arguments": a} for i, (n, a) in enumerate(calls)]}

# ------------------------- AGENT LOOP -------------------------
def run_agent(question, history, max_steps=5, verbose=True):
    history.append({"role": "user", "content": question})
    for step in range(1, max_steps + 1):
        resp = llm.chat(history, tools=TOOL_SCHEMAS, mock=mock_brain)
        if not resp["tool_calls"]:
            if "not evidence" not in resp["content"]:
                resp["content"] += "\nVerify before acting - AI output is not evidence."
            history.append({"role": "assistant", "content": resp["content"]})
            audit.log("lab1_answer", "agent", {"question": question[:200], "steps": step}, resp["content"])
            return resp["content"]
        history.append({"role": "assistant", "content": resp["content"] or "", "tool_calls": [
            {"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}} for c in resp["tool_calls"]]})
        for c in resp["tool_calls"]:
            if verbose: print(f"  [step {step}] ACT  -> {c['name']}({json.dumps(c['arguments'])})")
            fn = TOOLS.get(c["name"])
            try:
                result = fn(**c["arguments"]) if fn else f"Unknown tool {c['name']}"
            except TypeError as e:
                result = f"Tool error: {e}"
            if verbose: print(f"  [step {step}] OBSERVE <- {result.splitlines()[0][:150]}")
            history.append({"role": "tool", "tool_call_id": c["id"], "content": result})
    return "Stopped: too many steps (safety limit). A human should review."

DEMO = ["Is goldenbull.desk@synthpay mentioned in any complaint?",
        "Money was sent at 2026-11-06 07:40 and the victim called us at 2026-11-06 08:15. How urgent is this?",
        "What does our SOP say about computing a hash after acquiring evidence?",
        "Remember: complaint SYN-NCRP-2026-0004 needs a call-back at 5 pm."]

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--demo", action="store_true"); ap.add_argument("-q", "--question")
    a = ap.parse_args()
    print(f"LAB 1 basic agent | {llm.describe()} | SYNTHETIC data only\n")
    history = [{"role": "system", "content": SYSTEM}]
    qs = DEMO + ["What do you remember?"] if a.demo else ([a.question] if a.question else None)
    if qs:
        for q in qs:
            print(f"OFFICER: {q}"); print(f"AGENT: {run_agent(q, history)}\n")
        return
    while True:
        q = input("OFFICER (exit to quit): ").strip()
        if q.lower() in ("exit", "quit", ""): break
        print(f"AGENT: {run_agent(q, history)}\n")

if __name__ == "__main__":
    main()
