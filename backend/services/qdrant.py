from typing import List, Dict, Any

from qdrant_client import QdrantClient, models

from config.settings import settings
from .base import BaseSearchService


class QdrantService(BaseSearchService):
    """
    Service for interacting with Qdrant.
    """

    def __init__(self):
        self.client = QdrantClient(
            url=settings.qdrant_host,
            api_key=settings.qdrant_api_key
        )

    def search(
        self,
        dense_vector: List[float] = None,
        sparse_vector: Dict[str, float] = None,
        top_k: int = 10
    ) -> Dict[str, Any]:
        """
        Perform semantic search using Qdrant.
        """
        if sparse_vector is not None:
            raise NotImplementedError("Sparse vector search is not yet implemented for Qdrant.")

        if dense_vector is None:
            raise ValueError("Dense vector must be provided for Qdrant search.")

        results = self.client.query_points(
            collection_name=settings.qdrant_collection,
            query=dense_vector,
            limit=top_k,
            with_payload=True,
            using="dense"
        )

        # format results to match Elasticsearch response structure
        formatted_results = []
        for point in results.points:
            result = {
                "id": str(point.id),
                "score": point.score,
                **point.payload
            }
            formatted_results.append(result)

        return {
            "hits": {
                "hits": [
                    {
                        "_id": r["id"],
                        "_score": r["score"],
                        "_source": {k: v for k, v in r.items() if k not in ["id", "score"]}
                    }
                    for r in formatted_results
                ],
                "total": {"value": len(formatted_results)}
            }
        }

    def health_check(self) -> bool:
        """
        Check if Qdrant is reachable.
        """
        try:
            self.client.get_collections()
            return True
        except Exception:
            return False


# global instance
qdrant_service = QdrantService()