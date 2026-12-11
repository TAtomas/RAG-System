import sys
import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from stores.vectordb.HybridRetrieval import bm25_rank, fuse_ranks
from stores.vectordb.providers.QdrantDBProvider import QdrantDBProvider


def point(identifier, text):
    return SimpleNamespace(id=identifier, payload={"text": text})


class HybridRetrievalTests(unittest.TestCase):
    def test_lexical_search_finds_exact_historical_name(self):
        points = [point(1, "تاريخ مصر القديمة"), point(2, "حكم سنفرو في الأسرة الرابعة")]
        self.assertEqual(bm25_rank("سنفرو", points, 2)[0].id, 2)

    def test_fusion_deduplicates_and_rewards_both_lists(self):
        a, b, c = point(1, "a"), point(2, "b"), point(3, "c")
        result = fuse_ranks([a, b], [b, c], 3)
        self.assertEqual(result[0][1].id, 2)
        self.assertEqual(len(result), 3)

    def test_qdrant_hybrid_search_returns_source_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            db = QdrantDBProvider(directory, "cosine")
            db.connect()
            db.create_collection("books", 2)
            self.assertTrue(db.insert_many(
                "books", ["تاريخ مصر القديمة", "حكم سنفرو في الأسرة الرابعة"],
                [[1.0, 0.0], [0.0, 1.0]],
                metadata=[{"page": 1}, {"page": 8}], record_ids=[1, 2],
            ))
            results = db.search_hybrid("books", [1.0, 0.0], "سنفرو", 2)
            self.assertEqual(len(results), 2)
            self.assertIn(8, [item.metadata["page"] for item in results])
            db.disconnect()


if __name__ == "__main__":
    unittest.main()
