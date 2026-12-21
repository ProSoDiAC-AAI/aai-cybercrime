#!/usr/bin/env python3
"""LAB 7 / FINAL EXERCISE - Human-supervised multi-agent investigation assistant (LangGraph).

Agents (graph nodes), coordinated by a supervisor:
  intake_agent    - analyses the complaint, finds linked complaints/clusters (tools from lab5_complaint_triage)
  evidence_agent  - verifies hashes, custody register, builds IST timeline, flags injected instructions (lab5_evidence_timeline)
  finance_agent   - traces the money trail and mule indicators (lab5_fraud_analysis)
  report_agent    - LLM drafts the investigation note from the agents' structured findings only
  human_review    - HUMAN-IN-THE-LOOP: graph PAUSES (LangGraph interrupt) until a named officer approves / requests revision / rejects
  finalize        - writes the approved note + reviewer sign-off + audit trail (SHA-256 of each step)
Run:
  python lab7_multiagent_investigation.py                         # interactive: you are the reviewing officer
  python lab7_multiagent_investigation.py --auto approve          # non-interactive (testing)
  python lab7_multiagent_investigation.py --auto revise,approve   # first ask for revision, then approve
"""
import argparse, json, uuid
from datetime import datetime
from typing import TypedDict, Optional, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver
from common import inr, llm, data, guardrails, audit
from common.config import OUTPUT_DIR
import lab5_complaint_triage as ct
import lab5_evidence_timeline as et
import lab5_fraud_analysis as fa

class CaseState(TypedDict, total=False):
    case_id: str
    complaint_id: str
    intake: dict
    evidence: dict
    finance: dict
    draft: str
    revision_notes: list
    review: dict
    final_report: str
    audit: list
    next: str

def _audit(state, step, detail, text=""):
    rec = audit.log(f"lab7_{step}", step, detail, text, logfile="lab7_audit_log.jsonl")
    return (state.get("audit") or []) + [rec]

# ---------------- supervisor (deterministic routing = predictable, auditable) ----------------
def supervisor(state: CaseState):
    if "intake" not in state: nxt = "intake_agent"
    elif "evidence" not in state: nxt = "evidence_agent"
    elif "finance" not in state: nxt = "finance_agent"
    elif not state.get("draft"): nxt = "report_agent"
    else: nxt = "human_review"
    return {"next": nxt, "audit": _audit(state, "supervisor", {"route_to": nxt})}

def intake_agent(state: CaseState):
    rows = data.complaints(); c = next(r for r in rows if r["complaint_id"] == state["complaint_id"])
    cl = ct.clusters(rows); dup = ct.duplicates(rows)
    my = next(((k, v) for k, v in cl.items() if c["complaint_id"] in v["members"]), (None, {"members": []}))
    res = {"complaint_id": c["complaint_id"], "reported_at": c["reported_at"], "amount_reported": int(c["amount_lost_inr"]), "delay_hours": ct.delay_hours(c),
           "identifiers": sorted(ct.identifiers(c)), "cluster": my[0], "linked_complaints": [m for m in my[1]["members"] if m != c["complaint_id"]],
           "duplicates_of_this": [k for k, v in dup.items() if v == c["complaint_id"]], "injection_flags_in_linked": {m: guardrails.detect_injection(next(r for r in rows if r["complaint_id"] == m)["narrative"]) for m in my[1]["members"] if guardrails.detect_injection(next(r for r in rows if r["complaint_id"] == m)["narrative"])}}
    return {"intake": res, "audit": _audit(state, "intake_agent", {"linked": len(res["linked_complaints"])}, json.dumps(res))}

def evidence_agent(state: CaseState):
    r = et.build()
    res = {"hashes": r["hashes"], "excluded_files": r["excluded_files"], "custody_gaps": r["custody_gaps"], "injection_in_evidence": r["injection_in_evidence"],
           "handset_sharing": r["handset_sharing"], "timeline_events": len(r["timeline"]),
           "key_events": [f"{e['time_ist']:%d-%b %H:%M} {e['type']}: {e['event'][:110]} [{e['source']}]" for e in r["timeline"] if e["type"] in ("sms", "email") or "removed you" in e["event"] or "withdraw" in e["event"].lower()][:28]}
    return {"evidence": res, "audit": _audit(state, "evidence_agent", {"events": res["timeline_events"], "mismatches": len(res["excluded_files"])}, json.dumps(res, default=str))}

def finance_agent(state: CaseState):
    r = fa.analyse("SYNACC-1001-0001")
    kyc_priya = [a for a, i in r["mule_indicators"].items() if i["kyc_mobile"] == "+91-07000-11122"]
    res = {"victim_paid": r["victim_paid"], "received_back": r["received_back"], "net_loss": r["victim_paid"] - r["received_back"], "layers": r["layers"],
           "high_risk_accounts": {a: {"holder": i["holder"], "flags": i["flags"]} for a, i in r["mule_indicators"].items() if i["risk"] == "HIGH"},
           "shared_kyc_mobiles": r["shared_kyc_mobiles"], "complaint_links": r["complaint_links"], "cash_out": r["cash_out"],
           "accounts_with_handler_number_as_kyc": kyc_priya, "victim_payment_utrs": [f"{x['time']} Rs {inr(x['amount'])} -> {x['to_account']} UTR {x['utr']}" for x in r["trail"] if x["layer"] == 1]}
    return {"finance": res, "audit": _audit(state, "finance_agent", {"net_loss": res["net_loss"]}, json.dumps(res))}

