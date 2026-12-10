from typing import Any

from supabase import Client

from app.core.exceptions import NotFoundError


class ResumeRepository:
    """Database access for public.resumes."""

    def __init__(self, client: Client) -> None:
        self._client = client

    def create(
        self,
        user_id: str,
        file_name: str,
        resume_markdown: str,
        resume_qwen_json: dict[str, Any],
    ) -> dict[str, Any]:
        res = (
            self._client.table("resumes")
            .insert(
                {
                    "user_id": user_id,
                    "file_name": file_name,
                    "resume_markdown": resume_markdown,
                    "resume_qwen_json": resume_qwen_json,
                }
            )
            .execute()
        )
        return res.data[0]

    def list_by_user(self, user_id: str) -> list[dict[str, Any]]:
        res = (
            self._client.table("resumes")
            .select("id, user_id, file_name, created_at")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return res.data

    def get_by_id(self, resume_id: str) -> dict[str, Any]:
        res = (
            self._client.table("resumes")
            .select("*")
            .eq("id", resume_id)
            .maybe_single()
            .execute()
        )
        if not res.data:
            raise NotFoundError(f"Resume '{resume_id}' not found.")
        return res.data
