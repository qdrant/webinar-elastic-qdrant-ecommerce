from abc import ABC, abstractmethod
from typing import List, Dict, Any


class BaseSearchService(ABC):
    """
    Abstract base class for search services.
    """

    @abstractmethod
    def search(
        self,
        dense_vector: List[float] = None,
        sparse_vector: Dict[str, float] = None,
        top_k: int = 10
    ) -> Dict[str, Any]:
        """
        Perform hybrid search combining dense and sparse vectors.

        Args:
            dense_vector: Dense embedding vector
            sparse_vector: Sparse embedding as {index: value} dict
            top_k: Number of results to return

        Returns:
            Dictionary with 'hits' containing search results in standardized format:
            {
                "hits": {
                    "hits": [
                        {
                            "_id": str,
                            "_score": float,
                            "_source": dict
                        }
                    ],
                    "total": {"value": int}
                }
            }
        """
        raise NotImplementedError

    @abstractmethod
    def health_check(self) -> bool:
        """
        Check if the search service is reachable and healthy.

        Returns:
            True if healthy, False otherwise
        """
        raise NotImplementedError