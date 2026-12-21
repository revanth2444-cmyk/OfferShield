import React, { useMemo, useState } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  Clock,
  FilePlus2,
  FolderOpen,
  History,
  Info,
  LayoutDashboard,
  Menu,
  Search,
  Server,
  Settings,
  ShieldAlert,
  ShieldCheck,
  ShieldQuestion,
  AlertTriangle,
  X,
} from 'lucide-react';
import { BrandMark } from './BrandMark';
import { RiskLabel } from './RiskVisuals';
import { SAMPLE_REPORTS } from '../data/sampleAnalyses';
import { getBackendIntegrationStatus } from '../services/analysisService';
import { AnalysisReport, DashboardTab, RiskLevel } from '../types/offershield';

interface DashboardScreenProps {
  activeTab: DashboardTab;
  onChangeTab: (tab: DashboardTab) => void;
  onNewAnalysis: () => void;
  onOpenReport: (report: AnalysisReport) => void;
  onBackHome: () => void;
}

const FILTER_OPTIONS: { id: 'all' | RiskLevel; label: string }[] = [
  { id: 'all', label: 'All' },
  { id: 'high', label: 'High Risk' },
  { id: 'medium', label: 'Medium Risk' },
  { id: 'low', label: 'Low Risk' },
  { id: 'insufficient_evidence', label: 'Insufficient Evidence' },
];

