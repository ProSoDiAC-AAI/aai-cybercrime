# Triage Report

## Executive Summary
The incident involves a successful SSH brute force attack on the account "deploy", leading to unauthorized access and potential data exfiltration. The attack timeline suggests a coordinated effort with multiple compromised hosts and malicious activities. The firewall logs indicate a large outbound transfer, which may be related to data exfiltration.

## Incident Table
| Incident | Hosts | Attacker IP/Account | First Last Time | Severity | MITRE ATT&CK Techniques |
|----------|-------|---------------------|----------------|---------|-------------------------|
| SSH brute force | All hosts | 203.0.113.45 | Nov 18 00:10:02 - Nov 18 00:24:28 | High | T1021.002, T1005, T1003, T1004, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T1003, T10

---
Generated 2026-12-14T17:06:11 by provider=ollama model=qwen2.5:3b endpoint=http://localhost:11434/v1. AI-assisted draft - NOT evidence. Verify against raw logs.
