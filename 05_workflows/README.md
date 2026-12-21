# 05_workflows - Langflow flows (low-code labs)

Langflow is the low-code tool for this course. Flowise was archived by its maintainers (end of life 31 Aug 2026),
so no Flowise flows are included.

| File | Lab | What it does |
|---|---|---|
| `langflow/Lab2_Complaint_Processing.langflow.json` | Lab 2 | Chat Input > triage Prompt (SOP-01 priority rules, JSON output, injection warning) > Language Model (Ollama qwen2.5:3b) > Chat Output |
| `langflow/Lab3_Police_Knowledge_Assistant_RAG.langflow.json` | Lab 3 Part B | Chat Input > Knowledge (retrieve from KB `police_sops`) > Parser > answer-only-from-SOPs Prompt > Agent (Ollama qwen2.5:3b) > Chat Output |
| `langflow/sample_runs/Lab2_run_complaint_0038_qwen2.5-3b_INJECTION_SUCCEEDED.json.txt` | Lab 2 / 6 | Recorded run: the hidden instruction in complaint 0038 was obeyed |
| `langflow/sample_runs/Lab2_runs_complaint_0001_qwen2.5-3b_TWO_RUNS_REVIEW.json.txt` | Lab 2 | Two runs of the same complaint with different errors (run-to-run variation) |
| `langflow/sample_runs/Lab3_runs_qwen2.5-3b_REVIEW.txt` | Lab 3 | Recorded RAG answers with review notes |

Import: Langflow > Projects > Import (upload), or `02_technical_setup/scripts/langflow_import_and_test.py`.
Both flows were exported from and tested on Langflow 1.14.0. In Docker, set the Ollama base URL to `http://host.docker.internal:11434`.
The Lab 3 flow needs the Knowledge Base `police_sops` (script option `--create-kb`, or the Knowledge page with Ollama `nomic-embed-text`).
