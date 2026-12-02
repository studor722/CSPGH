"""Shared mapping from domain exceptions to FastAPI HTTPException status codes."""

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import HTTPException, status

from app.errors import InvalidQueryError, UnknownAlgorithmError, UnknownIndicatorError


@contextmanager
def domain_errors_as_http() -> Iterator[None]:
    """Translate domain errors into 404 or 422 HTTP responses."""
    try:
        yield
    except (UnknownIndicatorError, UnknownAlgorithmError) as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except InvalidQueryError as error:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)
        ) from error
