"""Offline integration checks using a temporary dataset and synthetic inputs."""

from unittest.mock import Mock, patch

import numpy as np
import pytest
from fastapi.testclient import TestClient

from api import create_app
from config import settings
from data_loaders import CounselingDataLoader


@pytest.fixture
def sample_data(tmp_path):
    path = tmp_path / "sample.jsonl"
    path.write_text('{"Context":"red","Response":"first"}\n{"Context":"blue","Response":"second"}\n')
    return path


def test_similarity_search(sample_data):
    loader = CounselingDataLoader(sample_data)
    model = Mock()
    model.encode.side_effect = [
        np.array([[0.0, 1.0]]),
        np.array([[1.0, 0.0], [0.0, 1.0]]),
    ]
    result = loader.search_by_similarity("query", model, max_results=1)
    assert result == [{"Context": "blue", "Response": "second"}]


def test_survey_contract(sample_data, monkeypatch):
    monkeypatch.setattr(settings, "counseling_data_path", sample_data)
    monkeypatch.setattr(settings, "sentiment_data_path", sample_data.parent)
    monkeypatch.setattr(settings, "diagnosis_data_path", sample_data.parent)
    monkeypatch.setattr(settings, "anthropic_api_key", "offline-test")
    monkeypatch.setattr(settings, "enable_sms_alerts", False)
    with patch("sentence_transformers.SentenceTransformer") as encoder:
        app = create_app()
        encoder.assert_called_once_with(settings.embedding_model)
        assert app.state.agent.embeddings_model is encoder.return_value

    survey = {
        "medication_taken": True,
        "mood_rating": 7,
        "sleep_quality": 7,
        "physical_activity": 7,
        "thoughts": "Test entry",
    }
    response = {
        "message": "Example response",
        "recommendations": [],
        "risk_level": "low",
        "key_concerns": [],
        "provider_contacted": False,
    }
    with TestClient(app) as client, patch.object(
        app.state.agent, "analyze_survey", return_value=response
    ) as analyze:
        assert client.get("/").status_code == 200
        invalid = {**survey, "mood_rating": 11}
        assert client.post("/api/analyze-survey", json=invalid).status_code == 422
        analyze.assert_not_called()
        result = client.post("/api/analyze-survey", json=survey)
        assert result.status_code == 200
        assert result.json() == response
        analyze.assert_called_once_with(**survey)
