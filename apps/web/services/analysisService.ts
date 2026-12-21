import { SAMPLE_REPORTS } from '../data/sampleAnalyses';
import {
  AnalysisEvidence,
  AnalysisSubmissionDraft,
  DemoAnalysisReport,
  EvidenceDetector,
  LiveAnalysisReport,
  SignalSource,
} from '../types/offershield';

const RISK_LABELS = ['low_risk', 'medium_risk', 'high_risk', 'insufficient_evidence'] as const;
const CATEGORIES = [
  'advance_payment',
  'unrealistic_compensation',
  'urgency_and_pressure',
  'sensitive_information',
  'suspicious_communication_channel',
  'recruitment_inconsistency',
  'possible_impersonation',
  'suspicious_url',
] as const;
const SEVERITIES = ['low', 'medium', 'high'] as const;
const DETECTORS = ['deterministic_rules', 'gemini_candidate'] as const;

interface BackendEvidence {
  source: 'message' | 'document';
  quotation: string;
  category: (typeof CATEGORIES)[number];
  detector: EvidenceDetector;
}

interface BackendFinding {
  category: (typeof CATEGORIES)[number];
  severity: (typeof SEVERITIES)[number];
  explanation: string;
  supporting_evidence: BackendEvidence[];
}

interface BackendAnalysisResponse {
  risk_label: (typeof RISK_LABELS)[number];
  score: number;
  summary: string;
  findings: BackendFinding[];
  evidence: BackendEvidence[];
  recommendations: string[];
  limitations: string[];
}

export class AnalysisApiError extends Error {}

