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
            url=f"http://{settings.qdrant_host}:6333",
            api_key=settings.qdrant_api_key
        )

    def hybrid_search(
        self,
        dense_vector: List[float],
        sparse_vector: Dict[str, float],
        top_k: int = 10
    ) -> Dict[str, Any]:
        """
        Perform hybrid search combining dense and sparse vectors using RRF.
        """
        sparse_indices = [int(idx) for idx in sparse_vector.keys()]
        sparse_values = list(sparse_vector.values())

        results = self.client.query_points(
            collection_name=settings.qdrant_collection,
            prefetch=[
                models.Prefetch(
                    query=dense_vector,
                    using="dense",
                    limit=top_k * 2
                ),
                models.Prefetch(
                    query=models.SparseVector(
                        indices=sparse_indices,
                        values=sparse_values
                    ),
                    using="sparse",
                    limit=top_k * 2
                )
            ],
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            limit=top_k,
            with_payload=True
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