"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";

import { ConversationSidebar } from "@/components/layout/conversation-sidebar";
import { ChatWorkspace } from "@/features/chat/chat-workspace";
import {
  useConversationsQuery,
  useDeleteConversationMutation,
  useHealthQuery,
  useRenameConversationMutation,
} from "@/hooks/use-career-queries";

const DEFAULT_USER_ID = "sundarraj_test_user";

function WorkspaceContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const activeConversationId = searchParams.get("id");

  const [userId, setUserId] = useState(DEFAULT_USER_ID);

  useEffect(() => {
    const saved = window.localStorage.getItem("career_ai_user_id");
    if (saved) setUserId(saved);
  }, []);

  const handleChangeUserId = (nextId: string) => {
    setUserId(nextId);
    window.localStorage.setItem("career_ai_user_id", nextId);
    router.push("/");
  };

  const healthQuery = useHealthQuery();
  const conversationsQuery = useConversationsQuery(userId);
  const renameMutation = useRenameConversationMutation(userId);
  const deleteMutation = useDeleteConversationMutation(userId);

  const handleSelectConversation = (id: string) => {
    router.push(`/?id=${encodeURIComponent(id)}`);
  };

  const handleNewAnalysis = () => {
    router.push("/");
  };

  const handleRenameConversation = async (id: string, title: string) => {
    await renameMutation.mutateAsync({ conversationId: id, title });
  };

  const handleDeleteConversation = async (id: string) => {
    await deleteMutation.mutateAsync(id);
    if (activeConversationId === id) {
      router.push("/");
    }
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#090d16] text-slate-100">
      <ConversationSidebar
        userId={userId}
        onChangeUserId={handleChangeUserId}
        conversations={conversationsQuery.data ?? []}
        isLoading={conversationsQuery.isLoading}
        activeConversationId={activeConversationId}
        onSelectConversation={handleSelectConversation}
        onNewAnalysis={handleNewAnalysis}
        onRenameConversation={handleRenameConversation}
        onDeleteConversation={handleDeleteConversation}
        apiOnline={Boolean(healthQuery.data?.status === "ok")}
      />

      <main className="flex min-w-0 flex-1 overflow-hidden">
        <ChatWorkspace
          key={activeConversationId ?? "new"}
          conversationId={activeConversationId}
          userId={userId}
          onConversationCreated={handleSelectConversation}
        />
      </main>
    </div>
  );
}

export default function HomePage() {
  return (
    <Suspense
      fallback={
        <div className="flex h-screen items-center justify-center bg-[#090d16] text-sm text-slate-400">
          Loading workspace...
        </div>
      }
    >
      <WorkspaceContent />
    </Suspense>
  );
}
