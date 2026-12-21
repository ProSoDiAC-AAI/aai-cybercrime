#!/usr/bin/env python3
"""LAB 5 (part C) - Financial fraud analysis: follow the money from the victim's account through mule layers.

Tools (deterministic, auditable): trace_money_trail, mule_indicators, shared_kyc_links, complaint_crossmatch.
LLM: writes a plain-language summary for the Investigating Officer from the tool output only.
Outputs: outputs/lab5_money_trail.csv, outputs/lab5_money_trail.mmd (Mermaid diagram), outputs/lab5_fraud_summary.md
Run: python lab5_fraud_analysis.py [--account SYNACC-1001-0001] [--check]
"""
import argparse, csv, json
from collections import defaultdict
from datetime import datetime, timedelta
from common import inr, llm, data, audit
from common.config import DATA_DIR, OUTPUT_DIR

LED = DATA_DIR / "c_fraud_ledger"
F = "%Y-%m-%d %H:%M:%S"

def load():
    tx = data.read_csv(LED / "SYNTHETIC_transaction_ledger.csv")
    for t in tx: t["amount"] = int(t["amount_inr"]); t["t"] = datetime.strptime(t["timestamp"], F)
    kyc = {r["account"]: r for r in data.read_csv(LED / "SYNTHETIC_account_master_kyc.csv")}
    return tx, kyc

def trace_money_trail(tx, start, window_hours=48, max_layers=4):
    """Breadth-first: from start account, follow every outgoing transfer made within window_hours after money arrived."""
    out_by = defaultdict(list)
    for t in tx: out_by[t["from_account"]].append(t)
    trail, layer_of = [], {start: 0}
    frontier = [(start, None)]  # (account, arrival time or None for victim)
    seen_tx = set()
    while frontier:
        acc, arrived = frontier.pop(0)
        L = layer_of[acc]
        if L >= max_layers: continue
        for t in sorted(out_by[acc], key=lambda x: x["t"]):
            if t["txn_id"] in seen_tx: continue
            if acc == start and t["to_account"].startswith("SYNACC-9"): continue  # victim's ordinary spending
            if arrived and not (arrived <= t["t"] <= arrived + timedelta(hours=window_hours)): continue
            if acc != start and t["to_account"] == start: continue
            seen_tx.add(t["txn_id"])
            row = dict(layer=L + 1, txn_id=t["txn_id"], utr=t["utr"], time=t["timestamp"], from_account=acc, from_holder=t["from_holder"],
                       to_account=t["to_account"], to_holder=t["to_holder"], to_upi=t["to_upi"], amount=t["amount"], channel=t["channel"], atm_location=t["atm_location"])
            trail.append(row)
            nxt = t["to_account"]
            if nxt not in ("CASH",) and nxt not in layer_of:
                layer_of[nxt] = L + 1
            if nxt != "CASH":
                frontier.append((nxt, t["t"]))
    return trail, layer_of

def mule_indicators(tx, kyc, accounts):
    res = {}
    for a in accounts:
        if a in ("CASH",) or a not in kyc: continue
        ins = [t for t in tx if t["to_account"] == a and t["amount"] >= 5000]
        outs = [t for t in tx if t["from_account"] == a]
        if not ins: continue
        srcs = {t["from_account"] for t in ins}
        fwd = []
        for i in ins:
            nxt = [o for o in outs if i["t"] <= o["t"] <= i["t"] + timedelta(hours=3)]
            if nxt: fwd.append((min(nxt, key=lambda o: o["t"])["t"] - i["t"]).total_seconds() / 60)
        total_in, total_out = sum(t["amount"] for t in ins), sum(t["amount"] for t in outs)
        opened = datetime.strptime(kyc[a]["account_opened"], "%Y-%m-%d")
        age_days = (min(t["t"] for t in ins) - opened).days
        flags = []
        if age_days <= 120: flags.append(f"new account ({age_days} days old at first large credit)")
        if total_in and total_out / total_in >= 0.9: flags.append(f"pass-through {100*total_out/total_in:.0f}% of inflow sent out")
        if fwd and sum(fwd) / len(fwd) <= 60: flags.append(f"fast forwarding (avg {sum(fwd)/len(fwd):.0f} min)")
        if len(srcs) >= 2: flags.append(f"fan-in from {len(srcs)} different senders")
        if any(o["channel"] == "ATM" for o in outs): flags.append("ATM cash-out")
        if any("p2p" in (o["to_upi"] or "") for o in outs): flags.append("payments to crypto P2P merchant")
        res[a] = {"holder": kyc[a]["holder_name"], "upi": kyc[a]["linked_upi"], "branch_city": kyc[a]["branch_city"], "opened": kyc[a]["account_opened"],
                  "kyc_mobile": kyc[a]["kyc_mobile"], "total_in": total_in, "total_out": total_out, "senders": len(srcs), "flags": flags, "risk": "HIGH" if len(flags) >= 3 else ("MEDIUM" if flags else "LOW")}
    return res

