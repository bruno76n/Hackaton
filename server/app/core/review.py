"""Preparar la lista para revisar: normalizar teléfonos y marcar problemas por fila.

Python puro. Una fila se llama solo si la persona la dejó incluida y no tiene
problemas. Los problemas: `invalid_phone`, `duplicate_phone` (se llama a la
primera), `missing_name`, `not_allowed_in_safe_mode` y `do_not_call`.
"""

from dataclasses import dataclass, field
from datetime import datetime

from app.core import phones


@dataclass(frozen=True)
class PersonInput:
    name: str
    phone: str
    original_at: datetime | None = None
    note: str = ""
    included: bool = True


@dataclass(frozen=True)
class ReviewedPerson:
    position: int
    name: str
    phone_raw: str
    phone_e164: str
    original_at: datetime | None
    note: str
    included: bool
    issues: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        return "queued" if self.included and not self.issues else "excluded"


def review_people(
    people: list[PersonInput],
    *,
    safe_mode: bool,
    safe_numbers: set[str],
    do_not_call: set[str],
) -> list[ReviewedPerson]:
    seen: set[str] = set()
    reviewed = []
    for position, person in enumerate(people, start=1):
        e164 = phones.normalize(person.phone) or ""
        issues = []
        if not person.name.strip():
            issues.append("missing_name")
        if not e164:
            issues.append("invalid_phone")
        elif e164 in seen:
            issues.append("duplicate_phone")
        else:
            if person.included:
                seen.add(e164)
            if e164 in do_not_call:
                issues.append("do_not_call")
            if safe_mode and e164 not in safe_numbers:
                issues.append("not_allowed_in_safe_mode")
        reviewed.append(
            ReviewedPerson(
                position=position,
                name=person.name.strip(),
                phone_raw=person.phone.strip(),
                phone_e164=e164,
                original_at=person.original_at,
                note=person.note.strip(),
                included=person.included,
                issues=issues,
            )
        )
    return reviewed
