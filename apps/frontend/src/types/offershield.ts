export type RiskLevel =
  | 'high'
  | 'medium'
  | 'low'
  | 'insufficient_evidence';

export type EvidenceStatus = 'verified' | 'suspicious' | 'unavailable';

export type SignalSeverity = 'critical' | 'moderate' | 'informational' | 'high' | 'medium' | 'low';

export type SignalSource =
  | 'Offer Letter'
  | 'Recruitment Message'
  | 'Domain Metadata'
  | 'Recruiter Channel'
  | 'Compensation Terms'
  | 'Submitted content'
  | 'Recruitment message'
  | 'Uploaded document';

export type EvidenceDetector = 'deterministic_rules' | 'gemini_candidate';
export type IndicatorCategory =
  | 'advance_payment'
  | 'unrealistic_compensation'
  | 'urgency_and_pressure'
  | 'sensitive_information'
  | 'suspicious_communication_channel'
  | 'recruitment_inconsistency'
  | 'possible_impersonation'
  | 'suspicious_url';

export interface AnalysisEvidence {
  source: 'message' | 'document';
  quotation: string;
  category: IndicatorCategory;
  detector: EvidenceDetector;
}

export type AppScreen = 'landing' | 'dashboard' | 'submit' | 'results';

export type DashboardTab = 'overview' | 'history' | 'settings';

export interface SuspiciousSignal {
  id: string;
  title: string;
  severity: SignalSeverity;
  source: SignalSource;
  summary: string;
  explanation: string;
  excerpt?: string;
  evidence?: AnalysisEvidence[];
}

export interface VerificationItem {
  label: string;
  value: string;
  status: EvidenceStatus;
  detail: string;
}

export interface VerificationSection {
  subject: string;
  overallStatus: EvidenceStatus;
  summary: string;
  checks: VerificationItem[];
}

export interface RecommendedAction {
  id: string;
  title: string;
  detail: string;
  priority: 'immediate' | 'recommended' | 'standard';
}

export interface AnalysisReport {
  id: string;
  isDemoData: true;
  demoScenarioLabel: string;
  opportunityTitle: string;
  companyName: string;
  recruiterName: string;
  recruitmentUrl: string;
  submittedDate: string;
  analysisType: 'Offer Letter & Message' | 'Recruitment Message' | 'Offer Letter' | 'Link & Metadata';
  riskLevel: RiskLevel;
  /** Illustrative 0-100 risk index for demonstration only; null when evidence is insufficient. */
  illustrativeScore: number | null;
  confidenceNote: string;
  executiveSummary: string;
  signals: SuspiciousSignal[];
  companyVerification: VerificationSection;
  recruiterVerification: VerificationSection;
  domainVerification: VerificationSection;
  recommendedActions: RecommendedAction[];
  limitations: string[];
}

/** A report returned by the real FastAPI analysis endpoint. */
export interface LiveAnalysisReport {
  id: string;
  isDemoData: false;
  opportunityTitle: string;
  companyName: string;
  recruiterName: string;
  recruitmentUrl: string;
  submittedDate: string;
  analysisType: 'Offer Letter & Message' | 'Recruitment Message' | 'Offer Letter';
  riskLevel: RiskLevel;
  score: number;
  executiveSummary: string;
  signals: SuspiciousSignal[];
  recommendedActions: RecommendedAction[];
  limitations: string[];
}

export type DisplayAnalysisReport = AnalysisReport | LiveAnalysisReport;

export interface UploadedFileSummary {
  name: string;
  size: number;
  type: string;
  previewUrl?: string;
}

export interface AnalysisSubmissionDraft {
  file: UploadedFileSummary | null;
  uploadedFile: File | null;
  recruitmentMessage: string;
  companyName: string;
  recruiterName: string;
  recruitmentUrl: string;
  jobTitle: string;
  submittedAt: string;
  sampleInputLabel: string | null;
}
