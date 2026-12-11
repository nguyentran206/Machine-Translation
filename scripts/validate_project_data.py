"""Validate JSON registries and the checked-in preference dataset without training."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
EXPECTED={"vit5-200k-sft","vit5-200k-synthetic-sft","vit5-400k-sft","vit5-400k-synthetic-sft","vit5-400k-dpo","vit5-400k-synthetic-dpo"}
ALLOWED_EVIDENCE={"VERIFIED","USER_CONFIRMED","INFERRED","NOT_AVAILABLE","CONFLICTING"}


def validate() -> dict:
    experiments=json.loads((ROOT/"data/experiments.json").read_text(encoding="utf-8"))["experiments"]
    ids=[item["id"] for item in experiments]
    if len(ids)!=len(set(ids)) or set(ids)!=EXPECTED:
        raise ValueError("Experiment registry must contain the six unique required IDs")
    for item in experiments:
        evaluation=item["evaluation"]
        if evaluation.get("status") not in {"VERIFIED","CONFLICTING","NOT_AVAILABLE"}:
            raise ValueError(f"Invalid evaluation status: {item['id']}")
        for key in ("bleu","chrf","rougeL","perplexity","llm_score"):
            value=evaluation.get(key)
            if value is not None and (not isinstance(value,(int,float)) or value!=value):
                raise ValueError(f"Metric must be numeric or null: {item['id']} {key}")
    models=json.loads((ROOT/"data/models.json").read_text(encoding="utf-8"))["models"]
    model_ids=[model["id"] for model in models]
    if len(model_ids)!=len(set(model_ids)):
        raise ValueError("Model IDs must be unique")
    if not EXPECTED.issubset(set(model_ids)):
        raise ValueError("Model registry must include a record for each of the six experiments")
    for model in models:
        if model.get("live_inference_enabled") and not model.get("repo_id"):
            raise ValueError(f"Live model has no repository: {model['id']}")
    examples=json.loads((ROOT/"data/translation_examples.json").read_text(encoding="utf-8"))
    if not isinstance(examples,list) or any(not item.get("source") for item in examples):
        raise ValueError("Translation examples must have non-empty sources")
    preference_count=0
    with (ROOT/"DPO/dpo_data_filtered.jsonl").open(encoding="utf-8") as source:
        for line_number,line in enumerate(source,1):
            if not line.strip():
                continue
            row=json.loads(line)
            if not all(isinstance(row.get(key),str) and row[key].strip() for key in ("prompt","chosen","rejected")):
                raise ValueError(f"Invalid preference row at line {line_number}")
            preference_count+=1
    report=json.loads((ROOT/"data/notebook_extraction_report.json").read_text(encoding="utf-8"))
    if report.get("missing_notebooks") or report.get("registry_validation_errors"):
        raise ValueError("Notebook extraction report is missing sources or has registry errors")
    return {"experiments":len(experiments),"models":len(models),"translation_examples":len(examples),"preference_pairs":preference_count,"notebooks":len(report["notebooks"])}


if __name__=="__main__":
    print(json.dumps(validate(),sort_keys=True))
