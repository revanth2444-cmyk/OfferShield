import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowLeft,
  Building2,
  CheckSquare,
  ChevronDown,
  ChevronUp,
  FilePlus2,
  Globe,
  Info,
  Square,
  UserCheck,
} from 'lucide-react';
import { BrandMark } from './BrandMark';
import {
  EvidenceStatusLabel,
  RISK_META,
  RiskLabel,
  RiskScoreGauge,
  SeverityText,
} from './RiskVisuals';
import { SAMPLE_REPORTS } from '../data/sampleAnalyses';
import {
  AnalysisReport,
  AnalysisSubmissionDraft,
  DisplayAnalysisReport,
  VerificationSection,
} from '../types/offershield';

interface ResultsScreenProps {
  report: DisplayAnalysisReport;
  submissionDraft: AnalysisSubmissionDraft | null;
  onSelectReport: (report: AnalysisReport) => void;
  onBackToDashboard: () => void;
  onNewAnalysis: () => void;
  onBackHome: () => void;
}

const VerificationCard: React.FC<{
  title: string;
  icon: React.ComponentType<{ className?: string }>;
  section: VerificationSection;
}> = ({ title, icon: Icon, section }) => {
  const isReservedExampleDomain = section.subject.toLowerCase().includes('.example');

  return (
    <article className="rounded-xl bg-[#0D1322] border border-slate-400/14 p-5 sm:p-6 flex flex-col min-w-0">
      <div className="flex items-start justify-between gap-3 pb-4 border-b border-slate-400/12">
        <div className="min-w-0">
          <div className="flex items-center gap-2 text-xs font-medium text-[#94A3B8]">
            <Icon className="w-4 h-4 text-[#62D8FF] shrink-0" aria-hidden="true" />
            <span>{title}</span>
          </div>
          <h3 className="mt-2 text-sm font-semibold text-[#F4F7FF] break-all sm:break-words">
            {section.subject}
          </h3>
          {isReservedExampleDomain && (
            <p className="mt-1 text-[11px] text-amber-300/90 leading-snug">
              Reserved demonstration domain (.example) · Not a real website
            </p>
          )}
        </div>
        <EvidenceStatusLabel status={section.overallStatus} className="text-xs shrink-0" />
      </div>

      <p className="mt-4 text-xs text-[#94A3B8] leading-relaxed">{section.summary}</p>

      <ul className="mt-5 divide-y divide-slate-400/10 flex-1">
        {section.checks.map((check) => (
          <li key={check.label} className="py-3 first:pt-0 last:pb-0 space-y-1">
            <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
              <span className="text-xs font-medium text-slate-200">{check.label}</span>
              <EvidenceStatusLabel status={check.status} className="text-xs shrink-0" />
            </div>
            <p className="font-mono text-[11px] text-slate-300 break-words">{check.value}</p>
            <p className="text-xs text-[#94A3B8] leading-relaxed">{check.detail}</p>
          </li>
        ))}
      </ul>
    </article>
  );
};

