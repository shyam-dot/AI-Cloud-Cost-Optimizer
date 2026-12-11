from typing import Any

from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    answer: str
    model: str
    context: dict[str, Any]


class ExplanationResponse(BaseModel):
    resource_id: str
    explanation: str
    model: str
    context: dict[str, Any]


class AiStatus(BaseModel):
    available: bool
    model: str
    base_url: str
