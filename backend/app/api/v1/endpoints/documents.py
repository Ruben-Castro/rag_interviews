from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status

from app.api.dependencies import get_document_repository, get_ingestion_service
from app.core.exceptions import DocumentNotFoundError
from app.schemas.documents import DocumentListResponse, DocumentResponse
from app.services.document_ingestion_service import DocumentIngestionService

router = APIRouter()


@router.post("/upload", response_model=DocumentResponse, status_code=201)
def upload(
    file: UploadFile = File(...),
    title: str | None = Form(None),
    service: DocumentIngestionService = Depends(get_ingestion_service),
) -> object:
    return service.ingest(file.file.read(), file.filename or "document.pdf", file.content_type or "")


@router.get("", response_model=DocumentListResponse)
def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: str | None = Query(None, alias="status"),
    search: str | None = None,
    repository: Any = Depends(get_document_repository),
) -> DocumentListResponse:
    items, total = repository.list(page, page_size, status_filter, search)
    return DocumentListResponse(items=items, page=page, page_size=page_size, total=total)


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: UUID, repository: Any = Depends(get_document_repository)) -> object:
    document = repository.get(document_id)
    if not document:
        raise DocumentNotFoundError("Document not found.")
    return document


@router.post("/{document_id}/reingest", response_model=DocumentResponse)
def reingest(document_id: UUID, service: DocumentIngestionService = Depends(get_ingestion_service)) -> object:
    return service.reingest(document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(document_id: UUID, service: DocumentIngestionService = Depends(get_ingestion_service)) -> Response:
    service.delete(document_id)
    return Response(status_code=204)