export function getBackendIntegrationStatus(): {
  configuredApiBaseUrl: string | null;
  connected: boolean;
  message: string;
} {
  const configuredUrl = process.env.NEXT_PUBLIC_API_BASE_URL?.trim() || null;
  return {
    configuredApiBaseUrl: configuredUrl,
    connected: Boolean(configuredUrl),
    message: configuredUrl
      ? 'Analysis submissions are configured to use the OfferShield backend.'
      : 'Set NEXT_PUBLIC_API_BASE_URL to connect submissions to the OfferShield backend.',
  };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isBackendEvidence(value: unknown): value is BackendEvidence {
  return (
    isRecord(value) &&
    (value.source === 'message' || value.source === 'document') &&
    typeof value.quotation === 'string' &&
    value.quotation.trim().length > 0 &&
    CATEGORIES.includes(value.category as (typeof CATEGORIES)[number]) &&
    DETECTORS.includes(value.detector as EvidenceDetector)
  );
}

function isBackendFinding(value: unknown): value is BackendFinding {
  return (
    isRecord(value) &&
    CATEGORIES.includes(value.category as (typeof CATEGORIES)[number]) &&
    SEVERITIES.includes(value.severity as (typeof SEVERITIES)[number]) &&
    typeof value.explanation === 'string' &&
    value.explanation.trim().length > 0 &&
    Array.isArray(value.supporting_evidence) &&
    value.supporting_evidence.every(isBackendEvidence)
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
    value.findings.every(isBackendFinding) &&
    Array.isArray(value.evidence) &&
    value.evidence.every(isBackendEvidence) &&
    Array.isArray(value.recommendations) &&
    value.recommendations.every((item) => typeof item === 'string' && item.trim().length > 0) &&
    Array.isArray(value.limitations) &&
    value.limitations.length > 0 &&
    value.limitations.every((item) => typeof item === 'string' && item.trim().length > 0)
  );
}

function riskLevel(label: BackendAnalysisResponse['risk_label']): LiveAnalysisReport['riskLevel'] {
  switch (label) {
    case 'high_risk': return 'high';
    case 'medium_risk': return 'medium';
    case 'low_risk': return 'low';
    case 'insufficient_evidence': return 'insufficient_evidence';
  }
}

function categoryTitle(category: BackendFinding['category']): string {
  return category.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function sourceLabel(evidence: BackendEvidence[]): string {
  const hasMessage = evidence.some((item) => item.source === 'message');
  const hasDocument = evidence.some((item) => item.source === 'document');
  if (hasMessage && hasDocument) return 'Recruitment Message · Offer Document';
  if (hasDocument) return 'Offer Document';
  if (hasMessage) return 'Recruitment Message';
  return 'No quoted evidence';
}

function mapEvidence(evidence: BackendEvidence[]): AnalysisEvidence[] {
  return evidence.map((item) => ({
    source: item.source,
    quotation: item.quotation,
    category: item.category,
    detector: item.detector,
  }));
}

export function mapBackendResponse(
  response: BackendAnalysisResponse,
  draft: AnalysisSubmissionDraft,
): LiveAnalysisReport {
  return {
    id: `live-${Date.now()}`,
    isDemoData: false,
    opportunityTitle: draft.jobTitle || 'Recruitment opportunity analysis',
    companyName: draft.companyName || 'Company not specified',
    recruiterName: draft.recruiterName,
    recruitmentUrl: draft.recruitmentUrl,
    submittedDate: draft.submittedAt,
    analysisType: draft.file
      ? (draft.recruitmentMessage ? 'Offer Letter & Message' : 'Offer Letter')
      : 'Recruitment Message',
    riskLevel: riskLevel(response.risk_label),
    score: response.score,
    executiveSummary: response.summary,
    evidence: mapEvidence(response.evidence),
    signals: response.findings.map((finding, index) => {
      const evidence = mapEvidence(finding.supporting_evidence);
      return {
        id: `finding-${index + 1}`,
        title: categoryTitle(finding.category),
        severity: finding.severity,
        source: sourceLabel(finding.supporting_evidence) as SignalSource,
        summary: finding.explanation,
        explanation: finding.explanation,
        excerpt: evidence[0]?.quotation,
        evidence,
        detectors: [...new Set(evidence.map((item) => item.detector))],
      };
    }),
    recommendedActions: response.recommendations.map((title, index) => ({
      id: `recommendation-${index + 1}`,
      title,
      detail: '',
      priority: 'standard',
    })),
    limitations: response.limitations,
  };
}

function recruitmentContext(draft: AnalysisSubmissionDraft): string {
  const message = draft.recruitmentMessage.trim();
  if (!draft.jobTitle.trim()) return message;
  const context = `Job title (user-provided context): ${draft.jobTitle.trim()}`;
  return message ? `${context}\n\nRecruitment message (original text):\n${message}` : context;
}

function safeHttpMessage(status: number): string {
  if (status === 413) return 'The submission is larger than the server allows. Reduce the file or text size and try again.';
  if (status === 415) return 'The request format was not accepted. Please try again.';
  if (status === 422) return 'Check that the message or document is valid, then try again.';
  if (status === 503 || status === 504) return 'Analysis is temporarily unavailable. Please try again shortly.';
  return 'The analysis request could not be completed. Please try again.';
}

export async function submitAnalysis(draft: AnalysisSubmissionDraft): Promise<LiveAnalysisReport> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (!baseUrl) {
    throw new AnalysisApiError('The analysis service is not configured. Please contact support.');
  }

  const form = new FormData();
  const message = recruitmentContext(draft);
  if (message) form.append('recruitment_message', message);
  if (draft.companyName) form.append('company_name', draft.companyName);
  if (draft.recruiterName) form.append('recruiter_information', draft.recruiterName);
  if (draft.recruitmentUrl) form.append('recruitment_url', draft.recruitmentUrl);
  if (draft.uploadedFile) form.append('offer_document', draft.uploadedFile, draft.uploadedFile.name);

  let response: Response;
  try {
    response = await fetch(`${baseUrl.replace(/\/+$/, '')}/analysis`, {
      method: 'POST',
      body: form,
    });
  } catch {
    throw new AnalysisApiError('Could not reach the analysis service. Check your connection and try again.');
  }

  if (!response.ok) throw new AnalysisApiError(safeHttpMessage(response.status));

  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    throw new AnalysisApiError('The analysis service returned an unreadable response. Please try again.');
  }
  if (!isBackendResponse(payload)) {
    throw new AnalysisApiError('The analysis service returned an invalid response. Please try again.');
  }
  return mapBackendResponse(payload, draft);
}

/** Selects a synthetic report only for the existing demonstration flow. */
export function selectIllustrativeDemoReport(draft: AnalysisSubmissionDraft): DemoAnalysisReport {
  const combined = `${draft.recruitmentMessage} ${draft.companyName} ${draft.recruitmentUrl}`.toLowerCase();
  const hasFeeOrUrgencyCue = ['deposit', 'fee', 'upi', 'transfer', 'whatsapp', 'gift card', 'refundable']
    .some((cue) => combined.includes(cue));
  const hasMinimalInfo = !draft.file && !draft.companyName.trim() && !draft.recruitmentUrl.trim() && draft.recruitmentMessage.trim().length < 220;
  if (hasFeeOrUrgencyCue) return SAMPLE_REPORTS[0];
  if (hasMinimalInfo) return SAMPLE_REPORTS[3];
  if (combined.includes('stealth') || combined.includes('contractor') || !draft.file) return SAMPLE_REPORTS[1];
  return SAMPLE_REPORTS[2];
}
