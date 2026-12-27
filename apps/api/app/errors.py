"""Application errors with a stable JSON shape.

Every handled failure the client shows to a person uses:

    {"error": {"code": "...", "message": "..."}}

Request-schema failures stay on FastAPI's 422 response. Those mean the
JSON shape was wrong. `AppError` means the shape was valid and the
action was refused.
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    """A refusal the UI can show with `message`."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


def install_error_handlers(app: FastAPI) -> None:
    """Render `AppError` with the documented envelope."""

    @app.exception_handler(AppError)
    def render_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )
