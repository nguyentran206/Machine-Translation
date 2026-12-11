# Repository audit

Audit date: 2026-12-10 (Asia/Bangkok)

## Scope inspected

- Root files: four supervised fine-tuning (SFT) notebooks, `README.md`, and `SyntheticDataChatGPT.json`.
- `DPO/`: both `_final` DPO notebooks and `dpo_data_filtered.jsonl`.
- No backend, frontend, Docker, CI, Supabase migration, environment template, or dependency manifest existed at audit time.
- The original notebooks and data files are retained in place.

## Evidence and confidence labels

- **VERIFIED** means present in a saved notebook cell output or repository file.
- **USER_CONFIRMED** means supplied in the project brief, but not independently proven by a saved artifact.
- **INFERRED** means suggested by code/configuration but not confirmed by a completed run.
- **NOT_AVAILABLE** means no reliable evidence was found in the inspected repository.
- **CONFLICTING** means saved outputs or code disagree and must not be silently reconciled.

## Findings

| Area | Finding | Status |
|---|---|---|
| Base model | Notebook code loads `VietAI/ViT5-base` with `AutoModelForSeq2SeqLM`; README uses `VietAI/vit5-base` casing. | VERIFIED |
| SFT framework | `transformers.Seq2SeqTrainer` and `Seq2SeqTrainingArguments` appear in the notebooks. | VERIFIED |
| 200K source | `harouzie/vi_en-translation`; saved DatasetDict shows 203,272 train, 25,409 test, 25,409 valid rows in one run. | VERIFIED |
| 400K source | `Eugenememe/mix-en-vi-500k`; saved source split shows 495,942 train and 55,105 validation. | VERIFIED |
| Dataset licensing | The current `harouzie/vi_en-translation` dataset page lists MIT. The current `Eugenememe/mix-en-vi-500k` page does not show a clear license. Kaggle synthetic page was inaccessible to the browser check. | VERIFIED current page / NOT_AVAILABLE upstream terms |
| 400K split | A notebook applies a 10% split with seed 42 to source train, producing 446,347 train and 49,595 test, with 55,105 validation. | VERIFIED |
| Preprocessed row counts | Notebook outputs differ by experiment/run (for example 437,182/54,007/48,569 in a synthetic 400K output). Treat as experiment-specific, not one universal dataset size. | CONFLICTING / VERIFIED per cell |
| Synthetic volume | Brief states approximately 5,000 prepared per configuration before filtering. No uniformly traceable saved count for every notebook was established. | USER_CONFIRMED |
| SFT task prefix | Training code creates `vi_en: ` input prefixes. | VERIFIED |
| Token limits | SFT code uses source and target max length 64 with truncation; padding behavior varies by code version. | VERIFIED |
| DPO preference data | `DPO/dpo_data_filtered.jsonl` uses `prompt`, `chosen`, `rejected`; prompt examples include `vi_en:`. | VERIFIED |
| Preference pair count | The checked-in JSONL has 4,712 non-empty records and both DPO notebooks load this same file. | VERIFIED |
| DPO method | DPO notebook invokes TRL `DPOTrainer` directly. No custom trainer/loss implementation is present in the inspected DPO script. | VERIFIED |
| DPO parameters | The visible `DPOConfig` only sets `output_dir`; beta, learning rate, epochs and batch settings therefore depend on TRL defaults/version. The installed version is not pinned in the notebook. | VERIFIED / NOT_AVAILABLE |
| Preference provenance | Preference data is already filtered, but the inspected artifacts do not establish candidate count, scorer, selection procedure, filtering count, or human annotation. Never call it human-labelled. | NOT_AVAILABLE |
| Hardware/runtime | Project brief says Kaggle T4 GPUs. Per-run hardware and complete training runtime are not consistently saved. | USER_CONFIRMED / NOT_AVAILABLE per run |
| Checkpoint | Notebook outputs show uploads to several model repositories. The supplied checkpoint page redirects to `nguyentran206/vit5-translation-vi2en-v2.3`, lists Transformers loading instructions and about 0.2B parameters, and reports no hosted inference provider. | VERIFIED page metadata / NOT_AVAILABLE as local inference |
| Results | Saved BLEU/chrF/ROUGE outputs exist in some cells. Metric values must remain tied to the notebook and its exact split; unlike splits cannot be treated as a controlled comparison. | VERIFIED per evidence registry |
| LLM evaluation | A 200-example evaluation output reports `LLM-based Score: nan` after API 429 errors. This is not a valid numeric quality result. | VERIFIED |

## DPO implementation review

The synthetic 400K DPO notebook writes a training script which loads an SFT checkpoint via `AutoModelForSeq2SeqLM`, loads a JSONL preference dataset, constructs `trl.DPOTrainer(model=model, args=args, train_dataset=dataset, processing_class=tokenizer)`, then calls `train()` and saves the model. No explicit reference model, `beta`, optimizer, learning rate, epochs, batch sizes, or encoder-decoder-specific loss customization are shown in that script. Those are delegated to the installed TRL version/defaults and cannot be asserted from this repository. The other DPO notebook must be treated with the same caution; DPO on encoder-decoder models is version-sensitive. A notebook cell completing and uploading a checkpoint is not proof that preference optimization improved quality.

The preference file contains translation candidates in chosen/rejected form, but its creation provenance and complete filtering statistics are absent. Raw sample examples show that chosen entries are not guaranteed to be error-free. No reward accuracy, reward margin, or comparable before/after evaluation has been verified.

## Security and reproducibility

- Notebooks contain hosted-environment install commands and refer to external Kaggle/Hugging Face resources; no API credential should be copied into the app.
- The existing README makes unsupported claims that DPO increased BLEU/chrF and calls preferences human preference alignment. Those claims are removed from the project documentation and preserved only as historical source material where needed.
- Notebook outputs may embed private runtime paths and transient outputs; notebooks are preserved unchanged.
- No local model checkpoint is present in the repository inventory.

## Confirmation checklist

- [ ] Confirm the exact public/private status and intended live-serving revision for each Hugging Face checkpoint.
- [ ] Confirm which published checkpoint is the preferred live model and whether the supplied v2.3 repository is publicly loadable.
- [ ] Confirm synthetic data generation model/version, raw count per configuration, filtering rules, and retained counts.
- [ ] Confirm DPO preference pair-generation/scoring process and whether an LLM or automatic metric selected pairs.
- [ ] Confirm per-run GPU type, duration, and intended evaluation split for results lacking saved provenance.
- [ ] Confirm author display name and preferred project/repository URL.

