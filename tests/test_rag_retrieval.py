"""Tests for conservative RAG retrieval."""

import unittest

from utils.rag import retrieve_passages, resolve_citations


class RetrievalTests(unittest.TestCase):
    """Unit tests for passage retrieval and citation resolution."""

    def test_relevant_question_returns_scored_passage(self):
        """A supported question should retrieve a relevant passage."""
        passages = retrieve_passages(
            "How did scribes learn their craft and keep records?",
            era_id="ancient-egypt",
            persona_id="merit",
        )
        self.assertTrue(passages)
        self.assertIn("ancient-egypt-scribes-06", [p.id for p in passages])

    def test_nile_question_returns_nile_passage(self):
        """Nile questions should retrieve the Nile passage (recall guard)."""
        passages = retrieve_passages(
            "Talk to me about the Nile?",
            era_id="ancient-egypt",
            persona_id="kha",
        )
        self.assertTrue(passages)
        self.assertEqual(passages[0].id, "ancient-egypt-nile-01")

    def test_out_of_scope_location_question_returns_no_passages(self):
        """Out-of-scope location/entity prompts should fail safe with no passages."""
        passages = retrieve_passages(
            "What do you know about Cairo, Egypt?",
            era_id="ancient-egypt",
            persona_id="merit",
        )
        self.assertEqual(passages, [])

    def test_unrelated_question_returns_no_passages(self):
        """Unrelated questions should not produce citations/passages."""
        passages = retrieve_passages(
            "What is your favorite smartphone app?",
            era_id="victorian-london",
            persona_id="ada",
        )
        self.assertEqual(passages, [])

    def test_citations_resolve_only_candidate_ids(self):
        """Only candidate passage IDs should resolve to UI citations."""
        passages = retrieve_passages(
            "How does the telegraph send messages?",
            era_id="victorian-london",
            persona_id="ada",
        )
        self.assertTrue(passages)
        citations = resolve_citations(passages, ["not-a-real-id", passages[0].id, passages[0].id])
        self.assertEqual([c["passage_id"] for c in citations], [passages[0].id])
        self.assertIn("source_url", citations[0])
        self.assertIn("excerpt", citations[0])


if __name__ == "__main__":
    unittest.main()
