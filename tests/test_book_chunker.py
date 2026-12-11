import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from langchain_core.documents import Document
from controllers.BookChunker import BookChunker
from routes.schemas.data import ProcessRequest


class BookChunkerTests(unittest.TestCase):
    def test_preserves_section_page_and_order(self):
        pages = [
            Document(page_content="الفصل الأول\n\nحكم سنفرو مصر.\nوتولى بعده خوفو.\n\nبنى خوفو الهرم الأكبر.", metadata={"page": 4}),
            Document(page_content="واستمر الحديث عن الدولة القديمة.", metadata={"page": 5}),
        ]
        chunks = BookChunker(chunk_size=200, overlap_size=20).split(pages, "book.txt")
        self.assertEqual([c.metadata["page"] for c in chunks], [4, 5])
        self.assertEqual([c.metadata["chunk_order"] for c in chunks], [1, 2])
        self.assertEqual(chunks[0].metadata["section"], "الفصل الأول")
        self.assertIn("حكم سنفرو مصر. وتولى", chunks[0].page_content)
        self.assertEqual(chunks[1].metadata["file_id"], "book.txt")

    def test_rejects_invalid_overlap_at_api_boundary(self):
        with self.assertRaises(ValueError):
            ProcessRequest(chunk_size=200, overlap_size=200)


if __name__ == "__main__":
    unittest.main()
