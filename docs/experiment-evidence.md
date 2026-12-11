# Experiment evidence registry

Notebook cells below were inspected from saved JSON notebooks. Metrics are preserved without cross-run normalization. `null` means unavailable or not safe to attribute.

| Experiment | Evidence | Observed result | Status / caveat |
|---|---|---|---|
| `vit5-200k-sft` | `mt_nonsythetic_vi_en_data200k.ipynb`, cell 4 | Source split: train 203,272; test 25,409; valid 25,409. | VERIFIED |
| `vit5-200k-sft` | same notebook, cell 78 | lr 1e-4; 10 epochs; train/eval batch 32; accumulation 2; input/target max 64; fp16; gradient checkpointing. | VERIFIED config in notebook; exact run provenance not complete |
| `vit5-200k-sft` | same notebook, cells 82–83 | BLEU 66.5137; chrF 78.5580; ROUGE-L 0.8401; test perplexity 6.1610. | VERIFIED saved output; sample count/split fingerprint unavailable |
| `vit5-200k-synthetic-sft` | `mt_sythetic_vi_en_data200k.ipynb`, cell 56 | Saved split counts 208,095 / 25,396 / 25,402 (train/valid/test). | VERIFIED |
| `vit5-200k-synthetic-sft` | same notebook, cells 92, 96–97 | Same SFT config as 200K SFT; BLEU 66.4596; chrF 78.5665; ROUGE-L 0.8394; test perplexity 6.1332. | VERIFIED saved output |
| `vit5-400k-sft` | `mt_nonsythetic_vi_en_data400k.ipynb`, cells 4, 7 | Source 495,942 train + 55,105 validation; train split seed 42 yields 446,347 train + 49,595 test, validation 55,105. | VERIFIED |
| `vit5-400k-sft` | same notebook, cells 82, 80, 85 | lr 1e-4; 3 epochs; batch 16; accumulation 2; BLEU 38.8679; chrF 60.6890; ROUGE-L 0.6228; perplexity 10.8690. | VERIFIED saved output; cell 80 metric corpus length aligns with a large test set, but exact sample count is not printed |
| `vit5-400k-sft` | same notebook, cells 91, 95; `Report_NLP_Endterm.pdf`, §4.2.2.4, printed p. 60 | LLM-based score 7.215; sample loop selects 200 examples. Report identifies Gemini 2.5 Flash, with adequacy, fluency, and faithfulness scored on a 0–10 scale. | VERIFIED saved output; model-graded, not human; exact prompt and run configuration unavailable |
| `vit5-400k-synthetic-sft` | `mt_sythetic_vi_en_data400k.ipynb`, cell 59 | Saved processed split counts 437,182 / 54,007 / 48,569. | VERIFIED |
| `vit5-400k-synthetic-sft` | same notebook, cells 99, 97, 102 | lr 1e-4; 3 epochs; batch 16; accumulation 2; BLEU 38.8525; chrF 60.6919; ROUGE-L 0.6230; perplexity 10.8584. | VERIFIED output; metric sample count not explicitly printed |
| `vit5-400k-synthetic-sft` | same notebook, cells 116, 111; `Report_NLP_Endterm.pdf`, §4.2.2.4, printed pp. 60–61 | LLM-based score 7.3; selects 100 examples. Report identifies Gemini 2.5 Flash, with adequacy, fluency, and faithfulness scored on a 0–10 scale. | VERIFIED output; model-graded, not human; exact prompt and run configuration unavailable |
| `vit5-400k-dpo` | `DPO/dpo_mt_nonsythetic_vi_en_data400k_final.ipynb`, cell 87 | TRL `DPOTrainer`; policy initialized from `tnguyen20604/machine-translation-v1-data400k`; JSONL prompt/chosen/rejected; only output_dir set in visible `DPOConfig`. | VERIFIED code; major hyperparameters/version unknown |
| Both 400K DPO runs | `DPO/dpo_data_filtered.jsonl` | 4,712 non-empty JSONL records. | VERIFIED file line count; same file is loaded by both notebooks |
| `vit5-400k-dpo` | same notebook, cell 108 | BLEU 38.5988; chrF 60.7056; ROUGE-L 0.6221. | CONFLICTING attribution: no clearly identifiable before/after DPO evaluation protocol; exclude from controlled ablation |
| `vit5-400k-synthetic-dpo` | `DPO/dpo_mt_sythetic_vi_en_data400k_final.ipynb`, cell 82 | TRL `DPOTrainer`; policy initialized from `tnguyen20604/machine-translation-synthetic-data-v1-data400k`; same JSONL schema and only output_dir set. | VERIFIED code; major hyperparameters/version unknown |
| `vit5-400k-synthetic-dpo` | same notebook, cell 103 | BLEU 38.6133; chrF 60.7335; ROUGE-L 0.6222. | CONFLICTING attribution: exact output duplicates the synthetic SFT notebook metrics; excluded from DPO result claims |

## Comparable result cautions

- The two 200K metric cells report nearly the same test corpus token totals, but the exact evaluation identifiers and sample counts are not saved. The registry preserves their reported values; treat the comparison as suggestive, not a fully reproducible controlled ablation.
- 400K synthetic and non-synthetic SFT have different saved processed split sizes, and their source data preparation may differ. Do not claim a causal synthetic-data effect from raw differences alone.
- The DPO metric outputs cannot be safely attributed: the synthetic DPO notebook repeats the synthetic SFT metric output exactly. The app therefore displays DPO evaluation cells as unresolved rather than charting them as validated DPO gains.
- `nan` is not a score. The 200K original notebook's LLM evaluation output is explicitly excluded.

## Other extracted facts

- Dataset columns are normalized to English/Vietnamese and then `input_text` / `target_text` in notebook code. Vi→En training input uses `vi_en: `.
- Source/target tokenization uses max length 64 and truncation. Notebook preprocessing includes text cleanup and language checks; exact filter counts and full reproducible recipe differ between notebooks.
- The 400K split code uses `train_test_split(test_size=0.1, seed=42)` before preprocessing; this does not establish deduplication across all corpora.
- SFT uses Hugging Face Transformers `Seq2SeqTrainer`; optimizer/scheduler values not explicitly specified in active configs are not asserted.
- Saved checkpoint folders are uploaded in notebook cells, but upload output does not establish current repository visibility or revision for every experiment.
- Preference JSONL contains 4,712 non-empty records; reproduce with `Get-Content DPO/dpo_data_filtered.jsonl | Where-Object { $_.Trim() } | Measure-Object`. Do not infer sample count from its file size.