export const DashboardScreen: React.FC<DashboardScreenProps> = ({
  activeTab,
  onChangeTab,
  onNewAnalysis,
  onOpenReport,
  onBackHome,
}) => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [showSampleData, setShowSampleData] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [riskFilter, setRiskFilter] = useState<'all' | RiskLevel>('all');

  const integrationStatus = useMemo(() => getBackendIntegrationStatus(), []);

  const dataset = showSampleData ? SAMPLE_REPORTS : [];

  const filteredReports = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return dataset.filter((item) => {
      const matchesRisk = riskFilter === 'all' || item.riskLevel === riskFilter;
      const matchesQuery =
        q.length === 0 ||
        item.opportunityTitle.toLowerCase().includes(q) ||
        item.companyName.toLowerCase().includes(q) ||
        item.analysisType.toLowerCase().includes(q);
      return matchesRisk && matchesQuery;
    });
  }, [dataset, riskFilter, searchQuery]);

  const counts = useMemo(() => {
    return {
      total: dataset.length,
      high: dataset.filter((r) => r.riskLevel === 'high').length,
      medium: dataset.filter((r) => r.riskLevel === 'medium').length,
      low: dataset.filter((r) => r.riskLevel === 'low').length,
      insufficient: dataset.filter((r) => r.riskLevel === 'insufficient_evidence').length,
    };
  }, [dataset]);

  const navItems: {
    id: DashboardTab | 'new';
    label: string;
    icon: React.ComponentType<{ className?: string }>;
  }[] = [
    { id: 'overview', label: 'Overview', icon: LayoutDashboard },
    { id: 'new', label: 'New Analysis', icon: FilePlus2 },
    { id: 'history', label: 'Analysis History', icon: History },
    { id: 'settings', label: 'Settings', icon: Settings },
  ];

  const handleNavClick = (id: DashboardTab | 'new') => {
    setSidebarOpen(false);
    if (id === 'new') {
      onNewAnalysis();
    } else {
      onChangeTab(id);
    }
  };

  const tabTitle =
    activeTab === 'overview'
      ? 'Overview'
      : activeTab === 'history'
        ? 'Analysis History'
        : 'Settings';

  const handleSummaryCardClick = (level: RiskLevel) => {
    setRiskFilter((prev) => (prev === level ? 'all' : level));
    const tableEl = document.getElementById('dashboard-records');
    if (tableEl) {
      tableEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  };

  return (
    <div className="min-h-screen bg-[#080B14] text-[#F4F7FF] flex overflow-x-clip">
      {/* Desktop Left Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:shrink-0 border-r border-slate-400/12 bg-[#0D1322] sticky top-0 h-screen">
        <div className="px-6 py-5 border-b border-slate-400/12">
          <button
            type="button"
            onClick={onBackHome}
            className="flex items-center gap-2.5 whitespace-nowrap focus-visible:outline-2 focus-visible:outline-[#62D8FF] rounded-md"
          >
            <BrandMark className="w-6 h-6" />
            <span className="font-display text-lg font-semibold tracking-tight text-[#F4F7FF]">
              OfferShield
            </span>
          </button>
        </div>

        <nav aria-label="Workspace navigation" className="flex-1 px-3 py-5 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = item.id !== 'new' && activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleNavClick(item.id)}
                className={`w-full flex items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-medium transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-[#62D8FF] ${
                  item.id === 'new'
                    ? 'text-[#62D8FF] hover:bg-[#62D8FF]/10'
                    : isActive
                      ? 'bg-[#111D32] text-[#F4F7FF]'
                      : 'text-[#94A3B8] hover:text-[#F4F7FF] hover:bg-white/[0.03]'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-400/12 space-y-3">
          <p className="text-[11px] leading-relaxed text-[#94A3B8]">
            Demo workspace preview. No account or live database is connected.
          </p>
          <button
            type="button"
            onClick={onBackHome}
            className="inline-flex items-center gap-2 text-xs font-medium text-[#94A3B8] hover:text-[#F4F7FF] transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to home</span>
          </button>
        </div>
      </aside>

      {/* Mobile Slide-Over Sidebar */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex" role="dialog" aria-modal="true" aria-label="Workspace menu">
          <div
            className="fixed inset-0 bg-[#080B14]/80 backdrop-blur-sm"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="relative z-10 flex w-72 max-w-[82vw] flex-col bg-[#0D1322] border-r border-slate-400/15 h-full">
            <div className="flex items-center justify-between px-5 py-4 border-b border-slate-400/12">
              <div className="flex items-center gap-2.5">
                <BrandMark className="w-6 h-6" />
                <span className="font-display text-lg font-semibold text-[#F4F7FF]">OfferShield</span>
              </div>
              <button
                type="button"
                onClick={() => setSidebarOpen(false)}
                aria-label="Close sidebar"
                className="p-2 text-slate-400 hover:text-[#F4F7FF] rounded-lg"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <nav className="flex-1 px-3 py-5 space-y-1">
              {navItems.map((item) => {
                const Icon = item.icon;
                const isActive = item.id !== 'new' && activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => handleNavClick(item.id)}
                    className={`w-full flex items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-medium transition-colors ${
                      item.id === 'new'
                        ? 'text-[#62D8FF] hover:bg-[#62D8FF]/10'
                        : isActive
                          ? 'bg-[#111D32] text-[#F4F7FF]'
                          : 'text-[#94A3B8] hover:text-[#F4F7FF]'
                    }`}
                  >
                    <Icon className="w-4 h-4 shrink-0" />
                    <span>{item.label}</span>
                  </button>
                );
              })}
            </nav>
            <div className="p-4 border-t border-slate-400/12">
              <button
                type="button"
                onClick={() => {
                  setSidebarOpen(false);
                  onBackHome();
                }}
                className="inline-flex items-center gap-2 text-xs font-medium text-[#94A3B8] hover:text-[#F4F7FF]"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                <span>Back to home</span>
              </button>
            </div>
          </aside>
        </div>
      )}

      {/* Main Content Viewport */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Contextual Workspace Header */}
        <header className="sticky top-0 z-30 border-b border-slate-400/12 bg-[#080B14]/90 backdrop-blur-md">
          <div className="px-5 sm:px-8 py-4 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3 min-w-0">
              <button
                type="button"
                onClick={() => setSidebarOpen(true)}
                aria-label="Open workspace menu"
                className="lg:hidden inline-flex items-center justify-center rounded-lg border border-slate-400/20 p-2 text-[#F4F7FF]"
              >
                <Menu className="w-4 h-4" />
              </button>
              <div className="flex items-center gap-2 text-sm truncate">
                <span className="text-[#94A3B8] hidden sm:inline">Workspace</span>
                <span className="text-slate-600 hidden sm:inline" aria-hidden="true">/</span>
                <span className="font-medium text-[#F4F7FF] truncate">{tabTitle}</span>
              </div>
            </div>

            <button
              type="button"
              onClick={onNewAnalysis}
              className="inline-flex items-center gap-2 rounded-lg bg-[#62D8FF] px-4 py-2 text-xs sm:text-sm font-semibold text-[#080B14] hover:bg-[#82E1FF] transition-colors whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#62D8FF]"
            >
              <FilePlus2 className="w-4 h-4" />
              <span>New Analysis</span>
            </button>
          </div>
        </header>

        <main className="flex-1 px-4 sm:px-6 lg:px-8 py-8 max-w-[1200px] w-full mx-auto space-y-8 min-w-0">
          {/* Transparent Demonstration Mode Strip */}
          <div className="rounded-xl border border-slate-400/16 bg-[#0D1322] px-5 py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-start sm:items-center gap-2.5 text-xs text-[#94A3B8]">
              <Info className="w-4 h-4 text-[#62D8FF] shrink-0 mt-0.5 sm:mt-0" aria-hidden="true" />
              <span>
                <strong className="font-medium text-slate-200">Demonstration preview:</strong>{' '}
                Sample records below are synthetic and not tied to real users or completed backend scans.
              </span>
            </div>
            {activeTab !== 'settings' && (
              <div
                className="inline-flex items-center gap-1 p-0.5 rounded-lg bg-[#080B14] border border-slate-400/15 self-start sm:self-auto shrink-0"
                role="group"
                aria-label="Preview data mode"
              >
                <button
                  type="button"
                  onClick={() => setShowSampleData(true)}
                  className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap ${
                    showSampleData
                      ? 'bg-[#111D32] text-[#F4F7FF]'
                      : 'text-[#94A3B8] hover:text-[#F4F7FF]'
                  }`}
                >
                  Sample Data
                </button>
                <button
                  type="button"
                  onClick={() => setShowSampleData(false)}
                  className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap ${
                    !showSampleData
                      ? 'bg-[#111D32] text-[#F4F7FF]'
                      : 'text-[#94A3B8] hover:text-[#F4F7FF]'
                  }`}
                >
                  Empty State
                </button>
              </div>
            )}
          </div>

          {activeTab === 'overview' && (
            <>
              {/* Welcome Section */}
              <section className="flex flex-col md:flex-row md:items-end justify-between gap-6">
                <div>
                  <h1 className="text-2xl sm:text-3xl font-semibold text-[#F4F7FF] tracking-tight">
                    Verification Workspace
                  </h1>
                  <p className="mt-2 text-sm text-[#94A3B8] max-w-[60ch] leading-relaxed">
                    Submit suspicious offer letters, recruiter messages, or hiring links to evaluate risk signals before committing time, identity documents, or money.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => onChangeTab('history')}
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-[#62D8FF] hover:text-[#F4F7FF] transition-colors self-start md:self-auto whitespace-nowrap"
                >
                  <span>View full history</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </section>

              {/* Category Summary Cards — Interactive Risk Filters */}
              <section
                aria-label="Analysis categories summary"
                className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4"
              >
                <button
                  type="button"
                  aria-pressed={riskFilter === 'high'}
                  onClick={() => handleSummaryCardClick('high')}
                  className={`text-left rounded-xl border p-5 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#62D8FF] ${
                    riskFilter === 'high'
                      ? 'bg-[#15233C] border-red-400/50'
                      : 'bg-[#111D32] border-slate-400/14 hover:border-slate-300/30'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 text-xs text-[#94A3B8]">
                    <span>High Risk</span>
                    <ShieldAlert className="w-4 h-4 text-red-400 shrink-0" aria-hidden="true" />
                  </div>
                  <p className="mt-3 font-mono text-3xl font-semibold text-red-400 font-tabular">
                    {counts.high}
                  </p>
                  <p className="mt-1 text-xs text-[#94A3B8]">
                    {showSampleData ? 'Synthetic sample · Filter' : 'No analyses yet'}
                  </p>
                </button>

                <button
                  type="button"
                  aria-pressed={riskFilter === 'medium'}
                  onClick={() => handleSummaryCardClick('medium')}
                  className={`text-left rounded-xl border p-5 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#62D8FF] ${
                    riskFilter === 'medium'
                      ? 'bg-[#15233C] border-amber-300/50'
                      : 'bg-[#111D32] border-slate-400/14 hover:border-slate-300/30'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 text-xs text-[#94A3B8]">
                    <span>Medium Risk</span>
                    <AlertTriangle className="w-4 h-4 text-amber-300 shrink-0" aria-hidden="true" />
                  </div>
                  <p className="mt-3 font-mono text-3xl font-semibold text-amber-300 font-tabular">
                    {counts.medium}
                  </p>
                  <p className="mt-1 text-xs text-[#94A3B8]">
                    {showSampleData ? 'Synthetic sample · Filter' : 'No analyses yet'}
                  </p>
                </button>

                <button
                  type="button"
                  aria-pressed={riskFilter === 'low'}
                  onClick={() => handleSummaryCardClick('low')}
                  className={`text-left rounded-xl border p-5 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#62D8FF] ${
                    riskFilter === 'low'
                      ? 'bg-[#15233C] border-emerald-400/50'
                      : 'bg-[#111D32] border-slate-400/14 hover:border-slate-300/30'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 text-xs text-[#94A3B8]">
                    <span>Low Risk</span>
                    <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" aria-hidden="true" />
                  </div>
                  <p className="mt-3 font-mono text-3xl font-semibold text-emerald-400 font-tabular">
                    {counts.low}
                  </p>
                  <p className="mt-1 text-xs text-[#94A3B8]">
                    {showSampleData ? 'Synthetic sample · Filter' : 'No analyses yet'}
                  </p>
                </button>

                <button
                  type="button"
                  aria-pressed={riskFilter === 'insufficient_evidence'}
                  onClick={() => handleSummaryCardClick('insufficient_evidence')}
                  className={`text-left rounded-xl border p-5 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#62D8FF] ${
                    riskFilter === 'insufficient_evidence'
                      ? 'bg-[#15233C] border-slate-300/50'
                      : 'bg-[#111D32] border-slate-400/14 hover:border-slate-300/30'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 text-xs text-[#94A3B8]">
                    <span>Insufficient Evidence</span>
                    <ShieldQuestion className="w-4 h-4 text-slate-300 shrink-0" aria-hidden="true" />
                  </div>
                  <p className="mt-3 font-mono text-3xl font-semibold text-slate-200 font-tabular">
                    {counts.insufficient}
                  </p>
                  <p className="mt-1 text-xs text-[#94A3B8]">
                    {showSampleData ? 'Synthetic sample · Filter' : 'No analyses yet'}
                  </p>
                </button>
              </section>
            </>
          )}

          {(activeTab === 'overview' || activeTab === 'history') && (
            <section
              id="dashboard-records"
              className="rounded-xl bg-[#0D1322] border border-slate-400/14 overflow-hidden min-w-0"
            >
              {/* Two-row responsive toolbar prevents horizontal overflow across desktop widths */}
              <div className="p-5 border-b border-slate-400/12 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1 min-w-0">
                    <h2 className="text-base font-semibold text-[#F4F7FF]">
                      {activeTab === 'overview' ? 'Recent Analyses' : 'Analysis History'}
                    </h2>
                    {showSampleData && (
                      <span className="text-xs text-[#94A3B8]">
                        · Synthetic sample records ({filteredReports.length} of {dataset.length})
                      </span>
                    )}
                  </div>

                  <div className="relative w-full sm:w-64 shrink-0">
                    <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" aria-hidden="true" />
                    <input
                      type="search"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder="Search role, company, or type"
                      aria-label="Search analyses"
                      className="w-full rounded-lg bg-[#080B14] border border-slate-400/20 pl-9 pr-3 py-2 text-xs text-[#F4F7FF] placeholder:text-slate-500 focus:border-[#62D8FF] focus:outline-none focus-visible:ring-1 focus-visible:ring-[#62D8FF]"
                    />
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div
                    className="inline-flex flex-wrap items-center gap-1 p-1 rounded-lg bg-[#080B14] border border-slate-400/15"
                    role="group"
                    aria-label="Filter by risk category"
                  >
                    {FILTER_OPTIONS.map((opt) => {
                      const active = riskFilter === opt.id;
                      return (
                        <button
                          key={opt.id}
                          type="button"
                          aria-pressed={active}
                          onClick={() => setRiskFilter(opt.id)}
                          className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-[#62D8FF] ${
                            active
                              ? 'bg-[#111D32] text-[#F4F7FF]'
                              : 'text-[#94A3B8] hover:text-[#F4F7FF]'
                          }`}
                        >
                          {opt.label}
                        </button>
                      );
                    })}
                  </div>

                  {(riskFilter !== 'all' || searchQuery.trim().length > 0) && (
                    <button
                      type="button"
                      onClick={() => {
                        setRiskFilter('all');
                        setSearchQuery('');
                      }}
                      className="text-xs font-medium text-[#62D8FF] hover:text-[#F4F7FF] transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-[#62D8FF] rounded px-1"
                    >
                      Clear filters
                    </button>
                  )}
                </div>
              </div>

              {/* Empty state when user has no previous analyses */}
              {!showSampleData ? (
                <div className="px-6 py-16 text-center flex flex-col items-center">
                  <div className="w-12 h-12 rounded-xl bg-[#111D32] border border-slate-400/15 flex items-center justify-center mb-5">
                    <FolderOpen className="w-6 h-6 text-[#62D8FF]" aria-hidden="true" />
                  </div>
                  <h3 className="text-lg font-semibold text-[#F4F7FF]">
                    No analyses yet
                  </h3>
                  <p className="mt-2 max-w-md text-sm text-[#94A3B8] leading-relaxed">
                    When you submit an offer letter, recruiter email, or hiring link, your completed assessments and verification evidence will appear here.
                  </p>
                  <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
                    <button
                      type="button"
                      onClick={onNewAnalysis}
                      className="inline-flex items-center gap-2 rounded-lg bg-[#62D8FF] px-5 py-2.5 text-sm font-semibold text-[#080B14] hover:bg-[#82E1FF] transition-colors"
                    >
                      <FilePlus2 className="w-4 h-4" />
                      <span>Submit First Offer</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => setShowSampleData(true)}
                      className="inline-flex items-center gap-2 rounded-lg border border-slate-400/20 px-4 py-2.5 text-sm font-medium text-[#F4F7FF] hover:border-[#62D8FF]/50 transition-colors"
                    >
                      <span>Load Demo Examples</span>
                    </button>
                  </div>
                </div>
              ) : filteredReports.length === 0 ? (
                <div className="px-6 py-12 text-center">
                  <p className="text-sm text-[#94A3B8]">
                    No demonstration records match your current filter.
                  </p>
                  <button
                    type="button"
                    onClick={() => {
                      setSearchQuery('');
                      setRiskFilter('all');
                    }}
                    className="mt-3 text-xs font-medium text-[#62D8FF] hover:text-[#F4F7FF]"
                  >
                    Clear filters
                  </button>
                </div>
              ) : (
                <>
                  {/* Desktop Table — fits comfortably inside desktop viewport with zero horizontal scroll */}
                  <div className="hidden lg:block">
                    <table className="w-full table-fixed text-left border-collapse">
                      <thead>
                        <tr className="border-b border-slate-400/12 text-xs font-medium text-[#94A3B8]">
                          <th className="py-3.5 pl-5 pr-3 w-[32%]">Opportunity</th>
                          <th className="py-3.5 px-3 w-[17%]">Type</th>
                          <th className="py-3.5 px-3 w-[25%]">Risk Assessment</th>
                          <th className="py-3.5 px-3 w-[15%]">Date &amp; Status</th>
                          <th className="py-3.5 pl-3 pr-5 w-[11%] text-right">Action</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-400/10 text-sm">
                        {filteredReports.map((report) => (
                          <tr
                            key={report.id}
                            className="hover:bg-[#111D32]/55 transition-colors cursor-pointer"
                            onClick={() => onOpenReport(report)}
                          >
                            <td className="py-4 pl-5 pr-3 align-top">
                              <div className="font-medium text-[#F4F7FF] leading-snug break-words">
                                {report.opportunityTitle}
                              </div>
                              <div className="mt-1 text-xs text-[#94A3B8] truncate">
                                {report.companyName}
                              </div>
                            </td>
                            <td className="py-4 px-3 align-top text-xs text-[#94A3B8] leading-snug">
                              {report.analysisType}
                            </td>
                            <td className="py-4 px-3 align-top">
                              <RiskLabel level={report.riskLevel} className="text-xs whitespace-normal" />
                            </td>
                            <td className="py-4 px-3 align-top">
                              <div className="font-mono text-xs text-slate-300 font-tabular whitespace-nowrap">
                                {report.submittedDate}
                              </div>
                              <div className="mt-1 text-[11px] text-[#94A3B8]">
                                Sample Report
                              </div>
                            </td>
                            <td className="py-4 pl-3 pr-5 align-top text-right">
                              <button
                                type="button"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  onOpenReport(report);
                                }}
                                aria-label={`View sample report for ${report.opportunityTitle}`}
                                className="inline-flex items-center gap-1 text-xs font-medium text-[#62D8FF] hover:text-[#F4F7FF] whitespace-nowrap rounded focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#62D8FF]"
                              >
                                <span>View</span>
                                <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {/* Tablet & Mobile Responsive Card List */}
                  <ul className="lg:hidden divide-y divide-slate-400/12">
                    {filteredReports.map((report) => (
                      <li key={report.id}>
                        <button
                          type="button"
                          onClick={() => onOpenReport(report)}
                          className="w-full text-left p-5 hover:bg-[#111D32]/55 transition-colors space-y-2.5 focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-[#62D8FF]"
                        >
                          <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-2">
                            <div className="min-w-0">
                              <p className="text-sm font-medium text-[#F4F7FF] break-words">
                                {report.opportunityTitle}
                              </p>
                              <p className="mt-0.5 text-xs text-[#94A3B8] break-words">
                                {report.companyName}
                              </p>
                            </div>
                            <RiskLabel level={report.riskLevel} className="text-xs shrink-0" />
                          </div>
                          <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-xs text-[#94A3B8]">
                            <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                              <span>{report.analysisType}</span>
                              <span aria-hidden="true">·</span>
                              <span className="font-mono font-tabular">{report.submittedDate}</span>
                              <span aria-hidden="true">·</span>
                              <span>Sample Report</span>
                            </div>
                            <span className="inline-flex items-center gap-1 font-medium text-[#62D8FF]">
                              <span>View report</span>
                              <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
                            </span>
                          </div>
                        </button>
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </section>
          )}

          {activeTab === 'settings' && (
            <section className="space-y-6">
              <div>
                <h1 className="text-2xl font-semibold text-[#F4F7FF] tracking-tight">
                  Workspace Settings
                </h1>
                <p className="mt-1.5 text-sm text-[#94A3B8]">
                  Review integration status and frontend privacy defaults.
                </p>
              </div>

              <div className="rounded-xl bg-[#0D1322] border border-slate-400/14 divide-y divide-slate-400/12">
                <div className="p-6 flex flex-col sm:flex-row sm:items-start justify-between gap-4">
                  <div className="space-y-1.5 max-w-xl">
                    <div className="flex items-center gap-2 text-sm font-semibold text-[#F4F7FF]">
                      <Server className="w-4 h-4 text-[#62D8FF]" />
                      <span>Backend Integration Status</span>
                    </div>
                    <p className="text-sm text-[#94A3B8] leading-relaxed">
                      {integrationStatus.message}
                    </p>
                  </div>
                  <span className={`text-xs font-mono whitespace-nowrap shrink-0 ${
                    integrationStatus.configuredApiBaseUrl ? 'text-emerald-300' : 'text-amber-300'
                  }`}>
                    {integrationStatus.statusLabel}
                  </span>
                </div>

                <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-6 text-sm">
                  <div>
                    <p className="text-xs text-[#94A3B8] mb-1">Approved Backend Stack</p>
                    <p className="text-[#F4F7FF]">Python · FastAPI · PostgreSQL · PyMuPDF / OCR</p>
                  </div>
                  <div>
                    <p className="text-xs text-[#94A3B8] mb-1">AI Integration Policy</p>
                    <p className="text-[#F4F7FF]">Server-side Google Gemini API only (never browser-side)</p>
                  </div>
                  <div>
                    <p className="text-xs text-[#94A3B8] mb-1">Frontend Environment Variable</p>
                    <p className="font-mono text-xs text-slate-300">
                      VITE_API_BASE_URL · {integrationStatus.configuredApiBaseUrl ?? 'Unset'}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-[#94A3B8] mb-1">Local Browser Privacy</p>
                    <p className="text-[#F4F7FF]">Uploads are sent only when an analysis is submitted and are not retained by the API</p>
                  </div>
                </div>

                <div className="p-6 flex items-center gap-3 text-xs text-[#94A3B8]">
                  <Clock className="w-4 h-4 shrink-0" />
                  <span>
                    Authentication and saved analysis history are not implemented. Dashboard reports are synthetic demonstrations.
                  </span>
                </div>
              </div>
            </section>
          )}
        </main>
      </div>
    </div>
  );
};
