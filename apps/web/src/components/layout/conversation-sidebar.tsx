"use client";

import { AnimatePresence, motion } from "framer-motion";
import {
  Check,
  MessageSquare,
  PanelLeftClose,
  PanelLeftOpen,
  Pencil,
  Plus,
  Sparkles,
  Trash2,
  UserCheck,
  X,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";

import type { ConversationSummary } from "@/types/career";

const MIN_SIDEBAR_WIDTH = 220;
const DEFAULT_SIDEBAR_WIDTH = 288;
const MAX_SIDEBAR_WIDTH = 520;
const STORAGE_WIDTH_KEY = "career_ai_sidebar_width";

interface ConversationSidebarProps {
  userId: string;
  onChangeUserId: (nextUserId: string) => void;
  conversations: ConversationSummary[];
  isLoading: boolean;
  activeConversationId: string | null;
  onSelectConversation: (id: string) => void;
  onNewAnalysis: () => void;
  onRenameConversation: (id: string, title: string) => Promise<void>;
  onDeleteConversation: (id: string) => void;
  apiOnline: boolean;
}

export function ConversationSidebar({
  userId,
  onChangeUserId,
  conversations,
  isLoading,
  activeConversationId,
  onSelectConversation,
  onNewAnalysis,
  onRenameConversation,
  onDeleteConversation,
  apiOnline,
}: ConversationSidebarProps) {
  const [width, setWidth] = useState(DEFAULT_SIDEBAR_WIDTH);
  const [collapsed, setCollapsed] = useState(false);
  const [isResizing, setIsResizing] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftTitle, setDraftTitle] = useState("");
  const [isSavingRename, setIsSavingRename] = useState(false);
  const widthRef = useRef(width);
  widthRef.current = width;

  const startEditing = (id: string, currentTitle: string) => {
    setEditingId(id);
    setDraftTitle(currentTitle);
  };

  const cancelEditing = () => {
    setEditingId(null);
    setDraftTitle("");
  };

  const submitRename = async (id: string, originalTitle: string) => {
    const trimmed = draftTitle.trim();
    if (!trimmed || trimmed === originalTitle) {
      cancelEditing();
      return;
    }
    setIsSavingRename(true);
    try {
      await onRenameConversation(id, trimmed);
      setEditingId(null);
    } finally {
      setIsSavingRename(false);
    }
  };

  useEffect(() => {
    const saved = window.localStorage.getItem(STORAGE_WIDTH_KEY);
    if (saved) {
      const parsed = Number(saved);
      if (
        Number.isFinite(parsed) &&
        parsed >= MIN_SIDEBAR_WIDTH &&
        parsed <= MAX_SIDEBAR_WIDTH
      ) {
        setWidth(parsed);
      }
    }
  }, []);

  useEffect(() => {
    if (!isResizing) return;

    const handleMouseMove = (e: MouseEvent) => {
      const clamped = Math.min(
        MAX_SIDEBAR_WIDTH,
        Math.max(MIN_SIDEBAR_WIDTH, e.clientX)
      );
      setWidth(clamped);
    };

    const handleMouseUp = () => {
      setIsResizing(false);
      window.localStorage.setItem(STORAGE_WIDTH_KEY, String(widthRef.current));
    };

    document.body.style.cursor = "col-resize";
    document.body.style.userSelect = "none";
    window.addEventListener("mousemove", handleMouseMove);
    window.addEventListener("mouseup", handleMouseUp);

    return () => {
      document.body.style.cursor = "";
      document.body.style.userSelect = "";
      window.removeEventListener("mousemove", handleMouseMove);
      window.removeEventListener("mouseup", handleMouseUp);
    };
  }, [isResizing]);

  if (collapsed) {
    return (
      <aside className="flex h-full w-14 shrink-0 flex-col items-center border-r border-slate-800/80 bg-[#0d1320] py-3.5">
        <button
          type="button"
          onClick={() => setCollapsed(false)}
          title="Expand sidebar"
          className="flex h-9 w-9 items-center justify-center rounded-lg border border-slate-800 text-slate-300 transition hover:border-indigo-500 hover:text-indigo-300"
        >
          <PanelLeftOpen className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={onNewAnalysis}
          title="New Chat"
          className="mt-3 flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white transition hover:bg-indigo-500"
        >
          <Plus className="h-4 w-4" />
        </button>
      </aside>
    );
  }

  return (
    <aside
      style={{ width }}
      className="relative flex h-full shrink-0 flex-col border-r border-slate-800/80 bg-[#0d1320]"
    >
      <div className="flex items-center justify-between border-b border-slate-800/80 px-4 py-4">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-indigo-500/15 text-indigo-400 ring-1 ring-indigo-500/30">
            <Sparkles className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold text-slate-100">
              Career AI
            </p>
            <p className="flex items-center gap-1.5 text-[11px] text-slate-400">
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  apiOnline ? "bg-emerald-400" : "bg-rose-400"
                }`}
              />
              {apiOnline ? "API connected" : "API offline"}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setCollapsed(true)}
          title="Collapse sidebar"
          className="rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-800 hover:text-slate-200"
        >
          <PanelLeftClose className="h-4 w-4" />
        </button>
      </div>

      {/* Demo User Switcher for v1 (no auth wall) */}
      <div className="border-b border-slate-800/80 px-3 py-3">
        <label className="mb-1 flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-slate-400">
          <UserCheck className="h-3.5 w-3.5 text-indigo-400" />
          Active Profile
        </label>
        <input
          type="text"
          value={userId}
          onChange={(e) => onChangeUserId(e.target.value)}
          placeholder="user_id"
          className="w-full rounded-lg border border-slate-700/80 bg-slate-900/70 px-2.5 py-1.5 text-xs text-slate-100 outline-none transition focus:border-indigo-500"
        />
      </div>

      <div className="p-3">
        <button
          type="button"
          onClick={onNewAnalysis}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-3 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-indigo-500 active:scale-[0.99]"
        >
          <Plus className="h-4 w-4" />
          New Chat
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-2 pb-4">
        <p className="px-2 pb-2 text-[11px] font-medium uppercase tracking-wider text-slate-500">
          Saved Chats
        </p>

        {isLoading ? (
          <div className="space-y-2 px-2">
            {[1, 2, 3].map((n) => (
              <div
                key={n}
                className="h-11 animate-pulse rounded-lg bg-slate-800/60"
              />
            ))}
          </div>
        ) : conversations.length === 0 ? (
          <p className="px-3 py-6 text-center text-xs text-slate-500">
            No conversations yet. Start a new chat above.
          </p>
        ) : (
          <AnimatePresence initial={false}>
            <div className="space-y-1">
              {conversations.map((conv) => {
                const isActive = conv.id === activeConversationId;
                const isEditing = editingId === conv.id;
                return (
                  <motion.div
                    key={conv.id}
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, height: 0 }}
                    className={`group flex items-center justify-between rounded-lg px-2.5 py-2 text-sm transition ${
                      isActive
                        ? "bg-indigo-500/15 text-indigo-200 ring-1 ring-indigo-500/30"
                        : "text-slate-300 hover:bg-slate-800/60"
                    }`}
                  >
                    {isEditing ? (
                      <div className="flex min-w-0 flex-1 items-center gap-1">
                        <input
                          type="text"
                          value={draftTitle}
                          autoFocus
                          maxLength={200}
                          disabled={isSavingRename}
                          onChange={(e) => setDraftTitle(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") {
                              e.preventDefault();
                              submitRename(conv.id, conv.title);
                            } else if (e.key === "Escape") {
                              e.preventDefault();
                              cancelEditing();
                            }
                          }}
                          className="min-w-0 flex-1 rounded border border-indigo-500/60 bg-slate-950 px-2 py-0.5 text-xs text-slate-100 outline-none"
                        />
                        <button
                          type="button"
                          disabled={isSavingRename}
                          onClick={() => submitRename(conv.id, conv.title)}
                          title="Save name"
                          className="rounded p-1 text-emerald-400 transition hover:bg-emerald-500/15 disabled:opacity-50"
                        >
                          <Check className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          disabled={isSavingRename}
                          onClick={cancelEditing}
                          title="Cancel"
                          className="rounded p-1 text-slate-400 transition hover:bg-slate-800 hover:text-slate-200 disabled:opacity-50"
                        >
                          <X className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    ) : (
                      <>
                        <button
                          type="button"
                          onClick={() => onSelectConversation(conv.id)}
                          title={conv.title}
                          className="flex min-w-0 flex-1 items-center gap-2 text-left"
                        >
                          <MessageSquare className="h-4 w-4 shrink-0 text-slate-400" />
                          <span className="truncate font-medium">
                            {conv.title}
                          </span>
                        </button>
                        <div className="ml-1 flex shrink-0 items-center gap-0.5 opacity-0 transition group-hover:opacity-100">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              startEditing(conv.id, conv.title);
                            }}
                            title="Rename conversation"
                            className="rounded p-1 text-slate-500 transition hover:bg-slate-700/70 hover:text-indigo-300"
                          >
                            <Pencil className="h-3.5 w-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              onDeleteConversation(conv.id);
                            }}
                            title="Delete conversation"
                            className="rounded p-1 text-slate-500 transition hover:bg-rose-500/15 hover:text-rose-400"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </>
                    )}
                  </motion.div>
                );
              })}
            </div>
          </AnimatePresence>
        )}
      </div>

      {/* Drag handle to resize sidebar width */}
      <div
        role="separator"
        aria-orientation="vertical"
        title="Drag to resize sidebar (double-click to reset)"
        onMouseDown={(e) => {
          e.preventDefault();
          setIsResizing(true);
        }}
        onDoubleClick={() => {
          setWidth(DEFAULT_SIDEBAR_WIDTH);
          window.localStorage.setItem(
            STORAGE_WIDTH_KEY,
            String(DEFAULT_SIDEBAR_WIDTH)
          );
        }}
        className={`absolute top-0 right-0 z-20 h-full w-1.5 cursor-col-resize transition-colors ${
          isResizing
            ? "bg-indigo-500"
            : "bg-transparent hover:bg-indigo-500/60"
        }`}
      />
    </aside>
  );
}
