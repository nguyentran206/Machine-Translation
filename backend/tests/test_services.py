import contextlib
import sys
import types
from pathlib import Path
from unittest.mock import patch

import pytest

from app.monitoring.store import EventStore
from app.monitoring.supabase import SupabaseWriter
from app.services.model_manager import ModelManager
from app.services.translation import TranslationService

ROOT = Path(__file__).resolve().parents[2]


def test_model_registry_is_allowlisted_and_cached():
    class FakeModel:
        def to(self, device):
            self.device = device
            return self
        def eval(self):
            return self
    class FakeCuda:
        @staticmethod
        def is_available(): return False
        @staticmethod
        def empty_cache(): pass
    class FakeTorch(types.ModuleType):
        cuda = FakeCuda()
    class FakeTokenizer:
        pass
    fake_torch = FakeTorch("torch")
    fake_transformers = types.ModuleType("transformers")
    fake_transformers.AutoTokenizer = types.SimpleNamespace(from_pretrained=lambda *a, **k: FakeTokenizer())
    fake_transformers.AutoModelForSeq2SeqLM = types.SimpleNamespace(from_pretrained=lambda *a, **k: FakeModel())
    manager = ModelManager(str(ROOT / "data" / "models.json"), 1)
    with patch.dict(sys.modules, {"torch":fake_torch,"transformers":fake_transformers}):
        first = manager.load("published-vit5-v2.3")
        second = manager.load("published-vit5-v2.3")
    assert first[3] >= 0 and first[4] is True
    assert second[3] == 0 and second[4] is False
    assert manager.list_models()[0]["loaded"] is True


def test_translation_prefix_and_token_limit():
    class FakeTensor:
        shape = (1, 65)
        def to(self, device): return self
    class FakeTokenizer:
        received = None
        def __call__(self, value, **kwargs):
            self.received = value
            return types.SimpleNamespace(input_ids=FakeTensor())
    class FakeManager:
        def metadata(self, _): return {"task_prefix":"vi_en: ","max_source_tokens":64}
        def load(self, _): return object(), tokenizer, "cpu", 1.0, True
    tokenizer=FakeTokenizer()
    service=TranslationService(FakeManager())
    fake_torch=types.ModuleType("torch")
    fake_torch.inference_mode=contextlib.nullcontext
    with patch.dict(sys.modules,{"torch":fake_torch}):
        with pytest.raises(ValueError,match="64-token"):
            service.translate("xin chào","allowlisted",{"num_beams":4,"max_new_tokens":64})
    assert tokenizer.received == "vi_en: xin chào"


def test_event_aggregation_and_empty_state():
    store=EventStore(10)
    assert store.summary()["sample_count"] == 0
    store.add({"model_id":"m","status":"success","total_latency_ms":100,"cold_start":True,"inference_ms":50,"output_tokens":10,"truncated":False,"empty_output":False})
    store.add({"model_id":"m","status":"failed","total_latency_ms":200,"cold_start":False,"inference_ms":None,"output_tokens":None,"truncated":False,"empty_output":False})
    result=store.summary("m")
    assert result["sample_count"] == 2 and result["successes"] == 1
    assert result["error_rate"] == .5 and result["latency_p50_ms"] == 100
    assert result["cold_start_count"] == 1 and result["output_tokens_per_second"] == 200


def test_unconfigured_telemetry_storage_is_non_blocking():
    writer=SupabaseWriter("","")
    assert writer.submit("inference_events",{"status":"success"}) is False
