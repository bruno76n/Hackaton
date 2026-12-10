"""Errores de la API en el formato único `{"error": {"code", "message"}}`, en español.

Cualquier capa de la puerta (`api/`) lanza `ApiError`; los manejadores de abajo
convierten también los errores propios de FastAPI (404, validación) a ese formato.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core import messages

_STATUS_BY_CODE = {
    "unauthorized": 401,
    "not_found": 404,
    "invalid_state": 409,
    "validation": 422,
    "limit_reached": 429,
    "outside_hours": 409,
    "file_unreadable": 422,
    "file_too_large": 413,
    "server_error": 500,
}


class ApiError(Exception):
    def __init__(self, code: str, message: str | None = None):
        super().__init__(code)
        self.code = code
        self.message = message or messages.ERRORS[code]
        self.status = _STATUS_BY_CODE[code]


def error_response(code: str, message: str | None = None) -> JSONResponse:
    err = ApiError(code, message)
    return JSONResponse({"error": {"code": err.code, "message": err.message}}, err.status)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error(_: Request, exc: ApiError) -> JSONResponse:
        return error_response(exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else {}
        field = ".".join(str(p) for p in first.get("loc", [])[1:])
        detail = f" Campo: {field}." if field else ""
        return error_response("validation", messages.ERRORS["validation"] + detail)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return error_response("not_found")
        if exc.status_code == 401:
            return error_response("unauthorized")
        return error_response("validation" if exc.status_code < 500 else "server_error")

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, exc: Exception) -> JSONResponse:
        return error_response("server_error")
