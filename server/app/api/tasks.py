"""Endpoints del panel para encargos: crear, ver (sondeo), editar, aprobar, cancelar, CSV e .ics.

Es la puerta: valida, llama a lo de abajo y arma la respuesta. Las etiquetas en
español (estados, horas, teléfonos) salen ya listas para que el panel no formatee
nada. Contratos en docs/12-api.md.
"""

import csv
import io
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks, File, Form, Query, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app import dispatcher, reading
from app.api.access import CallerDep
from app.api.errors import ApiError
from app.core import messages, phones, slots
from app.core.calendar_ics import CalendarEvent, build_calendar
from app.core.review import PersonInput
from app.db import repo
from app.reader.files import ALLOWED_EXTENSIONS, extension
from app.task_view import task_view

router = APIRouter(prefix="/v1/tasks")


def _settings(request: Request):
    return request.app.state.settings


async def _own_task(task_id: UUID, caller) -> dict:
    task = await repo.get_task(task_id, caller.code)
    if task is None:
        raise ApiError("not_found")
    return task


# ---------- Crear y listar ----------


@router.post("", status_code=202)
async def create_task(
    request: Request,
    background: BackgroundTasks,
    caller: CallerDep,
    business_name: Annotated[str, Form(max_length=200)] = "",
    request_text: Annotated[str, Form(max_length=4000)] = "",
    file: Annotated[UploadFile | None, File()] = None,
) -> dict:
    settings = _settings(request)
    if not request_text.strip():
        raise ApiError("validation", "Escribe qué necesitas que haga Ronda.")
    file_name, data = None, None
    if file is not None and file.filename:
        file_name = file.filename
        if extension(file_name) not in ALLOWED_EXTENSIONS:
            raise ApiError("file_unreadable")
        data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
        if len(data) > settings.max_upload_mb * 1024 * 1024:
            raise ApiError(
                "file_too_large",
                messages.ERRORS["file_too_large"].format(mb=settings.max_upload_mb),
            )
    task_id = await repo.create_task(
        code=caller.code,
        source="panel",
        business_name=business_name.strip(),
        request_text=request_text.strip(),
        file_name=file_name,
    )
    background.add_task(
        reading.read_task,
        task_id,
        reader=request.app.state.reader,
        settings=settings,
        business_name=business_name.strip(),
        request_text=request_text.strip(),
        file_name=file_name,
        file_data=data,
    )
    return {"id": str(task_id), "status": "reading"}


@router.get("")
async def list_tasks(caller: CallerDep) -> list[dict]:
    rows = await repo.list_tasks(caller.code, limit=10)
    return [
        {
            "id": str(row["id"]),
            "status": row["status"],
            "business_name": row["business_name"],
            "request_text": row["request_text"],
            "goal_summary": row["goal_summary"],
            "counts": row["counts"],
            "summary_line": messages.summary_line(row["counts"]) if row["counts"] else "",
            "created_at": row["created_at"].isoformat(),
        }
        for row in rows
    ]


# ---------- Ver (lo que sondea el panel) ----------


@router.get("/{task_id}")
async def get_task(
    request: Request, task_id: UUID, caller: CallerDep, after_event: int = Query(0, ge=0)
) -> dict:
    task = await _own_task(task_id, caller)
    return await task_view(task, after_event, _settings(request).business_tz)


# ---------- Editar (solo en revisión) ----------


class TaskPatch(BaseModel):
    business_name: str | None = Field(None, max_length=200)
    goal_summary: str | None = Field(None, max_length=1000)
    agent_instructions: str | None = Field(None, max_length=4000)
    slot_minutes: int | None = Field(None, ge=5, le=240)


@router.patch("/{task_id}")
async def patch_task(request: Request, task_id: UUID, body: TaskPatch, caller: CallerDep) -> dict:
    task = await _own_task(task_id, caller)
    if not await repo.update_task_fields(task_id, body.model_dump(exclude_none=True)):
        raise ApiError("invalid_state")
    return await task_view(await repo.get_task(task["id"]), 0, _settings(request).business_tz)


class PersonEdit(BaseModel):
    id: UUID | None = None
    name: str = Field("", max_length=200)
    phone: str = Field("", max_length=40)
    original_at: datetime | None = None
    note: str = Field("", max_length=500)
    include: bool = True


@router.put("/{task_id}/people")
async def put_people(
    request: Request, task_id: UUID, body: list[PersonEdit], caller: CallerDep
) -> dict:
    settings = _settings(request)
    task = await _own_task(task_id, caller)
    if len(body) > settings.max_people_per_task:
        raise ApiError("validation", messages.LIMIT_PEOPLE.format(max=settings.max_people_per_task))
    tz = settings.business_tz
    inputs = [
        PersonInput(p.name, p.phone, slots.in_zone(p.original_at, tz), p.note, p.include)
        for p in body
    ]
    try:
        await reading.edit_people(task_id, inputs, [p.id for p in body], settings)
    except repo.NotEditable as exc:
        raise ApiError("invalid_state") from exc
    return await task_view(task, 0, settings.business_tz)


