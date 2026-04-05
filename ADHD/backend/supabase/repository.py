"""Supabase repository for telemetry, todos, focus sessions and rankings."""

from __future__ import annotations

from datetime import date
from typing import Any


class SupabaseRepository:
    def __init__(self, client: Any):
        self.client = client

    @staticmethod
    def _response_data(resp: Any):
        return getattr(resp, "data", resp)

    def insert_telemetry(
        self,
        *,
        user_id: str,
        hrv: float | None,
        stress_level: int | None,
        distance_meters: float | None,
        is_at_desk: bool,
        squeeze_pressure: float | None = None,
        bpm: float | None = None,
        focus_score: int | None = None,
        source: str = "desktop_gateway",
    ) -> dict:
        payload = {
            "user_id": user_id,
            "hrv": hrv,
            "stress_level": stress_level,
            "distance_meters": distance_meters,
            "is_at_desk": is_at_desk,
            "squeeze_pressure": squeeze_pressure,
            "bpm": bpm,
            "focus_score": focus_score,
            "source": source,
        }
        resp = self.client.table("telemetry_data").insert(payload).execute()
        data = self._response_data(resp)
        return data[0] if isinstance(data, list) and data else payload

    def upsert_todo(
        self,
        *,
        user_id: str,
        task_text: str,
        priority: int = 1,
        is_completed: bool = False,
        todo_id: str | None = None,
    ) -> dict:
        payload = {
            "user_id": user_id,
            "task_text": task_text,
            "priority": int(priority),
            "is_completed": bool(is_completed),
        }
        if todo_id:
            payload["id"] = todo_id
            resp = (
                self.client.table("todos")
                .update(payload)
                .eq("id", todo_id)
                .eq("user_id", user_id)
                .execute()
            )
        else:
            resp = self.client.table("todos").insert(payload).execute()

        data = self._response_data(resp)
        return data[0] if isinstance(data, list) and data else payload

    def update_todo(self, *, user_id: str, todo_id: str, **patch: Any) -> dict:
        resp = (
            self.client.table("todos")
            .update(patch)
            .eq("id", todo_id)
            .eq("user_id", user_id)
            .execute()
        )
        data = self._response_data(resp)
        return data[0] if isinstance(data, list) and data else patch

    def delete_todo(self, *, user_id: str, todo_id: str):
        resp = (
            self.client.table("todos")
            .delete()
            .eq("id", todo_id)
            .eq("user_id", user_id)
            .execute()
        )
        return self._response_data(resp)

    def list_todos(self, *, user_id: str) -> list[dict]:
        resp = (
            self.client.table("todos")
            .select("*")
            .eq("user_id", user_id)
            .order("priority", desc=True)
            .order("created_at", desc=False)
            .execute()
        )
        data = self._response_data(resp)
        return list(data or [])

    def start_focus_session(
        self,
        *,
        user_id: str,
        duration: int = 25,
        trigger_source: str = "wristband_button",
    ) -> dict:
        payload = {
            "user_id": user_id,
            "duration": int(duration),
            "status": "running",
            "trigger_source": trigger_source,
        }
        resp = self.client.table("focus_sessions").insert(payload).execute()
        data = self._response_data(resp)
        return data[0] if isinstance(data, list) and data else payload

    def finish_focus_session(
        self,
        *,
        user_id: str,
        session_id: str,
        status: str = "completed",
        focus_score: int | None = None,
    ) -> dict:
        payload = {"status": status}
        if focus_score is not None:
            payload["focus_score"] = int(focus_score)

        resp = (
            self.client.table("focus_sessions")
            .update(payload)
            .eq("id", session_id)
            .eq("user_id", user_id)
            .execute()
        )
        data = self._response_data(resp)
        return data[0] if isinstance(data, list) and data else payload

    def get_focus_ranking(self, *, day: str | None = None, limit: int = 20) -> list[dict]:
        ranking_day = day or date.today().isoformat()
        resp = (
            self.client.table("focus_daily_ranking")
            .select("*")
            .eq("day", ranking_day)
            .order("focus_minutes", desc=True)
            .limit(int(limit))
            .execute()
        )
        data = self._response_data(resp)
        return list(data or [])

