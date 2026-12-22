import React, { useEffect, useRef, useState } from 'react';
import {
  AlertCircle,
  ArrowLeft,
  FileText,
  Image as ImageIcon,
  Info,
  Loader2,
  Lock,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import { BrandMark } from './BrandMark';
import {
  SAMPLE_MESSAGE_HIGH_RISK,
  SAMPLE_MESSAGE_INSUFFICIENT,
} from '../data/sampleAnalyses';
import { AnalysisSubmissionDraft, UploadedFileSummary } from '../types/offershield';
import { AnalysisApiError } from '../services/analysisService';

interface SubmissionScreenProps {
  onBackToDashboard: () => void;
  onBackHome: () => void;
  onSubmitDraft: (draft: AnalysisSubmissionDraft) => Promise<void>;
}

const ACCEPTED_MIME_TYPES = [
  'application/pdf',
  'image/png',
  'image/jpeg',
  'image/webp',
];
const ACCEPTED_EXTENSIONS = ['.pdf', '.png', '.jpg', '.jpeg', '.webp'];
const MAX_FILE_BYTES = 10 * 1024 * 1024; // 10 MB
const MIN_STANDALONE_MESSAGE_CHARS = 15;

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function getFileExtension(name: string): string {
  const idx = name.lastIndexOf('.');
  return idx >= 0 ? name.slice(idx).toLowerCase() : '';
}

function getFriendlyFormatLabel(file: UploadedFileSummary): string {
  const ext = getFileExtension(file.name);
  if (file.type === 'application/pdf' || ext === '.pdf') return 'PDF Document';
  if (file.type === 'image/png' || ext === '.png') return 'PNG Image';
  if (file.type === 'image/jpeg' || ext === '.jpg' || ext === '.jpeg') return 'JPG Image';
  if (file.type === 'image/webp' || ext === '.webp') return 'WEBP Image';
  return file.type || 'Document';
}

function isSupportedOfferFile(file: File): boolean {
  const ext = getFileExtension(file.name);
  const mimeAllowed = ACCEPTED_MIME_TYPES.includes(file.type.toLowerCase());
  const extAllowed = ACCEPTED_EXTENSIONS.includes(ext);
  // Allow when MIME matches explicitly, or when the browser omits MIME / uses octet-stream for a valid extension
  if (mimeAllowed) return true;
  if ((!file.type || file.type === 'application/octet-stream') && extAllowed) {
    return true;
  }
  return false;
}

function isValidOptionalUrl(raw: string): boolean {
  const trimmed = raw.trim();
  if (!trimmed) return true;
  try {
    const candidate = /^https?:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`;
    const parsed = new URL(candidate);
    return (
      (parsed.protocol === 'http:' || parsed.protocol === 'https:') &&
      Boolean(parsed.hostname && parsed.hostname.includes('.') && !parsed.hostname.endsWith('.'))
    );
  } catch {
    return false;
  }
}

export const SubmissionScreen: React.FC<SubmissionScreenProps> = ({
  onBackToDashboard,
  onBackHome,
  onSubmitDraft,
}) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const urlInputRef = useRef<HTMLInputElement>(null);
  const messageRef = useRef<HTMLTextAreaElement>(null);
  const activePreviewUrlRef = useRef<string | undefined>(undefined);

  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState<UploadedFileSummary | null>(null);
  const [selectedBrowserFile, setSelectedBrowserFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [fileNotice, setFileNotice] = useState<string | null>(null);

  const [recruitmentMessage, setRecruitmentMessage] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [recruiterName, setRecruiterName] = useState('');
  const [recruitmentUrl, setRecruitmentUrl] = useState('');
  const [jobTitle, setJobTitle] = useState('');
  const [loadedSampleLabel, setLoadedSampleLabel] = useState<string | null>(null);

  const [formError, setFormError] = useState<string | null>(null);
  const [urlError, setUrlError] = useState<string | null>(null);
  const [messageError, setMessageError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const revokeCurrentPreview = () => {
    if (activePreviewUrlRef.current) {
      URL.revokeObjectURL(activePreviewUrlRef.current);
      activePreviewUrlRef.current = undefined;
    }
  };

  useEffect(() => {
    return () => {
      revokeCurrentPreview();
    };
  }, []);

  const processFileList = (files: FileList | null) => {
    setFileError(null);
    setFileNotice(null);

    if (!files || files.length === 0) return;

    // A newly selected file replaces the previous selection, even if invalid.
    revokeCurrentPreview();
    setSelectedFile(null);
    setSelectedBrowserFile(null);

    if (files.length > 1) {
      setFileNotice('Multiple files selected. Only the first file has been attached for review.');
    }

    const file = files[0];
    if (!isSupportedOfferFile(file)) {
      setFileError(
        `Unsupported file type ("${file.name}"). Upload a PDF, PNG, JPG, or WEBP file.`
      );
      return;
    }

    if (file.size === 0) {
      setFileError(
        `The selected file ("${file.name}") is empty. Please choose a valid document or image.`
      );
      return;
    }

    if (file.size > MAX_FILE_BYTES) {
      setFileError(
        `File exceeds the 10 MB limit (${formatBytes(file.size)} selected). Please compress or choose a smaller file.`
      );
      return;
    }

    const ext = getFileExtension(file.name);
    const isImage =
      file.type.startsWith('image/') ||
      ['.png', '.jpg', '.jpeg', '.webp'].includes(ext);
    const resolvedType =
      file.type || (ext === '.pdf' ? 'application/pdf' : `image/${ext.slice(1)}`);

    const previewUrl = isImage ? URL.createObjectURL(file) : undefined;
    activePreviewUrlRef.current = previewUrl;

    setSelectedFile({
      name: file.name,
      size: file.size,
      type: resolvedType,
      previewUrl,
    });
    setSelectedBrowserFile(file);
    setLoadedSampleLabel(null);
    setFormError(null);
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    processFileList(e.target.files);
    e.target.value = '';
  };

  const handleDragEnter = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isDragging) setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    const related = e.relatedTarget as Node | null;
    if (related && e.currentTarget.contains(related)) return;
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    processFileList(e.dataTransfer.files);
  };

  const handleRemoveFile = () => {
    revokeCurrentPreview();
    setSelectedFile(null);
    setSelectedBrowserFile(null);
    setLoadedSampleLabel(null);
    setFileError(null);
    setFileNotice(null);
  };

  const loadHighRiskSample = () => {
    setRecruitmentMessage(SAMPLE_MESSAGE_HIGH_RISK);
    setCompanyName('Northbridge Analytics [Demo Entity]');
    setRecruiterName('R. Mehta [Demo Contact]');
    setRecruitmentUrl('https://careers-northbridge-fasttrack.example');
    setJobTitle('Remote Data Analyst Intern (Paid) [Demo]');
    setLoadedSampleLabel(
      'Synthetic High-Risk demonstration data loaded (fictional entity, not a real company).'
    );
    setFormError(null);
    setUrlError(null);
    setMessageError(null);
  };

  const loadMinimalSample = () => {
    setRecruitmentMessage(SAMPLE_MESSAGE_INSUFFICIENT);
    setCompanyName('');
    setRecruiterName('HR Team [Demo Label]');
    setRecruitmentUrl('');
    setJobTitle('Part-Time Operations Assistant [Demo]');
    setLoadedSampleLabel(
      'Synthetic Minimal / Insufficient Evidence demonstration data loaded (fictional snippet).'
    );
    setFormError(null);
    setUrlError(null);
    setMessageError(null);
  };

  const handleClearForm = () => {
    handleRemoveFile();
    setRecruitmentMessage('');
    setCompanyName('');
    setRecruiterName('');
    setRecruitmentUrl('');
    setJobTitle('');
    setLoadedSampleLabel(null);
    setFormError(null);
    setUrlError(null);
    setMessageError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isSubmitting) return;
    setFormError(null);
    setUrlError(null);
    setMessageError(null);

    if (fileError) {
      setFormError('Please correct the uploaded file before submitting.');
      return;
    }

    const trimmedMsg = recruitmentMessage.trim();
    const trimmedUrl = recruitmentUrl.trim();
    const hasFile = Boolean(selectedBrowserFile);
    const hasMessage = trimmedMsg.length > 0;
    const hasUrl = trimmedUrl.length > 0;

    if (!hasFile && !hasMessage) {
      setFormError(
        'Provide a recruitment message or upload an offer document. A company name or link alone is not enough to analyze.'
      );
      return;
    }

    if (hasUrl && !isValidOptionalUrl(trimmedUrl)) {
      const msg =
        'Enter a valid website or recruitment link (for example, https://company.com/careers).';
      setUrlError(msg);
      setFormError('Fix the highlighted website or recruitment link before continuing.');
      urlInputRef.current?.focus();
      return;
    }

    if (!hasFile && trimmedMsg.length < MIN_STANDALONE_MESSAGE_CHARS) {
      const msg = `Enter at least ${MIN_STANDALONE_MESSAGE_CHARS} characters of recruitment message text, or attach an offer document.`;
      setMessageError(msg);
      setFormError('Add more context so the backend can analyze the submission.');
      messageRef.current?.focus();
      return;
    }

    setIsSubmitting(true);
    try {
      await onSubmitDraft({
        file: selectedFile,
        uploadedFile: selectedBrowserFile,
        recruitmentMessage: recruitmentMessage,
        companyName: companyName.trim(),
        recruiterName: recruiterName.trim(),
        recruitmentUrl: trimmedUrl,
        jobTitle: jobTitle.trim(),
        submittedAt: new Date().toISOString().slice(0, 10),
        sampleInputLabel: loadedSampleLabel,
      });
    } catch (error) {
      setFormError(
        error instanceof AnalysisApiError
          ? error.message
          : 'The analysis could not be completed. Please try again.'
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  const characterCount = recruitmentMessage.length;

  return (
    <div className="min-h-screen bg-[#080B14] text-[#F4F7FF] flex flex-col overflow-x-clip">
      {/* Top Bar */}
      <header className="sticky top-0 z-30 border-b border-slate-400/12 bg-[#080B14]/90 backdrop-blur-md">
        <div className="mx-auto max-w-[1040px] px-4 sm:px-6 py-4 flex items-center justify-between gap-4">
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

          <button
            type="button"
            onClick={onBackToDashboard}
            className="inline-flex items-center gap-2 text-xs sm:text-sm font-medium text-[#94A3B8] hover:text-[#F4F7FF] transition-colors whitespace-nowrap shrink-0 rounded-md px-1 py-1 focus-visible:outline-2 focus-visible:outline-[#62D8FF]"
          >
            <ArrowLeft className="w-4 h-4" aria-hidden="true" />
            <span>Back to Dashboard</span>
          </button>
        </div>
      </header>

      <main className="flex-1 mx-auto w-full max-w-[920px] min-w-0 px-4 sm:px-6 py-10 sm:py-14">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-6 mb-8">
          <div className="min-w-0">
            <p className="text-xs font-medium text-[#62D8FF]">New Analysis</p>
            <h1 className="mt-2 text-2xl sm:text-3xl font-semibold text-[#F4F7FF] tracking-tight">
              Submit an employment opportunity
            </h1>
            <p className="mt-2 text-sm text-[#94A3B8] max-w-[60ch] leading-relaxed">
              Add an offer letter, recruiter correspondence, and any available context. More verifiable evidence yields a clearer assessment.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs shrink-0">
            <button
              type="button"
              onClick={loadHighRiskSample}
              className="rounded-lg border border-slate-400/20 bg-[#0D1322] px-3 py-2 font-medium text-slate-200 hover:border-[#62D8FF]/55 hover:text-[#62D8FF] transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-[#62D8FF]"
            >
              Load High-Risk Sample
            </button>
            <button
              type="button"
              onClick={loadMinimalSample}
              className="rounded-lg border border-slate-400/20 bg-[#0D1322] px-3 py-2 font-medium text-slate-200 hover:border-[#62D8FF]/55 hover:text-[#62D8FF] transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-[#62D8FF]"
            >
              Load Minimal Sample
            </button>
          </div>
        </div>

        {/* Live submission and data-transmission notice */}
        <div className="mb-6 rounded-xl border border-amber-300/25 bg-amber-400/[0.06] px-5 py-4 flex items-start gap-3 text-xs leading-relaxed text-amber-100/95">
          <Info className="w-4 h-4 text-amber-300 shrink-0 mt-0.5" aria-hidden="true" />
          <p>
            <strong className="font-semibold text-amber-200">Analysis and privacy notice:</strong>{' '}
            Submissions are sent to the OfferShield FastAPI backend for analysis. When backend Gemini analysis is configured, your recruitment text and extracted document text may also be sent to Google Gemini. OfferShield does not independently verify companies, recruiters, or domains.
          </p>
        </div>

        {/* Active Synthetic Sample Indicator */}
        {loadedSampleLabel && (
          <div className="mb-6 rounded-xl border border-[#62D8FF]/25 bg-[#62D8FF]/[0.05] px-5 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs text-slate-200">
            <span>{loadedSampleLabel}</span>
            <button
              type="button"
              onClick={handleClearForm}
              className="text-[#62D8FF] hover:text-[#F4F7FF] font-medium whitespace-nowrap self-start sm:self-auto focus-visible:outline-2 focus-visible:outline-[#62D8FF] rounded"
            >
              Clear sample
            </button>
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate className="space-y-8">
          {/* A. Offer Letter Upload */}
          <section className="rounded-xl bg-[#0D1322] border border-slate-400/14 p-5 sm:p-8 min-w-0">
            <div className="flex flex-col sm:flex-row sm:items-baseline justify-between gap-2 mb-5">
              <div className="min-w-0">
                <h2 className="text-base font-semibold text-[#F4F7FF]">
                  A. Offer letter upload
                </h2>
                <p className="mt-1 text-xs text-[#94A3B8]">
                  Accepted formats: PDF, PNG, JPG, and WEBP · Maximum file size: 10 MB. Optional if providing a message or link.
                </p>
              </div>
            </div>

            {!selectedFile ? (
              <div
                onDragEnter={handleDragEnter}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    fileInputRef.current?.click();
                  }
                }}
                role="button"
                tabIndex={0}
                aria-label="Upload offer letter PDF, PNG, JPG, or WEBP file up to 10 megabytes"
                className={`rounded-xl border border-dashed px-5 py-10 text-center cursor-pointer transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#62D8FF] ${
                  isDragging
                    ? 'border-[#62D8FF] bg-[#62D8FF]/[0.08]'
                    : 'border-slate-400/25 bg-[#080B14]/60 hover:border-[#62D8FF]/55'
                }`}
              >
                <UploadCloud className="w-8 h-8 text-[#62D8FF] mx-auto mb-3" aria-hidden="true" />
                <p className="text-sm font-medium text-[#F4F7FF]">
                  {isDragging
                    ? 'Drop file to attach offer letter'
                    : 'Drag and drop your offer letter here, or click to browse'}
                </p>
                <p className="mt-1.5 text-xs text-[#94A3B8]">
                  PDF, PNG, JPG, or WEBP · Up to 10 MB
                </p>
              </div>
            ) : (
              <div className="rounded-xl border border-slate-400/20 bg-[#111D32] p-4 flex flex-col sm:flex-row sm:items-center gap-4 min-w-0">
                <div className="flex items-center gap-3.5 min-w-0 flex-1">
                  {selectedFile.previewUrl ? (
                    <img
                      src={selectedFile.previewUrl}
                      alt={`Thumbnail preview of ${selectedFile.name}`}
                      className="w-12 h-12 rounded-lg object-cover border border-slate-400/20 shrink-0"
                    />
                  ) : (
                    <div className="w-12 h-12 rounded-lg bg-[#080B14] border border-slate-400/15 flex items-center justify-center shrink-0">
                      {selectedFile.type === 'application/pdf' ? (
                        <FileText className="w-5 h-5 text-[#62D8FF]" aria-hidden="true" />
                      ) : (
                        <ImageIcon className="w-5 h-5 text-[#62D8FF]" aria-hidden="true" />
                      )}
                    </div>
                  )}

                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium text-[#F4F7FF] truncate" title={selectedFile.name}>
                      {selectedFile.name}
                    </p>
                    <p className="mt-1 font-mono text-xs text-[#94A3B8] font-tabular">
                      {formatBytes(selectedFile.size)} · {getFriendlyFormatLabel(selectedFile)}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-4 self-end sm:self-center shrink-0">
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    className="text-xs font-medium text-[#62D8FF] hover:text-[#F4F7FF] transition-colors whitespace-nowrap rounded px-1 py-1 focus-visible:outline-2 focus-visible:outline-[#62D8FF]"
                  >
                    Replace
                  </button>
                  <button
                    type="button"
                    onClick={handleRemoveFile}
                    aria-label={`Remove ${selectedFile.name}`}
                    className="inline-flex items-center gap-1.5 text-xs font-medium text-red-400 hover:text-red-300 transition-colors whitespace-nowrap rounded px-1 py-1 focus-visible:outline-2 focus-visible:outline-[#62D8FF]"
                  >
                    <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>Remove</span>
                  </button>
                </div>
              </div>
            )}

            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.webp,application/pdf,image/png,image/jpeg,image/webp"
              onChange={handleFileChange}
              className="hidden"
            />

            {fileNotice && (
              <p className="mt-3 text-xs text-slate-300">{fileNotice}</p>
            )}

            {fileError && (
              <div
                role="alert"
                className="mt-4 rounded-lg border border-red-400/25 bg-red-500/[0.06] px-3.5 py-2.5 flex items-start gap-2.5 text-xs text-red-200"
              >
                <AlertCircle className="w-4 h-4 shrink-0 text-red-400 mt-0.5" aria-hidden="true" />
                <span>{fileError}</span>
              </div>
            )}
          </section>

          {/* B. Recruitment Message Input */}
          <section className="rounded-xl bg-[#0D1322] border border-slate-400/14 p-5 sm:p-8 min-w-0">
            <div className="flex flex-wrap items-baseline justify-between gap-2 mb-3">
              <label
                htmlFor="recruitment-message"
                className="text-base font-semibold text-[#F4F7FF]"
              >
                B. Recruitment message
              </label>
              <span
                className="font-mono text-xs text-[#94A3B8] font-tabular"
                aria-live="polite"
              >
                {characterCount.toLocaleString()} {characterCount === 1 ? 'character' : 'characters'}
              </span>
            </div>
            <p className="text-xs text-[#94A3B8] mb-4">
              Paste a recruitment email, WhatsApp chat, Telegram outreach, LinkedIn message, or SMS communication.
            </p>
            <textarea
              ref={messageRef}
              id="recruitment-message"
              rows={7}
              value={recruitmentMessage}
              onChange={(e) => {
                setRecruitmentMessage(e.target.value);
                setLoadedSampleLabel(null);
                if (messageError) setMessageError(null);
                if (formError) setFormError(null);
              }}
              aria-invalid={Boolean(messageError)}
              aria-describedby={messageError ? 'recruitment-message-error' : undefined}
              placeholder="Paste the exact wording sent by the recruiter or employer, including any deadlines, payment instructions, interview steps, or links..."
              className={`w-full rounded-xl bg-[#080B14] border px-4 py-3.5 text-sm text-[#F4F7FF] placeholder:text-slate-500 leading-relaxed focus:outline-none transition-colors resize-y ${
                messageError
                  ? 'border-red-400 focus:border-red-400'
                  : 'border-slate-400/20 focus:border-[#62D8FF]'
              }`}
            />
            {messageError && (
              <p
                id="recruitment-message-error"
                role="alert"
                className="mt-2 text-xs text-red-400"
              >
                {messageError}
              </p>
            )}
          </section>

          {/* C. Opportunity Information */}
          <section className="rounded-xl bg-[#0D1322] border border-slate-400/14 p-5 sm:p-8 min-w-0">
            <h2 className="text-base font-semibold text-[#F4F7FF]">
              C. Opportunity information
            </h2>
            <p className="mt-1 text-xs text-[#94A3B8] mb-6">
              Optional context helps cross-check company names, sender identities, and recruitment URLs.
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
              <div className="min-w-0">
                <label
                  htmlFor="company-name"
                  className="block text-xs font-medium text-slate-300 mb-1.5"
                >
                  Company name
                </label>
                <input
                  id="company-name"
                  type="text"
                  value={companyName}
                  onChange={(e) => {
                    setCompanyName(e.target.value);
                    setLoadedSampleLabel(null);
                  }}
                  placeholder="e.g., Northbridge Analytics"
                  className="w-full rounded-lg bg-[#080B14] border border-slate-400/20 px-3.5 py-2.5 text-sm text-[#F4F7FF] placeholder:text-slate-500 focus:border-[#62D8FF] focus:outline-none transition-colors"
                />
              </div>

              <div className="min-w-0">
                <label
                  htmlFor="recruiter-name"
                  className="block text-xs font-medium text-slate-300 mb-1.5"
                >
                  Recruiter name
                </label>
                <input
                  id="recruiter-name"
                  type="text"
                  value={recruiterName}
                  onChange={(e) => {
                    setRecruiterName(e.target.value);
                    setLoadedSampleLabel(null);
                  }}
                  placeholder="e.g., R. Mehta"
                  className="w-full rounded-lg bg-[#080B14] border border-slate-400/20 px-3.5 py-2.5 text-sm text-[#F4F7FF] placeholder:text-slate-500 focus:border-[#62D8FF] focus:outline-none transition-colors"
                />
              </div>

              <div className="min-w-0">
                <label
                  htmlFor="recruitment-url"
                  className="block text-xs font-medium text-slate-300 mb-1.5"
                >
                  Company website or recruitment link
                </label>
                <input
                  ref={urlInputRef}
                  id="recruitment-url"
                  type="url"
                  value={recruitmentUrl}
                  onChange={(e) => {
                    setRecruitmentUrl(e.target.value);
                    setLoadedSampleLabel(null);
                    if (urlError) setUrlError(null);
                    if (formError) setFormError(null);
                  }}
                  placeholder="https://careers.company.example"
                  aria-invalid={Boolean(urlError)}
                  aria-describedby={urlError ? 'recruitment-url-error' : undefined}
                  className={`w-full rounded-lg bg-[#080B14] border px-3.5 py-2.5 text-sm text-[#F4F7FF] placeholder:text-slate-500 focus:outline-none transition-colors ${
                    urlError
                      ? 'border-red-400 focus:border-red-400'
                      : 'border-slate-400/20 focus:border-[#62D8FF]'
                  }`}
                />
                {urlError && (
                  <p id="recruitment-url-error" role="alert" className="mt-1.5 text-xs text-red-400">
                    {urlError}
                  </p>
                )}
              </div>

              <div className="min-w-0">
                <label
                  htmlFor="job-title"
                  className="block text-xs font-medium text-slate-300 mb-1.5"
                >
                  Job or internship title
                </label>
                <input
                  id="job-title"
                  type="text"
                  value={jobTitle}
                  onChange={(e) => {
                    setJobTitle(e.target.value);
                    setLoadedSampleLabel(null);
                  }}
                  placeholder="e.g., Remote Data Analyst Intern"
                  className="w-full rounded-lg bg-[#080B14] border border-slate-400/20 px-3.5 py-2.5 text-sm text-[#F4F7FF] placeholder:text-slate-500 focus:border-[#62D8FF] focus:outline-none transition-colors"
                />
              </div>
            </div>
          </section>

          {/* Form Error Summary */}
          {formError && (
            <div
              role="alert"
              className="rounded-xl border border-red-400/30 bg-red-500/[0.08] px-5 py-4 flex items-start gap-3 text-sm text-red-200"
            >
              <AlertCircle className="w-5 h-5 text-red-400 shrink-0 mt-0.5" aria-hidden="true" />
              <span>{formError}</span>
            </div>
          )}

          {/* D. Submission Action & Accurate Privacy Notice */}
          <section className="pt-2 flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div className="flex items-start gap-2.5 text-xs text-[#94A3B8] max-w-md leading-relaxed">
              <Lock className="w-4 h-4 text-[#62D8FF] shrink-0 mt-0.5" aria-hidden="true" />
              <span>
                Uploaded documents are sent to the OfferShield backend for extraction and are not retained there. If Gemini is configured, recruitment text and extracted document text may be sent to Google Gemini. Avoid submitting information you are not comfortable sharing with those services.
              </span>
            </div>

            <div className="flex flex-col-reverse sm:flex-row items-stretch sm:items-center gap-3 w-full md:w-auto shrink-0">
              <button
                type="button"
                onClick={handleClearForm}
                disabled={isSubmitting}
                className="rounded-lg border border-slate-400/20 px-4 py-3 text-sm font-medium text-[#94A3B8] hover:text-[#F4F7FF] hover:border-slate-300/40 transition-colors disabled:opacity-50 whitespace-nowrap focus-visible:outline-2 focus-visible:outline-[#62D8FF]"
              >
                Clear
              </button>
              <button
                type="submit"
                disabled={isSubmitting}
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#62D8FF] px-6 py-3 text-sm font-semibold text-[#080B14] hover:bg-[#82E1FF] transition-colors disabled:opacity-75 whitespace-nowrap focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#62D8FF]"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                    <span>Analysing Submission...</span>
                  </>
                ) : (
                  <span>Analyse Opportunity</span>
                )}
              </button>
            </div>
          </section>
        </form>
      </main>
    </div>
  );
};
