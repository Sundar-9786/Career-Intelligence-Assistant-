"use client";

import { motion } from "framer-motion";
import {
  Bot,
  Briefcase,
  FileText,
  Loader2,
  PanelRightClose,
  PanelRightOpen,
  Pencil,
  Send,
  Sparkles,
  User,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { InsightsPanel } from "@/features/analyses/insights-panel";
import {
  ResumePicker,
  ResumeSelectorModal,
} from "@/features/resumes/resume-picker";
import {
  useConversationDetailQuery,
  useCreateConversationMutation,
  useReplaceJobsMutation,
  useResumesQuery,
  useSendMessageMutation,
  useUpdateConversationMutation,
} from "@/hooks/use-career-queries";

interface ChatWorkspaceProps {
  conversationId: string | null;
  userId: string;
  onConversationCreated: (newId: string) => void;
}

const RESUME_ONLY_PROMPTS = [
  "Review my resume and highlight key strengths and improvements.",
  "How can I strengthen my resume bullet points with stronger impact?",
  "Give me 5 tailored interview questions based on my projects.",
  "What roles and seniority levels match my background best?",
];

const JOB_COMPARISON_PROMPTS = [
  "What skills am I missing for Job #1?",
  "How does my experience align with Job #2?",
  "Give me 5 targeted interview prep questions for Job #1.",
  "Score and compare my fit across all job postings.",
];

export function ChatWorkspace({
  conversationId,
  userId,
  onConversationCreated,
}: ChatWorkspaceProps) {
  const [input, setInput] = useState("");
  const [pendingMessage, setPendingMessage] = useState<string | null>(null);
  const [showInsights, setShowInsights] = useState(true);
  const [insightsTab, setInsightsTab] = useState<"analyses" | "jobs">(
    "analyses"
  );
  const [isResumeModalOpen, setIsResumeModalOpen] = useState(false);
  const [draftResumeId, setDraftResumeId] = useState("");
  const [draftJobPostings, setDraftJobPostings] = useState<string[]>([]);
  const [localError, setLocalError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const isSavedConversation = Boolean(conversationId);

  const { data: resumes = [] } = useResumesQuery(userId);
  const {
    data: detail,
    isLoading,
    isError,
    error,
  } = useConversationDetailQuery(conversationId);

  const createMutation = useCreateConversationMutation(userId);
  const updateConversationMutation = useUpdateConversationMutation(
    conversationId,
    userId
  );
  const replaceJobsMutation = useReplaceJobsMutation(conversationId, userId);
  const sendMutation = useSendMessageMutation(conversationId, userId);

  const activeResumeId = isSavedConversation
    ? detail?.resume_id ?? ""
    : draftResumeId;

  const activeResumeName = useMemo(() => {
    if (isSavedConversation) {
      return detail?.resume_file_name ?? null;
    }
    return resumes.find((r) => r.id === draftResumeId)?.file_name ?? null;
  }, [detail?.resume_file_name, draftResumeId, isSavedConversation, resumes]);

  const savedJobs = detail?.job_postings ?? [];
  const savedAnalyses = detail?.job_analyses ?? [];
  const messages = detail?.messages ?? [];

  const nonEmptyDraftJobs = useMemo(
    () => draftJobPostings.map((j) => j.trim()).filter(Boolean),
    [draftJobPostings]
  );

  const effectiveJobCount = isSavedConversation
    ? savedJobs.length
    : nonEmptyDraftJobs.length;

  const starterPrompts =
    effectiveJobCount > 0 ? JOB_COMPARISON_PROMPTS : RESUME_ONLY_PROMPTS;

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, pendingMessage]);

  const isBusy =
    createMutation.isPending ||
    sendMutation.isPending ||
    updateConversationMutation.isPending ||
    replaceJobsMutation.isPending;

  const handleSelectOrSwapResume = async (resumeId: string) => {
    setLocalError(null);
    if (!isSavedConversation) {
      setDraftResumeId(resumeId);
      return;
    }
    if (resumeId !== detail?.resume_id) {
      await updateConversationMutation.mutateAsync({ resume_id: resumeId });
    }
  };

  const handleSaveJobs = async (jobs: string[]) => {
    setLocalError(null);
    if (!isSavedConversation) {
      setDraftJobPostings(jobs);
      return;
    }
    await replaceJobsMutation.mutateAsync(jobs);
  };

  const handleOpenJobsPanel = () => {
    if (!isSavedConversation && draftJobPostings.length === 0) {
      setDraftJobPostings([""]);
    }
    setShowInsights(true);
    setInsightsTab("jobs");
  };

  const handleSend = async (textToSend?: string) => {
    const trimmed = (textToSend ?? input).trim();
    if (!trimmed || !activeResumeId || isBusy) return;

    setLocalError(null);

    if (!isSavedConversation) {
      const tooShortIdx = nonEmptyDraftJobs.findIndex((j) => j.length < 20);
      if (tooShortIdx !== -1) {
        setLocalError(
          `Job #${tooShortIdx + 1} must be at least 20 characters (or remove it).`
        );
        setShowInsights(true);
        setInsightsTab("jobs");
        return;
      }
    }

    if (!textToSend) setInput("");
    setPendingMessage(trimmed);
    try {
      if (!isSavedConversation) {
        const created = await createMutation.mutateAsync({
          resume_id: activeResumeId,
          job_postings: nonEmptyDraftJobs,
        });
        await sendMutation.mutateAsync({
          targetConversationId: created.conversation.id,
          message: trimmed,
        });
        onConversationCreated(created.conversation.id);
      } else {
        await sendMutation.mutateAsync({ message: trimmed });
      }
    } finally {
      setPendingMessage(null);
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  if (isSavedConversation && isLoading) {
    return (
      <div className="flex flex-1 items-center justify-center text-sm text-slate-400">
        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
        Loading conversation from Supabase...
      </div>
    );
  }

  if (isSavedConversation && (isError || !detail)) {
    return (
      <div className="flex flex-1 items-center justify-center p-6 text-sm text-rose-400">
        {error?.message || "Failed to load conversation."}
      </div>
    );
  }

  const activeTitle = isSavedConversation
    ? detail?.conversation.title ?? "New Chat"
    : "New Chat";

  const actionError =
    localError ||
    createMutation.error?.message ||
    sendMutation.error?.message ||
    updateConversationMutation.error?.message ||
    replaceJobsMutation.error?.message ||
    null;

  return (
    <div className="flex h-full flex-1 overflow-hidden">
      {/* Main Chat Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Header */}
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 px-5 py-3.5">
          <div className="min-w-0">
            <h1 className="truncate text-base font-semibold text-slate-100">
              {activeTitle}
            </h1>
            <div className="mt-1 flex flex-wrap items-center gap-2 text-xs">
              <button
                type="button"
                onClick={() => setIsResumeModalOpen(true)}
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 transition ${
                  activeResumeName
                    ? "border-indigo-500/40 bg-indigo-500/10 text-indigo-200 hover:border-indigo-400"
                    : "border-amber-500/40 bg-amber-500/10 text-amber-200 hover:border-amber-400"
                }`}
              >
                <FileText className="h-3.5 w-3.5" />
                <span className="max-w-52 truncate">
                  {activeResumeName ?? "Select or Upload Resume PDF"}
                </span>
                <Pencil className="h-3 w-3 opacity-75" />
              </button>

              <button
                type="button"
                onClick={handleOpenJobsPanel}
                className="inline-flex items-center gap-1.5 rounded-full border border-slate-700/80 bg-slate-900/80 px-2.5 py-0.5 text-slate-300 transition hover:border-indigo-500 hover:text-indigo-200"
              >
                <Briefcase className="h-3.5 w-3.5 text-slate-400" />
                {effectiveJobCount > 0
                  ? `${effectiveJobCount} job posting(s)`
                  : "+ Add Jobs (Optional)"}
              </button>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setShowInsights((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700/80 px-2.5 py-1.5 text-xs font-medium text-slate-300 transition hover:border-indigo-500 hover:text-indigo-300"
          >
            {showInsights ? (
              <>
                <PanelRightClose className="h-4 w-4" />
                Hide Panel
              </>
            ) : (
              <>
                <PanelRightOpen className="h-4 w-4" />
                Show Panel
              </>
            )}
          </button>
        </header>

        {/* Messages / Empty State */}
        <div className="flex-1 overflow-y-auto px-5 py-6">
          <div className="mx-auto max-w-3xl space-y-5">
            {messages.length === 0 && !pendingMessage && (
              <>
                {!activeResumeId ? (
                  <div className="rounded-2xl border border-slate-800 bg-slate-900/50 p-6">
                    <div className="mb-4 text-center">
                      <Sparkles className="mx-auto mb-2 h-6 w-6 text-indigo-400" />
                      <h2 className="text-base font-semibold text-slate-100">
                        Career Intelligence Assistant
                      </h2>
                      <p className="mt-1 text-xs text-slate-400">
                        Upload or pick a resume PDF to start chatting. Job
                        postings are optional and can be added anytime on the
                        right.
                      </p>
                    </div>
                    <ResumePicker
                      userId={userId}
                      selectedResumeId={activeResumeId}
                      onSelectResume={handleSelectOrSwapResume}
                      label=""
                    />
                  </div>
                ) : (
                  <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6 text-center">
                    <Sparkles className="mx-auto mb-2 h-6 w-6 text-indigo-400" />
                    <h2 className="text-sm font-semibold text-slate-100">
                      {effectiveJobCount > 0
                        ? `Ready to analyze ${activeResumeName} against ${effectiveJobCount} job posting(s)`
                        : `Ready to chat about ${activeResumeName}`}
                    </h2>
                    <p className="mt-1 text-xs text-slate-400">
                      {effectiveJobCount > 0
                        ? "Ask a question below or pick a starter prompt:"
                        : "Ask about resume improvements or interview prep — or add optional job postings on the right anytime."}
                    </p>
                    <div className="mt-4 flex flex-wrap justify-center gap-2">
                      {starterPrompts.map((prompt) => (
                        <button
                          key={prompt}
                          type="button"
                          onClick={() => handleSend(prompt)}
                          className="rounded-full border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-300 transition hover:border-indigo-500 hover:text-indigo-200"
                        >
                          {prompt}
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}

            {messages.map((msg) => {
              const isUser = msg.role === "user";
              const totals = msg.metadata?.totals;
              return (
                <motion.div
                  key={msg.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}
                >
                  {!isUser && (
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-indigo-500/15 text-indigo-400 ring-1 ring-indigo-500/30">
                      <Bot className="h-4 w-4" />
                    </div>
                  )}

                  <div
                    className={`rounded-2xl text-sm leading-relaxed ${
                      isUser
                        ? "max-w-[80%] bg-indigo-600 px-4 py-3 text-white"
                        : "max-w-[92%] border border-slate-800/90 bg-slate-900/75 px-5 py-4 text-slate-200 shadow-sm"
                    }`}
                  >
                    {isUser ? (
                      <p className="whitespace-pre-wrap">{msg.content}</p>
                    ) : (
                      <div className="prose-chat">
                        <ReactMarkdown
                          remarkPlugins={[remarkGfm]}
                          components={{
                            table: ({ children }) => (
                              <div className="prose-chat-table-wrap">
                                <table>{children}</table>
                              </div>
                            ),
                          }}
                        >
                          {msg.content}
                        </ReactMarkdown>
                      </div>
                    )}

                    {!isUser && totals && (
                      <p className="mt-2 border-t border-slate-800/80 pt-1.5 text-[11px] text-slate-500">
                        {totals.calls} LLM call(s) · {totals.total_tokens} tokens
                      </p>
                    )}
                  </div>

                  {isUser && (
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-800 text-slate-300">
                      <User className="h-4 w-4" />
                    </div>
                  )}
                </motion.div>
              );
            })}

            {pendingMessage && (
              <>
                <div className="flex justify-end gap-3">
                  <div className="max-w-[82%] rounded-2xl bg-indigo-600 px-4 py-3 text-sm text-white">
                    <p className="whitespace-pre-wrap">{pendingMessage}</p>
                  </div>
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-800 text-slate-300">
                    <User className="h-4 w-4" />
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-indigo-500/15 text-indigo-400 ring-1 ring-indigo-500/30">
                    <Loader2 className="h-4 w-4 animate-spin" />
                  </div>
                  <div className="rounded-2xl border border-slate-800 bg-slate-900/70 px-4 py-2.5 text-xs text-slate-400">
                    Thinking...
                  </div>
                </div>
              </>
            )}

            {actionError && (
              <p className="rounded-lg bg-rose-500/10 p-3 text-xs text-rose-300 ring-1 ring-rose-500/30">
                {actionError}
              </p>
            )}

            <div ref={bottomRef} />
          </div>
        </div>

        {/* Input Box */}
        <div className="border-t border-slate-800/80 px-5 py-4">
          <div className="mx-auto flex max-w-3xl items-end gap-2 rounded-2xl border border-slate-700/80 bg-slate-900/70 p-2 focus-within:border-indigo-500">
            <textarea
              rows={2}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={!activeResumeId}
              placeholder={
                activeResumeId
                  ? "Ask about resume feedback, skill gaps, interview prep, or scoring..."
                  : "Upload or select a resume PDF above to start chatting..."
              }
              className="max-h-40 flex-1 resize-none bg-transparent px-2 py-1.5 text-sm text-slate-100 outline-none placeholder:text-slate-500 disabled:cursor-not-allowed disabled:opacity-60"
            />
            <button
              type="button"
              onClick={() => handleSend()}
              disabled={!input.trim() || !activeResumeId || isBusy}
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white transition hover:bg-indigo-500 disabled:opacity-40"
            >
              <Send className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Right Insights / Job Postings Panel */}
      {showInsights && (
        <InsightsPanel
          isSavedConversation={isSavedConversation}
          hasResume={Boolean(activeResumeId)}
          jobPostings={savedJobs}
          draftJobPostings={draftJobPostings}
          onDraftJobPostingsChange={setDraftJobPostings}
          onSaveJobPostings={handleSaveJobs}
          isSavingJobs={replaceJobsMutation.isPending}
          jobAnalyses={savedAnalyses}
          activeTab={insightsTab}
          onTabChange={setInsightsTab}
          onSuggestScorePrompt={(prompt) => handleSend(prompt)}
        />
      )}

      {/* Resume Selector / Swapper Modal */}
      <ResumeSelectorModal
        isOpen={isResumeModalOpen}
        onClose={() => setIsResumeModalOpen(false)}
        userId={userId}
        selectedResumeId={activeResumeId}
        onSelectResume={handleSelectOrSwapResume}
        isUpdating={updateConversationMutation.isPending}
        isSavedConversation={isSavedConversation}
      />
    </div>
  );
}
