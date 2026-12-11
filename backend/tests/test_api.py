import json
from pathlib import Path
from fastapi.testclient import TestClient
from app import main as main_module
from app.main import app

client = TestClient(app)


def test_health_and_registry():
    assert client.get("/health/live").json()["status"] == "ok"
    models = client.get("/api/v1/models").json()["models"]
    assert any(model["id"] == "published-vit5-v2.3" for model in models)
    assert len(client.get("/api/v1/experiments").json()["experiments"]) == 6


def test_empty_and_unavailable_inputs():
    assert client.post("/api/v1/translate", json={"text":"  ","model_id":"published-vit5-v2.3"}).status_code == 422
    response = client.post("/api/v1/translate", json={"text":"Xin chào","model_id":"missing"})
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "invalid_model_id"
    disabled = client.post("/api/v1/translate", json={"text":"Xin chào","model_id":"vit5-200k-sft"})
    assert disabled.status_code == 503


def test_generation_limits_are_validated():
    response = client.post("/api/v1/translate", json={"text":"Xin chào","model_id":"published-vit5-v2.3","generation":{"num_beams":0}})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "validation_error"


def test_compare_keeps_partial_failures():
    response = client.post("/api/v1/compare", json={"text":"Xin chào","model_ids":["vit5-200k-sft","missing"]})
    assert response.status_code == 200
    assert len(response.json()["results"]) == 2
    assert all(item["status"] == "failed" for item in response.json()["results"])


def test_successful_translation_is_not_persisted_in_telemetry(monkeypatch):
    monkeypatch.setattr(main_module.translator, "translate", lambda text, model_id, generation: {
        "translation":"Hello there","device":"cpu","input_tokens":4,"output_tokens":2,
        "inference_ms":10.0,"model_load_ms":0.0,"cold_start":False,"truncated":False,
        "model_revision":"test","empty_output":False,
    })
    response=client.post("/api/v1/translate",json={"text":"Xin chào","model_id":"published-vit5-v2.3"})
    assert response.status_code==200 and response.json()["translation"]=="Hello there"
    event=main_module.store.events[-1]
    assert "translation" not in event and "source_text" not in event


def test_summary_empty_shape():
    summary = client.get("/api/v1/metrics/summary").json()
    assert "sample_count" in summary and summary["storage"] == "temporary_in_memory"


def test_registry_json_contains_six_experiments():
    root = Path(__file__).resolve().parents[2]
    data = json.loads((root / "data" / "experiments.json").read_text(encoding="utf-8"))
    assert len(data["experiments"]) == 6
    assert all("id" in item and "evaluation" in item for item in data["experiments"])
