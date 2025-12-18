from typing import List, Dict, Any

from elasticsearch import Elasticsearch
from qdrant_client import QdrantClient

from config.settings import settings

from .base import BaseSearchService


class JointSearchService(BaseSearchService):
    """
    Service for performing joint search across both Elasticsearch and Qdrant. Elasticsearch is used for full-text search, while Qdrant is used for vector search.
    """
    def __init__(self, es_client: Elasticsearch, qdrant_client: QdrantClient):
        super().__init__()
        self.es_client = es_client
        self.qdrant_client = qdrant_client

    def search(self, query: str, vector: List[float], k: int = 10) -> List[Dict[str, Any]]:
        """
        Perform a joint search using both Elasticsearch and Qdrant.

        Args:
            query (str): The full-text search query.
            vector (List[float]): The vector for similarity search.
            k (int, optional): The number of results to return. Defaults to 10.

        Returns:
            List[Dict[str, Any]]: The combined search results.
        """
        # perform Elasticsearch search
        es_results = self.es_client.search(
            index=settings.ELASTICSEARCH_INDEX,
            body={
                "query": {
                    "match": {
                        "content": query
                    }
                },
                "size": k
            }
        )

        # perform Qdrant search
        qdrant_results = self.qdrant_client.query_points(
            collection_name=settings.QDRANT_COLLECTION,
            vector=vector,
            top=k
        )

        # combine results
        combined_results = es_results + qdrant_results
        return combined_results