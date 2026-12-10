import { z } from "zod";

export const jobPostingsSchema = z.object({
  job_postings: z
    .array(
      z.object({
        text: z
          .string()
          .trim()
          .min(20, "Paste at least 20 characters for each job description"),
      })
    )
    .max(10, "Maximum 10 job postings per conversation"),
});

export type JobPostingsFormValues = z.infer<typeof jobPostingsSchema>;

export const chatMessageSchema = z.object({
  message: z
    .string()
    .trim()
    .min(1, "Enter a question")
    .max(8000, "Message is too long"),
});
