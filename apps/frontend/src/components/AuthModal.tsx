import React, { useEffect, useState } from 'react';
import { Lock, X, ArrowRight } from 'lucide-react';
import { BrandMark } from './BrandMark';

interface AuthModalProps {
  open: boolean;
  initialMode: 'signin' | 'signup';
  onClose: () => void;
  onEnterDemoWorkspace: () => void;
}

export const AuthModal: React.FC<AuthModalProps> = ({
  open,
  initialMode,
  onClose,
  onEnterDemoWorkspace,
}) => {
  const [mode, setMode] = useState<'signin' | 'signup'>(initialMode);
  const [email, setEmail] = useState('');
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    setMode(initialMode);
    setNotice(null);
  }, [initialMode, open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setNotice(
      'Authentication is not active in this frontend-only preview. Sign-in connects to the OfferShield FastAPI backend when deployed.'
    );
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[#080B14]/80 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="auth-modal-title"
    >
      <div className="relative w-full max-w-md rounded-xl bg-[#0D1322] border border-slate-400/20 p-6 sm:p-8 shadow-2xl">
        <button
          type="button"
          onClick={onClose}
          aria-label="Close sign-in dialog"
          className="absolute right-4 top-4 p-2 text-slate-400 hover:text-[#F4F7FF] rounded-lg transition-colors focus-visible:outline-2 focus-visible:outline-[#62D8FF]"
        >
          <X className="w-4 h-4" />
        </button>

        <div className="flex items-center gap-2.5 mb-6">
          <BrandMark className="w-6 h-6" />
          <span className="font-display font-semibold text-[#F4F7FF]">OfferShield</span>
        </div>

        <h2 id="auth-modal-title" className="text-xl font-semibold text-[#F4F7FF]">
          {mode === 'signin' ? 'Sign in to OfferShield' : 'Create an account'}
        </h2>
        <p className="mt-2 text-sm text-[#94A3B8] leading-relaxed">
          Account authentication is deferred to your existing Python / FastAPI backend. You can explore the full interactive workspace using demonstration data now.
        </p>

        <div className="mt-5 flex items-center gap-1 p-1 rounded-lg bg-[#080B14] border border-slate-400/15">
          <button
            type="button"
            onClick={() => {
              setMode('signin');
              setNotice(null);
            }}
            className={`flex-1 py-2 text-xs font-medium rounded-md transition-colors whitespace-nowrap ${
              mode === 'signin'
                ? 'bg-[#111D32] text-[#F4F7FF]'
                : 'text-[#94A3B8] hover:text-[#F4F7FF]'
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('signup');
              setNotice(null);
            }}
            className={`flex-1 py-2 text-xs font-medium rounded-md transition-colors whitespace-nowrap ${
              mode === 'signup'
                ? 'bg-[#111D32] text-[#F4F7FF]'
                : 'text-[#94A3B8] hover:text-[#F4F7FF]'
            }`}
          >
            Get Started
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label htmlFor="auth-email" className="block text-xs font-medium text-slate-300 mb-1.5">
              Work or Student Email
            </label>
            <input
              id="auth-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@university.edu"
              className="w-full rounded-lg bg-[#080B14] border border-slate-400/20 px-3.5 py-2.5 text-sm text-[#F4F7FF] placeholder:text-slate-500 focus:border-[#62D8FF] focus:outline-none transition-colors"
            />
          </div>

          <button
            type="submit"
            className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-[#111D32] border border-slate-400/20 px-4 py-2.5 text-sm font-medium text-[#F4F7FF] hover:border-[#62D8FF]/50 transition-colors"
          >
            <Lock className="w-4 h-4 text-[#94A3B8]" />
            <span>{mode === 'signin' ? 'Check Sign-In Availability' : 'Check Registration Availability'}</span>
          </button>
        </form>

        {notice && (
          <div className="mt-4 rounded-lg border border-amber-300/25 bg-amber-400/[0.06] px-3.5 py-3 text-xs leading-relaxed text-amber-200">
            {notice}
          </div>
        )}

        <div className="mt-6 pt-5 border-t border-slate-400/15 flex items-center justify-between gap-4">
          <span className="text-xs text-[#94A3B8]">No account needed to inspect UI</span>
          <button
            type="button"
            onClick={() => {
              onClose();
              onEnterDemoWorkspace();
            }}
            className="inline-flex items-center gap-1.5 text-sm font-medium text-[#62D8FF] hover:text-[#F4F7FF] transition-colors whitespace-nowrap shrink-0"
          >
            <span>Open Demo Workspace</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
