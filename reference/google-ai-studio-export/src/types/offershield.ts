export type RiskLevel =
  | 'high'
  | 'medium'
  | 'low'
  | 'insufficient_evidence';

export type EvidenceStatus = 'verified' | 'suspicious' | 'unavailable';

export type SignalSeverity = 'critical' | 'moderate' | 'informational';

export type SignalSource =
  | 'Offer Letter'
  | 'Recruitment Message'
  | 'Domain Metadata'
  | 'Recruiter Channel'
  | 'Compensation Terms';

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

export interface UploadedFileSummary {
  name: string;
  size: number;
  type: string;
  previewUrl?: string;
}

export interface AnalysisSubmissionDraft {
  file: UploadedFileSummary | null;
  recruitmentMessage: string;
  companyName: string;
  recruiterName: string;
  recruitmentUrl: string;
  jobTitle: string;
  submittedAt: string;
}
