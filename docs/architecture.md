# OfferShield Architecture

## Current implementation

- **Primary frontend:** React, TypeScript, Vite, and Tailwind CSS (`apps/frontend`).
- **Backend:** Python and FastAPI (`apps/api`).
- **Document processing:** PyMuPDF and Tesseract OCR for supported uploaded documents.
- **Risk assessment:** Python deterministic detection rules produce the authoritative risk score and risk label.
- **Supplementary AI:** Google Gemini can provide additional candidate observations when configured. The backend validates their evidence; Gemini observations cannot change the deterministic score or risk label.
- **Database integration:** PostgreSQL readiness integration is present. This description does not imply that every analysis is persisted to a production database.

## Analysis flow

1. The primary frontend accepts recruitment text and an optional supported offer document.
2. The frontend submits the material to the FastAPI `POST /analysis` endpoint.
3. The backend validates the submission and extracts text from supported documents.
4. Deterministic rules inspect the submitted material and produce findings, evidence, the authoritative score, and the risk label.
5. When configured, Gemini may return supplementary candidate observations. The backend checks their source and exact quotations before including accepted observations; they do not affect scoring.
6. The frontend presents the analysis, supporting evidence, recommendations, and limitations.

## Verification boundaries

- OfferShield analyses information supplied by the user. It does not currently perform independent live verification of company registrations, recruiter identities, domain ownership, DNS, WHOIS/RDAP, TLS certificates, or email authentication.
- A suspicious indicator is not proof of fraud, and a low-risk result is not a guarantee that an opportunity is genuine.
- Risk scores are not probabilities of fraud or statistically validated predictions.
- When Gemini is configured, submitted recruitment text and extracted document text may be transmitted to Google's Gemini API for supplementary analysis.
- Backend credentials and secrets must remain server-side and must not be exposed through frontend configuration or source control.

This document describes the current implementation and its stated limitations. It does not authorize additional architecture, integrations, or product scope.
