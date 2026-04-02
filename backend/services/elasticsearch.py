from typing import List, Dict, Any
import logging

from elasticsearch import Elasticsearch, ConnectionError as ESConnectionError, RequestError

from config.settings import settings

from .base import BaseSearchService

logger = logging.getLogger(__name__)


class ElasticsearchService(BaseSearchService):
    """
    Service for interacting with Elasticsearch.
    """

    def __init__(self):
        # prefer API key auth, fall back to basic auth
        auth_kwargs = {}
        if settings.es_api_key:
            auth_kwargs["api_key"] = settings.es_api_key
        elif settings.es_password:
            auth_kwargs["basic_auth"] = (settings.es_username, settings.es_password)

        self.client = Elasticsearch(
            settings.es_host,
            **auth_kwargs,
            request_timeout=settings.es_timeout,
            max_retries=settings.es_max_retries,
            retry_on_timeout=True
        )

    def search(
        self,
        query_text: str = None,
        dense_vector: List[float] = None,
        top_k: int = 10
    ) -> Dict[str, Any]:
        """
        Perform hybrid search combining dense vectors and traditional keyword search.

        Args:
            query_text: Text query for traditional keyword search
            dense_vector: Dense embedding vector for semantic search
            top_k: Number of results to return

        Returns:
            Elasticsearch response with hits

        Raises:
            ValueError: If neither query_text nor dense_vector is provided
            RequestError: If the query is malformed
            ESConnectionError: If cannot connect to Elasticsearch
        """
        if query_text is None and dense_vector is None:
            raise ValueError("At least one of query_text or dense_vector must be provided!")

        try:
            source_fields = [
                "product_code",
                "prod_name",
                "product_group_name",
                "colour_group_name",
                "department_name",
                "section_name",
                "index_name",
                "garment_group_name",
                "detail_desc",
                "image_url"
            ]

            # build search parameters based on what is provided
            search_params = {
                "index": settings.es_index,
                "size": top_k,
                "source": source_fields
            }

            # boosted fields for keyword search
            # - index_name (Menswear/Ladieswear) high boost for gender filtering
            # - colour_group_name boosted for color queries
            # - prod_name boosted for product type matching
            keyword_query = {
                "bool": {
                    "should": [
                        {
                            "multi_match": {
                                "query": query_text,
                                "fields": [
                                    "prod_name^2",
                                    "detail_desc",
                                    "colour_group_name^2",
                                    "department_name",
                                    "section_name",
                                    "index_name^3"
                                ],
                                "type": "cross_fields",
                                "operator": "or"
                            }
                        },
                        {
                            "multi_match": {
                                "query": query_text,
                                "fields": [
                                    "prod_name",
                                    "detail_desc"
                                ],
                                "type": "phrase",
                                "boost": 2
                            }
                        }
                    ]
                }
            }

            # handle hybrid search (both dense vector and keyword search)
            if dense_vector is not None and query_text is not None:
                search_params["knn"] = {
                    "field": "dense",
                    "query_vector": dense_vector,
                    "k": settings.knn_candidates,
                    "num_candidates": settings.knn_candidates,
                    "boost": settings.dense_boost
                }
                search_params["query"] = keyword_query
            # dense vector only
            elif dense_vector is not None:
                search_params["knn"] = {
                    "field": "dense",
                    "query_vector": dense_vector,
                    "k": top_k,
                    "num_candidates": settings.knn_candidates,
                    "boost": settings.dense_boost
                }
            # keyword search only
            else:
                search_params["query"] = keyword_query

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

    def hybrid_search(
        self,
        query_text: str,
        dense_vector: List[float],
        top_k: int = 10
    ) -> Dict[str, Any]:
        """
        Perform hybrid search combining dense vectors and keyword search.

        Both query_text and dense_vector are required.
        """
        try:
            source_fields = [
                "product_code",
                "prod_name",
                "product_group_name",
                "colour_group_name",
                "department_name",
                "section_name",
                "index_name",
                "garment_group_name",
                "detail_desc",
                "image_url"
            ]

            response = self.client.search(
                index=settings.es_index,
                size=top_k,
                source=source_fields,
                knn={
                    "field": "dense",
                    "query_vector": dense_vector,
                    "k": settings.knn_candidates,
                    "num_candidates": settings.knn_candidates,
                    "boost": settings.dense_boost
                },
                query={
                    "bool": {
                        "should": [
                            {
                                "multi_match": {
                                    "query": query_text,
                                    "fields": [
                                        "prod_name^2",
                                        "detail_desc",
                                        "colour_group_name^2",
                                        "department_name",
                                        "section_name",
                                        "index_name^3"
                                    ],
                                    "type": "cross_fields",
                                    "operator": "or"
                                }
                            },
                            {
                                "multi_match": {
                                    "query": query_text,
                                    "fields": [
                                        "prod_name",
                                        "detail_desc"
                                    ],
                                    "type": "phrase",
                                    "boost": 2
                                }
                            }
                        ]
                    }
                }
            )
            return response.body if hasattr(response, 'body') else response

        except RequestError as e:
            logger.error(f"Elasticsearch query error: {e.info}")
            raise ValueError(f"Invalid search query: {e.info.get('error', {}).get('reason', str(e))}")
        except ESConnectionError as e:
            logger.error(f"Cannot connect to Elasticsearch: {e}")
            raise ConnectionError(f"Failed to connect to Elasticsearch at {settings.es_host}")
        except Exception as e:
            logger.error(f"Unexpected error during Elasticsearch hybrid search: {e}")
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