import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.llm_benchmark import build_benchmark_cases, run_llm_benchmark


class LlmBenchmarkTests(unittest.TestCase):
    def test_build_benchmark_cases_has_60_cases(self):
        cases = build_benchmark_cases()
        self.assertEqual(len(cases["summary"]), 30)
        self.assertEqual(len(cases["vision"]), 30)
        self.assertEqual(len(cases["summary"]) + len(cases["vision"]), 60)

    def test_run_llm_benchmark_writes_csv_outputs(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            result = run_llm_benchmark(output_dir=Path(temp_dir))
            self.assertEqual(result["case_count"], 60)
            self.assertTrue(Path(result["accuracy_csv"]).exists())
            self.assertTrue(Path(result["case_csv"]).exists())
            self.assertTrue(Path(result["best_csv"]).exists())
            self.assertGreater(len(result["aggregate_rows"]), 0)
            self.assertGreater(len(result["best_rows"]), 0)


if __name__ == "__main__":
    unittest.main()