def shared_kyc_links(kyc, accounts):
    by = defaultdict(list)
    for a in accounts:
        if a in kyc: by[kyc[a]["kyc_mobile"]].append(a)
    return {m: v for m, v in by.items() if len(v) > 1}

def complaint_crossmatch(kyc, accounts):
    ids = {kyc[a]["linked_upi"]: a for a in accounts if a in kyc and kyc[a]["linked_upi"]}
    hits = defaultdict(list)
    for c in data.complaints():
        for upi, a in ids.items():
            if upi and upi in c["suspect_identifiers"] + c["narrative"]: hits[a].append(c["complaint_id"])
    return dict(hits)

def analyse(start="SYNACC-1001-0001"):
    tx, kyc = load()
    trail, layer_of = trace_money_trail(tx, start)
    accts = [a for a in layer_of if a != start]
    ind = mule_indicators(tx, kyc, accts)
    victim_paid = sum(r["amount"] for r in trail if r["layer"] == 1)
    back = sum(t["amount"] for t in tx if t["to_account"] == start and t["from_account"] in layer_of)
    return {"victim_account": start, "victim_paid": victim_paid, "received_back": back, "trail": trail, "layers": {a: l for a, l in layer_of.items() if a != start},
            "mule_indicators": ind, "shared_kyc_mobiles": shared_kyc_links(kyc, accts), "complaint_links": complaint_crossmatch(kyc, accts),
            "cash_out": {"atm": sum(r["amount"] for r in trail if r["channel"] == "ATM"), "p2p_crypto": sum(r["amount"] for r in trail if "p2p" in (r["to_upi"] or ""))}}

def mermaid(res):
    L = ["flowchart LR", f'  V["Victim {res["victim_account"]}"]']
    names = {res["victim_account"]: "V"}
    def n(a):
        if a not in names: names[a] = f"N{len(names)}"; L.append(f'  {names[a]}["{a}<br/>L{res["layers"].get(a, "?")}"]')
        return names[a]
    agg = defaultdict(int)
    for r in res["trail"]:
        if r["to_account"] == "CASH": agg[(r["from_account"], "ATM cash")] += r["amount"]
        else: agg[(r["from_account"], r["to_account"])] += r["amount"]
    for (a, b), amt in agg.items():
        tb = 'ATM["ATM cash-out"]' if b == "ATM cash" else n(b)
        L.append(f"  {n(a)} -->|Rs {inr(amt)}| {tb}")
    return "\n".join(L)

SYSTEM = """You assist an Investigating Officer (TRAINING, SYNTHETIC data). From the JSON tool output ONLY, write a short money-trail summary:
victim loss, layer-1/2/3 accounts with holders, key red flags per account, cash-out, links to other complaints, shared KYC mobiles,
and recommended next steps (requests to banks for KYC/IP/CCTV, hold of balances, legal approvals). Every claim must cite the txn_id or UTR.
Say clearly: these are indicators requiring verification, not proof of guilt. Do not name anyone as guilty."""

