# OfferShield - Google AI Studio UI

This directory contains the original Google AI Studio Build-mode interface. It is the primary submission UI and uses Vite, React, and TypeScript. The submission form sends analyses to the existing OfferShield FastAPI API; the frontend does not call Gemini directly.

## Run the frontend

Prerequisite: Node.js compatible with the Vite version in `package.json`.

```powershell
npm install
Copy-Item .env.example .env.local
npm run dev
```

Set `VITE_API_BASE_URL` in `.env.local` to the public FastAPI base URL. For the local API, use `http://127.0.0.1:8000`. Vite exposes `VITE_*` variables in browser code, so put only the API address here—never `GEMINI_API_KEY` or `DATABASE_URL`.

## Run the existing API

The FastAPI backend is in the existing OfferShield repository's `apps\api` directory. A database URL is optional for ordinary analysis. From apps/api, create and activate the Python environment, install dependencies, and start the API:

```powershell
if (!(Test-Path ".venv")) { py -3.13 -m venv .venv }
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload
```

The API allows `http://localhost:3000` by default. If the browser uses another frontend origin, set `OFFERSHIELD_FRONTEND_ORIGINS` in the API process to that exact origin. Keep CORS origins specific. Set `GEMINI_API_KEY` only in the backend process if supplementary Gemini analysis is desired; without it, the backend uses deterministic-only analysis.

The API accepts recruitment text and optional PDF, PNG, JPG/JPEG, or WEBP offer documents at `POST /analysis`. It validates and processes uploads without retaining them. When backend Gemini analysis is configured, submitted recruitment text and extracted document text may be sent to Google Gemini. Review the provider's privacy terms before submitting sensitive information.

## Product limitations

- Deterministic backend rules alone determine the final risk score and risk label. Gemini observations are supplementary.
- The service does not independently verify companies, recruiters, or domains and does not guarantee that an opportunity is genuine or fraudulent.
- Landing-page and dashboard sample reports are synthetic demonstrations. They are clearly labelled and are not live analysis results.
- Authentication and persisted analysis history are not implemented.

## Checks

```powershell
npm run lint
npm run build
```
