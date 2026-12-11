from fastapi import APIRouter, HTTPException

from app.config import settings
from app.schemas.ai import AiStatus, ChatRequest, ChatResponse, ExplanationResponse
from app.services import llm_service

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/status", response_model=AiStatus)
async def get_ai_status():
    available = await llm_service.is_ollama_available()
    return AiStatus(available=available, model=settings.ollama_model, base_url=settings.ollama_base_url)


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        return await llm_service.generate_chat_response(request.question)
    except llm_service.OllamaUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/explain/{resource_id}", response_model=ExplanationResponse)
async def explain_recommendation(resource_id: str):
    try:
        return await llm_service.generate_recommendation_explanation(resource_id)
    except llm_service.ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except llm_service.OllamaUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
