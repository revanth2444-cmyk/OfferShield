import {
  AnalysisEvidence,
  AnalysisSubmissionDraft,
  EvidenceDetector,
  IndicatorCategory,
  LiveAnalysisReport,
  RiskLevel,
  SignalSource,
  SignalSeverity,
} from '../types/offershield';

const RISK_LABELS = ['low_risk', 'medium_risk', 'high_risk', 'insufficient_evidence'] as const;
const CATEGORIES: IndicatorCategory[] = [
  'advance_payment',
  'unrealistic_compensation',
  'urgency_and_pressure',
  'sensitive_information',
  'suspicious_communication_channel',
  'recruitment_inconsistency',
  'possible_impersonation',
  'suspicious_url',
];
const SEVERITIES: SignalSeverity[] = ['low', 'medium', 'high'];
const DETECTORS: EvidenceDetector[] = ['deterministic_rules', 'gemini_candidate'];
const MAX_RECRUITMENT_MESSAGE_CHARACTERS = 100_000;
const CATEGORY_TITLES: Record<IndicatorCategory, string> = {
  advance_payment: 'Advance payment request',
  unrealistic_compensation: 'Unrealistic compensation',
  urgency_and_pressure: 'Urgency and pressure tactics',
  sensitive_information: 'Sensitive information request',
  suspicious_communication_channel: 'Suspicious communication channel',
  recruitment_inconsistency: 'Recruitment inconsistency',
  possible_impersonation: 'Possible impersonation indicator',
  suspicious_url: 'Suspicious URL',
};

interface BackendFinding {
  category: IndicatorCategory;
  severity: SignalSeverity;
  explanation: string;
  supporting_evidence: AnalysisEvidence[];
}

interface BackendAnalysisResponse {
  risk_label: (typeof RISK_LABELS)[number];
  score: number;
  summary: string;
  findings: BackendFinding[];
  evidence: AnalysisEvidence[];
  recommendations: string[];
  limitations: string[];
}

export class AnalysisApiError extends Error {}

export interface BackendIntegrationStatus {
  configuredApiBaseUrl: string | null;
  statusLabel: 'URL configured' | 'URL not set';
  message: string;
}

