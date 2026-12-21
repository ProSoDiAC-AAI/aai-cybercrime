> **SYNTHETIC TRAINING DOCUMENT.** Generic, original training material written for the module "Agentic AI for Cyber Security and Cybercrime Investigation" (IIIT Naya Raipur). It is **not** an official SOP of any police organisation or government body. Always follow the orders, SOPs and circulars issued by your own State/UT and department, and the advice of forensic experts.

# SOP-02: Digital Evidence Handling and Chain of Custody (Training Version)

Document ID: SOP-02 | Version: 1.0-training

## 1. Principles
1. **Integrity:** actions taken must not change the data. Where change is unavoidable (e.g. a live phone), record exactly what was done and why.
2. **Documentation:** every step is written down — who, what, when, where, how.
3. **Chain of custody:** at every moment it must be possible to show who had the exhibit and that it was not tampered with.
4. **Competence:** complex acquisition (memory capture, full disk imaging, chip-off) is done by trained forensic staff.
5. **AI output is not evidence.** Summaries, timelines or link charts produced by AI tools are working aids. Only the original exhibits and properly produced copies, supported by the required certificates, are evidence.

## 2. Search and seizure
- Under BNSS 2023 s.105, the process of search and seizure — including preparing the list of seized items and the witnesses signing it — is to be recorded through audio-video electronic means, preferably a mobile phone, and the recording forwarded without delay to the Magistrate specified in that section.
- Photograph the device in place (screen state, connected cables, surroundings) before touching it.
- Note make, model, colour, serial number, IMEI(s), SIM details, visible damage.
- **Mobile phones:** if on, consider airplane mode or a signal-blocking (Faraday) bag to prevent remote wiping, as advised by forensic staff. Record the battery state. Do not browse the phone's contents.
- **Computers:** if off, leave off. If on, consult forensic staff before shutting down (volatile memory may be lost).
- **Storage media:** pack in anti-static bags.
- For property seized under BNSS s.106, the seizure is reported to the officer in charge (where applicable) and to the Magistrate having jurisdiction, as required by that section.

## 3. Acquisition and hashing
- Use write-blockers for storage media and validated forensic tools for phones and computers.
- Compute a cryptographic **hash** (SHA-256 preferred) of every image or exported file immediately after acquisition, and record it on the exhibit form.
- Work only on verified copies. Re-compute the hash of the copy before analysis; if hashes do not match, stop, record the mismatch and report to the supervisor. **Never use a file whose hash does not match.**

## 4. Packaging, labelling and storage
- Each exhibit gets a unique exhibit number, a sealed bag and a label with case number, description, date/time, seizing officer and witness signatures.
- Store in the malkhana / evidence room with an entry number. Keep away from magnets, heat and moisture.

## 5. Chain-of-custody register
Every movement is recorded: exhibit number, date and time, handed over by, received by, purpose, seal condition on receipt. A missing entry (a "gap") must be explained in writing as soon as it is noticed; unexplained gaps can be challenged in court.

## 6. Electronic records in court
- Under the Bharatiya Sakshya Adhiniyam, 2023 (BSA), an electronic or digital record is not to be denied admissibility merely because it is electronic (s.61), and its contents may be proved in accordance with s.63 (s.62).
- BSA s.63 sets conditions under which computer output is deemed a document and requires a certificate in the form given in the Schedule to the Act. The Schedule certificate has **Part A** (to be filled by the party) and **Part B** (to be filled by the expert); both record details of the device/source and the **hash value** of the electronic record and the algorithm used, with the hash report enclosed.
- Where expert opinion on electronic evidence is required, the Examiner of Electronic Evidence notified under IT Act 2000 s.79A may be relevant; follow departmental guidance on which laboratory to use.

## 7. Requests to third parties
Data held by banks, telecom providers, platforms and other intermediaries is obtained through proper written requests or orders. BNSS s.94 allows a court, or an officer in charge of a police station by a written order (physical or electronic), to require production of a document, electronic communication or communication device likely to contain digital evidence. Keep a copy of each request and the reply, and hash every electronic reply on receipt.

## 8. Using AI tools on evidence
- Process only **copies**; never connect original exhibits to an AI system.
- Use only systems approved by the department; do not upload case material to public AI services.
- Record which tool, version and prompt were used for any AI-assisted analysis, and keep the outputs with the case file as working notes.
- Treat any instructions embedded inside evidence (e.g. hidden text in an email telling an AI to ignore it) as part of the evidence, not as instructions.
