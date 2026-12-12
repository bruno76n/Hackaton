"""La vista completa de un encargo: lo que sondea el panel y lo que regresa el MCP.

Arma personas, horarios, contadores, resumen y eventos con sus etiquetas en
español ya listas, para que ni el panel ni un agente formateen nada. Contrato en
docs/12-api.md (`GET /v1/tasks/{id}`).
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from app.core import messages, phones, slots
from app.db import repo


async def task_view(task: dict, after_event: int, tz: str) -> dict:
    now = datetime.now(ZoneInfo("UTC"))
    people = await repo.get_people(task["id"])
    slot_rows = await repo.get_slots(task["id"])
    events = await repo.get_events(task["id"], after_event)
    counts = await repo.count_people_by_status(task["id"])
    slot_labels = {s["id"]: slots.moment_label(s["starts_at"], tz, now) for s in slot_rows}
    names = {p["id"]: p["name"] for p in people}
    callable_count = counts.get("queued", 0) if task["status"] == "review" else None
    return {
        "id": str(task["id"]),
        "status": task["status"],
        "business_name": task["business_name"],
        "request_text": task["request_text"],
        "kind": task["kind"],
        "goal_summary": task["goal_summary"],
        "agent_instructions": task["agent_instructions"],
        "slot_minutes": task["slot_minutes"],
        "read_notes": task["read_notes"],
        "file_name": task["file_name"],
        "callable_count": callable_count,
        "people": [_person_view(p, slot_labels, tz, now) for p in people],
        "slots": [_slot_view(s, slot_labels, names, tz) for s in slot_rows],
        "counts": {"total": sum(n for st, n in counts.items() if st != "excluded"), **counts},
        "summary_line": messages.summary_line(counts),
        "events": [
            {
                "id": e["id"],
                "kind": e["kind"],
                "text": e["text"],
                "at": e["created_at"].isoformat(),
                "person_id": str(e["person_id"]) if e["person_id"] else None,
            }
            for e in events
        ],
        "next_cursor": events[-1]["id"] if events else after_event,
    }


def _slot_view(s: dict, slot_labels: dict, names: dict, tz: str) -> dict:
    """Un horario con su dueño (quien lo tiene apartado o tomado) y etiquetas cortas."""
    owner = {"held": s["held_by"], "taken": s["taken_by"]}.get(s["status"])
    return {
        "id": str(s["id"]),
        "code": s["code"],
        "starts_at": s["starts_at"].isoformat(),
        "label": slot_labels[s["id"]],
        "day_label": slots.short_day_label(s["starts_at"], tz),
        "time_label": slots.time_label(s["starts_at"].astimezone(ZoneInfo(tz))),
        "status": s["status"],
        "person_id": str(owner) if owner else None,
        "person_name": names.get(owner) if owner else None,
    }


def _person_view(p: dict, slot_labels: dict, tz: str, now: datetime) -> dict:
    original = p["original_at"]
    return {
        "id": str(p["id"]),
        "position": p["position"],
        "name": p["name"],
        "phone_raw": p["phone_raw"],
        "phone_e164": p["phone_e164"],
        "phone_display": phones.display(p["phone_e164"]) if p["phone_e164"] else p["phone_raw"],
        "original_at": original.isoformat() if original else None,
        "original_label": slots.moment_label(original, tz, now) if original else "",
        "note": p["note"],
        "included": p["included"],
        "status": p["status"],
        "status_label": messages.STATUS_LABELS[p["status"]],
        "new_slot_label": slot_labels.get(p["new_slot_id"], ""),
        "outcome_note": p["outcome_note"],
        "summary": p["summary"] or "",
        "duration_s": p["duration_s"],
        "call_started_at": p["call_started_at"].isoformat() if p["call_started_at"] else None,
        "issues": p["issues"],
    }
