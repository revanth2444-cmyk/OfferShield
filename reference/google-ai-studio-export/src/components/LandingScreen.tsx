import React, { useState } from 'react';
import {
  ArrowRight,
  ArrowUpRight,
  CheckCircle2,
  FileSearch,
  Globe,
  Menu,
  Scale,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
  X,
} from 'lucide-react';
import { BrandMark } from './BrandMark';
import { EvidenceStatusLabel, RiskLabel, RiskScoreGauge } from './RiskVisuals';
import { SAMPLE_REPORTS } from '../data/sampleAnalyses';
import { AnalysisReport } from '../types/offershield';

const HERO_IMAGE = '/src/assets/images/hero_offer_shield_3d_1797786242771.jpg';
const DOC_MACRO_IMAGE = '/src/assets/images/evidence_document_macro_1797785928615.jpg';
const PRISM_IMAGE = '/src/assets/images/identity_prism_abstract_1797785928126.jpg';

interface LandingScreenProps {
  onStartAnalysis: () => void;
  onOpenDashboard: () => void;
  onOpenReport: (report: AnalysisReport) => void;
  onOpenAuth: (mode: 'signin' | 'signup') => void;
}

const HOW_IT_WORKS_STEPS = [
  {
    number: '01',
    title: 'Submit an offer',
    description:
      'Upload an offer letter (PDF or image), paste a recruiter email or chat message, and optionally add company details or a recruitment URL.',
  },
  {
    number: '02',
    title: 'Analyse suspicious signals',
    description:
      'Deterministic screening rules and AI-assisted contextual review flag advance-fee demands, artificial urgency, domain lookalikes, and irregular clauses.',
  },
  {
    number: '03',
    title: 'Examine available verification evidence',
    description:
      'Review structured company, recruiter, and website checks—each clearly labeled Verified, Suspicious, or Unavailable with supporting reasoning.',
  },
  {
    number: '04',
    title: 'Understand the risk and take action',
    description:
      'Receive a plain-language risk classification, uncertainty disclosure, and concrete protective steps before sharing documents or funds.',
  },
];

