import json
import tempfile
import unittest
from pathlib import Path

from extract_experiments import EXPERIMENT_IDS, extract, validate_registry


class ExtractNotebookEvidenceTests(unittest.TestCase):
    def test_saved_metrics_include_notebook_cell_index(self):
        notebook = {"cells": [{"cell_type": "code", "source": ["pass"], "outputs": []},
                              {"cell_type": "code", "source": ["print metrics"],
                               "outputs": [{"text": ["BLEU: {'score': 12.5}\n", "chrF: {'score': 50.0}\n"]}]}]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.ipynb"
            path.write_text(json.dumps(notebook), encoding="utf-8")
            result = extract(path, "sample.ipynb")
        self.assertEqual(result["metrics"][0]["cell"], 1)
        self.assertEqual(result["metrics"][0]["metrics"], {"bleu": 12.5, "chrf": 50.0})

    def test_nan_is_unavailable_not_zero(self):
        notebook = {"cells": [{"cell_type": "code", "source": [],
                               "outputs": [{"text": ["LLM-based Score: nan"]}]}]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.ipynb"
            path.write_text(json.dumps(notebook), encoding="utf-8")
            result = extract(path)
        self.assertIsNone(result["metrics"][0]["metrics"]["llm_score"])

    def test_registry_schema_requires_all_six_unique_ids(self):
        registry={"experiments":[{"id":item,"evaluation":{"bleu":None,"chrf":None,"rougeL":None,"perplexity":None,"llm_score":None}} for item in sorted(EXPERIMENT_IDS)]}
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"experiments.json"
            path.write_text(json.dumps(registry),encoding="utf-8")
            self.assertEqual(validate_registry(path),[])


if __name__ == "__main__":
    unittest.main()
