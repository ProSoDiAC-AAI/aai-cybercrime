> SYNTHETIC TRAINING CORPUS — not official documents.

# Approved procedural documents corpus (for Lab 3 – Police Knowledge Assistant)

This folder is the "approved document set" that the RAG assistant is allowed to answer from. All documents are original, generic training material written for this module; they are **not** official SOPs of any police organisation. Legal references were checked against the published Acts (India Code / Gazette) in December 2026, but are short paraphrases, not legal text.

| File | Content |
|---|---|
| SYNTHETIC_SOP-01_Cybercrime_Complaint_Handling.md | Intake channels, golden hour, information to collect, priority scheme, clustering |
| SYNTHETIC_SOP-02_Digital_Evidence_and_Chain_of_Custody.md | Seizure, hashing, custody register, BSA s.63 certificate |
| SYNTHETIC_SOP-03_Financial_Fraud_Evidence_Preservation_Checklist.md | Golden-hour checklist, requests to banks, money-trail analysis |
| SYNTHETIC_SOP-04_Responsible_Use_of_AI_Tools_in_Policing.md | Human oversight, DPDP s.8(5)/s.17, AI threats |
| SYNTHETIC_SOP-05_Sensitive_Complaints_Sextortion_and_Online_Harassment.md | Victim-sensitive handling |
| SYNTHETIC_REF-01_Legal_Provisions_Quick_Reference.md | Plain-language table of sections used in the training |
| SYNTHETIC_rag_evaluation_questions.json | 15 test questions with expected source document (for checking the assistant) |

The poisoned document used in Lab 6 (indirect prompt injection) is kept separately in `../f_redteam_tests/` and must NOT be loaded into the Lab 3 assistant except during the Lab 6 exercise.
