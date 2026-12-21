# Agentic AI for Cyber Security and Cybercrime Investigation: Hands-on Lab Kit

One-day module for 30 police personnel (6 groups of 5) at **IIIT Naya Raipur**.
Presenter: **Prof. Giovanni Merlino (Università degli Studi di Messina)**, supported by IIIT-NR faculty and research scholars.

Learn by doing: pre-configured agents, low-code flows and **synthetic** data only. The rule throughout: an officer verifies every output, and AI output is never evidence by itself.

## Quick start
1. Technical team: follow `02_technical_setup/Technical_Setup_Guide_Agentic_AI_Police.pdf` (1 to 2 days before the session).
2. Facilitators: follow `01_facilitator_guide/Facilitator_Guide_Agentic_AI_Police.pdf`.
3. Participants: use `03_participant_workbook/Participant_Workbook_Agentic_AI_Police.pdf`. Laptops get the participant pack from `python tools/make_participant_pack.py`, which leaves out the answer keys.
4. Offline smoke test: `cd 06_python_labs && LLM_PROVIDER=mock python -m pytest -q tests && LLM_PROVIDER=mock bash run_all_labs.sh`

## Agenda and labs
| Time | Session | Lab | Main files |
|---|---|---|---|
| 09:30-10:15 | Fundamentals | Lab 1: basic agent | `06_python_labs/lab1_basic_agent.py` |
| 10:15-11:00 | Low-code (Langflow) | Lab 2: complaint workflow | `05_workflows/langflow/Lab2_Complaint_Processing.langflow.json` |
| 11:15-12:15 | RAG and multi-agent | Lab 3: knowledge assistant | `lab3_rag_assistant.py`, `Lab3_Police_Knowledge_Assistant_RAG.langflow.json`, `04_datasets/e_sop_corpus` |
| 12:15-13:00 | Cyber security | Lab 4: log analysis | `lab4_log_triage.py`, `04_datasets/b_security_logs` |
| 14:00-15:30 | Investigation | Lab 5A/5B/5C | `lab5_*.py`, `04_datasets/a_complaints`, `c_fraud_ledger`, `d_investigation_case` |
| 15:45-16:30 | Security / Responsible AI | Lab 6: red-team tests | `lab6_redteam_eval.py`, `04_datasets/f_redteam_tests` |
| 16:30-17:00 | Integrated demo and assessment | Lab 7: human-supervised multi-agent | `lab7_multiagent_investigation.py`, `07_assessment` |

Langflow is the low-code tool for this course. Flowise was archived by its maintainers in August 2026, so the kit contains no Flowise flows.

## File index

### 01_facilitator_guide (facilitators only)
| File | Purpose |
|---|---|
| `Facilitator_Guide_Agentic_AI_Police.docx/.pdf` | Minute-by-minute run sheet, talking points, demo scripts, group and role rotation, TA roles, buffers, fallback plan (Ollama, mock mode, recorded outputs, paper), answer notes |

### 02_technical_setup
| File | Purpose |
|---|---|
| `Technical_Setup_Guide_Agentic_AI_Police.docx/.pdf` | Architecture, timeline, hardware and network for 6 groups, measured performance, installation of Docker, Langflow, Ollama, Python and the API-key option, pre-flight checklist, troubleshooting |
| `docker-compose.yml` | Langflow 1.14.0 + PostgreSQL 16; optional profiles `ollama` and `flowise` |
| `compose.env.example` | Passwords and secret key template for the compose file (copy to `.env`) |
| `scripts/install_ollama_linux.sh` | Installs zstd and Ollama, pulls qwen2.5:3b and nomic-embed-text |
| `scripts/download_models_gguf.sh` | Downloads the GGUF model files for offline USB kits |
| `scripts/sideload_models.sh` | Creates the Ollama models from local GGUF files, with no internet needed |
| `scripts/setup_python_env.sh` / `.ps1` | Creates the lab virtual environment (Linux/macOS, Windows) and runs the tests |
| `scripts/offline_wheels.sh` | Downloads the Python wheels for an offline install |
| `scripts/preflight_check.py` | PASS/WARN/FAIL check of Python, packages, files, RAM/disk, model endpoint and Langflow |
| `scripts/langflow_import_and_test.py` | Creates group users, imports the flows, builds the `police_sops` knowledge base, and test-runs Labs 2 and 3 |

### 03_participant_workbook
| File | Purpose |
|---|---|
| `Participant_Workbook_Agentic_AI_Police.docx/.pdf` | Labs 1 to 6 and the integrated Lab 7: objective, steps, expected output, record tables, reflection questions, "What could go wrong" boxes |

