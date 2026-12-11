from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pandas as pd
import pytest

from app.services import llm_service

COMMON = {"network_in": 5.0, "network_out": 5.0, "storage_used": 100.0, "running_hours": 24.0}


def _rows(resource_id, service, region, resource_type, instance_type, cpu, memory, requests, cost, days=30):
    return [
        {
            "timestamp": pd.Timestamp("2026-01-01") + pd.Timedelta(days=d),
            "cloud_provider": "azure",
            "region": region,
            "service": service,
            "resource_id": resource_id,
            "resource_type": resource_type,
            "instance_type": instance_type,
            "cpu_utilization": cpu,
            "memory_utilization": memory,
            "request_count": requests,
            "cost": cost,
            **COMMON,
        }
        for d in range(days)
    ]


def _make_df():
    rows = []
    rows += _rows("vm-0017-abc123", "Virtual Machines", "eastus", "vm", "D8s_v5", cpu=12.0, memory=18.0, requests=5000, cost=31.6 * 24)
    rows += _rows("vm-0002-def456", "Virtual Machines", "eastus", "vm", "D4s_v5", cpu=55.0, memory=60.0, requests=20000, cost=15.8 * 24)
    return pd.DataFrame(rows)


RESOURCE_IDS = ["vm-0017-abc123", "vm-0002-def456", "storage-0005-ghi789", "database-0003-jkl012"]


def test_find_resource_mention_matches_hyphenated_form():
    assert llm_service.find_resource_mention("Why should VM-17 be rightsized?", RESOURCE_IDS) == "vm-0017-abc123"


def test_find_resource_mention_matches_no_hyphen_form():
    assert llm_service.find_resource_mention("what about vm17", RESOURCE_IDS) == "vm-0017-abc123"


def test_find_resource_mention_matches_storage_and_db_aliases():
    assert llm_service.find_resource_mention("is storage 5 wasting money", RESOURCE_IDS) == "storage-0005-ghi789"
    assert llm_service.find_resource_mention("db 3 status", RESOURCE_IDS) == "database-0003-jkl012"


def test_find_resource_mention_returns_none_when_not_found():
    assert llm_service.find_resource_mention("how much can I save overall?", RESOURCE_IDS) is None
    assert llm_service.find_resource_mention("what about vm-999", RESOURCE_IDS) is None


@patch("app.services.llm_service.load_usage_dataframe")
def test_build_chat_context_includes_core_sections(mock_load):
    mock_load.return_value = _make_df()
    context = llm_service.build_chat_context("How much can I save?")

    assert "dataset_summary" in context
    assert "monthly_cost_trend" in context
    assert "cost_by_service" in context
    assert "optimization_summary" in context
    assert "top_recommendations" in context
    assert context["dataset_summary"]["total_resources"] == 2


@patch("app.services.llm_service.load_usage_dataframe")
def test_build_chat_context_includes_mentioned_resource(mock_load):
    mock_load.return_value = _make_df()
    context = llm_service.build_chat_context("Why should VM-17 be rightsized?")

    assert "mentioned_resource" in context
    assert context["mentioned_resource"]["resource_id"] == "vm-0017-abc123"
    assert context["mentioned_resource"]["recommendation"] != "No recommendation - utilization is within a healthy range for this resource."


@patch("app.services.llm_service.load_usage_dataframe")
def test_build_explanation_context_unknown_resource_raises(mock_load):
    mock_load.return_value = _make_df()
    with pytest.raises(llm_service.ResourceNotFoundError):
        llm_service.build_explanation_context("vm-9999-doesnotexist")


@patch("app.services.llm_service.load_usage_dataframe")
def test_build_explanation_context_known_resource(mock_load):
    mock_load.return_value = _make_df()
    context = llm_service.build_explanation_context("vm-0017-abc123")
    assert context["resource"]["resource_id"] == "vm-0017-abc123"


@pytest.mark.asyncio
async def test_is_ollama_available_true_on_200():
    mock_response = MagicMock(status_code=200)
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.get = AsyncMock(return_value=mock_response)

    with patch("httpx.AsyncClient", return_value=mock_client):
        assert await llm_service.is_ollama_available() is True


@pytest.mark.asyncio
async def test_is_ollama_available_false_on_connection_error():
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.get = AsyncMock(side_effect=httpx.ConnectError("refused"))

    with patch("httpx.AsyncClient", return_value=mock_client):
        assert await llm_service.is_ollama_available() is False


@pytest.mark.asyncio
async def test_call_ollama_raises_unavailable_on_connection_error():
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.post = AsyncMock(side_effect=httpx.ConnectError("refused"))

    with patch("httpx.AsyncClient", return_value=mock_client):
        with pytest.raises(llm_service.OllamaUnavailableError):
            await llm_service._call_ollama("system", "question")


@pytest.mark.asyncio
async def test_call_ollama_returns_message_content():
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {"message": {"content": "  Real answer.  "}}
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.post = AsyncMock(return_value=mock_response)

    with patch("httpx.AsyncClient", return_value=mock_client):
        result = await llm_service._call_ollama("system", "question")
        assert result == "Real answer."


@pytest.mark.asyncio
@patch("app.services.llm_service.load_usage_dataframe")
async def test_generate_chat_response_end_to_end_with_mocked_ollama(mock_load):
    mock_load.return_value = _make_df()

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {"message": {"content": "You can save some money."}}
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.post = AsyncMock(return_value=mock_response)

    with patch("httpx.AsyncClient", return_value=mock_client):
        result = await llm_service.generate_chat_response("How much can I save?")

    assert result.answer == "You can save some money."
    assert result.model == llm_service.settings.ollama_model
    assert "optimization_summary" in result.context