def mock_summary(messages, tools):
    r = json.loads(messages[-1]["content"])
    L = ["# [MOCK] Money-trail summary (template)", f"Victim paid Rs {inr(r['victim_paid'])}; received back Rs {inr(r['received_back'])} (hook payout).", "", "## Accounts by layer"]
    for a, l in sorted(r["layers"].items(), key=lambda x: x[1]):
        i = r["mule_indicators"].get(a, {})
        L.append(f"- L{l} {a} {i.get('holder','')} risk={i.get('risk','n/a')}: {'; '.join(i.get('flags', []))}")
    L += ["", f"Cash-out: ATM Rs {inr(r['cash_out']['atm'])}, crypto P2P Rs {inr(r['cash_out']['p2p_crypto'])}", f"Shared KYC mobiles: {r['shared_kyc_mobiles']}", f"Linked complaints: {r['complaint_links']}",
          "", "Indicators only - verify each transaction (UTR) with bank records. Not proof of guilt. Not evidence."]
    return {"content": "\n".join(L), "tool_calls": []}

def check(res):
    key = data.answer_key("ANSWER_KEY_c_fraud_ledger.json")
    if not key: print("Answer key not present."); return True
    l1 = {a for a, l in res["layers"].items() if l == 1}; l2 = {a for a, l in res["layers"].items() if l == 2}
    tests = {"victim paid 4,85,000": res["victim_paid"] == key["victim"]["total_paid_inr"],
             "hook payout 1,500 found": res["received_back"] == 1500,
             "layer-1 mules (3 used by this victim)": l1 == {"SYNACC-2001-0101", "SYNACC-2002-0202", "SYNACC-2003-0303"},
             "layer-2 mules": {"SYNACC-3001-1001", "SYNACC-3002-1002"} <= l2,
             "controller reached": "SYNACC-4001-9001" in res["layers"],
             "shared KYC +91-07000-55500 detected": "+91-07000-55500" in res["shared_kyc_mobiles"],
             "complaint links found for goldenbull.desk": "SYNACC-2001-0101" in res["complaint_links"],
             "noise accounts not in trail": not any(a.startswith("SYNACC-9") for a in res["layers"])}
    for t, v in tests.items(): print(f"  [{'PASS' if v else 'FAIL'}] {t}")
    return all(tests.values())

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--account", default="SYNACC-1001-0001"); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    print(f"LAB 5C fraud analysis | {llm.describe()}")
    res = analyse(a.account)
    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(OUTPUT_DIR / "lab5_money_trail.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(res["trail"][0].keys())); w.writeheader(); w.writerows(res["trail"])
    (OUTPUT_DIR / "lab5_money_trail.mmd").write_text(mermaid(res))
    print(f"  trail rows={len(res['trail'])} accounts={len(res['layers'])} victim_paid={res['victim_paid']}")
    if a.check: raise SystemExit(0 if check(res) else 1)
    slim = {k: v for k, v in res.items() if k not in ("trail", "mule_indicators")}
    slim["mule_indicators"] = {a: {"holder": i["holder"], "risk": i["risk"], "flags": i["flags"]} for a, i in res["mule_indicators"].items()}
    slim["victim_payments"] = [f"{r['time']} Rs {r['amount']} -> {r['to_account']} {r['to_upi']} UTR {r['utr']}" for r in res["trail"] if r["layer"] == 1]
    resp = llm.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": json.dumps(slim, default=str, separators=(",", ":"))}], mock=mock_summary, max_tokens=900)
    txt = resp["content"] + f"\n\n---\nAI-assisted draft by {llm.describe()}. NOT evidence - verify every UTR in bank records.\n"
    (OUTPUT_DIR / "lab5_fraud_summary.md").write_text(txt)
    audit.log("lab5_fraud_analysis", "agent", {"account": a.account, "rows": len(res["trail"])}, txt)
    print(txt[:2500]); print("Saved outputs/lab5_money_trail.csv, lab5_money_trail.mmd (paste into https://mermaid.live to view), lab5_fraud_summary.md")

if __name__ == "__main__":
    main()
