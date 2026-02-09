# Tech Hive Advisory Risk Intelligence Library

Search, filter, and inspect curated risks across AI, Privacy, and Security domains, designed for AI governance, security, and privacy teams.

## Overview
Risk Library is a web app that provides structured risk statements with IDs, categories, sub-categories, tags, and references to leading frameworks (e.g. GDPR, EU AI Act, NIST AI RMF, ENISA, ISO/IEC 42001). It helps AI governance leads, CISOs, DPOs, and privacy specialists bootstrap and standardise their AI risk registers.

## Features
150 curated AI, privacy, and security risks with stable IDs (e.g. AI-R-001).

- Filters by Category (Data, Model, Infrastructure, Governance, Societal) and Sub-category (e.g. Data privacy, Bias & fairness, Robustness).
- Rich tags per risk, covering use cases (e.g. credit-scoring, workplace), techniques (LLM, data-poisoning), and frameworks (GDPR, EU AI Act, NIST AI RMF, ENISA, ISO/IEC 27001/42001).
- Concise risk descriptions focused on cause → event → impact to support DPIAs, threat modelling, and policy work.

## Intended users
- AI governance and risk management teams needing a starting taxonomy for AI risk.
- Privacy teams and DPOs preparing DPIAs or AI Act risk management documentation.
- CISOs and security architects extending threat models to AI systems.

## Usage
- Filter by Category and Sub-category to focus on a part of the AI lifecycle or control area.
- Use search to find risks by title, tags, or framework references.
- Copy risk IDs, descriptions, and tags into your own risk register, GRC tool, or AI documentation.

## Data and sources
The library is compiled from widely discussed AI risk patterns and aligned with public frameworks such as NIST AI RMF, ENISA AI Threat Landscape, EU AI Act materials, GDPR guidance, and ISO/IEC security and AI management standards. It is intended as an opinionated starting point, not legal advice or a complete catalogue of all possible risks.

## Contributing
Contributions are welcome:

- Propose new risks, tags, or categories.
- Suggest improvements to descriptions or framework mappings.
- Open issues for bugs, UI suggestions, or feature ideas (e.g. exports, persona-specific views).

---

## Technical Setup

### Prerequisites
- Node.js 18+ (for Vite)
- Python 3.10+

### Install
```bash
npm install
python3 -m pip install -r requirements.txt
```

### Generate risk data
```bash
npm run ingest
```
This writes:
- `data/risks_canonical.json`
- `data/risks_review.csv`
- `data/ingestion_report.json`
- `public/data/risks.json`

### Run the UI
```bash
npm run dev
```

### Notes
- If `camelot` or `python-pptx` are not available, the ingestion script will still run but will skip PDF table parsing or PPTX extraction.
- The UI will show sample data until `public/data/risks.json` is generated.