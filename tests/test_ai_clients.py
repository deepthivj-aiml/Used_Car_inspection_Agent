import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.ai_clients import summarize_listing_context


class AiClientsTests(unittest.TestCase):
    def test_summarize_listing_context_returns_none_for_empty_text(self):
        self.assertIsNone(summarize_listing_context(""))


if __name__ == "__main__":
    unittest.main()
