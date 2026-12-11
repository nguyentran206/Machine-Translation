import json
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any


class ModelUnavailable(Exception):
    pass


class ModelManager:
    """Lazy allowlisted model loader. Transformers imports are delayed until inference."""

    def __init__(self, registry_path: str, max_loaded: int = 1):
        self.registry = json.loads(Path(registry_path).read_text(encoding="utf-8"))["models"]
        self.by_id = {item["id"]: item for item in self.registry}
        self.max_loaded = max(1, max_loaded)
        self.cache: OrderedDict[str, tuple[Any, Any, str]] = OrderedDict()
        self.lock = threading.RLock()

    def list_models(self) -> list[dict[str, Any]]:
        return [{**m, "loaded": m["id"] in self.cache} for m in self.registry]

    def metadata(self, model_id: str) -> dict[str, Any]:
        model = self.by_id.get(model_id)
        if model is None:
            raise KeyError(model_id)
        return model

    def load(self, model_id: str) -> tuple[Any, Any, str, float, bool]:
        with self.lock:
            if model_id in self.cache:
                model, tokenizer, device = self.cache.pop(model_id)
                self.cache[model_id] = (model, tokenizer, device)
                return model, tokenizer, device, 0.0, False
            metadata = self.metadata(model_id)
            if not metadata.get("live_inference_enabled") or not metadata.get("repo_id"):
                raise ModelUnavailable("This model is not enabled for live inference")
            started = time.perf_counter()
            try:
                import torch
                from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

                kwargs = {"revision": metadata["revision"]} if metadata.get("revision") else {}
                tokenizer = AutoTokenizer.from_pretrained(metadata["repo_id"], **kwargs)
                model = AutoModelForSeq2SeqLM.from_pretrained(metadata["repo_id"], **kwargs)
                device = "cuda" if torch.cuda.is_available() else "cpu"
                model.to(device)
                model.eval()
            except Exception as exc:
                raise ModelUnavailable("The configured checkpoint could not be loaded") from exc
            elapsed = (time.perf_counter() - started) * 1000
            while len(self.cache) >= self.max_loaded:
                _, (old_model, _, _) = self.cache.popitem(last=False)
                del old_model
                if device == "cuda":
                    torch.cuda.empty_cache()
            self.cache[model_id] = (model, tokenizer, device)
            return model, tokenizer, device, elapsed, True

    def unload_all(self) -> None:
        with self.lock:
            self.cache.clear()
        try:
            import gc
            import torch
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except ImportError:
            pass
