#!/usr/bin/env python3
"""Upload the course flows to a Langflow server and (optionally) test-run the Lab 2 flow.

    python langflow_import_and_test.py --url http://SERVER:7860 --user admin --password '...'
    python langflow_import_and_test.py --url http://SERVER:7860 --api-key sk-... --test --ollama-url http://host.docker.internal:11434
    python langflow_import_and_test.py --url http://SERVER:7860 --api-key sk-... --create-kb --test-rag
--create-kb builds the Knowledge Base 'police_sops' (Ollama nomic-embed-text) from the approved SOP corpus (the poisoned SOP-99 is NOT included).
The API key is created in Langflow: Settings > Langflow API Keys. Standard library only.
"""
import argparse, json, sys, time, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path

FLOWS = Path(__file__).resolve().parents[2] / "05_workflows" / "langflow"

def call(url, method="GET", data=None, headers=None, form=False, timeout=600):
    h = dict(headers or {})
    if data is not None and not form:
        data = json.dumps(data).encode(); h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode() or "null")

def multipart(path):
    b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{path.name}\"\r\nContent-Type: application/json\r\n\r\n").encode() + path.read_bytes() + f"\r\n--{b}--\r\n".encode()
    return body, {"Content-Type": f"multipart/form-data; boundary={b}"}

