import re
from typing import Any

import httpx
import pandas as pd

from app.config import settings
from app.schemas.ai import ChatResponse, ExplanationResponse
from app.services import analytics_service, optimization_service
from app.services import ml_service as ml_service_module
from app.services.data_processing import load_usage_dataframe
from app.services.ml_service import ModelNotTrainedError

STATUS_CHECK_TIMEOUT = 2.5
# qwen2.5:7b runs CPU-only on typical dev hardware here. Generation itself
# is fast (~10s), but *prompt processing* of our JSON-context system prompt
# is the real cost — measured at ~130s for a ~3,000-token context on this
# hardware. 90s was not enough headroom and caused frequent, misleading
# "Ollama unavailable" errors on requests Ollama was still actively working
# on. 240s gives comfortable margin above the measured worst case.
CHAT_TIMEOUT = 240.0

SYSTEM_PROMPT = """You are a cloud cost analysis assistant embedded in the \
CloudTrim platform. All figures in CONTEXT below were computed \
by the backend from real usage records, trained ML models, and a rule-based \
optimization engine - never by you.

Rules you must follow:
- Answer using ONLY the facts in CONTEXT. Never invent, estimate, or guess \
any cost, savings, utilization, or resource figures that are not explicitly \
present in CONTEXT.
- If the answer requires a fact that is not in CONTEXT, say plainly that you \
don't have that data, instead of guessing.
- Be concise (a few sentences, or a short list). Cite exact figures from \
CONTEXT when relevant.
- All currency figures are in Indian Rupees (INR, written as Rs. or INR).

CONTEXT (JSON):
{context_json}
"""

RECOMMENDATION_PROMPT = """You are a cloud cost analysis assistant. Explain, \
in plain language for a non-technical stakeholder, why the recommendation \
below makes sense and what its impact is. Use ONLY the numbers given in \
CONTEXT - never invent or round differently than shown. Keep it to 2-4 \
sentences. Currency is Indian Rupees.

CONTEXT (JSON):
{context_json}
"""

RESOURCE_MENTION_PATTERN = re.compile(r"\b(vm|storage|database|db|sql|cosmos)[\s\-_]?(\d+)\b", re.IGNORECASE)
RESOURCE_TYPE_ALIASES = {
    "vm": "vm",
    "storage": "storage",
    "database": "database",
    "db": "database",
    "sql": "database",
    "cosmos": "database",
}


class OllamaUnavailableError(RuntimeError):
    pass


class ResourceNotFoundError(ValueError):
    pass


def find_resource_mention(question: str, resource_ids: list[str]) -> str | None:
    """Looks for a mention like 'VM-17' or 'database 5' in the question and
    matches it to a real resource_id (e.g. 'vm-0017-a1b2c3') by comparing the
    numeric segment, so the assistant can ground its answer in that specific
    resource's real data."""
    match = RESOURCE_MENTION_PATTERN.search(question)
    if not match:
        return None

    prefix = RESOURCE_TYPE_ALIASES.get(match.group(1).lower())
    if prefix is None:
        return None

    number = int(match.group(2))
    for resource_id in resource_ids:
        parts = resource_id.split("-")
        if len(parts) >= 2 and parts[0] == prefix:
            try:
                if int(parts[1]) == number:
                    return resource_id
            except ValueError:
                continue
    return None


def _mentioned_resource_context(df: pd.DataFrame, resource_id: str, recommendations: list) -> dict[str, Any]:
    rows = df[df["resource_id"] == resource_id]
    matching_recs = [r.model_dump() for r in recommendations if r.resource_id == resource_id]

    return {
        "resource_id": resource_id,
        "service": rows["service"].iloc[0],
        "region": rows["region"].iloc[0],
        "instance_type": rows["instance_type"].iloc[0],
        "avg_cpu_utilization_pct": round(float(rows["cpu_utilization"].mean()), 2),
        "avg_memory_utilization_pct": round(float(rows["memory_utilization"].mean()), 2),
        "avg_daily_cost_inr": round(float(rows["cost"].mean()), 2),
        "days_observed": int(len(rows)),
        "recommendation": matching_recs[0]
        if matching_recs
        else "No recommendation - utilization is within a healthy range for this resource.",
    }


