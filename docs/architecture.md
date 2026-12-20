# OfferShield Architecture

## Approved architecture

OfferShield is planned as a web application with a Next.js, React, and TypeScript frontend styled with Tailwind CSS, and a Python backend built with FastAPI. PostgreSQL is the approved database.

The intended document processing approach uses PyMuPDF and OCR. Risk assessment combines Python-based deterministic rules with AI analysis through the Google Gemini API. Git and GitHub are the approved version-control tools.

## High-level flow

1. The frontend accepts employment-related information or a document for review.
2. The backend processes documents with PyMuPDF and OCR where needed.
3. Python deterministic rules and Google Gemini API analysis contribute to risk assessment.
4. The application presents resulting verification intelligence to the user.
5. PostgreSQL is used for application data.

This document records only the architecture approved by the project owner. It does not define implementation details, interfaces, schemas, deployment, or additional components.
