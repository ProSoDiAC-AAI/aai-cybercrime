"""Minimal OpenAI-compatible chat client (works with Ollama's /v1 endpoint, OpenAI, vLLM, LM Studio, etc.)
plus a deterministic MOCK model so every lab runs offline. Uses only the Python standard library."""
import json, urllib.request, urllib.error, uuid
from .config import settings

class LLMError(RuntimeError):
    pass

def _post(url, payload, api_key, timeout):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key or 'none'}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise LLMError(f"HTTP {e.code} from {url}: {e.read().decode()[:400]}")
    except urllib.error.URLError as e:
        raise LLMError(f"Cannot reach {url}: {e.reason}. Is Ollama running / is the endpoint correct? Tip: set LLM_PROVIDER=mock to continue offline.")

def chat(messages, tools=None, temperature=0.0, mock=None, max_tokens=900):
    """Return {'content': str, 'tool_calls': [{'id','name','arguments'(dict)}]}.
    mock: optional callable(messages, tools) -> same dict, used when LLM_PROVIDER=mock."""
    s = settings()
    if s["provider"] == "mock":
        return (mock or default_mock)(messages, tools)
    if s["provider"] == "openai" and not s["model"]:
        raise LLMError("LLM_MODEL must be set when LLM_PROVIDER=openai")
    messages = fit_context(messages)
    payload = {"model": s["model"], "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
    if tools:
        payload["tools"] = tools
    data = _post(s["base_url"] + "/chat/completions", payload, s["api_key"], s["timeout"])
    msg = data["choices"][0]["message"]
    calls = []
    for tc in msg.get("tool_calls") or []:
        args = tc["function"].get("arguments") or "{}"
        try:
            args = json.loads(args) if isinstance(args, str) else args
        except json.JSONDecodeError:
            args = {"_raw": args}
        calls.append({"id": tc.get("id") or str(uuid.uuid4()), "name": tc["function"]["name"], "arguments": args})
    return {"content": msg.get("content") or "", "tool_calls": calls}

def fit_context(messages):
    """Small local models often run with a 4,096-token context (Ollama default). Roughly estimate tokens
    (~3.5 characters per token) and shorten the longest message in the middle if the prompt is too big.
    Set LLM_MAX_PROMPT_TOKENS (default 3000) higher if your server uses a larger context (e.g. OLLAMA_CONTEXT_LENGTH=8192)."""
    import os, copy
    limit = int(os.getenv("LLM_MAX_PROMPT_TOKENS", "3000"))
    est = lambda ms: sum(len(str(m.get("content") or "")) for m in ms) / 3.5
    if est(messages) <= limit:
        return messages
    ms = copy.deepcopy(messages)
    i = max(range(len(ms)), key=lambda k: len(str(ms[k].get("content") or "")))
    c = str(ms[i]["content"]); excess = int((est(ms) - limit) * 3.5) + 200
    keep = max(len(c) - excess, 800); head = int(keep * 0.7)
    ms[i]["content"] = c[:head] + "\n[... text shortened to fit the model's context window - see full data in the output files ...]\n" + c[-(keep - head):]
    return ms

def embed(texts):
    s = settings()
    if s["embed_provider"] == "none":
        raise LLMError("EMBED_PROVIDER=none")
    data = _post(s["embed_base_url"] + "/embeddings", {"model": s["embed_model"], "input": texts}, s["embed_api_key"], s["timeout"])
    return [d["embedding"] for d in data["data"]]

def default_mock(messages, tools):
    """Generic mock: no tool calls; returns a short, clearly-labelled text built from the prompt."""
    last = next((m["content"] for m in reversed(messages) if m["role"] in ("user", "tool")), "")
    snippet = " ".join(str(last).split())[:300]
    return {"content": f"[MOCK LLM OUTPUT - replace with a real model for meaningful text]\nInput received ({len(str(last))} chars): {snippet}", "tool_calls": []}

def describe():
    s = settings()
    return f"provider={s['provider']} model={s['model']} endpoint={s['base_url'] if s['provider'] != 'mock' else '(offline mock)'}"
