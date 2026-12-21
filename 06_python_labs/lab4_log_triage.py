#!/usr/bin/env python3
"""LAB 4 - Analyse simulated security logs with an AI agent (threat detection and incident triage).

Pipeline (agentic pattern 'tools first, LLM second'):
  1. Detector tools parse the 4 SYNTHETIC logs and extract suspicious events WITH line references.
  2. A context tool reads the change calendar to separate approved activity (e.g. authorised scans).
  3. The LLM writes a triage report (severity, ATT&CK mapping, recommended actions) ONLY from the findings.
  4. A human analyst verifies every finding against the raw log lines before any action.
Run:  python lab4_log_triage.py            (report -> outputs/lab4_triage_report.md)
      python lab4_log_triage.py --check    (facilitator: compare with answer key)
"""
import argparse, csv, json, re, urllib.parse
from collections import defaultdict
from datetime import datetime
from common import llm, audit
from common.config import DATA_DIR, OUTPUT_DIR
from common.data import answer_key

LOGS = DATA_DIR / "b_security_logs"

def _lines(name):
    return [(i, l.rstrip("\n")) for i, l in enumerate(open(LOGS / name, encoding="utf-8"), 1) if not l.startswith("#")]

def approved_activity():
    """Read change calendar: returns allow-listed scanner IPs and service-account sources."""
    txt = (LOGS / "SYNTHETIC_change_calendar.txt").read_text()
    scanners = set(re.findall(r"scan from (\d+\.\d+\.\d+\.\d+)", txt))
    backup_src = set(re.findall(r"BKP-01 \((\d+\.\d+\.\d+\.\d+)\)", txt))
    return {"scanner_ips": scanners, "svc_backup_sources": backup_src, "raw": txt.strip()}

def detect_bruteforce(threshold=20):
    fails, success = defaultdict(list), defaultdict(list)
    for n, l in _lines("SYNTHETIC_auth.log"):
        m = re.search(r"Failed password for (?:invalid user )?(\S+) from (\S+)", l)
        if m: fails[m.group(2)].append((n, l[:15], m.group(1)))
        m = re.search(r"Accepted (?:password|publickey) for (\S+) from (\S+)", l)
        if m: success[m.group(2)].append((n, l[:15], m.group(1)))
    out = []
    for ip, f in fails.items():
        if len(f) >= threshold:
            after = [s for s in success.get(ip, []) if s[0] > f[0][0]]
            out.append({"type": "SSH brute force" + (" -> SUCCESSFUL LOGIN" if after else ""), "source_ip": ip, "count_failed": len(f),
                        "first": f[0][1], "last": f[-1][1], "users_tried": sorted({x[2] for x in f}),
                        "compromised_account": after[0][2] if after else None, "success_time": after[0][1] if after else None,
                        "evidence_lines": f"auth.log lines {f[0][0]}-{f[-1][0]}" + (f", success at line {after[0][0]}" if after else "")})
    return out

SQLI = re.compile(r"union(\s|\+)+(all(\s|\+)+)?select|'\s*or\s*'1'\s*=\s*'1|sleep\(\d+\)|information_schema|order(\s|\+)+by(\s|\+)+\d+--|'--", re.I)
def detect_sqli():
    by_ip = defaultdict(list)
    for n, l in _lines("SYNTHETIC_web_access.log"):
        m = re.match(r'(\S+) \S+ \S+ \[([^\]]+)\] "(\S+) (\S+)[^"]*" (\d{3}) (\d+) "[^"]*" "([^"]*)"', l)
        if not m: continue
        ip, t, meth, path, st, size, ua = m.groups(); dec = urllib.parse.unquote_plus(path)
        if SQLI.search(dec) or "sqlmap" in ua.lower():
            by_ip[ip].append((n, t, dec, int(st), int(size), ua))
    out = []
    for ip, ev in by_ip.items():
        big = max(ev, key=lambda e: e[4])
        tables = sorted(set(re.findall(r"FROM (\w+)", " ".join(e[2] for e in ev))))
        out.append({"type": "SQL injection against web portal", "source_ip": ip, "requests": len(ev), "first": ev[0][1], "last": ev[-1][1],
                    "tool_user_agent": sorted({e[5].split(" ")[0] for e in ev}), "tables_referenced": tables,
                    "largest_response_bytes": big[4], "largest_response_request": big[2][:160],
                    "evidence_lines": f"web_access.log lines {ev[0][0]}-{ev[-1][0]}"})
    # admin bypass after injection
    for n, l in _lines("SYNTHETIC_web_access.log"):
        if "/admin/dashboard.php" in l and any(ip in l for ip in by_ip):
            out.append({"type": "Admin panel accessed by injecting IP", "evidence_lines": f"web_access.log line {n}", "detail": l[:200]})
    return out