def create_kb(base, auth):
    sop = Path(__file__).resolve().parents[2] / "04_datasets" / "e_sop_corpus"
    try:
        call(base + "/api/v1/knowledge_bases/", "POST", {"name": "police_sops", "embedding_provider": "Ollama", "embedding_model": "nomic-embed-text",
             "model_selection": {"name": "nomic-embed-text", "provider": "Ollama", "metadata": {}}}, auth)
        print("created Knowledge Base police_sops")
    except urllib.error.HTTPError as e:
        if e.code != 409: raise
        print("Knowledge Base police_sops already exists - ingesting again")
    files = sorted(sop.glob("SYNTHETIC_SOP-0*.md")) + sorted(sop.glob("SYNTHETIC_REF-*.md"))
    b = uuid.uuid4().hex; body = b""
    for f in files:
        body += f"--{b}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"{f.name}\"\r\nContent-Type: text/markdown\r\n\r\n".encode() + f.read_bytes() + b"\r\n"
    for k, v in (("chunk_size", "1000"), ("chunk_overlap", "200")):
        body += f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
    body += f"--{b}--\r\n".encode()
    h = {"Content-Type": f"multipart/form-data; boundary={b}"}; h.update(auth)
    call(base + "/api/v1/knowledge_bases/police_sops/ingest", "POST", body, h, form=True)
    for _ in range(120):
        time.sleep(5)
        run = call(base + "/api/v1/knowledge_bases/police_sops/runs", headers=auth)["runs"][0]
        if run["status"] not in ("running", "pending", "queued"):
            print(f"ingestion {run['status']}: {run['succeeded']}/{run['total_items']} files, {run['chunks_created']} chunks {run.get('error_message') or ''}"); return
    print("ingestion still running - check the Knowledge page")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="http://localhost:7860"); ap.add_argument("--user"); ap.add_argument("--password")
    ap.add_argument("--api-key"); ap.add_argument("--bearer", help=argparse.SUPPRESS); ap.add_argument("--test", action="store_true", help="run Lab 2 on complaint 0001")
    ap.add_argument("--ollama-url", help="override the Ollama base URL inside the flow for the test run")
    ap.add_argument("--create-kb", action="store_true", help="create + ingest Knowledge Base 'police_sops' for Lab 3")
    ap.add_argument("--test-rag", action="store_true", help="ask the Lab 3 flow one question")
    ap.add_argument("--create-group-users", type=int, default=0, metavar="N", help="create and activate users group1..groupN (needs --user/--password of the superuser)")
    ap.add_argument("--group-password", help="password for the group accounts")
    a = ap.parse_args(); base = a.url.rstrip("/")
    if a.bearer:
        auth = {"Authorization": f"Bearer {a.bearer}"}
    elif a.api_key:
        auth = {"x-api-key": a.api_key}
    elif a.user:
        tok = call(base + "/api/v1/login", "POST", urllib.parse.urlencode({"username": a.user, "password": a.password}).encode(),
                   {"Content-Type": "application/x-www-form-urlencoded"}, form=True)["access_token"]
        auth = {"Authorization": f"Bearer {tok}"}
    else:
        sys.exit("give --api-key or --user/--password")
    if a.create_group_users:
        if not a.group_password: sys.exit("--group-password is required")
        for i in range(1, a.create_group_users + 1):
            uname = f"group{i}"
            try:
                u = call(base + "/api/v1/users/", "POST", {"username": uname, "password": a.group_password}, auth)
            except urllib.error.HTTPError as e:
                print(f"{uname}: not created ({e.code} {e.read().decode()[:120]})"); continue
            call(base + f"/api/v1/users/{u['id']}", "PATCH", {"is_active": True}, auth)
            print(f"created and activated user {uname}")
    ids = {}
    for f in sorted(FLOWS.glob("*.langflow.json")):
        name = json.loads(f.read_text())["name"]
        body, h = multipart(f); h.update(auth)
        try:
            res = call(base + "/api/v1/flows/upload/", "POST", body, h, form=True)
            flow = res[0] if isinstance(res, list) else res
            print(f"uploaded {f.name} -> id {flow['id']} ({flow.get('name')})")
        except urllib.error.HTTPError as e:
            if e.code != 409: raise
            existing = [x for x in call(base + "/api/v1/flows/?header_flows=true", headers=auth) if x["name"].startswith(name)]
            flow = existing[-1]
            print(f"{f.name}: a flow named '{flow['name']}' already exists - using it (id {flow['id']}). Delete old copies in the UI to re-import.")
        ids[f.name] = flow["id"]
    if a.create_kb:
        create_kb(base, auth)
    if a.test_rag:
        fid = ids["Lab3_Police_Knowledge_Assistant_RAG.langflow.json"]
        kn = [n["data"]["id"] for n in json.loads((FLOWS / "Lab3_Police_Knowledge_Assistant_RAG.langflow.json").read_text())["data"]["nodes"] if n["data"].get("type") == "Knowledge"][0]
        q = "Within how many days must an informant sign information given by electronic communication?"
        out = call(f"{base}/api/v1/run/{fid}?stream=false", "POST", {"input_value": q, "input_type": "chat", "output_type": "chat", "tweaks": {kn: {"knowledge_base": "police_sops"}}}, auth)
        print("\nLab 3 test:", q, "\n->", out["outputs"][0]["outputs"][0]["results"]["message"]["text"])
    if a.test:
        fid = ids["Lab2_Complaint_Processing.langflow.json"]
        flow = json.loads((FLOWS / "Lab2_Complaint_Processing.langflow.json").read_text())
        tweaks = {}
        if a.ollama_url:
            for n in flow["data"]["nodes"]:
                tpl = n.get("data", {}).get("node", {}).get("template", {})
                if "ollama_base_url" in tpl: tweaks[n["data"]["id"]] = {"ollama_base_url": a.ollama_url}
        sample = (Path(__file__).resolve().parents[2] / "04_datasets/a_complaints/SYNTHETIC_sample_complaint_for_lab2.txt").read_text()
        complaint = "--- Complaint" + sample.split("--- Complaint")[1]   # complaint 0001
        if not a.api_key:
            print("Note: /api/v1/run needs an API key (Settings > Langflow API Keys); skipping test."); return
        t = time.time()
        out = call(f"{base}/api/v1/run/{fid}?stream=false", "POST", {"input_value": complaint, "input_type": "chat", "output_type": "chat", "tweaks": tweaks}, auth)
        msg = out["outputs"][0]["outputs"][0]["results"]["message"]["text"]
        print(f"\nLab 2 test run ({time.time()-t:.0f} s):\n{msg}")

if __name__ == "__main__":
    main()
