from fastapi import APIRouter

from app.api.v1.endpoints import agents, documents, evaluations, health, rag

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["Health"])
api_router.include_router(documents.router, prefix="/documents", tags=["Documents"])
api_router.include_router(rag.router, prefix="/rag", tags=["RAG"])
api_router.include_router(agents.router, prefix="/agents", tags=["Agents"])
api_router.include_router(evaluations.router, prefix="/evaluations", tags=["Evaluations"])
