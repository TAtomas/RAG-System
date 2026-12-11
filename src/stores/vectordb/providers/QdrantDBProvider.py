from qdrant_client import models ,QdrantClient
from ..VectorDBInterface import VectorDBInterface
from ..VectorDBEnums import DistanceMethodEnums
from models.db_schemas import RetrievedDocument
from typing import List
import logging
from ..HybridRetrieval import bm25_rank, fuse_ranks


class QdrantDBProvider(VectorDBInterface):

    def __init__(self, db_path :str,distance_method:str):

        self.client =None
        self.db_path=db_path

        if distance_method == DistanceMethodEnums.COSINE.value:
            self.distance_method=models.Distance.COSINE

        if distance_method == DistanceMethodEnums.DOT.value:
            self.distance_method=models.Distance.DOT

        self.logger= logging.getLogger(__file__)


    def connect(self):
        self.client=QdrantClient(path=self.db_path)

    def disconnect(self):
        self.client=None

    def is_collection_existed(self , collection_name :str) -> bool:
        return self.client.collection_exists(collection_name=collection_name)

    def list_all_collections(self)->List :
        return self.client.get_collections()

    def get_collections_info(self,collection_name :str) ->dict :
        return self.client.get_collection(collection_name=collection_name)

    def delete_collection(self,collection_name:str):
        if self.is_collection_existed(collection_name=collection_name):
            return self.client.delete_collection(collection_name=collection_name)

    def create_collection(self ,collection_name:str , embedding_size:int ,do_reset :bool =False):

        if do_reset==True :
            _=self.delete_collection(collection_name=collection_name)
        if not self.is_collection_existed(collection_name=collection_name):
            _=self.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=models.VectorParams(
                        size=embedding_size,
                        distance=self.distance_method
                        )
                    )
            return True
        
        return False

    def insert_one(self ,collection_name :str ,text:str , vector:list ,metadata:dict =None ,record_id:str =None):
        if not self.is_collection_existed(collection_name=collection_name):
            self.logger.error("Non exists Collection")
            return False 
        try:
            _=self.client.upsert(
                collection_name=collection_name,
                points=[
                    models.PointStruct(
                    id=record_id,
                    vector=vector,
                    payload={
                        "text": text,
                        "metadata": metadata
                    }
                       
                    )
                ]
            )
        except Exception as e:
            self.logger.error(f"error while insert record {e}")
            return False
        return True

    def insert_many(self ,collection_name :str ,texts:list , vectors:list ,metadata:list =None ,record_ids:list =None,batch_size:int =50):
        if not self.is_collection_existed(collection_name=collection_name):
            self.logger.error("Non exists Collection")
            return False 
        if metadata is None:
            metadata = [None]*len(texts)
        if record_ids is None:
            record_ids = list(range(0,len(texts)))

        for i in range(0,len(texts),batch_size):
            batch_end = i + batch_size
            batch_text = texts[i:batch_end]
            batch_vector =vectors[i:batch_end]
            batch_metadata =metadata[i:batch_end]
            batch_record_ids = record_ids[i:batch_end]

            batch_points=[
                models.PointStruct(
                    id=batch_record_ids[x],
                    vector=batch_vector[x],
                    payload={
                        "text": batch_text[x],
                        "metadata": batch_metadata[x]
                    }
                )
                for x in range(len(batch_text))
                   ]
            try:
                _=self.client.upsert(
                    collection_name=collection_name,
                    points=batch_points
                )
            except Exception as e:
                self.logger.error(f"error while insert batch {e}")
                return False
        
        return True 


    def search_by_vector(self,collection_name:str,vector :list,limit:int=5):
        results=self.client.query_points(
            collection_name=collection_name,
            query=vector,
            limit=limit
        )
        return [
            RetrievedDocument(**{
                "score": result.score,
                "text": result.payload["text"],
                "metadata": result.payload.get("metadata") or {},
            })
            for result in results.points
        ]

    def search_hybrid(self, collection_name: str, vector: list, text: str, limit: int = 5):
        candidate_limit = max(limit * 4, 20)
        dense = self.client.query_points(
            collection_name=collection_name, query=vector, limit=candidate_limit,
            with_payload=True,
        ).points
        # Local Qdrant stores dense vectors only. Scan payloads for lexical BM25;
        # a server-side sparse index should replace this for large collections.
        all_points = []
        offset = None
        while True:
            page, offset = self.client.scroll(
                collection_name=collection_name, limit=256, offset=offset,
                with_payload=True, with_vectors=False,
            )
            all_points.extend(page)
            if offset is None:
                break
        lexical = bm25_rank(text, all_points, candidate_limit)
        return [
            RetrievedDocument(
                text=point.payload["text"], score=score,
                metadata=point.payload.get("metadata") or {},
            )
            for score, point in fuse_ranks(dense, lexical, limit)
        ]
    def delete_points_by_text(self, collection_name: str, text: str):
        if not self.is_collection_existed(collection_name=collection_name):
            self.logger.error("Non exists Collection")
            return False

        try:
            points, _ = self.client.scroll(
                collection_name=collection_name,
                scroll_filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="text",
                            match=models.MatchText(text=text)
                        )
                    ]
                ),
                limit=1000,
                with_payload=True,
                with_vectors=False
            )

            if not points:
                self.logger.info("No matching points found")
                return False

            point_ids = [point.id for point in points]

            self.client.delete(
                collection_name=collection_name,
                points_selector=models.PointIdsList(
                    points=point_ids
                )
            )

            self.logger.info(f"Deleted {len(point_ids)} points")
            return True

        except Exception as e:
            self.logger.error(f"Error while deleting points: {e}")
            return False




        






