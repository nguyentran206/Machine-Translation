# ViT5 Translation Model Card (historical source, corrected claims)

## Summary

The public [ViT5 Translation v2.3](https://huggingface.co/nguyentran206/vit5-translation-vi2en-v2.3) page identifies a Vietnamese–English sequence-to-sequence checkpoint based on VietAI ViT5-base and lists the mix-en-vi-500k dataset. Its page provides Transformers loading instructions and indicates about 0.2B parameters. A public listing does not itself establish service deployment or tested inference in this application.

## Intended use and limitations

Research and general Vietnamese-to-English translation with human review. Performance can vary by domain, terminology, sentence length, ambiguity, named entities, and tone. Do not rely on it for safety-critical or professional decisions without qualified review. Avoid entering sensitive personal or confidential text.

## Training and data

Repository notebooks document SFT and DPO experiments. The model page lists a two-stage SFT/DPO description, but the checked-in DPO code does not preserve enough configuration to reproduce or independently verify the stated process. Synthetic data is described in the legacy README as machine-generated; model/version and retained counts need confirmation. The exact relationship between the v2.3 public checkpoint and the six notebook experiment checkpoints is not established.

## Evaluation

See [`experiment-evidence.md`](experiment-evidence.md). Do not attribute ambiguous DPO metrics to DPO. LLM-based scores are judge outputs, not human annotations, and should not be interpreted as objective quality measurements.

## Licensing

The model page and legacy model card state Apache-2.0. Verify dataset and synthetic-data license compatibility independently before redistribution or commercial use; this repository does not establish compatibility.

## Suggested loading

```python
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

repo_id = "nguyentran206/vit5-translation-vi2en-v2.3"
tokenizer = AutoTokenizer.from_pretrained(repo_id)
model = AutoModelForSeq2SeqLM.from_pretrained(repo_id)
```

The application adds the notebook-observed `vi_en: ` task prefix and uses bounded generation settings. The final deployed revision should be pinned after a verified load/smoke test.
