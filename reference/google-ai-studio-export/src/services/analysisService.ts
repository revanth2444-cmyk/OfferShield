import { SAMPLE_REPORTS } from '../data/sampleAnalyses';
import { AnalysisReport, AnalysisSubmissionDraft } from '../types/offershield';

/**
 * Frontend integration boundary for the existing OfferShield Python / FastAPI backend.
 *
 * Architecture notes:
 * - This Vite + React + TypeScript frontend does NOT call Google Gemini directly.
 * - This frontend does NOT bundle secrets, API keys, Firebase, or a second backend.
 * - Configure VITE_API_BASE_URL when connecting to the FastAPI backend deployment.
 */
export interface BackendIntegrationStatus {
  mode: 'frontend_demo_preview';
  configuredApiBaseUrl: string | null;
  connected: false;
  message: string;
}

export function getBackendIntegrationStatus(): BackendIntegrationStatus {
  const configuredUrl =
    typeof import.meta.env.VITE_API_BASE_URL === 'string' &&
    import.meta.env.VITE_API_BASE_URL.trim().length > 0
      ? import.meta.env.VITE_API_BASE_URL.trim()
      : null;

  return {
    mode: 'frontend_demo_preview',
    configuredApiBaseUrl: configuredUrl,
    connected: false,
    message:
      'Live FastAPI backend analysis is not connected in this frontend preview. Sample results are clearly labeled as demonstration data.',
  };
}

/**
 * Selects the most relevant illustrative demonstration report based on simple
 * client-side keyword inspection of the user's draft — purely for previewing
 * the Screen D report layout. It does NOT claim to perform real fraud detection.
 */
export function selectIllustrativeDemoReport(
  draft: AnalysisSubmissionDraft
): AnalysisReport {
  const combined = `${draft.recruitmentMessage} ${draft.companyName} ${draft.recruitmentUrl}`.toLowerCase();

  const hasFeeOrUrgencyCue =
    combined.includes('deposit') ||
    combined.includes('fee') ||
    combined.includes('upi') ||
    combined.includes('transfer') ||
    combined.includes('whatsapp') ||
    combined.includes('gift card') ||
    combined.includes('refundable');

  const hasMinimalInfo =
    !draft.file &&
    !draft.companyName.trim() &&
    !draft.recruitmentUrl.trim() &&
    draft.recruitmentMessage.trim().length < 220;

  if (hasFeeOrUrgencyCue) {
    return SAMPLE_REPORTS[0]; // High Risk demo scenario
  }

  if (hasMinimalInfo) {
    return SAMPLE_REPORTS[3]; // Insufficient Evidence demo scenario
  }

  if (combined.includes('stealth') || combined.includes('contractor') || !draft.file) {
    return SAMPLE_REPORTS[1]; // Medium Risk demo scenario
  }

  return SAMPLE_REPORTS[2]; // Low Risk demo scenario
}