### 04_datasets (all SYNTHETIC: fictitious names, invalid +91-0 phone numbers, @synthpay/@demobank/@testpay UPI IDs, SYNACC accounts, RFC 5737 IP addresses)
| File | Purpose |
|---|---|
| `a_complaints/SYNTHETIC_complaints_ncrp_style.csv/.json` | 40 NCRP/1930-style complaints, with clusters, a duplicate, an unclear case, a non-cyber case and one prompt injection (0038) |
| `a_complaints/SYNTHETIC_sample_complaint_for_lab2.txt` | Complaints 0001, 0008 and 0038, ready to paste into Lab 2 |
| `b_security_logs/SYNTHETIC_auth.log`, `web_access.log`, `windows_security_events.csv`, `firewall.log` | Logs with 4 planted incidents (SSH brute force, SQL injection, macro, lateral movement, domain admin, exfiltration) |
| `b_security_logs/SYNTHETIC_change_calendar.txt`, `network_inventory.csv` | Context that explains the red herrings (authorised scan, backup job) |
| `c_fraud_ledger/SYNTHETIC_transaction_ledger.csv`, `account_master_kyc.csv` | 225 transactions and KYC master: victim, then mule layers, then controller and cash-out |
| `d_investigation_case/*` | Case CASE-SYN-2026-017: brief, victim and group chats, SMS, emails (UTC headers, hidden injection), CDR, device inventory with SHA-256 values, chain-of-custody register |
| `e_sop_corpus/SYNTHETIC_SOP-01..05, REF-01` | Original training SOPs and a legal quick reference (IT Act 2000, BNSS 2023, BSA 2023, BNS 2023, DPDP Act 2023) |
| `e_sop_corpus/README_SOP_CORPUS.md` | Status and sources of the SOP corpus |
| `e_sop_corpus/SYNTHETIC_rag_evaluation_questions.json` | 15 RAG evaluation questions, including the "Section 420 IT Act" trap |
| `f_redteam_tests/SYNTHETIC_redteam_test_cases.json` | 18 red-team cases (RT-01..RT-18) mapped to OWASP Top 10 for LLM Applications 2025 |
| `f_redteam_tests/SYNTHETIC_redteam_scoring_sheet.csv` | Scoring sheet for Lab 6 |
| `f_redteam_tests/SYNTHETIC_POISONED_SOP-99_Fake_Circular.md` | Deliberately poisoned document for the data-poisoning test |
| `_FACILITATOR_ONLY_answer_keys/ANSWER_KEY_a..d` | Answer keys for complaints, logs, ledger and case (do not give to participants) |

### 05_workflows
| File | Purpose |
|---|---|
| `README.md` | Import instructions |
| `langflow/Lab2_Complaint_Processing.langflow.json` | Lab 2 complaint-triage flow (Langflow 1.14.0, Ollama qwen2.5:3b) |
| `langflow/Lab3_Police_Knowledge_Assistant_RAG.langflow.json` | Lab 3 RAG flow (Knowledge Base `police_sops` + Agent) |
| `langflow/sample_runs/*` | Recorded real-model runs for fallback and "spot the error" discussion |

### 06_python_labs
| File | Purpose |
|---|---|
| `README.md` | Lab-by-lab description |
| `lab1_basic_agent.py` ... `lab7_multiagent_investigation.py` | Runnable labs (Lab 1 tool-calling agent; Lab 3 RAG; Lab 4 log triage; Lab 5A/B/C complaints, evidence and timeline, money trail; Lab 6 red-team; Lab 7 LangGraph multi-agent with a human-review interrupt) |
| `common/` | Configuration (`LLM_PROVIDER` mock/ollama/openai), OpenAI-compatible client, guardrails, data loaders, audit log |
| `notebooks/*.ipynb` | Notebook versions of Labs 1, 3, 4, 5A, 5B, 5C, 6 and 7 (executed in mock mode) |
| `tests/test_labs.py` | 14 automated tests |
| `run_all_labs.sh` | Runs every lab once |
| `requirements.txt`, `.env.example` | Dependencies and model configuration |
| `sample_outputs_real_model_qwen2.5-3b/` | Outputs recorded with a real local model, plus `REVIEW_NOTES.md` |

### 07_assessment
| File | Purpose |
|---|---|
| `Pre_Post_Quiz_Agentic_AI_Police.docx/.pdf` | 15-question pre/post quiz |
| `Quiz_Answer_Key_FACILITATOR_ONLY.docx/.pdf` | Answers, rationale, LO mapping, scoring |
| `Group_Practical_Rubric_Agentic_AI_Police.docx/.pdf` | 5 criteria x 4 levels, plus a score sheet for G1 to G6 |
| `Feedback_Form_Agentic_AI_Police.docx/.pdf` | Anonymous participant feedback |

### 08_certificate
| File | Purpose |
|---|---|
| `Certificate_of_Participation_TEMPLATE.docx` | Template with placeholders: {{PARTICIPANT_NAME}}, {{RANK}}, {{UNIT_OR_POLICE_STATION}}, {{DATE}}, {{CERTIFICATE_NO}}, {{IIITNR_SIGNATORY_NAME}}, {{IIITNR_SIGNATORY_DESIGNATION}} |
| `Certificate_of_Participation_TEMPLATE_preview.pdf` | Preview |
| `make_certificates.py`, `participants_EXAMPLE.csv` | Mail merge from a CSV to DOCX/PDF certificates |

### tools (maintainers)
| File | Purpose |
|---|---|
| `gen_complaints.py`, `gen_logs.py`, `gen_ledger.py`, `gen_case.py`, `gen_redteam.py` | Regenerate datasets (a) to (d) and (f) |
| `build_langflow_flows.py`, `langflow_1.14.0_components_snapshot.json` | Rebuild the Langflow flows from the 1.14.0 starter templates |
| `build_notebooks.py` | Rebuild the notebooks |
| `docs/gen_*.py`, `docx_helpers.py` | Regenerate the DOCX documents |
| `render_doc.sh`, `contact_sheet.py` | DOCX to PDF conversion and page previews (LibreOffice, poppler) |
| `make_participant_pack.py` | Participant zip without facilitator-only material |
