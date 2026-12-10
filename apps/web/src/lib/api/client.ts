import type {
  ChatTurnResponse,
  ConversationDetail,
  ConversationSummary,
  JobPosting,
  ResumeResponse,
  ResumeSummary,
} from "@/types/career";

const API_BASE = (
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");
const V1 = `${API_BASE}/api/v1`;

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) {
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      // Ignore JSON parse failure on non-JSON error responses
    }
    throw new Error(detail);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const careerApi = {
  health: () => requestJson<{ status: string }>(`${V1}/health`),

  listResumes: (userId: string) =>
    requestJson<ResumeSummary[]>(
      `${V1}/resumes?user_id=${encodeURIComponent(userId)}`
    ),

  uploadResume: async (userId: string, file: File): Promise<ResumeResponse> => {
    const form = new FormData();
    form.append("user_id", userId);
    form.append("file", file);
    return requestJson<ResumeResponse>(`${V1}/resumes/upload`, {
      method: "POST",
      body: form,
    });
  },

  listConversations: (userId: string) =>
    requestJson<ConversationSummary[]>(
      `${V1}/conversations?user_id=${encodeURIComponent(userId)}`
    ),

  getConversation: (conversationId: string) =>
    requestJson<ConversationDetail>(`${V1}/conversations/${conversationId}`),

  createConversation: (payload: {
    user_id: string;
    resume_id: string;
    title?: string;
    job_postings?: string[];
  }) =>
    requestJson<{ conversation: ConversationSummary; job_postings: JobPosting[] }>(
      `${V1}/conversations`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }
    ),

  updateConversation: (
    conversationId: string,
    payload: { resume_id?: string; title?: string }
  ) =>
    requestJson<ConversationSummary>(`${V1}/conversations/${conversationId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  replaceJobPostings: (conversationId: string, jobPostings: string[]) =>
    requestJson<JobPosting[]>(`${V1}/conversations/${conversationId}/jobs`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_postings: jobPostings }),
    }),

  deleteConversation: (conversationId: string) =>
    requestJson<void>(`${V1}/conversations/${conversationId}`, {
      method: "DELETE",
    }),

  sendMessage: (
    conversationId: string,
    payload: { user_id: string; message: string }
  ) =>
    requestJson<ChatTurnResponse>(`${V1}/conversations/${conversationId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
};