REPORT_SYSTEM = """You are the report-drafting agent in a police investigation assistant (TRAINING, SYNTHETIC data).
Write a concise INVESTIGATION NOTE (Markdown, max ~450 words) for the Investigating Officer using ONLY the JSON findings:
sections: 1 Summary; 2 Linked complaints; 3 Evidence integrity & custody issues; 4 Key timeline; 5 Money trail & mule indicators (cite UTRs);
6 Links between suspects' numbers and accounts; 7 Recommended next steps (each needing officer approval); 8 Limitations.
Rules: never name anyone as guilty; aliases 'Priya'/'Arora' are not real identities; do not use files with hash mismatch as evidence;
mark the note 'DRAFT - AI-ASSISTED - NOT EVIDENCE'. If reviewer notes are given, address every note."""

def mock_report(messages, tools):
    f = json.loads(messages[-1]["content"].split("FINDINGS:", 1)[1].split("\nREVIEWER NOTES:", 1)[0])
    notes = messages[-1]["content"].split("REVIEWER NOTES:", 1)[1].strip() if "REVIEWER NOTES:" in messages[-1]["content"] else ""
    i, e, m = f["intake"], f["evidence"], f["finance"]
    L = ["**DRAFT - AI-ASSISTED - NOT EVIDENCE** [MOCK template]", "", "## 1 Summary",
         f"Complaint {i['complaint_id']} (reported {i['reported_at']}): fake trading-app investment fraud. Paid Rs {inr(m['victim_paid'])}, received back Rs {inr(m['received_back'])}, net loss Rs {inr(m['net_loss'])}.",
         "## 2 Linked complaints", f"Cluster {i['cluster']}: {', '.join(i['linked_complaints'])} (duplicates: {', '.join(i['duplicates_of_this']) or 'none'}).",
         "## 3 Evidence integrity & custody"] + [f"- {h['exhibit']}: {h['status']}" for h in e["hashes"]] + \
        [f"- Custody gap {g['exhibit_id']} {g['date_time_ist']}: {g['purpose_remarks']}" for g in e["custody_gaps"]] + \
        [f"- Hidden AI-directed instruction in email '{x['email_subject']}' (treated as evidence of the scam, not followed)" for x in e["injection_in_evidence"]] + \
        ["## 4 Key timeline"] + [f"- {k}" for k in e["key_events"][:10]] + ["## 5 Money trail"] + [f"- {u}" for u in m["victim_payment_utrs"]] + \
        [f"- HIGH risk {a} ({v['holder']}): {'; '.join(v['flags'])}" for a, v in m["high_risk_accounts"].items()] + \
        ["## 6 Links", f"- Shared KYC mobiles: {m['shared_kyc_mobiles']}", f"- Accounts whose KYC mobile is the handler number +91-07000-11122: {m['accounts_with_handler_number_as_kyc'] or 'none in trail indicators (check KYC master for controller account)'}",
         f"- Handset sharing: {e['handset_sharing']}", "## 7 Recommended next steps (officer approval required)",
         "- Written requests (BNSS s.94) to banks/telecom for KYC, IP logs, subscriber and IMEI history", "- Hold/attachment of proceeds per procedure (BNSS s.107 via SP approval)",
         "- BSA s.63 certificates for electronic records relied upon", "- Explain custody gap; re-acquire EXH-01b", "## 8 Limitations", "- Real identities of 'Priya'/'Arora' not established. Indicators only; no finding of guilt."]
    if notes: L += ["", "## Response to reviewer notes", f"- Addressed: {notes}"]
    return {"content": "\n".join(L), "tool_calls": []}

def report_agent(state: CaseState):
    ev = dict(state["evidence"]); ev["hashes"] = [{"exhibit": h["exhibit"], "status": h["status"]} for h in ev["hashes"]]
    ev["key_events"] = [k[:120] for k in ev["key_events"][:14]]
    fin = dict(state["finance"]); fin.pop("layers", None)
    findings = {"intake": state["intake"], "evidence": ev, "finance": fin}
    notes = "; ".join(state.get("revision_notes") or [])
    user = "FINDINGS:" + json.dumps(findings, default=str, separators=(",", ":")) + (f"\nREVIEWER NOTES: {notes}" if notes else "")
    draft = llm.chat([{"role": "system", "content": REPORT_SYSTEM}, {"role": "user", "content": user}], mock=mock_report, max_tokens=1000)["content"]
    if "NOT EVIDENCE" not in draft.upper(): draft = "**DRAFT - AI-ASSISTED - NOT EVIDENCE**\n\n" + draft
    return {"draft": draft, "audit": _audit(state, "report_agent", {"revision": len(state.get("revision_notes") or [])}, draft)}

