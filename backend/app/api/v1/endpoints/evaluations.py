from typing import Any, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Response

from app.api.dependencies import get_evaluation_repository, get_evaluation_service, settings_dependency
from app.core.config import Settings
from app.core.exceptions import DocumentNotFoundError
from app.schemas.evaluations import EvaluationRequest
from app.services.evaluation_service import EvaluationService
from app.services.rag_system_service import (
    COMMON_EMBEDDING_DIMENSIONS,
    SUPPORTED_EMBEDDING_MODELS,
    default_rag_systems,
)

router = APIRouter()


@router.post("/run", status_code=201)
def run(request: EvaluationRequest, service: EvaluationService = Depends(get_evaluation_service)) -> dict[str, UUID]:
    return {"id": service.enqueue(request)}


@router.get("/systems/configuration")
def systems(settings: Settings = Depends(settings_dependency)) -> dict[str, object]:
    return {
        "systems": [system.to_dict() for system in default_rag_systems()],
        "embedding_models": list(SUPPORTED_EMBEDDING_MODELS),
        "embedding_dimensions": list(COMMON_EMBEDDING_DIMENSIONS),
        "chat_models": settings.evaluation_chat_models,
    }


@router.get("")
def list_runs(repository: Any = Depends(get_evaluation_repository)) -> list[dict[str, Any]]:
    return cast(list[dict[str, Any]], repository.list_runs())


@router.get("/{evaluation_run_id}")
def get_run(evaluation_run_id: UUID, repository: Any = Depends(get_evaluation_repository)) -> dict[str, Any]:
    result = repository.get_run(evaluation_run_id)
    if not result:
        raise DocumentNotFoundError("Evaluation run not found.")
    return cast(dict[str, Any], result)


@router.delete("/{evaluation_run_id}", status_code=204)
def delete_run(evaluation_run_id: UUID, repository: Any = Depends(get_evaluation_repository)) -> Response:
    if not repository.delete_run(evaluation_run_id):
        raise DocumentNotFoundError("Evaluation run not found.")
    return Response(status_code=204)