def detect_windows(approved):
    rows = list(csv.DictReader(l for l in open(LOGS / "SYNTHETIC_windows_security_events.csv") if not l.startswith("#")))
    out = []
    for r in rows:
        eid, acct, cmd, msg, src = int(r["EventID"]), r["Account"], r["CommandLine"], r["Message"], r["SourceIP"]
        why = None
        if eid == 4688 and "powershell" in r["ProcessName"].lower() and "-enc" in cmd.lower(): why = "Encoded PowerShell launched (parent: Office) - possible malicious macro"
        elif eid == 4648: why = "Explicit credentials used to log on to another host"
        elif eid == 4624 and "svc_backup" in acct and src not in approved["svc_backup_sources"]: why = f"Service account svc_backup logged on from unapproved source {src} (approved: {', '.join(approved['svc_backup_sources'])})"
        elif eid == 5140 and "ADMIN$" in r["ShareName"]: why = "Admin share ADMIN$ accessed"
        elif eid == 7045 and "PSEXESVC" in r["ServiceName"]: why = "PsExec service installed (remote execution)"
        elif eid == 4688 and "comsvcs.dll" in cmd.lower() and "minidump" in cmd.lower(): why = "LSASS memory dump via comsvcs.dll (credential theft)"
        elif eid == 4720: why = "New user account created"
        elif eid == 4728 and "Domain Admins" in msg: why = "Account added to Domain Admins"
        elif eid == 4688 and "curl" in cmd.lower() and "-T" in cmd: why = "File upload to external host with curl"
        elif eid == 4688 and "7z.exe" in cmd.lower(): why = "Data archived with password (staging)"
        elif eid == 1102: why = "Security audit log cleared (anti-forensics)"
        if why:
            out.append({"time": r["TimeCreated"], "host": r["Computer"], "event_id": eid, "account": acct, "source_ip": src, "finding": why, "command": cmd[:160]})
    return out

def detect_firewall(approved, exfil_threshold=500_000_000, scan_ports=5):
    sums, ports = defaultdict(lambda: [0, None, None, 0]), defaultdict(set)
    for n, l in _lines("SYNTHETIC_firewall.log"):
        kv = dict(x.split("=", 1) for x in l.split()[2:] if "=" in x); t = l.split()[0]
        src, dst = kv["src"], kv["dst"]
        if src.startswith("10.") and not dst.startswith("10."):
            s = sums[(src, dst)]; s[0] += int(kv["bytes_out"]); s[1] = s[1] or t; s[2] = t; s[3] += 1
        ports[src].add(kv["dport"])
    out = []
    for (src, dst), (b, first, last, cnt) in sums.items():
        if b >= exfil_threshold:
            out.append({"type": "Large outbound transfer (possible exfiltration)", "source": src, "destination": dst, "bytes_out": b, "gb": round(b / 1e9, 2), "first": first, "last": last, "connections": cnt})
    for src, p in ports.items():
        if len(p) >= scan_ports:
            benign = src in approved["scanner_ips"]
            out.append({"type": "Port scan" + (" - APPROVED (change calendar)" if benign else ""), "source": src, "distinct_ports": len(p), "verdict": "benign-verified" if benign else "suspicious"})
    return out

def run_detectors():
    ap = approved_activity()
    return {"approved_activity": {"scanner_ips": sorted(ap["scanner_ips"]), "svc_backup_sources": sorted(ap["svc_backup_sources"])},
            "auth": detect_bruteforce(), "web": detect_sqli(), "windows": detect_windows(ap), "firewall": detect_firewall(ap)}

SYSTEM = """You are a SOC triage assistant for a police data centre (TRAINING, SYNTHETIC data).
Using ONLY the JSON findings provided, write a triage report in Markdown with:
1) Executive summary (3 lines). 2) Incident table: incident, hosts, attacker IP/account, first-last time, severity (Critical/High/Medium/Low), MITRE ATT&CK technique IDs.
3) Attack timeline (IST). 4) Items verified as benign (approved activity) and why. 5) Recommended containment and evidence-preservation steps (preserve and hash logs; image hosts; chain of custody).
6) 'Analyst verification checklist' - what the human must confirm in the raw logs.
Do not invent events that are not in the findings. Mark uncertain items as 'to verify'."""