export const ResultsScreen: React.FC<ResultsScreenProps> = ({
  report,
  submissionDraft,
  onSelectReport,
  onBackToDashboard,
  onNewAnalysis,
  onBackHome,
}) => {
  const isDemoData = report.isDemoData;
  const displayedScore = isDemoData ? report.illustrativeScore : report.score;
  const [expandedSignalIds, setExpandedSignalIds] = useState<string[]>(() =>
    report.signals.slice(0, 2).map((s) => s.id)
  );
  // Keyed by `${report.id}:${action.id}` so each report maintains independent checklist state cleanly
  const [checkedActions, setCheckedActions] = useState<Record<string, boolean>>({});

  useEffect(() => {
    setExpandedSignalIds(report.signals.slice(0, 2).map((s) => s.id));
  }, [report.id]);

  const handleSwitchReport = (next: AnalysisReport) => {
    onSelectReport(next);
  };

  const toggleSignal = (id: string) => {
    setExpandedSignalIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const getActionKey = (actionId: string) => `${report.id}:${actionId}`;

  const toggleAction = (actionId: string) => {
    const key = getActionKey(actionId);
    setCheckedActions((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const completedCount = report.recommendedActions.filter(
    (a) => Boolean(checkedActions[getActionKey(a.id)])
  ).length;
  const riskMeta = RISK_META[report.riskLevel];

  return (
    <div className="min-h-screen bg-[#080B14] text-[#F4F7FF] flex flex-col overflow-x-clip">
      {/* Top Bar */}
      <header className="sticky top-0 z-30 border-b border-slate-400/12 bg-[#080B14]/90 backdrop-blur-md">
        <div className="mx-auto max-w-[1200px] px-4 sm:px-6 py-4 flex items-center justify-between gap-4">
          <button
            type="button"
            onClick={onBackHome}
            className="flex items-center gap-2.5 whitespace-nowrap shrink-0 rounded-md focus-visible:outline-2 focus-visible:outline-[#62D8FF]"
          >
            <BrandMark className="w-6 h-6" />
            <span className="font-display text-lg font-semibold tracking-tight text-[#F4F7FF]">
              OfferShield
            </span>
          </button>

          <div className="flex items-center gap-3 shrink-0">
            <button
              type="button"
              onClick={onBackToDashboard}
              className="hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-slate-400/20 px-3.5 py-2 text-xs font-medium text-[#F4F7FF] hover:border-[#62D8FF]/50 transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-[#62D8FF]"
            >
              <ArrowLeft className="w-3.5 h-3.5" aria-hidden="true" />
              <span>Dashboard</span>
            </button>
            <button
              type="button"
              onClick={onNewAnalysis}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#62D8FF] px-4 py-2 text-xs font-semibold text-[#080B14] hover:bg-[#82E1FF] transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#62D8FF]"
            >
              <FilePlus2 className="w-3.5 h-3.5" aria-hidden="true" />
              <span>New Analysis</span>
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 mx-auto w-full max-w-[1200px] min-w-0 px-4 sm:px-6 py-8 sm:py-10 space-y-8">
        {/* Mobile back link + Scenario Switcher */}
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs text-[#94A3B8]">
            <button
              type="button"
              onClick={onBackToDashboard}
              className="sm:hidden inline-flex items-center gap-1 text-[#62D8FF] mr-1 rounded focus-visible:outline-2 focus-visible:outline-[#62D8FF]"
            >
              <ArrowLeft className="w-3.5 h-3.5" aria-hidden="true" />
              <span>Dashboard</span>
            </button>
            <span className={isDemoData ? 'text-amber-300 font-medium' : 'text-[#62D8FF] font-medium'}>
              {isDemoData ? 'Demonstration Report' : 'Live Backend Analysis'}
            </span>
            {isDemoData && (
              <>
                <span aria-hidden="true">·</span>
                <span>{report.demoScenarioLabel}</span>
              </>
            )}
            <span aria-hidden="true">·</span>
            <span className="font-mono font-tabular">{report.submittedDate}</span>
          </div>

          {report.isDemoData && <div
            className="inline-flex flex-wrap items-center gap-1 p-1 rounded-lg bg-[#0D1322] border border-slate-400/15 self-start lg:self-auto"
            role="tablist"
            aria-label="Inspect sample classification"
          >
            {SAMPLE_REPORTS.map((sample) => {
              const isActive = sample.id === report.id;
              return (
                <button
                  key={sample.id}
                  type="button"
                  role="tab"
                  aria-selected={isActive}
                  onClick={() => handleSwitchReport(sample)}
                  className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-[#62D8FF] ${
                    isActive
                      ? 'bg-[#111D32] text-[#F4F7FF]'
                      : 'text-[#94A3B8] hover:text-[#F4F7FF]'
                  }`}
                >
                  {RISK_META[sample.riskLevel].shortLabel}
                </button>
              );
            })}
          </div>}
        </div>

        {/* Submission Draft Context Banner (when arriving from Screen C) */}
        {submissionDraft && (
          <div className="rounded-xl border border-[#62D8FF]/25 bg-[#62D8FF]/[0.05] px-5 py-4 flex items-start gap-3 text-xs leading-relaxed text-slate-200">
            <Info className="w-4 h-4 text-[#62D8FF] shrink-0 mt-0.5" aria-hidden="true" />
            <div className="min-w-0">
              <strong className="font-semibold text-[#F4F7FF]">
                This report was returned by the OfferShield FastAPI backend.
              </strong>{' '}
              It reflects only the submitted information and does not independently verify a company, recruiter, or domain.
              {submissionDraft.sampleInputLabel && (
                <span className="block mt-1 text-amber-200">Synthetic sample input: {submissionDraft.sampleInputLabel}</span>
              )}
              <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[11px] text-[#94A3B8]">
                {submissionDraft.jobTitle && (
                  <span className="break-words">Draft Role: {submissionDraft.jobTitle}</span>
                )}
                {submissionDraft.companyName && (
                  <span className="break-words">Company: {submissionDraft.companyName}</span>
                )}
                {submissionDraft.file && (
                  <span className="break-all">File: {submissionDraft.file.name}</span>
                )}
              </div>
            </div>
          </div>
        )}

        {/* 1–3. Overall Risk Assessment Panel */}
        <section className={`rounded-xl border p-5 sm:p-8 lg:p-10 ${riskMeta.surfaceTint}`}>
          <div className="flex flex-col lg:flex-row items-start lg:items-center gap-8 lg:gap-12">
            <div className="flex flex-col items-center shrink-0">
              <RiskScoreGauge
                level={report.riskLevel}
                score={displayedScore}
                scoreCaption={isDemoData ? 'of 100 · demo' : 'of 100'}
                size="lg"
              />
              <span className="mt-2 font-mono text-[11px] text-[#94A3B8] text-center max-w-[190px] leading-snug">
                {isDemoData
                  ? report.illustrativeScore === null
                    ? 'No score assigned · Insufficient Evidence'
                    : 'Illustrative demo score · Not a probability of fraud'
                  : 'Deterministic backend score · Not a probability of fraud'}
              </span>
            </div>

            <div className="flex-1 min-w-0">
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
                <RiskLabel level={report.riskLevel} className="text-xl sm:text-2xl" />
                <span className="text-xs text-[#94A3B8]">
                  · {report.analysisType} · {isDemoData ? 'Synthetic Demo Data' : 'Submitted Content'}
                </span>
              </div>

              <h1 className="mt-3 text-xl sm:text-2xl font-semibold text-[#F4F7FF] tracking-tight break-words">
                {report.opportunityTitle}
              </h1>
              <p className="mt-1 text-sm text-[#94A3B8] break-words">
                {report.companyName}
                {report.recruiterName ? ` · Contact: ${report.recruiterName}` : ''}
              </p>

              <p className="mt-5 text-sm sm:text-[15px] text-slate-200 leading-relaxed max-w-[70ch]">
                {report.executiveSummary}
              </p>

              {isDemoData && (
                <p className="mt-4 text-xs text-slate-300 leading-relaxed">
                  {report.confidenceNote}. This synthetic figure is for demonstration clarity only and does not represent a validated statistical prediction or live backend verdict.
                </p>
              )}
            </div>
          </div>
        </section>

        {/* 4–5. Detected Suspicious Signals & Individual Explanations */}
        <section aria-labelledby="signals-heading" className="space-y-4">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 id="signals-heading" className="text-xl font-semibold text-[#F4F7FF]">
              Detected Signals &amp; Reasoning
            </h2>
            <span className="font-mono text-xs text-[#94A3B8] font-tabular">
              {report.signals.length} items documented
            </span>
          </div>

          <div className="rounded-xl bg-[#0D1322] border border-slate-400/14 divide-y divide-slate-400/12">
            {report.signals.length === 0 && (
              <p className="p-5 sm:p-6 text-sm text-[#94A3B8]">
                No findings were returned for the submitted material. This does not verify the opportunity.
              </p>
            )}
            {report.signals.map((signal) => {
              const isOpen = expandedSignalIds.includes(signal.id);
              return (
                <div key={signal.id} className="p-5 sm:p-6">
                  <button
                    type="button"
                    onClick={() => toggleSignal(signal.id)}
                    aria-expanded={isOpen}
                    className="w-full text-left flex items-start justify-between gap-4 group rounded-lg focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#62D8FF]"
                  >
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 mb-1.5">
                        <SeverityText severity={signal.severity} />
                        <span aria-hidden="true" className="text-slate-600 text-xs">·</span>
                        <span className="font-mono text-[11px] text-[#94A3B8]">
                          {signal.source}
                        </span>
                      </div>
                      <h3 className="text-sm sm:text-base font-medium text-[#F4F7FF] group-hover:text-[#62D8FF] transition-colors">
                        {signal.title}
                      </h3>
                      {signal.summary && (
                        <p className="mt-1 text-xs sm:text-sm text-[#94A3B8]">
                          {signal.summary}
                        </p>
                      )}
                    </div>
                    <span className="mt-1 p-1.5 rounded-lg text-slate-400 group-hover:text-[#F4F7FF] shrink-0">
                      {isOpen ? (
                        <ChevronUp className="w-4 h-4" aria-hidden="true" />
                      ) : (
                        <ChevronDown className="w-4 h-4" aria-hidden="true" />
                      )}
                    </span>
                  </button>

                  {isOpen && (
                    <div className="mt-4 pt-4 border-t border-slate-400/10 space-y-3 text-sm text-slate-300 leading-relaxed">
                      <p>{signal.explanation}</p>
                      {signal.excerpt && !signal.evidence?.length && (
                        <blockquote className="rounded-lg bg-[#080B14] border border-slate-400/14 px-4 py-3 font-mono text-xs text-slate-300 leading-relaxed break-words">
                          {signal.excerpt}
                        </blockquote>
                      )}
                      {signal.evidence?.map((evidence, evidenceIndex) => (
                        <blockquote
                          key={`${signal.id}-evidence-${evidenceIndex}`}
                          className="rounded-lg bg-[#080B14] border border-slate-400/14 px-4 py-3 font-mono text-xs text-slate-300 leading-relaxed break-words"
                        >
                          <span className="mb-2 block font-sans text-[11px] text-[#94A3B8]">
                            {evidence.source === 'message' ? 'Recruitment message' : 'Uploaded document'}
                            {' · '}
                            {evidence.detector === 'deterministic_rules'
                              ? 'Deterministic rules'
                              : 'Supplementary Gemini observation'}
                          </span>
                          {evidence.quotation}
                        </blockquote>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </section>

        {/* 6–9. Company, Recruiter, and Website Verification Evidence */}
        {report.isDemoData && (
        <section aria-labelledby="verification-heading" className="space-y-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h2 id="verification-heading" className="text-xl font-semibold text-[#F4F7FF]">
                Verification Evidence Matrix
              </h2>
              <span className="text-xs text-[#94A3B8]">
                Statuses: Verified · Suspicious · Unavailable
              </span>
            </div>
            <p className="text-xs text-[#94A3B8] leading-relaxed max-w-[78ch]">
              Entries marked as <strong className="font-medium text-slate-200">demo assumptions</strong> illustrate synthetic scenario inputs only. Checks requiring <strong className="font-medium text-slate-200">actual external verification</strong> (corporate registries, DNS, WHOIS/RDAP, TLS certificates, SPF/DKIM headers) are not queried live in this frontend preview.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <VerificationCard
              title="Company Verification"
              icon={Building2}
              section={report.companyVerification}
            />
            <VerificationCard
              title="Recruiter Verification"
              icon={UserCheck}
              section={report.recruiterVerification}
            />
            <VerificationCard
              title="Website & Domain"
              icon={Globe}
              section={report.domainVerification}
            />
          </div>
        </section>
        )}

        {/* 10–11. Protective Actions & Limitations */}
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          {/* Interactive Recommended Actions Checklist */}
          <div className="lg:col-span-7 rounded-xl bg-[#111D32] border border-slate-400/14 p-5 sm:p-8 min-w-0">
            <div className="flex flex-wrap items-baseline justify-between gap-2 mb-5">
              <h2 className="text-lg font-semibold text-[#F4F7FF]">
                Recommended Protective Actions
              </h2>
              <span
                className="font-mono text-xs text-[#94A3B8] font-tabular whitespace-nowrap"
                aria-live="polite"
              >
                {completedCount}/{report.recommendedActions.length} checked
              </span>
            </div>

            <ul className="divide-y divide-slate-400/12">
              {report.recommendedActions.map((action) => {
                const isDone = Boolean(checkedActions[getActionKey(action.id)]);
                return (
                  <li key={action.id} className="py-4 first:pt-0 last:pb-0">
                    <button
                      type="button"
                      role="checkbox"
                      aria-checked={isDone}
                      onClick={() => toggleAction(action.id)}
                      className="w-full text-left flex items-start gap-3.5 group rounded-lg py-0.5 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#62D8FF]"
                    >
                      <span className="mt-0.5 shrink-0 text-[#62D8FF]">
                        {isDone ? (
                          <CheckSquare className="w-5 h-5 text-emerald-400" aria-hidden="true" />
                        ) : (
                          <Square
                            className="w-5 h-5 text-slate-500 group-hover:text-[#62D8FF] transition-colors"
                            aria-hidden="true"
                          />
                        )}
                      </span>
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
                          <span
                            className={`text-sm font-medium ${
                              isDone ? 'line-through text-slate-400' : 'text-[#F4F7FF]'
                            }`}
                          >
                            {action.title}
                          </span>
                          {action.priority === 'immediate' && (
                            <span className="text-[11px] font-medium text-red-400">
                              · Immediate
                            </span>
                          )}
                        </div>
                        {action.detail && (
                          <p className="mt-1 text-xs text-[#94A3B8] leading-relaxed">
                            {action.detail}
                          </p>
                        )}
                      </div>
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>

          {/* Limitations & Uncertainty */}
          <div className="lg:col-span-5 rounded-xl bg-[#0D1322] border border-slate-400/14 p-5 sm:p-8 min-w-0">
            <div className="flex items-center gap-2 text-amber-300 mb-4">
              <AlertTriangle className="w-4 h-4 shrink-0" aria-hidden="true" />
              <h2 className="text-base font-semibold text-[#F4F7FF]">
                Analysis Limitations &amp; Uncertainty
              </h2>
            </div>

            <ul className="space-y-3.5 text-xs sm:text-sm text-[#94A3B8] leading-relaxed">
              {report.limitations.map((item, idx) => (
                <li
                  key={idx}
                  className="pb-3.5 border-b border-slate-400/10 last:border-b-0 last:pb-0"
                >
                  {item}
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* 12. Bottom Navigation Actions */}
        <div className="pt-4 border-t border-slate-400/12 flex flex-col-reverse sm:flex-row sm:items-center justify-between gap-4">
          <button
            type="button"
            onClick={onBackToDashboard}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-400/20 px-5 py-2.5 text-sm font-medium text-[#F4F7FF] hover:border-[#62D8FF]/55 transition-colors focus-visible:outline-2 focus-visible:outline-[#62D8FF]"
          >
            <ArrowLeft className="w-4 h-4" aria-hidden="true" />
            <span>Return to Dashboard</span>
          </button>

          <button
            type="button"
            onClick={onNewAnalysis}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#62D8FF] px-5 py-2.5 text-sm font-semibold text-[#080B14] hover:bg-[#82E1FF] transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#62D8FF]"
          >
            <FilePlus2 className="w-4 h-4" aria-hidden="true" />
            <span>Analyse Another Offer</span>
          </button>
        </div>
      </main>
    </div>
  );
};
