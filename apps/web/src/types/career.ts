export interface UsageEntry {
  step: string;
  provider: string;
  model: string;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  reasoning_effort: string;
  reasoning_tokens: number;
  cached_tokens: number;
  total_time_s: number | null;
  finish_reason: string;
}

export interface UsageTotals {
  calls: number;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  by_model: Record<
    string,
    {
      calls: number;
      input_tokens: number;
      output_tokens: number;
      total_tokens: number;
    }
  >;
}

export interface ResumeSummary {
  id: string;
  user_id: string;
  file_name: string;
  created_at: string;
}

export interface ResumeResponse extends ResumeSummary {
  resume_markdown: string;
  resume_qwen_json: Record<string, unknown>;
  extraction_usage?: UsageEntry | null;
}

export interface JobPosting {
  id: string;
  job_number: number;
  job_label: string;
  title?: string | null;
  raw_text: string;
  created_at: string;
}

export interface JobFitAnalysis {
  job_label: string;
  role_title: string;
  fit_score: number;
  matching_skills: string[];
  missing_skills: string[];
  experience_alignment: string;
  interview_focus_areas: string[];
}

export interface ConversationSummary {
  id: string;
  user_id: string;
  resume_id: string | null;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface MessageItem {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  metadata?: {
    usage?: UsageEntry[];
    totals?: UsageTotals;
  };
  created_at: string;
}

export interface ConversationDetail {
  conversation: ConversationSummary;
  resume_id: string | null;
  resume_file_name: string | null;
  job_postings: JobPosting[];
  job_analyses: JobFitAnalysis[];
  messages: MessageItem[];
}

export interface ChatTurnResponse {
  conversation_id: string;
  conversation_title?: string | null;
  reply: string;
  ran_job_analysis: boolean;
  job_analyses: JobFitAnalysis[];
  usage: UsageEntry[];
  totals: UsageTotals;
}
