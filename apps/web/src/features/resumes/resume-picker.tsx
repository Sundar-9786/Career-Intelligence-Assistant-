"use client";

import { CheckCircle2, FileText, Loader2, Upload, X } from "lucide-react";
import { useRef, useState } from "react";

import {
  useResumesQuery,
  useUploadResumeMutation,
} from "@/hooks/use-career-queries";
import type { UsageEntry } from "@/types/career";

interface ResumePickerProps {
  userId: string;
  selectedResumeId: string;
  onSelectResume: (resumeId: string) => void;
  label?: string;
  error?: string;
}

export function ResumePicker({
  userId,
  selectedResumeId,
  onSelectResume,
  label = "Candidate Resume (PDF)",
  error,
}: ResumePickerProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [lastUsage, setLastUsage] = useState<UsageEntry | null>(null);

  const { data: resumes = [], isLoading } = useResumesQuery(userId);
  const uploadMutation = useUploadResumeMutation(userId);

  const handleFileChange = (file: File | undefined) => {
    if (!file) return;
    uploadMutation.mutate(file, {
      onSuccess: (uploaded) => {
        setLastUsage(uploaded.extraction_usage ?? null);
        onSelectResume(uploaded.id);
      },
    });
  };

  return (
    <div className="space-y-3 text-left">
      {label && (
        <div className="flex items-center justify-between gap-2">
          <label className="text-sm font-medium text-slate-200">{label}</label>
          {lastUsage && (
            <span className="rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-[11px] text-emerald-300 ring-1 ring-emerald-500/30">
              Parsed via {lastUsage.model} ({lastUsage.total_tokens} tok
              {lastUsage.total_time_s ? ` · ${lastUsage.total_time_s.toFixed(1)}s` : ""})
            </span>
          )}
        </div>
      )}

      {/* Upload Box */}
      <div
        onClick={() => fileInputRef.current?.click()}
        className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 bg-slate-900/50 px-4 py-5 text-center transition hover:border-indigo-500/70 hover:bg-slate-900"
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,application/pdf"
          className="hidden"
          onChange={(e) => handleFileChange(e.target.files?.[0])}
        />
        {uploadMutation.isPending ? (
          <div className="flex items-center gap-2 text-sm text-indigo-300">
            <Loader2 className="h-4 w-4 animate-spin" />
            Extracting Markdown + Vision JSON...
          </div>
        ) : (
          <>
            <Upload className="mb-1.5 h-5 w-5 text-indigo-400" />
            <p className="text-sm font-medium text-slate-200">
              Click to upload a new PDF resume
            </p>
            <p className="text-xs text-slate-400">
              Parsed once with PyMuPDF4LLM + Qwen Vision &amp; saved for reuse
            </p>
          </>
        )}
      </div>

      {uploadMutation.isError && (
        <p className="text-xs text-rose-400">
          {uploadMutation.error.message}
        </p>
      )}

      {/* Saved Resumes List */}
      {isLoading ? (
        <div className="h-10 animate-pulse rounded-lg bg-slate-800/60" />
      ) : (
        resumes.length > 0 && (
          <div className="space-y-1.5">
            <p className="text-xs font-medium text-slate-400">
              Or reuse a saved resume:
            </p>
            <div className="grid gap-2 sm:grid-cols-2">
              {resumes.map((r) => {
                const active = r.id === selectedResumeId;
                return (
                  <button
                    key={r.id}
                    type="button"
                    onClick={() => onSelectResume(r.id)}
                    className={`flex items-center justify-between rounded-lg border px-3 py-2 text-left text-xs transition ${
                      active
                        ? "border-indigo-500 bg-indigo-500/15 text-indigo-200"
                        : "border-slate-800 bg-slate-900/60 text-slate-300 hover:border-slate-700"
                    }`}
                  >
                    <span className="flex min-w-0 items-center gap-2">
                      <FileText className="h-4 w-4 shrink-0 text-indigo-400" />
                      <span className="truncate font-medium">{r.file_name}</span>
                    </span>
                    {active && (
                      <CheckCircle2 className="ml-2 h-4 w-4 shrink-0 text-indigo-400" />
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        )
      )}

      {error && <p className="text-xs text-rose-400">{error}</p>}
    </div>
  );
}

interface ResumeSelectorModalProps {
  isOpen: boolean;
  onClose: () => void;
  userId: string;
  selectedResumeId: string;
  onSelectResume: (resumeId: string) => Promise<void> | void;
  isUpdating?: boolean;
  isSavedConversation?: boolean;
}

export function ResumeSelectorModal({
  isOpen,
  onClose,
  userId,
  selectedResumeId,
  onSelectResume,
  isUpdating = false,
  isSavedConversation = false,
}: ResumeSelectorModalProps) {
  if (!isOpen) return null;

  const handleSelect = async (resumeId: string) => {
    await onSelectResume(resumeId);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm">
      <div className="w-full max-w-lg rounded-2xl border border-slate-800 bg-[#0d1320] p-5 shadow-2xl">
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-slate-100">
              {isSavedConversation
                ? "Update Conversation Resume"
                : "Select or Upload Resume"}
            </h2>
            <p className="mt-0.5 text-xs text-slate-400">
              {isSavedConversation
                ? "Swapping the resume clears previous job fit scores while keeping your chat history."
                : "Attach a PDF resume to start chatting."}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            disabled={isUpdating}
            className="rounded-lg p-1 text-slate-400 transition hover:bg-slate-800 hover:text-slate-200 disabled:opacity-50"
            aria-label="Close resume selector"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className={isUpdating ? "pointer-events-none opacity-60" : ""}>
          <ResumePicker
            userId={userId}
            selectedResumeId={selectedResumeId}
            onSelectResume={handleSelect}
            label=""
          />
        </div>

        {isUpdating && (
          <div className="mt-3 flex items-center gap-2 text-xs text-indigo-300">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            Updating resume for this conversation...
          </div>
        )}
      </div>
    </div>
  );
}