def build_chat_context(question: str) -> dict[str, Any]:
    df = load_usage_dataframe()
    if df.empty:
        return {"error": "No usage data has been ingested yet."}

    monthly_trend = analytics_service.compute_cost_trend(df, "monthly")
    service_breakdown = analytics_service.compute_cost_breakdown(df, "service")
    recommendations = optimization_service.generate_recommendations(df)
    optimization_summary = optimization_service.compute_optimization_summary(
        recommendations, total_resources_analyzed=df["resource_id"].nunique()
    )

    context: dict[str, Any] = {
        "dataset_summary": {
            "total_records": int(len(df)),
            "total_resources": int(df["resource_id"].nunique()),
            "date_range_start": df["timestamp"].min().strftime("%Y-%m-%d"),
            "date_range_end": df["timestamp"].max().strftime("%Y-%m-%d"),
            "total_cost_inr": round(float(df["cost"].sum()), 2),
        },
        "monthly_cost_trend": [p.model_dump() for p in monthly_trend],
        "cost_by_service": [b.model_dump() for b in service_breakdown],
        "optimization_summary": optimization_summary.model_dump(),
        "top_recommendations": [r.model_dump() for r in recommendations[:5]],
    }

    if len(monthly_trend) >= 2 and monthly_trend[-2].cost:
        change_pct = (monthly_trend[-1].cost - monthly_trend[-2].cost) / monthly_trend[-2].cost * 100
        context["latest_month_over_month_change_pct"] = round(change_pct, 1)

    try:
        anomalies = ml_service_module.get_anomalies(limit=5)
        context["top_anomalies"] = [a.model_dump() for a in anomalies]
    except ModelNotTrainedError:
        context["top_anomalies"] = "Anomaly detection model has not been trained yet."

    try:
        forecast = ml_service_module.get_forecast(horizon_days=30)
        future_points = [p for p in forecast.points if p.actual_cost is None and p.forecast_cost is not None]
        context["forecast_next_30_days_total_inr"] = round(
            sum(p.forecast_cost or 0 for p in future_points), 2
        )
        context["forecast_holdout_mape_pct"] = forecast.metrics.mape
    except ModelNotTrainedError:
        context["forecast"] = "Forecast model has not been trained yet."

    mentioned_id = find_resource_mention(question, df["resource_id"].unique().tolist())
    if mentioned_id:
        context["mentioned_resource"] = _mentioned_resource_context(df, mentioned_id, recommendations)

    return context


def build_explanation_context(resource_id: str) -> dict[str, Any]:
    df = load_usage_dataframe()
    if df.empty or resource_id not in df["resource_id"].unique():
        raise ResourceNotFoundError(f"Unknown resource_id '{resource_id}'.")

    recommendations = optimization_service.generate_recommendations(df)
    return {"resource": _mentioned_resource_context(df, resource_id, recommendations)}


async def is_ollama_available() -> bool:
    try:
        async with httpx.AsyncClient(timeout=STATUS_CHECK_TIMEOUT) as client:
            response = await client.get(f"{settings.ollama_base_url}/api/tags")
            return response.status_code == 200
    except httpx.HTTPError:
        return False


async def _call_ollama(system_prompt: str, user_message: str) -> str:
    try:
        async with httpx.AsyncClient(timeout=CHAT_TIMEOUT) as client:
            response = await client.post(
                f"{settings.ollama_base_url}/api/chat",
                json={
                    "model": settings.ollama_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                    "stream": False,
                    "options": {"temperature": 0.2, "num_predict": 350},
                    # Keep the model loaded between requests so a user asking
                    # a follow-up question doesn't pay a reload penalty on
                    # top of already-slow CPU prompt processing.
                    "keep_alive": "30m",
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["message"]["content"].strip()
    except httpx.TimeoutException as exc:
        raise OllamaUnavailableError(
            f"Ollama at {settings.ollama_base_url} didn't respond within {CHAT_TIMEOUT:.0f}s. "
            "It's likely still processing (local CPU inference can be slow for a large "
            "question context) rather than down - try again, or ask a shorter question."
        ) from exc
    except httpx.HTTPError as exc:
        raise OllamaUnavailableError(
            f"Could not reach Ollama at {settings.ollama_base_url}. "
            f"Make sure Ollama is running and the '{settings.ollama_model}' model is pulled."
        ) from exc
    except (KeyError, ValueError) as exc:
        raise OllamaUnavailableError("Ollama returned an unexpected response format.") from exc


async def generate_chat_response(question: str) -> ChatResponse:
    context = build_chat_context(question)
    system_prompt = SYSTEM_PROMPT.format(context_json=_to_json(context))
    answer = await _call_ollama(system_prompt, question)
    return ChatResponse(answer=answer, model=settings.ollama_model, context=context)


async def generate_recommendation_explanation(resource_id: str) -> ExplanationResponse:
    context = build_explanation_context(resource_id)
    system_prompt = RECOMMENDATION_PROMPT.format(context_json=_to_json(context))
    answer = await _call_ollama(
        system_prompt, f"Explain the recommendation for resource {resource_id}."
    )
    return ExplanationResponse(
        resource_id=resource_id, explanation=answer, model=settings.ollama_model, context=context
    )


def _to_json(context: dict[str, Any]) -> str:
    import json

    # Compact (no pretty-printing whitespace) rather than indent=2: the
    # model doesn't need indentation to parse JSON, and on CPU-only
    # inference every extra token in the prompt costs real time - this
    # alone cuts the serialized context by roughly a quarter.
    return json.dumps(context, default=str, separators=(",", ":"))