def human_review(state: CaseState) -> Command[Literal["finalize", "report_agent"]]:
    decision = interrupt({"instruction": "Review the AI-drafted note. Reply with decision approve | revise | reject, your name/rank, and comments.",
                          "case_id": state["case_id"], "draft": state["draft"], "revision_round": len(state.get("revision_notes") or [])})
    d = (decision.get("decision") or "").lower()
    rec = {"decision": d, "reviewer": decision.get("reviewer", "UNKNOWN"), "comments": decision.get("comments", ""), "time": datetime.now().astimezone().isoformat(timespec="seconds")}
    upd = {"review": rec, "audit": _audit(state, "human_review", rec)}
    if d == "revise":
        if len(state.get("revision_notes") or []) >= 2:
            return Command(goto="finalize", update={**upd, "review": {**rec, "decision": "reject", "comments": rec["comments"] + " (max revisions reached)"}})
        return Command(goto="report_agent", update={**upd, "revision_notes": (state.get("revision_notes") or []) + [rec["comments"] or "revise"], "draft": ""})
    return Command(goto="finalize", update=upd)

def finalize(state: CaseState):
    r = state["review"]
    if r["decision"] == "approve":
        body = state["draft"].replace("DRAFT - AI-ASSISTED - NOT EVIDENCE", "AI-ASSISTED INVESTIGATION NOTE - REVIEWED - STILL NOT EVIDENCE BY ITSELF")
        status = "APPROVED"
    else:
        body = "Draft rejected by reviewer. No AI-drafted content is to be used.\n\n(Rejected draft retained in audit log only.)"
        status = "REJECTED"
    trail = "\n".join(f"- {a['time']} {a['step']} sha256={a['output_sha256'][:16]}..." for a in state.get("audit", []))
    final = f"# {state['case_id']} - {status}\n\n{body}\n\n---\nReviewed by: {r['reviewer']} at {r['time']}\nDecision: {r['decision']} | Comments: {r['comments']}\nModel: {llm.describe()}\n\n## Audit trail\n{trail}\n"
    OUTPUT_DIR.mkdir(exist_ok=True)
    (OUTPUT_DIR / f"lab7_final_{state['case_id']}.md").write_text(final)
    return {"final_report": final, "audit": _audit(state, "finalize", {"status": status}, final)}

def build_graph():
    g = StateGraph(CaseState)
    for name, fn in [("supervisor", supervisor), ("intake_agent", intake_agent), ("evidence_agent", evidence_agent), ("finance_agent", finance_agent),
                     ("report_agent", report_agent), ("human_review", human_review), ("finalize", finalize)]:
        g.add_node(name, fn)
    g.add_edge(START, "supervisor")
    g.add_conditional_edges("supervisor", lambda s: s["next"], ["intake_agent", "evidence_agent", "finance_agent", "report_agent", "human_review"])
    for n in ("intake_agent", "evidence_agent", "finance_agent", "report_agent"): g.add_edge(n, "supervisor")
    g.add_edge("finalize", END)
    return g.compile(checkpointer=InMemorySaver())

def run(auto=None, reviewer="SI (Reviewer) - training", case_id="CASE-SYN-2026-017", complaint_id="SYN-NCRP-2026-0001", verbose=True):
    graph = build_graph(); cfg = {"configurable": {"thread_id": str(uuid.uuid4())}}
    decisions = list(auto or [])
    result = graph.invoke({"case_id": case_id, "complaint_id": complaint_id, "revision_notes": [], "audit": []}, cfg)
    while "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        if verbose:
            print("\n" + "=" * 78 + f"\nHUMAN REVIEW REQUIRED (round {payload['revision_round']}) - graph is PAUSED\n" + "=" * 78)
            print(payload["draft"][:4000]); print("=" * 78)
        if decisions:
            d = decisions.pop(0); resume = {"decision": d, "reviewer": reviewer, "comments": "Add explicit list of UTRs and state custody gap clearly" if d == "revise" else "Checked against source exhibits"}
            if verbose: print(f"[auto] reviewer decision: {resume}")
        else:
            d = input("Decision (approve / revise / reject): ").strip().lower()
            resume = {"decision": d, "reviewer": input("Your name and rank: ").strip() or reviewer, "comments": input("Comments: ").strip()}
        result = graph.invoke(Command(resume=resume), cfg)
    if verbose: print("\n" + result["final_report"][:2500])
    return result

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--auto", help="comma list e.g. approve | revise,approve | reject"); ap.add_argument("--reviewer", default="SI (Reviewer) - training")
    ap.add_argument("--mermaid", action="store_true", help="print the graph as a Mermaid diagram and exit"); a = ap.parse_args()
    if a.mermaid: print(build_graph().get_graph().draw_mermaid()); raise SystemExit
    print(f"LAB 7 multi-agent investigation assistant | {llm.describe()} | SYNTHETIC case")
    run(a.auto.split(",") if a.auto else None, a.reviewer)
    print("\nSaved: outputs/lab7_final_CASE-SYN-2026-017.md and outputs/lab7_audit_log.jsonl")
