from fastapi import APIRouter, Depends

from app.api.dependencies import get_agent_service
from app.schemas.agents import AgentRequest, AgentResponse
from app.services.agent_service import AgentService

router = APIRouter()


@router.post("/document-analyst", response_model=AgentResponse)
def analyze(request: AgentRequest, service: AgentService = Depends(get_agent_service)) -> AgentResponse:
    return service.run(request.question, request.document_ids, request.max_steps)
