import time
from app.services.model_manager import ModelManager


class TranslationService:
    def __init__(self, manager: ModelManager, max_source_tokens: int = 64):
        self.manager = manager
        self.max_source_tokens = max_source_tokens

    def translate(self, text: str, model_id: str, generation: dict) -> dict:
        metadata = self.manager.metadata(model_id)
        model, tokenizer, device, load_ms, cold = self.manager.load(model_id)
        import torch
        prompt = f"{metadata.get('task_prefix', '')}{text.strip()}"
        tokenized = tokenizer(prompt, return_tensors="pt", truncation=False)
        input_tokens = int(tokenized.input_ids.shape[-1])
        if input_tokens > min(self.max_source_tokens, int(metadata.get("max_source_tokens", 64))):
            raise ValueError("Input exceeds the model's 64-token training limit; shorten the text")
        tokenized = {key: value.to(device) for key, value in tokenized.items()}
        if device == "cuda":
            torch.cuda.synchronize()
        started = time.perf_counter()
        with torch.inference_mode():
            output = model.generate(**tokenized, num_beams=generation["num_beams"], max_new_tokens=generation["max_new_tokens"])
        if device == "cuda":
            torch.cuda.synchronize()
        inference_ms = (time.perf_counter() - started) * 1000
        translation = tokenizer.decode(output[0], skip_special_tokens=True).strip()
        return {"translation": translation, "device": device, "input_tokens": input_tokens,
                "output_tokens": int(output.shape[-1]), "inference_ms": round(inference_ms, 2),
                "model_load_ms": round(load_ms, 2), "cold_start": cold, "truncated": False,
                "model_revision": metadata.get("revision") or "main", "empty_output": not bool(translation)}
