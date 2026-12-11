import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from controllers.NLPController import NLPController
from routes.schemas.nlp import PushRequest


class IndexBatchTests(unittest.TestCase):
    def test_page_request_validates_batch_size(self):
        self.assertEqual(PushRequest(page_no=1, page_size=10).page_size, 10)
        with self.assertRaises(ValueError):
            PushRequest(page_no=1, page_size=0)

    def test_index_reports_failed_qdrant_insert(self):
        controller = object.__new__(NLPController)
        controller.embedding_client = SimpleNamespace(
            embedding_size=2, embed_text=lambda **kwargs: [0.1, 0.2]
        )
        controller.vectordb_client = SimpleNamespace(
            create_collection=lambda **kwargs: True,
            insert_many=lambda **kwargs: False,
        )
        project = SimpleNamespace(project_id="5")
        chunk = SimpleNamespace(chunk_text="سنفرو", chunk_metadata={"page": 1})
        self.assertFalse(controller.index_into_vector_db(project, [chunk], [0], True))


if __name__ == "__main__":
    unittest.main()
