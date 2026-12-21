'use client';
import { useState } from 'react';
import { AuthModal } from './AuthModal';
import { DashboardScreen } from './DashboardScreen';
import { LandingScreen } from './LandingScreen';
import { ResultsScreen } from './ResultsScreen';
import { SubmissionScreen } from './SubmissionScreen';
import { SAMPLE_REPORTS } from '../data/sampleAnalyses';
import { submitAnalysis } from '../services/analysisService';
import {
  AnalysisReport,
  AnalysisSubmissionDraft,
  AppScreen,
  DashboardTab,
} from '../types/offershield';

export default function App() {
  const [screen, setScreen] = useState<AppScreen>('landing');
  const [dashboardTab, setDashboardTab] = useState<DashboardTab>('overview');
  const [activeReport, setActiveReport] = useState<AnalysisReport>(SAMPLE_REPORTS[0]);
  const [submissionDraft, setSubmissionDraft] = useState<AnalysisSubmissionDraft | null>(
    null
  );
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [authModalMode, setAuthModalMode] = useState<'signin' | 'signup'>('signin');

  const navigate = (nextScreen: AppScreen) => {
    setScreen(nextScreen);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleOpenDashboard = (tab: DashboardTab = 'overview') => {
    setDashboardTab(tab);
    navigate('dashboard');
  };

  const handleOpenReport = (
    report: AnalysisReport,
    draft: AnalysisSubmissionDraft | null = null
  ) => {
    setActiveReport(report);
    setSubmissionDraft(draft);
    navigate('results');
  };

  const handleSubmitDraft = async (draft: AnalysisSubmissionDraft) => {
    const liveReport = await submitAnalysis(draft);
    handleOpenReport(liveReport, draft);
  };

  const handleOpenAuth = (mode: 'signin' | 'signup') => {
    setAuthModalMode(mode);
    setAuthModalOpen(true);
  };

  return (
    <>
      {screen === 'landing' && (
        <LandingScreen
          onStartAnalysis={() => navigate('submit')}
          onOpenDashboard={() => handleOpenDashboard('overview')}
          onOpenReport={(report) => handleOpenReport(report, null)}
          onOpenAuth={handleOpenAuth}
        />
      )}

      {screen === 'dashboard' && (
        <DashboardScreen
          activeTab={dashboardTab}
          onChangeTab={setDashboardTab}
          onNewAnalysis={() => navigate('submit')}
          onOpenReport={(report) => handleOpenReport(report, null)}
          onBackHome={() => navigate('landing')}
        />
      )}

      {screen === 'submit' && (
        <SubmissionScreen
          onBackToDashboard={() => handleOpenDashboard('overview')}
          onBackHome={() => navigate('landing')}
          onSubmitDraft={handleSubmitDraft}
        />
      )}

      {screen === 'results' && (
        <ResultsScreen
          report={activeReport}
          submissionDraft={submissionDraft}
          onSelectReport={(report) => setActiveReport(report)}
          onBackToDashboard={() => handleOpenDashboard('overview')}
          onNewAnalysis={() => navigate('submit')}
          onBackHome={() => navigate('landing')}
        />
      )}

      <AuthModal
        open={authModalOpen}
        initialMode={authModalMode}
        onClose={() => setAuthModalOpen(false)}
        onEnterDemoWorkspace={() => handleOpenDashboard('overview')}
      />
    </>
  );
}


