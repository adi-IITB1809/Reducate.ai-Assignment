"""Quick checks that need no model: python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent))
import rag


class RagTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chunks = rag.load_chunks()
        cls.index = rag.Index(cls.chunks)

    def answer(self, text):
        with mock.patch.object(rag, "call_ollama", return_value={"message": {"content": text}}):
            return rag.ask(self.index, "How many credits is Engineering Economics?")

    def test_no_text_is_lost_when_splitting(self):
        import json
        pages = json.loads(rag.PAGES.read_text(encoding="utf-8"))
        original = " ".join(p["text"] for p in pages).split()
        for size in (120, 300):
            pieces = " ".join(c["text"] for c in rag.load_chunks(size)).split()
            self.assertEqual(original, pieces)

    def test_chunks_know_their_course(self):
        labels = {c["label"] for c in self.chunks if c["page"] == 98}
        self.assertIn("Engineering Economics (HS202), Semester IV", labels)

    def test_search_finds_the_right_page(self):
        found = self.index.search("How many credits is Engineering Economics?")
        self.assertEqual(found[0]["page"], 98)

    def test_semester_spellings_match(self):
        for text in ("Semester IV", "semester 4", "fourth semester", "SEMESTER – IV"):
            self.assertEqual(rag.tokens(text), ["semester4"])

    def test_valid_and_invented_citations_are_separated(self):
        result = self.answer("2 credits [page 98], [page 9999]")
        self.assertEqual((result["cited"], result["bad_citations"]), ([98], [9999]))

    def test_not_found_has_no_citation(self):
        result = self.answer("Not in the document. [page 98]")
        self.assertEqual((result["answer"], result["found"], result["cited"]),
                         (rag.NOT_FOUND, False, []))

    def test_empty_question_is_refused(self):
        with self.assertRaises(rag.AssistantError):
            rag.ask(self.index, "  ")


if __name__ == "__main__":
    unittest.main()
