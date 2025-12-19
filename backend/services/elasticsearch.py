from typing import List, Dict, Any
import logging

from elasticsearch import Elasticsearch, NotFoundError, ConnectionError as ESConnectionError, RequestError

from config.settings import settings

from .base import BaseSearchService

logger = logging.getLogger(__name__)


class ElasticsearchService(BaseSearchService):
    """
    Service for interacting with Elasticsearch.
    """

    def __init__(self):
        self.client = Elasticsearch(
            settings.es_host,
            api_key=settings.es_api_key,
            request_timeout=settings.es_timeout,
            max_retries=settings.es_max_retries,
            retry_on_timeout=True
        )

    def search(
        self,
        dense_vector: List[float] = None,
        sparse_vector: Dict[str, float] = None,
        top_k: int = 10
    ) -> Dict[str, Any]:
        """
        Perform hybrid search combining dense and sparse vectors.

        Args:
            dense_vector: Dense embedding vector for semantic search
            sparse_vector: Sparse embedding for keyword-based search
            top_k: Number of results to return

        Returns:
            Elasticsearch response with hits

        Raises:
            ValueError: If neither dense nor sparse vector is provided
            RequestError: If the query is malformed
            ESConnectionError: If cannot connect to Elasticsearch
        """
        if dense_vector is None and sparse_vector is None:
            raise ValueError("At least one of dense_vector or sparse_vector must be provided!")

        try:
            source_fields = [
                "product_code",
                "prod_name",
                "product_group_name",
                "colour_group_name",
                "department_name",
                "section_name",
                "garment_group_name",
                "detail_desc"
            ]

            # build search parameters based on what vectors are provided
            search_params = {
                "index": settings.es_index,
                "size": top_k,
                "source": source_fields
            }

            # handle hybrid search (both dense and sparse)
            if dense_vector is not None and sparse_vector is not None:
                search_params["knn"] = {
                    "field": "dense",
                    "query_vector": dense_vector,
                    "k": settings.knn_candidates,
                    "num_candidates": settings.knn_candidates,
                    "boost": settings.dense_boost
                }
                search_params["query"] = {
                    "sparse_vector": {
                        "field": "sparse",
                        "query_vector": sparse_vector,
                        "boost": settings.sparse_boost
                    }
                }
            # dense vector only
            elif dense_vector is not None:
                search_params["knn"] = {
                    "field": "dense",
                    "query_vector": dense_vector,
                    "k": top_k,
                    "num_candidates": settings.knn_candidates,
                    "boost": settings.dense_boost
                }
            # sparse vector only
            else:
                search_params["query"] = {
                    "sparse_vector": {
                        "field": "sparse",
                        "query_vector": sparse_vector,
                        "boost": settings.sparse_boost
                    }
                }

            response = self.client.search(**search_params)
            return response.body if hasattr(response, 'body') else response

        except RequestError as e:
            logger.error(f"Elasticsearch query error: {e.info}")
            raise ValueError(f"Invalid search query: {e.info.get('error', {}).get('reason', str(e))}")
        except ESConnectionError as e:
            logger.error(f"Cannot connect to Elasticsearch: {e}")
            raise ConnectionError(f"Failed to connect to Elasticsearch at {settings.es_host}")
        except Exception as e:
            logger.error(f"Unexpected error during Elasticsearch search: {e}")
            raise

    def health_check(self) -> bool:
        """
        Check if Elasticsearch is reachable.

        Returns:
            True if connected successfully, False otherwise
        """
        try:
            return self.client.ping()
        except Exception as e:
            logger.error(f"Elasticsearch health check failed: {e}")
            return False


# global instance
es_service = ElasticsearchService()