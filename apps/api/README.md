# OfferShield API

FastAPI backend for OfferShield. The existing liveness endpoint remains `GET /health` and returns `{"status":"ok"}`. `GET /health/ready` performs a non-destructive `SELECT 1` check against PostgreSQL and returns a generic `503` response if the database is unavailable.

## Requirements

- Python 3.13
- PostgreSQL (local development uses database `offershield` and role `offershield_app`)
- Runtime and test dependencies pinned in `requirements.txt` and `requirements-dev.txt`

## Install

From `apps/api`, activate the existing virtual environment and install the development requirements (which include runtime requirements):

```powershell
if (!(Test-Path ".venv")) { py -3.13 -m venv .venv }
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

For a runtime-only environment, use `python -m pip install -r requirements.txt`.

## Configure the database URL

Set `DATABASE_URL` in the process environment only when running database readiness checks or Alembic migrations. The URL must use SQLAlchemy's Psycopg 3 dialect:

```text
postgresql+psycopg://offershield_app:<URL-encoded-password>@127.0.0.1:5432/offershield
```

For local PowerShell development, the value has this form:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://offershield_app:<URL-encoded-password>@127.0.0.1:5432/offershield"
```

Replace the placeholder privately in your local shell setup, then run the API and Alembic commands from that same shell. Do not put a real value in source control, command examples, logs, or support output. Password characters reserved by URL syntax must be percent-encoded. The root `.gitignore` excludes `.env` files if a local environment loader is introduced later; the application currently reads the process environment directly.

## Run locally

A DATABASE_URL is optional for ordinary analysis and /health. Configure it privately only for database readiness checks or migrations:

```powershell
python -m uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. The liveness check is `http://127.0.0.1:8000/health`; database readiness is `http://127.0.0.1:8000/health/ready`; interactive API documentation is at `/docs`.

For local direct browser requests from the primary Vite frontend at `http://localhost:3000`, the API allows that exact origin for POST requests with the `Content-Type` header. Set `OFFERSHIELD_FRONTEND_ORIGINS` to a comma-separated list of exact trusted frontend origins for other deployments. Do not use `*`; credentials are disabled. In `apps/frontend`, copy `.env.example` to `.env.local` and set `VITE_API_BASE_URL` to the API base URL (for example `http://127.0.0.1:8000`), then restart the Vite development server. That variable contains only the public API address, never `GEMINI_API_KEY` or `DATABASE_URL`.

`/health` does not require database configuration. `/health/ready` returns a generic unavailable response if `DATABASE_URL` is absent or PostgreSQL cannot be reached. Connection strings and driver errors are not returned to clients.

## Migrations

Alembic uses the shared SQLAlchemy `Base.metadata` and the same `DATABASE_URL`. There are intentionally no business models or migrations yet. The application does not create tables at startup.

Read the current migration revision without changing the database:

```powershell
python -m alembic current
```

After an approved model change, create and review a revision, then apply it explicitly:

```powershell
python -m alembic revision --autogenerate -m "describe approved schema change"
python -m alembic upgrade head
```

Do not run schema changes against a production database without reviewing the generated migration first.

## Tests

Run unit tests:

```powershell
python -m pytest
```

The PostgreSQL integration test is skipped unless `TEST_DATABASE_URL` is set. Point it at a dedicated test database using the same `postgresql+psycopg` URL format. It only executes `SELECT 1`; it does not create, reset, or drop objects.

```powershell
$env:TEST_DATABASE_URL = "<private URL for a dedicated test database>"
python -m pytest tests\test_postgres_integration.py
```

No production database URL is required for unit tests.

## Document text extraction

`POST /documents/extract` accepts one multipart field named `file` with a PDF, PNG, JPG/JPEG, or WEBP document. It returns extracted text and processing metadata. Uploads are limited to 10 MiB, PDFs to 20 pages, images to 25 megapixels, and output to 200,000 characters. The request body is independently bounded to allow only small multipart framing overhead. Files are processed in a short-lived worker process and are not retained; temporary upload resources are closed after each request.

PDFs use native text when a page has sufficient text, then OCR for pages with little or no native text. Images always use OCR. WEBP and other supported images are validated and normalized to PNG in memory before OCR. Processing has a 30-second worker timeout, waits at most 5 seconds for one of two worker slots, and returns a generic `503` if the queue wait expires.