class SlotEdit(BaseModel):
    starts_at: datetime | None = None
    from_: datetime | None = Field(None, alias="from")
    to: datetime | None = None


@router.put("/{task_id}/slots")
async def put_slots(
    request: Request, task_id: UUID, body: list[SlotEdit], caller: CallerDep
) -> dict:
    settings = _settings(request)
    task = await _own_task(task_id, caller)
    minutes, tz = task["slot_minutes"], settings.business_tz
    ranges = []
    for item in body:
        if item.starts_at:
            start = slots.in_zone(item.starts_at, tz)
            ranges.append((start, start + timedelta(minutes=minutes)))
        elif item.from_ and item.to:
            ranges.append((slots.in_zone(item.from_, tz), slots.in_zone(item.to, tz)))
        else:
            raise ApiError("validation", "Cada horario necesita una hora de inicio.")
    expanded, truncated = slots.expand_ranges(ranges, minutes, settings.max_slots_per_task)
    if truncated:
        raise ApiError("validation", messages.LIMIT_SLOTS.format(max=settings.max_slots_per_task))
    try:
        await repo.replace_slots(task_id, expanded)
    except repo.NotEditable as exc:
        raise ApiError("invalid_state") from exc
    return await task_view(task, 0, settings.business_tz)


# ---------- Aprobar y cancelar ----------


class Approve(BaseModel):
    confirm_count: int = Field(ge=0)


@router.post("/{task_id}/approve")
async def approve_task(request: Request, task_id: UUID, body: Approve, caller: CallerDep) -> dict:
    settings = _settings(request)
    task = await _own_task(task_id, caller)
    try:
        await dispatcher.approve(task, body.confirm_count, settings, request.app.state.voice)
    except dispatcher.Rejected as exc:
        raise ApiError(exc.code, exc.message) from exc
    return await task_view(await repo.get_task(task_id), 0, settings.business_tz)


@router.post("/{task_id}/cancel")
async def cancel_task(request: Request, task_id: UUID, caller: CallerDep) -> dict:
    await _own_task(task_id, caller)
    if not await repo.cancel_task(task_id):
        raise ApiError("invalid_state")
    return await task_view(await repo.get_task(task_id), 0, _settings(request).business_tz)


# ---------- Lista resuelta en CSV ----------


@router.get("/{task_id}/result.csv")
async def result_csv(request: Request, task_id: UUID, caller: CallerDep) -> Response:
    task = await _own_task(task_id, caller)
    view = await task_view(task, 0, _settings(request).business_tz)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        ["Nombre", "Teléfono", "Cita original", "Resultado", "Horario nuevo", "Nota", "Resumen"]
    )
    for p in view["people"]:
        writer.writerow(
            [
                p["name"], p["phone_display"], p["original_label"], p["status_label"],
                p["new_slot_label"], p["outcome_note"], p["summary"],
            ]
        )  # fmt: skip
    body = "﻿" + out.getvalue()  # BOM para que Excel lea los acentos
    return Response(
        body.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ronda-resultado.csv"'},
    )


# ---------- Citas movidas en .ics («Agregar a mi calendario») ----------


@router.get("/{task_id}/result.ics")
async def result_ics(request: Request, task_id: UUID, caller: CallerDep) -> Response:
    task = await _own_task(task_id, caller)
    tz = _settings(request).business_tz
    starts = {s["id"]: s["starts_at"] for s in await repo.get_slots(task_id)}
    length = timedelta(minutes=task["slot_minutes"])
    # Solo quien quedó con horario nuevo: lo confirmado ya está en la agenda.
    events = [
        CalendarEvent(
            uid=f"{p['id']}@ronda",
            starts_at=starts[p["new_slot_id"]],
            ends_at=starts[p["new_slot_id"]] + length,
            summary=f"Cita: {p['name']}",
            description=_moved_description(p, tz),
        )
        for p in await repo.get_people(task_id)
        if p["new_slot_id"] in starts
    ]
    if not events:
        raise ApiError("not_found")
    body = build_calendar(task["business_name"] or "Ronda", events, datetime.now(UTC))
    return Response(
        body.encode("utf-8"),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="citas-movidas.ics"'},
    )


def _moved_description(person: dict, tz: str) -> str:
    """«Movida desde el sábado 12 de diciembre, 10:00 am. Tel. 33 1234 5678. Limpieza.»

    La cita original va con fecha completa (no «hoy»): el evento se lee otro día.
    """
    parts = []
    if person["original_at"]:
        local = person["original_at"].astimezone(ZoneInfo(tz))
        day = f"{slots.WEEKDAYS[local.weekday()]} {local.day} de {slots.MONTHS[local.month - 1]}"
        parts.append(f"Movida desde el {day}, {slots.time_label(local)}.")
    phone = phones.display(person["phone_e164"]) if person["phone_e164"] else person["phone_raw"]
    if phone:
        parts.append(f"Tel. {phone}.")
    if person["note"]:
        parts.append(person["note"].rstrip(".") + ".")
    parts.append("Agendada por Ronda.")
    return " ".join(parts)
