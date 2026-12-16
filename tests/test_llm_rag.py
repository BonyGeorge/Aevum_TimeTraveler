"""Tests for LLM structured output parsing/citation validation."""

import unittest

from utils.llm import LLM
from utils.rag import Passage


def _p(pid: str) -> Passage:
    """Create a minimal passage fixture for parsing tests."""
    return Passage(
        id=pid,
        era="ancient-egypt",
        personas=["merit"],
        topic="test",
        source_title="World History, Volume 1: to 1500",
        source_authors=["Ann Kordas", "Ryan J. Lynch"],
        source_url="https://openstax.org/details/books/world-history-volume-1",
        section="Test",
        page="1",
        license="CC BY-NC-SA 4.0",
        text="Test passage text.",
    )


class LLMParsingTests(unittest.TestCase):
    """Unit tests for structured model-output parsing and ID validation."""

    def setUp(self):
        """Create a lightweight LLM instance without API-client initialization."""
        # Bypass __init__ (no API key needed for parsing tests).
        self.llm = LLM.__new__(LLM)

    def test_parses_valid_json_and_filters_unknown_ids(self):
        """Valid JSON should parse and drop IDs not in candidate passages."""
        parsed = self.llm._parse_model_output(
            '{"reply":"I keep records by the temple.","source_ids":["eg-edu-scribes","fake"]}',
            candidates=[_p("eg-edu-scribes")],
        )
        self.assertEqual(parsed["reply"], "I keep records by the temple.")
        self.assertEqual(parsed["source_ids"], ["eg-edu-scribes"])

    def test_malformed_output_falls_back_to_plain_reply_no_citations(self):
        """Malformed model output should fall back to plain reply with no citations."""
        parsed = self.llm._parse_model_output(
            "I keep records by the temple.",
            candidates=[_p("eg-edu-scribes")],
        )
        self.assertEqual(parsed["reply"], "I keep records by the temple.")
        self.assertEqual(parsed["source_ids"], [])


if __name__ == "__main__":
    unittest.main()