OCR requires a separately installed Tesseract executable and English language data (`eng.traineddata`); installing the Python requirements or PyMuPDF does not install Tesseract. On Windows, install a trusted Tesseract distribution and confirm `tesseract --version` and `tesseract --list-langs` show the executable and `eng`. If Tesseract cannot be found automatically, set `TESSDATA_PREFIX` to the Tesseract `tessdata` directory in the API process environment. OCR-required requests return a generic `503` if the executable or language data is unavailable. The current development machine did not have Tesseract available during verification, so OCR execution must be verified after installing it.

The endpoint does not store documents or extracted text in PostgreSQL. It does not log document contents, filenames, passwords, or parser details. Validation and processing failures return generic error codes.

Run the API tests, including document processing tests, with `python -m pytest`. Real Tesseract-dependent tests skip when Tesseract and English data are unavailable; mock-based tests still exercise OCR routing and response behavior.

## AI analysis service foundation

The backend analysis orchestration service accepts recruitment message text and optional extracted document text. When Gemini analysis is enabled with a backend `GEMINI_API_KEY`, both submitted text sources are sent to Google's Gemini API for candidate indicator analysis. Do not send content unless the person submitting it has been informed. This service does not persist submitted text locally and makes no claim about Google's provider-side retention or processing terms; those terms must be reviewed for the deployment.

Configure `GEMINI_API_KEY` only in the FastAPI process environment. The default model is `gemini-3.8-flash`; set `GEMINI_MODEL` to another approved model ID when needed. Never place the key in frontend configuration, source control, logs, or support output. The orchestration layer sends at most 100,000 combined characters to Gemini, requests at most 4,096 output tokens, uses a 20-second provider timeout, waits at most 5 seconds for one of two provider slots, and returns deterministic-only analysis if the queue wait expires. Oversized input skips Gemini rather than truncating the source text.

Gemini returns candidate findings only. The application validates evidence against exact submitted source text, replaces AI explanations with cautious local text, and downgrades AI-only findings to low severity. Deterministic findings retain their severity, explanation, and evidence. Only deterministic-rule findings are passed to scoring; validated Gemini observations are appended to the report as separate findings afterward and cannot affect the score, label, or insufficient-evidence decision. Gemini failures, malformed responses, input over-limit conditions, and queue timeouts produce a deterministic-only report with an explicit limitation.

The analysis orchestration service is exposed through `POST /analysis`; see the Recruitment analysis endpoint section below for its multipart contract and privacy details. Tests mock the Gemini client and do not call Google's network service.

## Recruitment analysis endpoint

`POST /analysis` accepts `multipart/form-data` with `recruitment_message`, optional `company_name`, optional `recruiter_information`, optional `recruitment_url`, and an optional `offer_document` file. At least non-whitespace recruitment message text or an uploaded document is required. `recruiter_information` is limited to 10,000 characters; the message, company name, and URL use the same limits documented by the API request schema.

The optional document uses the same PDF/PNG/JPG/JPEG/WEBP signature and media-type validation and 10 MiB file, 20-page PDF, 25-megapixel image, extraction-time, and output limits as `POST /documents/extract`. It is passed to the existing isolated worker directly. The upload is closed after extraction or failure, and neither it nor extracted text is saved to PostgreSQL or a server-side document store. The whole request body is limited to 11,000,288 bytes: the 10 MiB maximum file, 64 KiB multipart overhead, and four UTF-8 bytes for every character allowed across all text fields. This body limit is enforced before multipart parsing.

Evidence with source `message` may quote any submitted non-document text field (message, company name, recruiter information, or recruitment URL); source `document` quotes the extracted offer text. Exact quotes are returned with their detector provenance (`deterministic_rules` or `gemini_candidate`).

When Gemini is configured, the submitted recruitment message, text fields, and extracted document text are sent to Google's Gemini API for candidate analysis. Tell users about this transmission before they submit information. `GEMINI_API_KEY` stays in the backend environment. Gemini's provider-side retention and processing terms are not controlled by this endpoint and must be reviewed separately. The endpoint does not verify a company, recruiter, or domain. Client-supplied scores and risk labels are not accepted; only deterministic-rule findings contribute to the final score and label. Validated Gemini observations remain supplementary and do not change either result. Gemini failures use the existing deterministic-only fallback.

Malformed fields return a generic `422`, invalid multipart requests return a generic `400`/`415`, and document validation or processing errors use the existing safe status and error-code behavior. Validation and parser errors do not include submitted values, filenames, or parser details. The endpoint does not add authentication; deploy it behind the access controls appropriate to the API environment.
