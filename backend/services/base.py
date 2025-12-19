from abc import ABC, abstractmethod
from typing import List, Dict, Any


class BaseSearchService(ABC):
    """
    Abstract base class for search services.
    """

    @abstractmethod
    def search(
        self,
        query_text: str = None,
        dense_vector: List[float] = None,
        top_k: int = 10
    ) -> Dict[str, Any]:
        """
        Perform search using keyword search and/or dense vectors.

        Args:
            query_text: Text query for keyword search
            dense_vector: Dense embedding vector for semantic search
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