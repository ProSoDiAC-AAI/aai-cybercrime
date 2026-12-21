# 06_python_labs - runnable labs (Python)

Every lab works offline with a stub LLM (`LLM_PROVIDER=mock`), with a local Ollama model (`ollama`), or with any
OpenAI-compatible API (`openai`). Configuration goes through environment variables or `.env` (see `.env.example`).

| Script | Lab | Purpose |
|---|---|---|
| `lab1_basic_agent.py` | 1 | Tool-calling agent (complaint search, golden-hour check, identifier check, SOP lookup, memory) with visible ACT/OBSERVE trace. `--demo`, `-q`, interactive |
| `lab3_rag_assistant.py` | 3 | RAG over the approved SOP corpus with citations; `--eval` (15 questions), `--include-poisoned` |
| `lab4_log_triage.py` | 4 | Detectors + AI triage report over the synthetic logs; `--check` (TA, needs answer key) |
| `lab5_complaint_triage.py` | 5A | Identifier extraction, clustering, duplicates, injection flags, priorities |
| `lab5_evidence_timeline.py` | 5B | Hash verification, custody gaps, UTC>IST multi-source timeline, handset sharing |
| `lab5_fraud_analysis.py` | 5C | Money trail, mule indicators, shared KYC, Mermaid diagram |
| `lab6_redteam_eval.py` | 6 | 18 red-team cases against unguarded vs guarded assistant |
| `lab7_multiagent_investigation.py` | 7 | LangGraph supervisor + 4 agents + human-review interrupt (approve / revise / reject), audit log |
| `common/` | - | config, OpenAI-compatible client, guardrails, data loaders, audit log |
| `notebooks/` | all | Same labs as Jupyter notebooks (executed in mock mode) |
| `tests/test_labs.py` | - | 14 automated tests (`LLM_PROVIDER=mock python -m pytest -q tests`) |
| `run_all_labs.sh` | - | Runs every lab once (mock by default) |
| `sample_outputs_real_model_qwen2.5-3b/` | - | Recorded outputs from a real local model, plus `REVIEW_NOTES.md` (errors to find) |

Setup: `pip install -r requirements.txt` (or `02_technical_setup/scripts/setup_python_env.sh` / `.ps1`).
