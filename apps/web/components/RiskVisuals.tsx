import React from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  HelpCircle,
  ShieldAlert,
  ShieldCheck,
  ShieldQuestion,
  XCircle,
} from 'lucide-react';
import { EvidenceStatus, RiskLevel, SignalSeverity } from '../types/offershield';

export const RISK_META: Record<
  RiskLevel,
  {
    label: string;
    shortLabel: string;
    textClass: string;
    strokeColor: string;
    trackClass: string;
    surfaceTint: string;
    description: string;
  }
> = {
  high: {
    label: 'High Risk',
    shortLabel: 'High',
    textClass: 'text-red-400',
    strokeColor: '#F87171',
    trackClass: 'bg-red-500/15',
    surfaceTint: 'border-red-400/25 bg-red-500/[0.06]',
    description: 'Multiple warning indicators detected in sample evidence.',
  },
  medium: {
    label: 'Medium Risk',
    shortLabel: 'Medium',
    textClass: 'text-amber-300',
    strokeColor: '#FCD34D',
    trackClass: 'bg-amber-400/15',
    surfaceTint: 'border-amber-300/25 bg-amber-400/[0.05]',
    description: 'Mixed signals or missing disclosures warrant follow-up checks.',
  },
  low: {
    label: 'Low Risk',
    shortLabel: 'Low',
    textClass: 'text-emerald-400',
    strokeColor: '#34D399',
    trackClass: 'bg-emerald-400/15',
    surfaceTint: 'border-emerald-400/25 bg-emerald-400/[0.05]',
    description: 'Few warning cues found; independent verification still advised.',
  },
  insufficient_evidence: {
    label: 'Insufficient Evidence',
    shortLabel: 'Insufficient Evidence',
    textClass: 'text-slate-300',
    strokeColor: '#94A3B8',
    trackClass: 'bg-slate-400/15',
    surfaceTint: 'border-slate-400/25 bg-slate-400/[0.05]',
    description: 'Too little verifiable data to produce a reliable risk score.',
  },
};

export const RiskLabel: React.FC<{ level: RiskLevel; className?: string }> = ({
  level,
  className = '',
}) => {
  const meta = RISK_META[level];
  const Icon =
    level === 'high'
      ? ShieldAlert
      : level === 'medium'
        ? AlertTriangle
        : level === 'low'
          ? ShieldCheck
          : ShieldQuestion;

  return (
    <span className={`inline-flex items-center gap-1.5 font-medium whitespace-nowrap ${meta.textClass} ${className}`}>
      <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
      <span>{meta.label}</span>
    </span>
  );
};

export const EvidenceStatusLabel: React.FC<{ status: EvidenceStatus; className?: string }> = ({
  status,
  className = '',
}) => {
  if (status === 'verified') {
    return (
      <span className={`inline-flex items-center gap-1.5 text-sm font-medium text-emerald-400 whitespace-nowrap ${className}`}>
        <CheckCircle2 className="w-4 h-4 shrink-0" aria-hidden="true" />
        <span>Verified</span>
      </span>
    );
  }
  if (status === 'suspicious') {
    return (
      <span className={`inline-flex items-center gap-1.5 text-sm font-medium text-red-400 whitespace-nowrap ${className}`}>
        <XCircle className="w-4 h-4 shrink-0" aria-hidden="true" />
        <span>Suspicious</span>
      </span>
    );
  }
  return (
    <span className={`inline-flex items-center gap-1.5 text-sm font-medium text-slate-400 whitespace-nowrap ${className}`}>
      <HelpCircle className="w-4 h-4 shrink-0" aria-hidden="true" />
      <span>Unavailable</span>
    </span>
  );
};

export const SeverityText: React.FC<{ severity: SignalSeverity }> = ({ severity }) => {
  if (severity === 'high') {
    return <span className="text-xs font-medium text-red-400 whitespace-nowrap">High signal</span>;
  }
  if (severity === 'medium') {
    return <span className="text-xs font-medium text-amber-300 whitespace-nowrap">Medium signal</span>;
  }
  if (severity === 'low') {
    return <span className="text-xs font-medium text-slate-400 whitespace-nowrap">Low signal</span>;
  }
  if (severity === 'critical') {
    return <span className="text-xs font-medium text-red-400 whitespace-nowrap">Critical signal</span>;
  }
  if (severity === 'moderate') {
    return <span className="text-xs font-medium text-amber-300 whitespace-nowrap">Moderate signal</span>;
  }
  return <span className="text-xs font-medium text-slate-400 whitespace-nowrap">Informational</span>;
};

interface RiskScoreGaugeProps {
  level: RiskLevel;
  score: number | null;
  size?: 'sm' | 'lg';
  isDemo?: boolean;
}

export const RiskScoreGauge: React.FC<RiskScoreGaugeProps> = ({
  level,
  score,
  size = 'lg',
  isDemo = true,
}) => {
  const meta = RISK_META[level];
  const dimension = size === 'lg' ? 176 : 124;
  const strokeWidth = size === 'lg' ? 8 : 6;
  const radius = (dimension - strokeWidth * 2) / 2;
  const circumference = 2 * Math.PI * radius;
  const arcFraction = 0.75; // 270 deg precision gauge
  const arcLength = circumference * arcFraction;
  const normalized = score === null ? 0 : Math.max(0, Math.min(100, score)) / 100;
  const dashOffset = arcLength * (1 - normalized);

  return (
    <div className="relative inline-flex items-center justify-center shrink-0" style={{ width: dimension, height: dimension }}>
      <svg
        width={dimension}
        height={dimension}
        viewBox={`0 0 ${dimension} ${dimension}`}
        className="rotate-[135deg]"
        aria-label={
          score === null
            ? 'Unscored due to insufficient evidence'
            : `${isDemo ? 'Illustrative demo' : 'Backend'} risk score ${score} out of 100, ${meta.label}`
        }
      >
        <circle
          cx={dimension / 2}
          cy={dimension / 2}
          r={radius}
          fill="none"
          stroke="rgba(148, 163, 184, 0.16)"
          strokeWidth={strokeWidth}
          strokeDasharray={`${arcLength} ${circumference}`}
          strokeLinecap="round"
        />
        {score !== null && (
          <circle
            cx={dimension / 2}
            cy={dimension / 2}
            r={radius}
            fill="none"
            stroke={meta.strokeColor}
            strokeWidth={strokeWidth}
            strokeDasharray={`${arcLength} ${circumference}`}
            strokeDashoffset={dashOffset}
            strokeLinecap="round"
            style={{ transition: 'stroke-dashoffset 450ms cubic-bezier(0.16, 1, 0.3, 1)' }}
          />
        )}
      </svg>

      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        {score === null ? (
          <>
            <span className={`font-mono font-semibold text-slate-300 ${size === 'lg' ? 'text-2xl' : 'text-lg'}`}>
              N/A
            </span>
            <span className="mt-1 text-[11px] text-slate-400">Unscored</span>
          </>
        ) : (
          <>
            <span
              className={`font-mono font-semibold font-tabular leading-none ${meta.textClass} ${
                size === 'lg' ? 'text-4xl' : 'text-2xl'
              }`}
            >
              {score}
            </span>
            <span className="mt-1.5 text-[11px] text-slate-400">{isDemo ? "of 100 \u00b7 demo" : "of 100"}</span>
          </>
        )}
      </div>
    </div>
  );
};
