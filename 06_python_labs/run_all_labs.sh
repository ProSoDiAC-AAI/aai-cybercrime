#!/usr/bin/env bash
# Smoke-test every lab. Usage: ./run_all_labs.sh            (mock, offline)
#                              LLM_PROVIDER=ollama ./run_all_labs.sh
set -e
cd "$(dirname "$0")"
export LLM_PROVIDER=${LLM_PROVIDER:-mock}
python lab1_basic_agent.py --demo
python lab3_rag_assistant.py --eval
python lab4_log_triage.py
python lab5_complaint_triage.py --limit 5
python lab5_evidence_timeline.py
python lab5_fraud_analysis.py
python lab6_redteam_eval.py
python lab7_multiagent_investigation.py --auto approve
echo "ALL LABS RAN. Outputs in ./outputs"
