"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { careerApi } from "@/lib/api/client";

export function useHealthQuery() {
  return useQuery({
    queryKey: ["health"],
    queryFn: () => careerApi.health(),
    refetchInterval: 30_000,
  });
}

export function useResumesQuery(userId: string) {
  return useQuery({
    queryKey: ["resumes", userId],
    queryFn: () => careerApi.listResumes(userId),
    enabled: Boolean(userId),
  });
}

export function useUploadResumeMutation(userId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => careerApi.uploadResume(userId, file),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["resumes", userId] });
    },
  });
}

export function useConversationsQuery(userId: string) {
  return useQuery({
    queryKey: ["conversations", userId],
    queryFn: () => careerApi.listConversations(userId),
    enabled: Boolean(userId),
  });
}

export function useConversationDetailQuery(conversationId: string | null) {
  return useQuery({
    queryKey: ["conversation", conversationId],
    queryFn: () => careerApi.getConversation(conversationId!),
    enabled: Boolean(conversationId),
  });
}

export function useCreateConversationMutation(userId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      resume_id: string;
      title?: string;
      job_postings?: string[];
    }) => careerApi.createConversation({ user_id: userId, ...payload }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["conversations", userId] });
    },
  });
}

export function useUpdateConversationMutation(
  conversationId: string | null,
  userId: string
) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { resume_id?: string; title?: string }) =>
      careerApi.updateConversation(conversationId!, payload),
    onSuccess: () => {
      if (conversationId) {
        qc.invalidateQueries({ queryKey: ["conversation", conversationId] });
      }
      qc.invalidateQueries({ queryKey: ["conversations", userId] });
    },
  });
}

export function useReplaceJobsMutation(
  conversationId: string | null,
  userId: string
) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (jobPostings: string[]) =>
      careerApi.replaceJobPostings(conversationId!, jobPostings),
    onSuccess: () => {
      if (conversationId) {
        qc.invalidateQueries({ queryKey: ["conversation", conversationId] });
      }
      qc.invalidateQueries({ queryKey: ["conversations", userId] });
    },
  });
}

export function useDeleteConversationMutation(userId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (conversationId: string) =>
      careerApi.deleteConversation(conversationId),
    onSuccess: (_data, deletedId) => {
      qc.invalidateQueries({ queryKey: ["conversations", userId] });
      qc.removeQueries({ queryKey: ["conversation", deletedId] });
    },
  });
}

export function useRenameConversationMutation(userId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      conversationId,
      title,
    }: {
      conversationId: string;
      title: string;
    }) => careerApi.updateConversation(conversationId, { title }),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: ["conversations", userId] });
      qc.invalidateQueries({
        queryKey: ["conversation", variables.conversationId],
      });
    },
  });
}

export function useSendMessageMutation(
  conversationId: string | null,
  userId: string
) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      targetConversationId,
      message,
    }: {
      targetConversationId?: string;
      message: string;
    }) => {
      const id = targetConversationId ?? conversationId;
      if (!id) {
        throw new Error("Conversation ID is required to send a message.");
      }
      return careerApi.sendMessage(id, { user_id: userId, message });
    },
    onSuccess: (_data, variables) => {
      const id = variables.targetConversationId ?? conversationId;
      if (id) {
        qc.invalidateQueries({ queryKey: ["conversation", id] });
      }
      qc.invalidateQueries({ queryKey: ["conversations", userId] });
    },
  });
}
