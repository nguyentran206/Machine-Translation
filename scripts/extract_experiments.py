"""Extract saved metric-like values from research notebooks without executing them."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

NOTEBOOKS = [
    "mt_nonsythetic_vi_en_data200k.ipynb",
    "mt_sythetic_vi_en_data200k.ipynb",
    "mt_nonsythetic_vi_en_data400k.ipynb",
    "mt_sythetic_vi_en_data400k.ipynb",
    "DPO/dpo_mt_nonsythetic_vi_en_data400k_final.ipynb",
    "DPO/dpo_mt_sythetic_vi_en_data400k_final.ipynb",
]
EXPERIMENT_IDS = {
    "vit5-200k-sft", "vit5-200k-synthetic-sft", "vit5-400k-sft",
    "vit5-400k-synthetic-sft", "vit5-400k-dpo", "vit5-400k-synthetic-dpo",
}
PATTERNS = {
    "bleu": re.compile(r"BLEU:\s*\{'score':\s*([0-9.eE+-]+)"),
    "chrf": re.compile(r"chrF:\s*\{'score':\s*([0-9.eE+-]+)"),
    "rougeL": re.compile(r"'rougeL':\s*(?:np\.float64\()?([0-9.eE+-]+)"),
    "perplexity": re.compile(r"Test Perplexity:\s*([0-9.eE+-]+)"),
    "llm_score": re.compile(r"LLM-based Score:\s*([0-9.eE+-]+|nan)", re.I),
}


def extract(path: Path, display_path: str | None = None) -> dict:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    found = []
    for index, cell in enumerate(notebook.get("cells", [])):
        source = "".join(cell.get("source", []))
        output_parts = []
        for output in cell.get("outputs", []):
            if "text" in output:
                output_parts.append("".join(output["text"]))
            data = output.get("data", {})
            if "text/plain" in data:
                output_parts.append("".join(data["text/plain"]))
        output = "\n".join(output_parts)
        metrics = {}
        for name, pattern in PATTERNS.items():
            match = pattern.search(output)
            if match:
                raw = match.group(1)
                metrics[name] = None if raw.lower() == "nan" else float(raw)
        if metrics:
            found.append({"cell": index, "source_excerpt": source[:180], "metrics": metrics})
    return {"notebook": display_path or str(path).replace("\\", "/"), "metrics": found}


def validate_registry(path: Path) -> list[str]:
    registry = json.loads(path.read_text(encoding="utf-8"))
    experiments = registry.get("experiments")
    if not isinstance(experiments, list):
        return ["registry.experiments must be a list"]
    identifiers = [item.get("id") for item in experiments if isinstance(item, dict)]
    errors = []
    if len(identifiers) != len(set(identifiers)):
        errors.append("experiment IDs must be unique")
    missing = EXPERIMENT_IDS - set(identifiers)
    unexpected = set(identifiers) - EXPERIMENT_IDS
    if missing:
        errors.append(f"missing experiment IDs: {sorted(missing)}")
    if unexpected:
        errors.append(f"unexpected experiment IDs: {sorted(unexpected)}")
    for item in experiments:
        item_id = item.get("id", "<unknown>") if isinstance(item, dict) else "<unknown>"
        evaluation = item.get("evaluation") if isinstance(item, dict) else None
        if not isinstance(evaluation, dict):
            errors.append(f"{item_id}: evaluation must be an object")
            continue
        for metric in ("bleu", "chrf", "rougeL", "perplexity", "llm_score"):
            value = evaluation.get(metric)
            if value is not None and not isinstance(value, (int, float)):
                errors.append(f"{item_id}: {metric} must be numeric or null")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--registry", type=Path, help="Curated experiment registry to validate")
    args = parser.parse_args()
    results = [extract(args.root / name, name) for name in NOTEBOOKS if (args.root / name).exists()]
    missing = sorted(set(NOTEBOOKS) - {item["notebook"] for item in results})
    registry_path = args.registry or (args.root / "data" / "experiments.json")
    validation_errors = validate_registry(registry_path) if registry_path.exists() else [f"registry not found: {registry_path}"]
    try:
        registry_label = registry_path.resolve().relative_to(args.root.resolve()).as_posix()
    except ValueError:
        registry_label = registry_path.name
    payload = {"notebooks": results, "missing_notebooks": missing,
               "registry": registry_label, "registry_validation_errors": validation_errors}
    rendered = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 1 if missing or validation_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
