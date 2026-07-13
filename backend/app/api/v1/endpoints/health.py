from fastapi import APIRouter, Depends

from app.api.dependencies import settings_dependency
from app.core.config import Settings
from app.schemas.common import HealthResponse

router = APIRouter()


@router.get("", response_model=HealthResponse)
def health(settings: Settings = Depends(settings_dependency)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        dependencies={
            "supabase": "ok" if settings.supabase_url and settings.supabase_service_role_key else "not_configured",
            "pinecone": "ok"
            if settings.pinecone_api_key and (settings.pinecone_index_host or settings.pinecone_index_name)
            else "not_configured",
            "llm": "configured" if settings.openai_api_key and settings.chat_model else "not_configured",
        },
    )
