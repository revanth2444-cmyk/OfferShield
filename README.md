# OfferShield

OfferShield is an AI-powered employment fraud detection and verification intelligence platform being developed for the SLAY HACKS 2026 hackathon. It is intended to help assess employment-related claims and documents by combining deterministic risk checks with AI-assisted analysis.

## Purpose

Employment scams can use convincing offers and documents to pressure candidates into sharing information or money. OfferShield is designed to support review of employment materials and surface risk signals in a clear, consistent way. It is an informational verification aid; its planned results should be interpreted with appropriate human judgment.

## Approved technology stack

- **Frontend:** Next.js, React, TypeScript, and Tailwind CSS
- **Backend:** Python and FastAPI
- **AI analysis:** Google Gemini API
- **Database:** PostgreSQL
- **Document processing:** PyMuPDF and OCR
- **Risk assessment:** Python-based deterministic rules combined with AI analysis
- **Version control:** Git and GitHub

## Intended high-level workflow

1. A user provides employment-related information or a document through the web application.
2. The backend processes supported documents using PyMuPDF and OCR where needed.
3. Python-based deterministic rules assess defined risk signals, while AI analysis using the Google Gemini API provides additional analysis.
4. The application combines the analysis into verification intelligence for the user.
5. PostgreSQL is the approved database for application data.

This repository currently contains only the initial project structure and foundational documentation. No application features or dependencies have been implemented.

## Project structure

```text
apps/
  web/       Next.js, React, and TypeScript frontend location
  api/       Python and FastAPI backend location
docs/
  architecture.md
```

## Development status

The project is at its initial scaffolding stage. Application behavior, APIs, database schema, and detailed implementation decisions are not defined in this documentation.