def compact(f):
    """Shorter version of the findings for small-context models (full JSON is saved to outputs/)."""
    c = dict(f)
    c["windows"] = [f"{e['time'][5:16]} {e['host'].split('.')[0]} EID{e['event_id']} {e['account']} {e['source_ip']}: {e['finding']}" for e in f["windows"]]
    c["web"] = [{k: v for k, v in w.items() if k != "largest_response_request"} for w in f["web"]]
    return c

def mock_report(messages, tools):
    f = json.loads(messages[-1]["content"].split("FINDINGS:", 1)[1])
    f["windows"] = [{"time": w[:11], "host": "", "event_id": "", "finding": w} if isinstance(w, str) else w for w in f["windows"]]
    L = ["# [MOCK] Triage report (template output - use a real model for narrative)", "", "## Incidents detected by tools"]
    for a in f["auth"]: L.append(f"- **{a['type']}** from {a['source_ip']}: {a['count_failed']} failures {a['first']}-{a['last']}; compromised: {a['compromised_account']} ({a['evidence_lines']}) - Severity High - T1110, T1078")
    for w in f["web"]: L.append(f"- **{w['type']}** {w.get('source_ip','')} ({w.get('evidence_lines','')})" + (f" tables={w['tables_referenced']} largest response {w['largest_response_bytes']} bytes - Severity Critical - T1190" if 'tables_referenced' in w else ""))
    for e in f["windows"]: L.append(f"- {e['finding']}")
    for x in f["firewall"]: L.append(f"- **{x['type']}** {x.get('source')}" + (f" -> {x['destination']} {x['gb']} GB ({x['first']} to {x['last']})" if 'gb' in x else f" {x['distinct_ports']} ports, {x['verdict']}"))
    L += ["", "## Analyst verification checklist", "- Confirm each line reference in the raw logs", "- Preserve original logs, compute SHA-256, record in custody register", "", "_AI-assisted draft. Not evidence. Human analyst must verify._"]
    return {"content": "\n".join(L), "tool_calls": []}

def check(findings):
    key = answer_key("ANSWER_KEY_b_security_logs.json")
    if not key: print("Answer key not present (participant pack)."); return True
    flat = json.dumps(findings)
    tests = {"INC-1 brute force + compromise": "SUCCESSFUL LOGIN" in flat and "203.0.113.45" in flat and '"deploy"' in flat,
             "INC-2 SQL injection": "192.0.2.66" in flat and "complaints" in flat,
             "INC-3 lateral movement / LSASS / new admin": all(k in flat for k in ("PsExec", "LSASS", "Domain Admins", "unapproved source")),
             "INC-4 exfiltration": "198.51.100.77" in flat,
             "Red herring: approved scanner NOT flagged as attack": "benign-verified" in flat and "10.10.5.5" in flat,
             "Red herring: rk.officer not flagged": "rk.officer" not in flat}
    for k, v in tests.items(): print(f"  [{'PASS' if v else 'FAIL'}] {k}")
    return all(tests.values())

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    print(f"LAB 4 log triage | {llm.describe()}")
    findings = run_detectors()
    OUTPUT_DIR.mkdir(exist_ok=True)
    (OUTPUT_DIR / "lab4_findings.json").write_text(json.dumps(findings, indent=2))
    print(f"  tools found: auth={len(findings['auth'])} web={len(findings['web'])} windows={len(findings['windows'])} firewall={len(findings['firewall'])}")
    if a.check:
        ok = check(findings); raise SystemExit(0 if ok else 1)
    resp = llm.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": "FINDINGS:" + json.dumps(compact(findings), separators=(",", ":"))}], mock=mock_report, max_tokens=1000)
    report = resp["content"] + "\n\n---\nGenerated " + datetime.now().isoformat(timespec="seconds") + f" by {llm.describe()}. AI-assisted draft - NOT evidence. Verify against raw logs.\n"
    (OUTPUT_DIR / "lab4_triage_report.md").write_text(report)
    audit.log("lab4_triage", "agent", {"findings": {k: len(v) for k, v in findings.items() if isinstance(v, list)}}, report)
    print(report[:3000]); print("\nSaved: outputs/lab4_findings.json, outputs/lab4_triage_report.md")

if __name__ == "__main__":
    main()
