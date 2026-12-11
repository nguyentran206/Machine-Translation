"""Offline reference-based evaluation; keeps dataset/model provenance in output."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path, help="JSON with predictions and references arrays")
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--dataset-id", required=True)
    parser.add_argument("--split", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    predictions, references = data["predictions"], data["references"]
    if not predictions or len(predictions) != len(references):
        raise ValueError("predictions and references must have equal non-zero lengths")
    import sacrebleu
    from rouge_score import rouge_scorer
    bleu = sacrebleu.corpus_bleu(predictions, [references]).score
    chrf = sacrebleu.corpus_chrf(predictions, [references]).score
    scorer = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)
    rouge_l = sum(scorer.score(ref, pred)["rougeL"].fmeasure for pred, ref in zip(predictions, references))/len(predictions)
    result = {"model_id":args.model_id,"model_revision":args.revision,"dataset_id":args.dataset_id,
              "split":args.split,"sample_count":len(predictions),"timestamp":datetime.now(timezone.utc).isoformat(),
              "implementation":{"sacrebleu":sacrebleu.__version__,"rouge_score":"runtime package version"},
              "metrics":{"bleu":bleu,"chrf":chrf,"rougeL":rouge_l}}
    args.output.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
