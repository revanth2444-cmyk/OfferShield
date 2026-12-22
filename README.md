# OfferShield

OfferShield helps job seekers assess recruitment messages and offer documents for potential fraud indicators. It provides an evidence-based informational assessment, not a guarantee that an opportunity is safe or fraudulent.

## Primary interface

The primary OfferShield submission and demonstration interface is the original Google AI Studio Build-mode design, maintained in `apps/frontend`.

This frontend uses Vite, React, and TypeScript. It preserves the original interface and connects to the OfferShield FastAPI backend for live recruitment analysis.

The existing Next.js application in `apps/web` is preserved as secondary development work. It is not the primary submission interface.

## Architecture

```text
OfferShield
|
|-- apps/
|   |-- frontend/   Primary Google AI Studio UI (Vite + React)
|   |-- api/        FastAPI analysis backend
|   |-- web/        Preserved Next.js application
|
|-- docs/
|-- reference/
|
|-- README.md
```

### Analysis flow

1. A user submits recruitment text and optionally an offer document through the primary frontend.
2. The frontend sends the submission to the FastAPI `POST /analysis` endpoint.
3. The backend validates the input and processes supported documents.
4. Deterministic detection rules produce the authoritative risk score and risk label.
5. When configured, Google Gemini can provide supplementary candidate observations. These observations cannot change the deterministic score or risk label.
6. The frontend displays the backend's actual analysis, evidence, recommendations, and limitations.

## Technology

- **Primary frontend:** React, TypeScript, Vite, Tailwind CSS
- **Backend:** Python, FastAPI
- **Document processing:** PyMuPDF and Tesseract OCR
- **Supplementary AI observations:** Google Gemini through the backend
- **Database connectivity:** PostgreSQL readiness integration

## Local development

### Requirements

- Node.js and npm
- Python 3.13
- PostgreSQL for database readiness checks
- Tesseract OCR with English language data for OCR-dependent document processing

### 1. Start the API

Open PowerShell:

```powershell
Set-Location "$HOME\Projects\OfferShield\apps\api"
if (!(Test-Path ".venv")) { py -3.13 -m venv .venv }
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

Configure `DATABASE_URL` privately in this PowerShell session if database readiness is required. Configure `GEMINI_API_KEY` only in the backend process environment if supplementary Gemini analysis is desired.

Start the API:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API address: `http://127.0.0.1:8000`

Health check: `http://127.0.0.1:8000/health`

API documentation: `http://127.0.0.1:8000/docs`

### 2. Start the primary frontend

Open a second PowerShell window:

```powershell
Set-Location "$HOME\Projects\OfferShield\apps\frontend"
npm install
Copy-Item .env.example .env.local
```

Set the public backend address in `.env.local`:

```text
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start Vite:

```powershell
npm run dev
```

Open the local URL printed by Vite. The default development port is 3000.

### 3. Verify the frontend

From `apps/frontend`:

```powershell
npm run lint
npm run build
```

## Current implementation and limitations

- The primary frontend submits recruitment text and supported offer documents to the live backend.
- Supported document formats include PDF, PNG, JPG/JPEG, and WEBP, subject to backend validation and processing limits.
- Deterministic backend rules are the sole authority for the final risk score and risk label.
- Gemini observations, when available, are supplementary and cannot control scoring.
- Gemini may be unavailable or time out; the backend then returns deterministic-only analysis with an appropriate limitation.
- Sample reports are synthetic demonstrations and are separate from live analysis.
- The system does not independently verify companies, recruiters, or domains.
- The system does not guarantee that an opportunity is genuine or fraudulent.
- Authentication and persisted analysis history are not implemented.
- PostgreSQL is currently used for readiness checks; business data tables and persisted analysis history are not implemented.
- OCR quality depends on document clarity and installed OCR resources.

## Privacy and security

Submitted recruitment text and uploaded documents are processed by the backend for analysis. When Gemini is configured, submitted text and extracted document text may be sent to Google's Gemini API for supplementary observations.

Inform users about this transmission before they submit information. Review Google's provider-side privacy and processing terms before handling sensitive information.

Keep `GEMINI_API_KEY` and `DATABASE_URL` in the backend environment. Never expose these secrets through frontend variables, source control, screenshots, or public support output.

`VITE_API_BASE_URL` is public frontend configuration and must contain only the backend address.

The analysis endpoint does not implement authentication. Do not expose an unrestricted public deployment without appropriate access controls and operational protections.

## Detailed documentation

- [Primary frontend setup and limitations](apps/frontend/README.md)
- [FastAPI backend setup and API documentation](apps/api/README.md)
- [Existing Next.js application](apps/web/)

## Project status

OfferShield is an active development and demonstration project. Its analysis should be treated as an informational aid, not a substitute for independent verification or professional judgment.
