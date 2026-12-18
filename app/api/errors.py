"""Structured HTTP error codes and response helpers (Module 14)."""

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


ERROR_CODES = {
    "INVALID_REQUEST": 422,
    "EMPTY_ANSWER": 400,
    "MODEL_UNAVAILABLE": 503,
    "UNSUPPORTED_FILE": 400,
    "INTERNAL_ERROR": 500,
}


def build_error_payload(code: str, message: str, detail=None) -> dict:
    payload = {
        "error": {
            "code": code,
            "message": message,
        }
    }
    if detail is not None:
        payload["error"]["detail"] = detail
    return payload


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=build_error_payload(
            code="INVALID_REQUEST",
            message="Request payload failed schema validation.",
            detail=exc.errors(),
        ),
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content=build_error_payload(
            code="INTERNAL_ERROR",
            message="An unexpected error occurred during verification.",
            detail=str(exc),
        ),
    )