export function getBackendIntegrationStatus(): BackendIntegrationStatus {
  const configuredUrl = import.meta.env.VITE_API_BASE_URL?.trim() || null;
  return {
    configuredApiBaseUrl: configuredUrl,
    statusLabel: configuredUrl ? 'URL configured' : 'URL not set',
    message: configuredUrl
      ? 'Analysis submissions use this API address. This setting does not check whether the backend is currently reachable.'
      : 'Set VITE_API_BASE_URL to the public address of the OfferShield FastAPI backend.',
  };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isEvidence(value: unknown): value is AnalysisEvidence {
  return (
    isRecord(value) &&
    (value.source === 'message' || value.source === 'document') &&
    typeof value.quotation === 'string' &&
    value.quotation.trim().length > 0 &&
    CATEGORIES.includes(value.category as IndicatorCategory) &&
    DETECTORS.includes(value.detector as EvidenceDetector)
  );
}

function isFinding(value: unknown): value is BackendFinding {
  return (
    isRecord(value) &&
    CATEGORIES.includes(value.category as IndicatorCategory) &&
    SEVERITIES.includes(value.severity as SignalSeverity) &&
    typeof value.explanation === 'string' &&
    value.explanation.trim().length > 0 &&
    Array.isArray(value.supporting_evidence) &&
    value.supporting_evidence.every(isEvidence)
  );
}

function isBackendResponse(value: unknown): value is BackendAnalysisResponse {
  return (
    isRecord(value) &&
    RISK_LABELS.includes(value.risk_label as (typeof RISK_LABELS)[number]) &&
    Number.isInteger(value.score) &&
    (value.score as number) >= 0 &&
    (value.score as number) <= 100 &&
    typeof value.summary === 'string' &&
    value.summary.trim().length > 0 &&
    Array.isArray(value.findings) &&
    value.findings.every(isFinding) &&
    Array.isArray(value.evidence) &&
    value.evidence.every(isEvidence) &&
    Array.isArray(value.recommendations) &&
    value.recommendations.every((item) => typeof item === 'string') &&
    Array.isArray(value.limitations) &&
    value.limitations.length > 0 &&
    value.limitations.every((item) => typeof item === 'string')
  );
}

function riskLevelFromBackend(label: BackendAnalysisResponse['risk_label']): RiskLevel {
  switch (label) {
    case 'low_risk':
      return 'low';
    case 'medium_risk':
      return 'medium';
    case 'high_risk':
      return 'high';
    case 'insufficient_evidence':
      return 'insufficient_evidence';
  }
}

function sourceLabel(evidence: AnalysisEvidence[]): SignalSource {
  const sources = [...new Set(evidence.map((item) => item.source))];
  if (sources.length === 0) return 'Submitted content';
  if (sources.length > 1) return 'Submitted content';
  return sources[0] === 'message' ? 'Recruitment message' : 'Uploaded document';
}

function mapLiveResponse(
  response: BackendAnalysisResponse,
  draft: AnalysisSubmissionDraft
): LiveAnalysisReport {
  const hasMessage = Boolean(draft.recruitmentMessage.trim());
  const hasFile = Boolean(draft.uploadedFile);
  const signals = response.findings.map((finding, index) => ({
    id: `finding-${index + 1}`,
    title: CATEGORY_TITLES[finding.category],
    severity: finding.severity,
    source: sourceLabel(finding.supporting_evidence),
    summary: '',
    explanation: finding.explanation,
    evidence: finding.supporting_evidence,
  }));

  return {
    id: `live-${Date.now()}`,
    isDemoData: false,
    opportunityTitle: draft.jobTitle || 'Recruitment opportunity analysis',
    companyName: draft.companyName || 'Company not provided',
    recruiterName: draft.recruiterName,
    recruitmentUrl: draft.recruitmentUrl,
    submittedDate: draft.submittedAt,
    analysisType:
      hasFile && hasMessage
        ? 'Offer Letter & Message'
        : hasFile
          ? 'Offer Letter'
          : 'Recruitment Message',
    riskLevel: riskLevelFromBackend(response.risk_label),
    score: response.score,
    executiveSummary: response.summary,
    signals,
    recommendedActions: response.recommendations.map((title, index) => ({
      id: `recommendation-${index + 1}`,
      title,
      detail: '',
      priority: 'standard' as const,
    })),
    limitations: response.limitations,
  };
}

function safeHttpError(status: number, code?: string): AnalysisApiError {
  const knownMessages: Record<string, string> = {
    invalid_document: 'The uploaded document appears to be invalid, corrupted, or not a supported document. Please choose a valid PDF or image.',
    encrypted_document: 'This document is password-protected. Please upload an unprotected copy.',
    empty_file: 'The uploaded file is empty. Please choose another file.',
    invalid_filename: 'The uploaded file has an invalid filename. Rename it and try again.',
    unsupported_file_type: 'This file format is not supported. Upload a PDF, PNG, JPG, or WEBP file.',
    media_type_mismatch: 'The file type does not match its contents. Please choose a valid PDF or image.',
    file_too_large: 'The uploaded file exceeds the 10 MB limit. Please choose a smaller file.',
    page_limit_exceeded: 'The PDF contains too many pages for analysis.',
    extracted_text_too_large: 'The extracted document text exceeds the analysis limit.',
    invalid_analysis_request: 'The submission could not be validated. Check that your message, document, and field lengths are valid.',
    processing_timeout: 'Document processing took too long. Please try again with a smaller or simpler document.',
    processing_unavailable: 'Document processing is temporarily unavailable. Please try again later.',
    processing_queue_timeout: 'The document processing service is busy. Please try again shortly.',
    analysis_unavailable: 'The analysis service could not complete this request. Please try again later.',
  };

  if (code && Object.prototype.hasOwnProperty.call(knownMessages, code)) {
    return new AnalysisApiError(knownMessages[code]);
  }

  if (status === 413) {
    return new AnalysisApiError('The submission is larger than the API allows. Try a smaller file or less text.');
  }
  if (status === 415) {
    return new AnalysisApiError('The API did not accept this request format or file type.');
  }
  if (status === 422) {
    return new AnalysisApiError('The submission could not be validated. Check the uploaded document and submitted field lengths.');
  }
  if (status === 503 || status === 504) {
    return new AnalysisApiError('The analysis or document processing service is temporarily unavailable. Please try again later.');
  }
  if (status === 400) {
    return new AnalysisApiError('The submitted request could not be read. Check the selected file and try again.');
  }
  return new AnalysisApiError('The analysis service returned an error. Please try again.');
}

export async function submitAnalysisDraft(
  draft: AnalysisSubmissionDraft
): Promise<LiveAnalysisReport> {
  const baseUrl = import.meta.env.VITE_API_BASE_URL?.trim().replace(/\/+$/, '');
  if (!baseUrl) {
    throw new AnalysisApiError('Analysis is not configured. Set VITE_API_BASE_URL to the FastAPI server address.');
  }

  const formData = new FormData();
  const messageParts: string[] = [];
  if (draft.jobTitle) {
    messageParts.push(`Job title (user-provided context): ${draft.jobTitle}`);
  }
  if (draft.recruitmentMessage) {
    messageParts.push(draft.recruitmentMessage);
  }
  const recruitmentMessage = messageParts.join('\n\n');
  if (Array.from(recruitmentMessage).length > MAX_RECRUITMENT_MESSAGE_CHARACTERS) {
    throw new AnalysisApiError('The recruitment message plus job title is over the 100,000-character limit. Shorten one of those fields and try again.');
  }
  if (recruitmentMessage.length > 0) {
    formData.append('recruitment_message', recruitmentMessage);
  }
  if (draft.companyName) formData.append('company_name', draft.companyName);
  if (draft.recruiterName) formData.append('recruiter_information', draft.recruiterName);
  if (draft.recruitmentUrl) formData.append('recruitment_url', draft.recruitmentUrl);
  if (draft.uploadedFile) formData.append('offer_document', draft.uploadedFile, draft.uploadedFile.name);

  let response: Response;
  try {
    response = await fetch(`${baseUrl}/analysis`, { method: 'POST', body: formData });
  } catch {
    throw new AnalysisApiError('Could not reach the OfferShield analysis service. Check the API address and try again.');
  }

  if (!response.ok) {
    let errorCode: string | undefined;

    try {
      const errorPayload: unknown = await response.json();
      if (isRecord(errorPayload) && typeof errorPayload.detail === 'string') {
        errorCode = errorPayload.detail;
      }
    } catch {
      // Keep the status-based safe fallback if the error body is unreadable.
    }

    throw safeHttpError(response.status, errorCode);
  }

  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    throw new AnalysisApiError('The analysis service returned an unreadable response. Please try again.');
  }
  if (!isBackendResponse(payload)) {
    throw new AnalysisApiError('The analysis service returned an invalid response. No report was created.');
  }

  return mapLiveResponse(payload, draft);
}

