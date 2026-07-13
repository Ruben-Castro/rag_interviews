from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    status_code = 500
    code = "application_error"


class InvalidPdfError(AppError):
    status_code, code = 400, "invalid_pdf"


class DuplicateDocumentError(AppError):
    status_code, code = 409, "duplicate_document"


class DocumentNotFoundError(AppError):
    status_code, code = 404, "document_not_found"


class DocumentNotReadyError(AppError):
    status_code, code = 409, "document_not_ready"


class NoExtractableTextError(InvalidPdfError):
    code = "no_extractable_text"


class EmbeddingProviderError(AppError):
    status_code, code = 502, "embedding_provider_error"


class ChatProviderError(AppError):
    status_code, code = 502, "chat_provider_error"


class VectorStoreError(AppError):
    status_code, code = 502, "vector_store_error"


class EvaluationError(AppError):
    status_code, code = 502, "evaluation_error"


class ProviderNotConfiguredError(AppError):
    status_code, code = 503, "provider_not_configured"


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.code, "detail": str(exc), "request_id": request_id},
        )
