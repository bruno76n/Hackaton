"""Normalizar teléfonos a E.164 y validarlos. Python puro.

Un error aquí es llamar al número equivocado, por eso es estricto: solo México
(+52 y 10 dígitos) y Estados Unidos o Canadá (+1 y 10 dígitos). Todo lo demás
(números cortos como 911, dígitos de más o de menos) es inválido.
"""

import re

_MX_PREFIXES = ("044", "045", "01")


def normalize(raw: str) -> str | None:
    """Regresa el número en E.164 o None si no es válido."""
    text = (raw or "").strip()
    if not text:
        return None
    has_plus = text.startswith("+")
    digits = re.sub(r"\D", "", text)

    if has_plus:
        if digits.startswith("1") and len(digits) == 11:
            return _checked("+1", digits[1:])
        return _mexican_with_country(digits)

    if len(digits) == 10:
        return _checked("+52", digits)
    for prefix in _MX_PREFIXES:
        if digits.startswith(prefix) and len(digits) == 10 + len(prefix):
            return _checked("+52", digits[len(prefix) :])
    return _mexican_with_country(digits)


def _mexican_with_country(digits: str) -> str | None:
    """`52` + 10 dígitos, o `521` + 10 (formato móvil antiguo)."""
    if digits.startswith("52") and len(digits) == 12:
        return _checked("+52", digits[2:])
    if digits.startswith("521") and len(digits) == 13:
        return _checked("+52", digits[3:])
    return None


def _checked(country: str, local: str) -> str | None:
    """Un número local de 10 dígitos nunca empieza con 0 ni con 1."""
    if len(local) != 10 or local[0] in "01":
        return None
    return country + local


def display(e164: str) -> str:
    """Para mostrar: «33 1234 5678» (México) o «(555) 123 4567» (EUA)."""
    if e164.startswith("+52") and len(e164) == 13:
        local = e164[3:]
        # Lada de 2 dígitos para CDMX, Guadalajara y Monterrey; 3 para el resto.
        split = 2 if local[:2] in ("33", "55", "56", "81") else 3
        area, rest = local[:split], local[split:]
        return f"{area} {rest[:-4]} {rest[-4:]}"
    if e164.startswith("+1") and len(e164) == 12:
        local = e164[2:]
        return f"({local[:3]}) {local[3:6]} {local[6:]}"
    return e164
