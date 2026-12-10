"use client";

import {
  AlertTriangle,
  BarChart3,
  Briefcase,
  CheckCircle2,
  HelpCircle,
  Loader2,
  Plus,
  Save,
  Sparkles,
  Trash2,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { JobFitAnalysis, JobPosting } from "@/types/career";

interface InsightsPanelProps {
  isSavedConversation: boolean;
  hasResume: boolean;
  jobPostings: JobPosting[];
  draftJobPostings: string[];
  onDraftJobPostingsChange: (jobs: string[]) => void;
  onSaveJobPostings: (jobs: string[]) => Promise<void>;
  isSavingJobs?: boolean;
  jobAnalyses: JobFitAnalysis[];
  activeTab: "analyses" | "jobs";
  onTabChange: (tab: "analyses" | "jobs") => void;
  onSuggestScorePrompt: (prompt: string) => void;
}

export function InsightsPanel({
  isSavedConversation,
  hasResume,
  jobPostings,
  draftJobPostings,
  onDraftJobPostingsChange,
  onSaveJobPostings,
  isSavingJobs = false,
  jobAnalyses,
  activeTab,
  onTabChange,
  onSuggestScorePrompt,
}: InsightsPanelProps) {
  const savedTexts = useMemo(
    () => jobPostings.map((j) => j.raw_text),
    [jobPostings]
  );
  const [editableSavedJobs, setEditableSavedJobs] =
    useState<string[]>(savedTexts);
  const [validationError, setValidationError] = useState<string | null>(null);

  useEffect(() => {
    setEditableSavedJobs(savedTexts);
    setValidationError(null);
  }, [savedTexts]);

  const displayedJobs = isSavedConversation
    ? editableSavedJobs
    : draftJobPostings;

  const isDirty = useMemo(() => {
    if (!isSavedConversation) return false;
    const normalizedCurrent = editableSavedJobs
      .map((t) => t.trim())
      .filter(Boolean);
    const normalizedSaved = savedTexts.map((t) => t.trim()).filter(Boolean);
    return (
      JSON.stringify(normalizedCurrent) !== JSON.stringify(normalizedSaved)
    );
  }, [editableSavedJobs, isSavedConversation, savedTexts]);

  const setJobs = (next: string[]) => {
    setValidationError(null);
    if (isSavedConversation) {
      setEditableSavedJobs(next);
    } else {
      onDraftJobPostingsChange(next);
    }
  };

  const handleAddJob = () => {
    if (displayedJobs.length >= 10) return;
    setJobs([...displayedJobs, ""]);
  };

  const handleUpdateJob = (index: number, value: string) => {
    setJobs(displayedJobs.map((item, i) => (i === index ? value : item)));
  };

  const handleRemoveJob = (index: number) => {
    setJobs(displayedJobs.filter((_, i) => i !== index));
  };

  const handleSaveSavedJobs = async () => {
    const cleaned = editableSavedJobs.map((j) => j.trim()).filter(Boolean);
    const tooShortIdx = cleaned.findIndex((j) => j.length < 20);
    if (tooShortIdx !== -1) {
      setValidationError(
        `Job #${tooShortIdx + 1} must be at least 20 characters.`
      );
      return;
    }
    setValidationError(null);
    await onSaveJobPostings(cleaned);
  };

  const effectiveJobCount = isSavedConversation
    ? jobPostings.length
    : draftJobPostings.filter((j) => j.trim().length > 0).length;

  const chartData = jobAnalyses.map((a) => ({
    name: a.job_label,
    role: a.role_title,
    score: a.fit_score,
  }));

  return (
    <aside className="flex h-full w-96 shrink-0 flex-col border-l border-slate-800/80 bg-[#0d1320]">
      <div className="flex border-b border-slate-800/80 p-2">
        <button
          type="button"
          onClick={() => onTabChange("analyses")}
          className={`flex flex-1 items-center justify-center gap-1.5 rounded-lg py-2 text-xs font-medium transition ${
            activeTab === "analyses"
              ? "bg-slate-800 text-indigo-300"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          <BarChart3 className="h-3.5 w-3.5" />
          Fit Analyses ({jobAnalyses.length})
        </button>
        <button
          type="button"
          onClick={() => onTabChange("jobs")}
          className={`flex flex-1 items-center justify-center gap-1.5 rounded-lg py-2 text-xs font-medium transition ${
            activeTab === "jobs"
              ? "bg-slate-800 text-indigo-300"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          <Briefcase className="h-3.5 w-3.5" />
          Job Postings ({effectiveJobCount})
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        {activeTab === "analyses" ? (
          effectiveJobCount === 0 ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 text-center">
              <Briefcase className="mx-auto mb-2 h-6 w-6 text-slate-400" />
              <p className="text-sm font-medium text-slate-200">
                No Job Postings Attached
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Job postings are optional. You can chat about resume review or
                general interview prep right away, or add jobs to score fit.
              </p>
              <button
                type="button"
                onClick={() => {
                  if (displayedJobs.length === 0) {
                    setJobs([""]);
                  }
                  onTabChange("jobs");
                }}
                className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-indigo-600/20 px-3 py-1.5 text-xs font-medium text-indigo-300 ring-1 ring-indigo-500/40 transition hover:bg-indigo-600/30"
              >
                <Plus className="h-3.5 w-3.5" />
                Add Job Postings (Optional)
              </button>
            </div>
          ) : jobAnalyses.length === 0 ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 text-center">
              <Sparkles className="mx-auto mb-2 h-6 w-6 text-indigo-400" />
              <p className="text-sm font-medium text-slate-200">
                On-Demand Scoring Not Run Yet
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Scoring runs automatically when you ask in chat to score or
                compare all jobs.
              </p>
              <button
                type="button"
                disabled={!hasResume}
                onClick={() =>
                  onSuggestScorePrompt(
                    "Score and compare my fit across all job postings."
                  )
                }
                className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-indigo-600/20 px-3 py-1.5 text-xs font-medium text-indigo-300 ring-1 ring-indigo-500/40 transition hover:bg-indigo-600/30 disabled:opacity-40"
              >
                Ask in chat to score all jobs
              </button>
            </div>
          ) : (
            <div className="space-y-4">
              {/* Recharts Fit Score Chart */}
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-3">
                <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Fit Score Comparison
                </p>
                <div className="h-44 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={chartData}
                      margin={{ top: 8, right: 8, left: -20, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis
                        dataKey="name"
                        tick={{ fill: "#94a3b8", fontSize: 11 }}
                      />
                      <YAxis
                        domain={[0, 100]}
                        tick={{ fill: "#94a3b8", fontSize: 11 }}
                      />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0f172a",
                          borderColor: "#334155",
                          borderRadius: "8px",
                          fontSize: "12px",
                          color: "#f1f5f9",
                        }}
                      />
                      <Bar dataKey="score" radius={[6, 6, 0, 0]}>
                        {chartData.map((entry, idx) => (
                          <Cell
                            key={idx}
                            fill={
                              entry.score >= 70
                                ? "#10b981"
                                : entry.score >= 45
                                ? "#6366f1"
                                : "#f59e0b"
                            }
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Per-Job Breakdown Cards */}
              {jobAnalyses.map((item) => (
                <div
                  key={item.job_label}
                  className="space-y-3 rounded-xl border border-slate-800 bg-slate-900/60 p-3.5"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-[11px] font-semibold text-indigo-400">
                        {item.job_label}
                      </span>
                      <h3 className="text-sm font-semibold text-slate-100">
                        {item.role_title}
                      </h3>
                    </div>
                    <span className="shrink-0 rounded-lg bg-indigo-500/15 px-2.5 py-1 text-xs font-bold text-indigo-300 ring-1 ring-indigo-500/30">
                      {item.fit_score}/100
                    </span>
                  </div>

                  <p className="text-xs leading-relaxed text-slate-300">
                    {item.experience_alignment}
                  </p>

                  <div>
                    <p className="mb-1 flex items-center gap-1 text-[11px] font-semibold text-emerald-400">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Matching Skills
                    </p>
                    <ul className="space-y-1 text-xs text-slate-300">
                      {item.matching_skills.map((skill, idx) => (
                        <li
                          key={idx}
                          className="rounded bg-emerald-500/10 px-2 py-1"
                        >
                          {skill}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div>
                    <p className="mb-1 flex items-center gap-1 text-[11px] font-semibold text-amber-400">
                      <AlertTriangle className="h-3.5 w-3.5" />
                      Skill / Experience Gaps
                    </p>
                    <ul className="space-y-1 text-xs text-slate-300">
                      {item.missing_skills.map((gap, idx) => (
                        <li
                          key={idx}
                          className="rounded bg-amber-500/10 px-2 py-1"
                        >
                          {gap}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div>
                    <p className="mb-1 flex items-center gap-1 text-[11px] font-semibold text-indigo-300">
                      <HelpCircle className="h-3.5 w-3.5" />
                      Interview Focus
                    </p>
                    <ul className="list-disc space-y-1 pl-4 text-xs text-slate-400">
                      {item.interview_focus_areas.map((topic, idx) => (
                        <li key={idx}>{topic}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              ))}
            </div>
          )
        ) : (
          <div className="space-y-3">
            <div className="flex items-center justify-between gap-2">
              <p className="text-xs text-slate-400">
                Optional target roles (up to 10)
              </p>
              <button
                type="button"
                onClick={handleAddJob}
                disabled={displayedJobs.length >= 10}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs font-medium text-indigo-300 transition hover:border-indigo-500 disabled:opacity-40"
              >
                <Plus className="h-3.5 w-3.5" />
                Add Job #{displayedJobs.length + 1}
              </button>
            </div>

            {displayedJobs.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/40 p-5 text-center">
                <p className="text-xs text-slate-400">
                  No job postings added. Click &ldquo;Add Job #1&rdquo; anytime
                  to compare your resume against target roles.
                </p>
              </div>
            ) : (
              displayedJobs.map((text, index) => (
                <div
                  key={index}
                  className="rounded-xl border border-slate-800 bg-slate-900/60 p-3"
                >
                  <div className="mb-1.5 flex items-center justify-between">
                    <span className="text-xs font-semibold text-indigo-300">
                      Job #{index + 1}
                    </span>
                    <button
                      type="button"
                      onClick={() => handleRemoveJob(index)}
                      className="rounded p-1 text-slate-500 transition hover:bg-rose-500/10 hover:text-rose-400"
                      aria-label={`Remove Job #${index + 1}`}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <textarea
                    rows={4}
                    value={text}
                    onChange={(e) => handleUpdateJob(index, e.target.value)}
                    placeholder={`Paste Job #${index + 1} description here (min 20 chars)...`}
                    className="w-full resize-y rounded-lg border border-slate-800 bg-slate-950/60 px-2.5 py-2 text-xs leading-relaxed text-slate-200 outline-none focus:border-indigo-500"
                  />
                </div>
              ))
            )}

            {validationError && (
              <p className="text-xs text-rose-400">{validationError}</p>
            )}

            {isSavedConversation && isDirty && (
              <div className="space-y-2 rounded-xl border border-indigo-500/30 bg-indigo-500/10 p-3">
                <p className="text-[11px] text-indigo-200">
                  Saving updates clears old fit scores so future analyses stay
                  accurate.
                </p>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleSaveSavedJobs}
                    disabled={isSavingJobs}
                    className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white transition hover:bg-indigo-500 disabled:opacity-50"
                  >
                    {isSavingJobs ? (
                      <>
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        Saving...
                      </>
                    ) : (
                      <>
                        <Save className="h-3.5 w-3.5" />
                        Save Job Postings
                      </>
                    )}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setEditableSavedJobs(savedTexts);
                      setValidationError(null);
                    }}
                    disabled={isSavingJobs}
                    className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 transition hover:bg-slate-800"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </aside>
  );
}
