from typing import Any

from supabase import Client

from app.core.exceptions import NotFoundError


class ConversationRepository:
    """Database access for conversations, job_postings, job_analyses, and messages."""

    def __init__(self, client: Client) -> None:
        self._client = client

    def create_conversation(
        self,
        user_id: str,
        resume_id: str,
        title: str,
        job_postings: list[str],
    ) -> dict[str, Any]:
        conv = (
            self._client.table("conversations")
            .insert({"user_id": user_id, "resume_id": resume_id, "title": title})
            .execute()
        ).data[0]

        jobs: list[dict[str, Any]] = []
        if job_postings:
            job_rows = [
                {
                    "conversation_id": conv["id"],
                    "job_number": idx,
                    "job_label": f"Job #{idx}",
                    "raw_text": jd.strip(),
                }
                for idx, jd in enumerate(job_postings, start=1)
            ]
            jobs = self._client.table("job_postings").insert(job_rows).execute().data

        return {"conversation": conv, "job_postings": jobs}

    def list_by_user(self, user_id: str) -> list[dict[str, Any]]:
        return (
            self._client.table("conversations")
            .select("id, user_id, resume_id, title, created_at, updated_at")
            .eq("user_id", user_id)
            .order("updated_at", desc=True)
            .execute()
        ).data

    def get_detail(self, conversation_id: str) -> dict[str, Any]:
        conv_res = (
            self._client.table("conversations")
            .select("*")
            .eq("id", conversation_id)
            .maybe_single()
            .execute()
        )
        if not conv_res.data:
            raise NotFoundError(f"Conversation '{conversation_id}' not found.")
        conv = conv_res.data

        resume = None
        if conv.get("resume_id"):
            resume_res = (
                self._client.table("resumes")
                .select("*")
                .eq("id", conv["resume_id"])
                .maybe_single()
                .execute()
            )
            resume = resume_res.data

        jobs = (
            self._client.table("job_postings")
            .select("*")
            .eq("conversation_id", conversation_id)
            .order("job_number")
            .execute()
        ).data

        analyses = (
            self._client.table("job_analyses")
            .select(
                "job_label, role_title, fit_score, matching_skills, missing_skills, experience_alignment, interview_focus_areas"
            )
            .eq("conversation_id", conversation_id)
            .execute()
        ).data

        messages = (
            self._client.table("messages")
            .select("id, role, content, metadata, created_at")
            .eq("conversation_id", conversation_id)
            .order("created_at")
            .execute()
        ).data

        return {
            "conversation": conv,
            "resume": resume,
            "job_postings": jobs,
            "job_analyses": analyses,
            "messages": messages,
        }

    def update_conversation(
        self,
        conversation_id: str,
        resume_id: str | None = None,
        title: str | None = None,
    ) -> dict[str, Any]:
        updates: dict[str, Any] = {}
        if resume_id is not None:
            updates["resume_id"] = resume_id
        if title is not None:
            updates["title"] = title

        if not updates:
            return self.get_detail(conversation_id)["conversation"]

        res = (
            self._client.table("conversations")
            .update(updates)
            .eq("id", conversation_id)
            .execute()
        )
        if not res.data:
            raise NotFoundError(f"Conversation '{conversation_id}' not found.")

        # Clear stale job_analyses when the attached resume changes
        if resume_id is not None:
            self._client.table("job_analyses").delete().eq(
                "conversation_id", conversation_id
            ).execute()

        return res.data[0]

    def replace_job_postings(
        self,
        conversation_id: str,
        job_postings: list[str],
    ) -> list[dict[str, Any]]:
        # Deleting job_postings cascades to clear stale job_analyses
        self._client.table("job_postings").delete().eq(
            "conversation_id", conversation_id
        ).execute()

        if not job_postings:
            return []

        job_rows = [
            {
                "conversation_id": conversation_id,
                "job_number": idx,
                "job_label": f"Job #{idx}",
                "raw_text": jd.strip(),
            }
            for idx, jd in enumerate(job_postings, start=1)
        ]
        return self._client.table("job_postings").insert(job_rows).execute().data

    def upsert_job_analyses(
        self,
        conversation_id: str,
        job_rows: list[dict[str, Any]],
        analyses: list[dict[str, Any]],
    ) -> None:
        label_to_job_id = {j["job_label"]: j["id"] for j in job_rows}
        rows = [
            {
                "conversation_id": conversation_id,
                "job_posting_id": label_to_job_id[a["job_label"]],
                "job_label": a["job_label"],
                "role_title": a["role_title"],
                "fit_score": a["fit_score"],
                "matching_skills": a["matching_skills"],
                "missing_skills": a["missing_skills"],
                "experience_alignment": a["experience_alignment"],
                "interview_focus_areas": a["interview_focus_areas"],
            }
            for a in analyses
            if a["job_label"] in label_to_job_id
        ]
        if rows:
            self._client.table("job_analyses").upsert(
                rows, on_conflict="conversation_id,job_posting_id"
            ).execute()

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return (
            self._client.table("messages")
            .insert(
                {
                    "conversation_id": conversation_id,
                    "role": role,
                    "content": content,
                    "metadata": metadata or {},
                }
            )
            .execute()
        ).data[0]

    def delete_conversation(self, conversation_id: str) -> None:
        res = (
            self._client.table("conversations")
            .delete()
            .eq("id", conversation_id)
            .execute()
        )
        if not res.data:
            raise NotFoundError(f"Conversation '{conversation_id}' not found.")