export const LandingScreen: React.FC<LandingScreenProps> = ({
  onStartAnalysis,
  onOpenDashboard,
  onOpenReport,
  onOpenAuth,
}) => {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [previewId, setPreviewId] = useState<string>(SAMPLE_REPORTS[0].id);
  const [heroImgFailed, setHeroImgFailed] = useState(false);
  const [docImgFailed, setDocImgFailed] = useState(false);
  const [prismImgFailed, setPrismImgFailed] = useState(false);

  const activePreview =
    SAMPLE_REPORTS.find((r) => r.id === previewId) ?? SAMPLE_REPORTS[0];

  const scrollToSection = (sectionId: string) => {
    setMobileMenuOpen(false);
    const el = document.getElementById(sectionId);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  return (
    <div id="top" className="min-h-screen bg-[#080B14] text-[#F4F7FF]">
      {/* Top Bar Contract: 3 zones */}
      <header className="sticky top-0 z-40 border-b border-slate-400/12 bg-[#080B14]/88 backdrop-blur-md">
        <div className="mx-auto flex max-w-[1240px] items-center justify-between gap-8 px-6 py-4">
          {/* Zone 1: Brand lockup */}
          <button
            type="button"
            onClick={() => scrollToSection('top')}
            className="flex items-center gap-2.5 whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-[#62D8FF] rounded-md"
          >
            <BrandMark className="w-6 h-6" />
            <span className="font-display text-lg font-semibold tracking-tight text-[#F4F7FF]">
              OfferShield
            </span>
          </button>

          {/* Zone 2: Clean single-line navigation links */}
          <nav
            aria-label="Primary"
            className="hidden md:flex items-center gap-8 text-sm font-medium text-[#94A3B8]"
          >
            <button
              type="button"
              onClick={() => scrollToSection('top')}
              className="hover:text-[#F4F7FF] transition-colors whitespace-nowrap shrink-0"
            >
              Home
            </button>
            <button
              type="button"
              onClick={() => scrollToSection('how-it-works')}
              className="hover:text-[#F4F7FF] transition-colors whitespace-nowrap shrink-0"
            >
              How It Works
            </button>
            <button
              type="button"
              onClick={() => scrollToSection('capabilities')}
              className="hover:text-[#F4F7FF] transition-colors whitespace-nowrap shrink-0"
            >
              Capabilities
            </button>
            <button
              type="button"
              onClick={onOpenDashboard}
              className="hover:text-[#F4F7FF] transition-colors whitespace-nowrap shrink-0"
            >
              Dashboard
            </button>
          </nav>

          {/* Zone 3: Single primary action + mobile menu trigger */}
          <div className="flex items-center gap-3 shrink-0">
            <button
              type="button"
              onClick={() => onOpenAuth('signin')}
              className="hidden sm:inline-flex items-center justify-center rounded-lg border border-slate-400/25 bg-[#0D1322] px-4 py-2 text-xs font-medium text-[#F4F7FF] hover:border-[#62D8FF]/60 hover:text-[#62D8FF] transition-colors whitespace-nowrap shrink-0"
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
              aria-expanded={mobileMenuOpen}
              className="md:hidden inline-flex items-center justify-center rounded-lg border border-slate-400/20 p-2 text-[#F4F7FF] hover:border-[#62D8FF]/50 transition-colors"
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>

        {/* Responsive Mobile Menu */}
        {mobileMenuOpen && (
          <nav
            aria-label="Mobile navigation"
            className="md:hidden border-t border-slate-400/12 bg-[#0D1322] px-6 py-4 space-y-1"
          >
            <button
              type="button"
              onClick={() => scrollToSection('top')}
              className="block w-full text-left py-2.5 text-sm font-medium text-[#F4F7FF] hover:text-[#62D8FF]"
            >
              Home
            </button>
            <button
              type="button"
              onClick={() => scrollToSection('how-it-works')}
              className="block w-full text-left py-2.5 text-sm font-medium text-[#94A3B8] hover:text-[#F4F7FF]"
            >
              How It Works
            </button>
            <button
              type="button"
              onClick={() => scrollToSection('capabilities')}
              className="block w-full text-left py-2.5 text-sm font-medium text-[#94A3B8] hover:text-[#F4F7FF]"
            >
              Capabilities
            </button>
            <button
              type="button"
              onClick={() => {
                setMobileMenuOpen(false);
                onOpenDashboard();
              }}
              className="block w-full text-left py-2.5 text-sm font-medium text-[#94A3B8] hover:text-[#F4F7FF]"
            >
              Dashboard
            </button>
            <div className="pt-3 mt-2 border-t border-slate-400/12 flex flex-col gap-2.5">
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  onOpenAuth('signin');
                }}
                className="w-full rounded-lg border border-slate-400/25 px-4 py-2.5 text-sm font-medium text-[#F4F7FF]"
              >
                Sign In / Get Started
              </button>
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  onStartAnalysis();
                }}
                className="w-full rounded-lg bg-[#62D8FF] px-4 py-2.5 text-sm font-semibold text-[#080B14]"
              >
                Analyse an Offer
              </button>
            </div>
          </nav>
        )}
      </header>

      <main>
        {/* Hero Section */}
        <section className="relative overflow-hidden border-b border-slate-400/10">
          {/* Subtle atmospheric depth behind right visual */}
          <div
            className="pointer-events-none absolute inset-0"
            aria-hidden="true"
            style={{
              background:
                'radial-gradient(ellipse 46% 58% at 74% 48%, rgba(98, 216, 255, 0.085) 0%, rgba(150, 117, 255, 0.055) 38%, rgba(8, 11, 20, 0) 72%)',
            }}
          />
          <div
            className="pointer-events-none absolute inset-x-0 bottom-0 h-28"
            aria-hidden="true"
            style={{
              background:
                'linear-gradient(180deg, rgba(8, 11, 20, 0) 0%, #080B14 100%)',
            }}
          />

          <div className="relative mx-auto max-w-[1240px] px-6 pt-16 pb-20 lg:pt-24 lg:pb-24">
            <div className="grid grid-cols-1 lg:grid-cols-12 items-center gap-12 lg:gap-10">
              {/* Left Column: Core proposition & actions */}
              <div className="lg:col-span-6">
                <p className="text-xs font-medium tracking-[0.04em] text-[#62D8FF]">
                  Employment Fraud Verification Intelligence
                </p>

                <h1
                  className="mt-5 font-display font-bold text-[#F4F7FF] leading-[1.08] tracking-tight"
                  style={{
                    fontSize: 'clamp(2.35rem, 4.3vw, 3.7rem)',
                    textWrap: 'balance',
                  }}
                >
                  Don&apos;t Trust the Offer. Verify the Opportunity.
                </h1>

                <p className="mt-6 max-w-[54ch] text-base sm:text-lg text-[#94A3B8] leading-[1.65]">
                  OfferShield helps students, job seekers, and freelancers scrutinize suspicious job offers, internship letters, recruiter messages, and payment requests—turning raw documents into transparent, evidence-based risk assessments.
                </p>

                <div className="mt-9 flex flex-wrap items-center gap-4">
                  <button
                    type="button"
                    onClick={onStartAnalysis}
                    className="inline-flex items-center gap-2 rounded-lg bg-[#62D8FF] px-6 py-3 text-sm font-semibold text-[#080B14] hover:bg-[#82E1FF] transition-colors whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#62D8FF]"
                  >
                    <span>Analyse an Offer</span>
                    <ArrowRight className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => scrollToSection('how-it-works')}
                    className="inline-flex items-center gap-2 rounded-lg border border-slate-400/25 bg-[#0D1322]/75 px-6 py-3 text-sm font-medium text-[#F4F7FF] hover:border-slate-300/45 transition-colors whitespace-nowrap shrink-0"
                  >
                    <span>Discover How It Works</span>
                  </button>
                </div>

                <div className="mt-10 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-[#94A3B8]">
                  <span>Evidence over assumptions</span>
                  <span aria-hidden="true" className="text-slate-600">·</span>
                  <span>Transparency over false confidence</span>
                  <span aria-hidden="true" className="text-slate-600">·</span>
                  <span>Frontend preview · Demo data clearly labeled</span>
                </div>
              </div>

              {/* Right Column: Minimal 3D offer document, verification shield & evidence layers */}
              <div className="lg:col-span-6 flex flex-col items-center lg:items-end">
                <div className="relative w-full max-w-[580px]">
                  <div className="relative aspect-[4/3] w-full overflow-hidden">
                    {!heroImgFailed ? (
                      <img
                        src={HERO_IMAGE}
                        alt="3D smoked-glass digital employment offer document protected by a sapphire crystal verification shield and layered evidence analysis plates"
                        referrerPolicy="no-referrer"
                        onError={() => setHeroImgFailed(true)}
                        className="h-full w-full object-contain scale-[1.03]"
                        style={{
                          WebkitMaskImage:
                            'radial-gradient(ellipse 76% 78% at 50% 50%, #000 62%, transparent 100%)',
                          maskImage:
                            'radial-gradient(ellipse 76% 78% at 50% 50%, #000 62%, transparent 100%)',
                        }}
                      />
                    ) : (
                      <div className="flex h-full w-full items-center justify-center rounded-2xl border border-slate-400/15 bg-[#0D1322]/70">
                        <div className="flex flex-col items-center gap-3 text-center px-6">
                          <ShieldCheck className="w-12 h-12 text-[#62D8FF]" aria-hidden="true" />
                          <p className="text-sm font-medium text-[#F4F7FF]">
                            Offer Document Verification
                          </p>
                          <p className="text-xs text-[#94A3B8]">
                            Clauses · Identity Shield · Evidence Layers
                          </p>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Quiet hairline legend clarifying visual layers */}
                  <div className="mt-2 grid grid-cols-3 gap-4 border-t border-slate-400/12 pt-4 text-left">
                    <div>
                      <p className="text-xs font-medium text-slate-200">Offer Document</p>
                      <p className="mt-0.5 text-[11px] text-[#94A3B8]">Clause &amp; fee screening</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-200">Verification Shield</p>
                      <p className="mt-0.5 text-[11px] text-[#94A3B8]">Domain &amp; sender checks</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-200">Evidence Layers</p>
                      <p className="mt-0.5 text-[11px] text-[#94A3B8]">Transparent risk signals</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Interactive Sample Risk Assessment Preview */}
        <section className="mx-auto max-w-[1240px] px-6 py-20 lg:py-24">
          <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-6 mb-10">
            <div className="max-w-xl">
              <p className="text-xs font-medium text-[#9675FF]">
                Sample Demonstration
              </p>
              <h2 className="mt-2.5 text-2xl sm:text-3xl font-semibold text-[#F4F7FF] tracking-tight">
                See how OfferShield explains risk without guessing
              </h2>
              <p className="mt-3 text-sm sm:text-base text-[#94A3B8] leading-relaxed">
                Switch between illustrative scenarios below to inspect how verified, suspicious, and unavailable evidence shape a final report. These are synthetic demonstration records, not live scans.
              </p>
            </div>

            {/* Functional interactive segmented control */}
            <div
              className="inline-flex flex-wrap items-center gap-1 p-1 rounded-lg bg-[#0D1322] border border-slate-400/15 self-start lg:self-auto"
              role="tablist"
              aria-label="Sample risk scenarios"
            >
              {SAMPLE_REPORTS.map((report) => {
                const isActive = report.id === activePreview.id;
                const label =
                  report.riskLevel === 'high'
                    ? 'High Risk'
                    : report.riskLevel === 'medium'
                      ? 'Medium Risk'
                      : report.riskLevel === 'low'
                        ? 'Low Risk'
                        : 'Insufficient Evidence';
                return (
                  <button
                    key={report.id}
                    type="button"
                    role="tab"
                    aria-selected={isActive}
                    onClick={() => setPreviewId(report.id)}
                    className={`px-3.5 py-2 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 ${
                      isActive
                        ? 'bg-[#111D32] text-[#F4F7FF]'
                        : 'text-[#94A3B8] hover:text-[#F4F7FF]'
                    }`}
                  >
                    {label}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Single-elevation preview surface */}
          <div className="rounded-xl bg-[#0D1322] border border-slate-400/15 overflow-hidden">
            {/* Sub-header line */}
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-400/12 px-6 py-4 bg-[#111D32]/55">
              <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs text-[#94A3B8]">
                <span className="font-medium text-slate-200">{activePreview.opportunityTitle}</span>
                <span aria-hidden="true">·</span>
                <span>{activePreview.companyName}</span>
                <span aria-hidden="true">·</span>
                <span className="text-amber-300/90">Sample Demonstration Data</span>
              </div>
              <button
                type="button"
                onClick={() => onOpenReport(activePreview)}
                className="inline-flex items-center gap-1.5 text-xs font-medium text-[#62D8FF] hover:text-[#F4F7FF] transition-colors whitespace-nowrap shrink-0"
              >
                <span>Open full sample report</span>
                <ArrowUpRight className="w-3.5 h-3.5" />
              </button>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 divide-y lg:divide-y-0 lg:divide-x divide-slate-400/12">
              {/* Left score & rationale */}
              <div className="lg:col-span-5 p-6 sm:p-8 flex flex-col justify-between gap-8">
                <div className="flex flex-col sm:flex-row lg:flex-col xl:flex-row items-start sm:items-center gap-6">
                  <RiskScoreGauge
                    level={activePreview.riskLevel}
                    score={activePreview.illustrativeScore}
                    size="sm"
                  />
                  <div>
                    <RiskLabel level={activePreview.riskLevel} className="text-lg" />
                    <p className="mt-2 text-xs text-[#94A3B8] leading-relaxed">
                      {activePreview.confidenceNote}
                    </p>
                  </div>
                </div>
                <p className="text-sm text-slate-300 leading-relaxed">
                  {activePreview.executiveSummary}
                </p>
              </div>

              {/* Right key signals & verification status */}
              <div className="lg:col-span-7 p-6 sm:p-8 space-y-8">
                <div>
                  <h3 className="text-sm font-semibold text-[#F4F7FF] mb-4">
                    Key Signals Flagged ({activePreview.signals.length})
                  </h3>
                  <ul className="divide-y divide-slate-400/10">
                    {activePreview.signals.slice(0, 3).map((signal) => (
                      <li key={signal.id} className="py-3 first:pt-0 last:pb-0 flex flex-col sm:flex-row sm:items-baseline justify-between gap-2">
                        <div>
                          <p className="text-sm font-medium text-[#F4F7FF]">{signal.title}</p>
                          <p className="mt-1 text-xs text-[#94A3B8]">{signal.summary}</p>
                        </div>
                        <span className="font-mono text-[11px] text-slate-400 whitespace-nowrap shrink-0">
                          {signal.source}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="pt-6 border-t border-slate-400/12">
                  <h3 className="text-sm font-semibold text-[#F4F7FF] mb-4">
                    Verification Evidence Summary
                  </h3>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
                    <div>
                      <p className="text-xs text-[#94A3B8] mb-1.5">Company Identity</p>
                      <EvidenceStatusLabel status={activePreview.companyVerification.overallStatus} />
                    </div>
                    <div>
                      <p className="text-xs text-[#94A3B8] mb-1.5">Recruiter Channel</p>
                      <EvidenceStatusLabel status={activePreview.recruiterVerification.overallStatus} />
                    </div>
                    <div>
                      <p className="text-xs text-[#94A3B8] mb-1.5">Domain &amp; URL</p>
                      <EvidenceStatusLabel status={activePreview.domainVerification.overallStatus} />
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* How It Works */}
        <section
          id="how-it-works"
          className="border-t border-slate-400/10 bg-[#0D1322]/45 py-20 lg:py-24"
        >
          <div className="mx-auto max-w-[1240px] px-6">
            <div className="max-w-xl mb-14">
              <p className="text-xs font-medium text-[#62D8FF]">Workflow</p>
              <h2 className="mt-2.5 text-2xl sm:text-3xl font-semibold text-[#F4F7FF] tracking-tight">
                How OfferShield evaluates an opportunity
              </h2>
              <p className="mt-3 text-sm sm:text-base text-[#94A3B8] leading-relaxed">
                Every review follows a transparent four-step pipeline combining structured rules with contextual language analysis on the backend.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-x-8 gap-y-10">
              {HOW_IT_WORKS_STEPS.map((step) => (
                <div
                  key={step.number}
                  className="pt-5 border-t border-slate-400/20 flex flex-col"
                >
                  <span className="font-mono text-sm font-medium text-[#62D8FF] font-tabular">
                    {step.number}.
                  </span>
                  <h3 className="mt-3 text-lg font-semibold text-[#F4F7FF]">
                    {step.title}
                  </h3>
                  <p className="mt-2.5 text-sm text-[#94A3B8] leading-relaxed">
                    {step.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Capabilities Asymmetric Grid */}
        <section id="capabilities" className="mx-auto max-w-[1240px] px-6 py-20 lg:py-24">
          <div className="max-w-xl mb-14">
            <p className="text-xs font-medium text-[#62D8FF]">Capabilities</p>
            <h2 className="mt-2.5 text-2xl sm:text-3xl font-semibold text-[#F4F7FF] tracking-tight">
              Built for clear judgement across modern hiring scams
            </h2>
            <p className="mt-3 text-sm sm:text-base text-[#94A3B8] leading-relaxed">
              From fake paid internships to recruiter impersonation and phishing links, OfferShield organizes clues so candidates can decide calmly.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Marquee Capability 1: AI-powered fraud analysis + image */}
            <article className="lg:col-span-7 rounded-xl bg-[#111D32] border border-slate-400/14 overflow-hidden flex flex-col justify-between">
              <div className="p-6 sm:p-8">
                <FileSearch className="w-5 h-5 text-[#62D8FF]" aria-hidden="true" />
                <h3 className="mt-4 text-xl font-semibold text-[#F4F7FF]">
                  AI-powered fraud analysis paired with deterministic rules
                </h3>
                <p className="mt-2.5 text-sm text-[#94A3B8] leading-relaxed max-w-[58ch]">
                  On the FastAPI backend, explicit rule checks flag measurable risks—such as upfront fee terms or domain mismatches—while server-side Gemini analysis explains subtle coercion, unusual compensation wording, and missing contractual safeguards.
                </p>
              </div>
              <div className="relative h-56 sm:h-64 w-full overflow-hidden border-t border-slate-400/12 bg-[#080B14]">
                {!docImgFailed ? (
                  <img
                    src={DOC_MACRO_IMAGE}
                    alt="Layered translucent sapphire glass sheets representing structured forensic document analysis"
                    referrerPolicy="no-referrer"
                    onError={() => setDocImgFailed(true)}
                    className="h-full w-full object-cover"
                  />
                ) : (
                  <div className="h-full w-full bg-gradient-to-br from-[#0D1322] via-[#111D32] to-[#080B14]" />
                )}
              </div>
            </article>

            {/* Capability 2: Offer letter & message analysis */}
            <article className="lg:col-span-5 rounded-xl bg-[#0D1322] border border-slate-400/14 p-6 sm:p-8 flex flex-col justify-between">
              <div>
                <ShieldAlert className="w-5 h-5 text-[#9675FF]" aria-hidden="true" />
                <h3 className="mt-4 text-xl font-semibold text-[#F4F7FF]">
                  Offer letter and message analysis
                </h3>
                <p className="mt-2.5 text-sm text-[#94A3B8] leading-relaxed">
                  Review PDF offer letters, scanned screenshots, WhatsApp messages, and recruitment emails in one submission workflow. Target backend extraction leverages PyMuPDF and OCR to inspect text claims line by line.
                </p>
              </div>

              <div className="mt-8 pt-6 border-t border-slate-400/12 space-y-3 text-sm text-slate-300">
                <div className="flex items-start justify-between gap-4">
                  <span>Advance-fee and deposit requests</span>
                  <span className="font-mono text-xs text-slate-400">Rule + AI</span>
                </div>
                <div className="flex items-start justify-between gap-4">
                  <span>Pressure deadlines &amp; fake urgency</span>
                  <span className="font-mono text-xs text-slate-400">Language</span>
                </div>
                <div className="flex items-start justify-between gap-4">
                  <span>Unrealistic stipend or salary promises</span>
                  <span className="font-mono text-xs text-slate-400">Heuristic</span>
                </div>
              </div>
            </article>

            {/* Capability 3: Company & recruiter verification + image */}
            <article className="lg:col-span-5 rounded-xl bg-[#111D32] border border-slate-400/14 overflow-hidden flex flex-col justify-between">
              <div className="relative h-48 w-full overflow-hidden border-b border-slate-400/12 bg-[#080B14]">
                {!prismImgFailed ? (
                  <img
                    src={PRISM_IMAGE}
                    alt="Precision anodized titanium optical lens refracting cool cyan light representing identity verification"
                    referrerPolicy="no-referrer"
                    onError={() => setPrismImgFailed(true)}
                    className="h-full w-full object-cover"
                  />
                ) : (
                  <div className="h-full w-full bg-gradient-to-br from-[#080B14] via-[#111D32] to-[#0D1322]" />
                )}
              </div>
              <div className="p-6 sm:p-8">
                <UserCheck className="w-5 h-5 text-[#62D8FF]" aria-hidden="true" />
                <h3 className="mt-4 text-xl font-semibold text-[#F4F7FF]">
                  Company and recruiter verification
                </h3>
                <p className="mt-2.5 text-sm text-[#94A3B8] leading-relaxed">
                  Structured checks separate verified corporate domains from lookalike hiring portals, personal webmail senders, and unattributable recruiter claims.
                </p>
              </div>
            </article>

            {/* Capabilities 4 & 5 side by side inside remaining 7 cols without nested rounded boxes */}
            <div className="lg:col-span-7 rounded-xl bg-[#0D1322] border border-slate-400/14 grid grid-cols-1 md:grid-cols-2 divide-y md:divide-y-0 md:divide-x divide-slate-400/12">
              <article className="p-6 sm:p-8 flex flex-col">
                <Globe className="w-5 h-5 text-[#62D8FF]" aria-hidden="true" />
                <h3 className="mt-4 text-xl font-semibold text-[#F4F7FF]">
                  Evidence-based risk assessment
                </h3>
                <p className="mt-2.5 text-sm text-[#94A3B8] leading-relaxed">
                  Every assessment distinguishes between Verified, Suspicious, and Unavailable evidence—and explicitly reports Insufficient Evidence when key details are missing.
                </p>
                <div className="mt-auto pt-8 flex flex-col gap-2 text-xs text-slate-300">
                  <RiskLabel level="low" className="text-xs" />
                  <RiskLabel level="medium" className="text-xs" />
                  <RiskLabel level="high" className="text-xs" />
                  <RiskLabel level="insufficient_evidence" className="text-xs" />
                </div>
              </article>

              <article className="p-6 sm:p-8 flex flex-col">
                <ShieldCheck className="w-5 h-5 text-emerald-400" aria-hidden="true" />
                <h3 className="mt-4 text-xl font-semibold text-[#F4F7FF]">
                  Actionable protection recommendations
                </h3>
                <p className="mt-2.5 text-sm text-[#94A3B8] leading-relaxed">
                  Instead of leaving users anxious with an abstract warning score, OfferShield translates findings into practical checklists covering payments, ID privacy, and independent outreach.
                </p>
                <ul className="mt-auto pt-8 space-y-2 text-xs text-[#94A3B8]">
                  <li className="flex items-center gap-2">
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                    <span>Pause upfront deposits and transfers</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                    <span>Confirm via official corporate directory</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                    <span>Preserve original headers &amp; receipts</span>
                  </li>
                </ul>
              </article>
            </div>
          </div>
        </section>

        {/* Responsible AI Section */}
        <section className="border-t border-slate-400/10 bg-[#0D1322]/45 py-20 lg:py-24">
          <div className="mx-auto max-w-[1240px] px-6 grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
            <div className="lg:col-span-5">
              <div className="flex items-center gap-2.5 text-[#9675FF]">
                <Scale className="w-5 h-5" aria-hidden="true" />
                <span className="text-xs font-medium">Responsible AI &amp; Limits</span>
              </div>
              <h2 className="mt-4 text-2xl sm:text-3xl font-semibold text-[#F4F7FF] tracking-tight">
                Clarity requires admitting what cannot be verified
              </h2>
            </div>

            <div className="lg:col-span-7 space-y-6 text-sm sm:text-base text-[#94A3B8] leading-relaxed">
              <p>
                OfferShield is designed as a decision-support tool, not a legal verdict. Risk classifications depend strictly on the documents, messages, links, and metadata supplied for analysis.
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 pt-4 border-t border-slate-400/14">
                <div>
                  <h3 className="text-sm font-semibold text-[#F4F7FF]">
                    No guarantee of legitimacy
                  </h3>
                  <p className="mt-1.5 text-sm text-[#94A3B8]">
                    A Low Risk assessment means few common warning indicators were observed. Always independently confirm employment offers, terms, and payroll details.
                  </p>
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-[#F4F7FF]">
                    No unverified accusations
                  </h3>
                  <p className="mt-1.5 text-sm text-[#94A3B8]">
                    OfferShield flags verifiable anomalies rather than declaring a named company or recruiter fraudulent from incomplete information.
                  </p>
                </div>
              </div>
              <p className="pt-4 border-t border-slate-400/14 text-xs text-slate-400">
                Architecture note: This frontend is built with React, TypeScript, and Tailwind CSS for preview and review, ready to connect to your existing Python / FastAPI backend, PostgreSQL database, PyMuPDF/OCR pipeline, and server-side Gemini API integration.
              </p>
            </div>
          </div>
        </section>

        {/* Closing Action Strip */}
        <section className="mx-auto max-w-[1240px] px-6 py-20 lg:py-24">
          <div className="rounded-xl bg-[#111D32] border border-slate-400/15 px-6 py-12 sm:px-12 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-8">
            <div className="max-w-xl">
              <h2 className="text-2xl sm:text-3xl font-semibold text-[#F4F7FF] tracking-tight">
                Ready to inspect an offer letter or recruitment message?
              </h2>
              <p className="mt-3 text-sm sm:text-base text-[#94A3B8]">
                Explore the full submission workflow or open the dashboard preview to examine sample reports.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-4 shrink-0">
              <button
                type="button"
                onClick={onStartAnalysis}
                className="inline-flex items-center gap-2 rounded-lg bg-[#62D8FF] px-6 py-3 text-sm font-semibold text-[#080B14] hover:bg-[#82E1FF] transition-colors whitespace-nowrap"
              >
                <span>Analyse an Offer</span>
                <ArrowRight className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={onOpenDashboard}
                className="inline-flex items-center gap-2 rounded-lg border border-slate-400/25 px-5 py-3 text-sm font-medium text-[#F4F7FF] hover:border-[#62D8FF]/60 transition-colors whitespace-nowrap"
              >
                <span>Preview Dashboard</span>
              </button>
            </div>
          </div>
        </section>
      </main>

      {/* Quiet Professional Footer */}
      <footer className="border-t border-slate-400/12 bg-[#080B14] py-12">
        <div className="mx-auto max-w-[1240px] px-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-8">
          <div>
            <div className="flex items-center gap-2.5">
              <BrandMark className="w-5 h-5" />
              <span className="font-display text-base font-semibold text-[#F4F7FF]">
                OfferShield
              </span>
            </div>
            <p className="mt-2 text-xs text-[#94A3B8]">
              Don&apos;t trust the offer. Verify the opportunity.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-xs text-[#94A3B8]">
            <button
              type="button"
              onClick={() => scrollToSection('how-it-works')}
              className="hover:text-[#F4F7FF] transition-colors"
            >
              How It Works
            </button>
            <button
              type="button"
              onClick={() => scrollToSection('capabilities')}
              className="hover:text-[#F4F7FF] transition-colors"
            >
              Capabilities
            </button>
            <button
              type="button"
              onClick={onOpenDashboard}
              className="hover:text-[#F4F7FF] transition-colors"
            >
              Dashboard
            </button>
            <button
              type="button"
              onClick={onStartAnalysis}
              className="hover:text-[#F4F7FF] transition-colors"
            >
              Submit Offer
            </button>
            <button
              type="button"
              onClick={() => onOpenAuth('signup')}
              className="hover:text-[#F4F7FF] transition-colors"
            >
              Get Started
            </button>
          </div>
        </div>
        <div className="mx-auto max-w-[1240px] px-6 mt-8 pt-6 border-t border-slate-400/10 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2 text-xs text-slate-500">
          <span>OfferShield · Employment Fraud Detection Platform (Frontend Preview)</span>
          <span>Sample reports shown for demonstration only</span>
        </div>
      </footer>
    </div>
  );
};
