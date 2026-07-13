from fastapi import APIRouter, Depends

from app.api.dependencies import get_rag_service, settings_dependency
from app.core.config import Settings
from app.schemas.rag import RagQueryRequest, RagResponse
from app.services.rag_service import RagService

router = APIRouter()


@router.post("/query", response_model=RagResponse)
def query(
    request: RagQueryRequest,
    service: RagService = Depends(get_rag_service),
    settings: Settings = Depends(settings_dependency),
) -> RagResponse:
    if request.top_k > settings.max_top_k:
        raise ValueError(f"top_k must not exceed {settings.max_top_k}")
    return service.answer(request.question, request.document_ids, request.top_k)
