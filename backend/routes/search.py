from typing import Literal

from fastapi import APIRouter, HTTPException

from models.schemas import SearchRequest, SearchResponse, SearchResult
from services.embedding import embedding_service
from services.elasticsearch import es_service
from services.qdrant import qdrant_service
from utils import reciprocal_rank_fusion

router = APIRouter(tags=["search"])

SEARCH_TYPES = Literal["elasticsearch", "joint"]

@router.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest, search_type: SEARCH_TYPES = "elasticsearch"):
    """
    Search endpoint that performs hybrid search using Elasticsearch.

    - **query**: The search query text
    - **top_k**: Number of results to return (1-100)
    - **search_type**: Type of search to perform ('elasticsearch' for hybrid ES search or 'joint' for ES+Qdrant)
    """
    try:
        dense_embedding = embedding_service.get_dense_embedding(request.query)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate embeddings: {str(e)}")

    if search_type == "elasticsearch":
        try:
            results = es_service.search(
                query_text=request.query,
                dense_vector=dense_embedding,
                top_k=request.top_k
            )
            results = results['hits']['hits']
            results_mapped = [SearchResult(
                id=result['_id'],
                score=result['_score'],
                product_code=result['_source'].get('product_code'),
                prod_name=result['_source'].get('prod_name'),
                product_group_name=result['_source'].get('product_group_name'),
                colour_group_name=result['_source'].get('colour_group_name'),
                department_name=result['_source'].get('department_name'),
                section_name=result['_source'].get('section_name'),
                garment_group_name=result['_source'].get('garment_group_name'),
                detail_desc=result['_source'].get('detail_desc'),
                image_url=result['_source'].get('image_url')
            ) for result in results]

            return SearchResponse(results=results_mapped, total=len(results_mapped))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except ConnectionError as e:
            raise HTTPException(status_code=503, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

    elif search_type == "joint":
        try:
            es_results = es_service.search(
                query_text=request.query,
                top_k=request.top_k
            )
            qdrant_results = qdrant_service.search(
                dense_vector=dense_embedding,
                top_k=request.top_k
            )

            # extract article IDs for RRF
            es_article_ids = [result['_source']['product_code'] for result in es_results['hits']['hits']]
            qdrant_article_ids = [result['_source']['product_code'] for result in qdrant_results['hits']['hits']]
            article_id_order = reciprocal_rank_fusion([es_article_ids, qdrant_article_ids])

            # create a dict to deduplicate results and map product_code to result
            # if a product appears in both sources, prefer the ES result
            results_by_product_code = {}
            for result in qdrant_results['hits']['hits']:
                product_code = result['_source']['product_code']
                if product_code:
                    results_by_product_code[product_code] = result

            for result in es_results['hits']['hits']:
                product_code = result['_source']['product_code']
                if product_code:
                    results_by_product_code[product_code] = result

            rank_map = {product_code: idx for idx, product_code in enumerate(article_id_order)}

            # sort deduplicated results by RRF rank
            results_ordered = sorted(
                results_by_product_code.values(),
                key=lambda x: rank_map.get(x['_source']['product_code'], len(article_id_order))
            )

            # limit to top_k results
            results_ordered = results_ordered[:request.top_k]

            results_mapped = [SearchResult(
                id=result['_id'],
                score=result['_score'],
                product_code=result['_source'].get('product_code'),
                prod_name=result['_source'].get('prod_name'),
                product_group_name=result['_source'].get('product_group_name'),
                colour_group_name=result['_source'].get('colour_group_name'),
                department_name=result['_source'].get('department_name'),
                section_name=result['_source'].get('section_name'),
                garment_group_name=result['_source'].get('garment_group_name'),
                detail_desc=result['_source'].get('detail_desc'),
                image_url=result['_source'].get('image_url')
            ) for result in results_ordered]

            return SearchResponse(results=results_mapped, total=len(results_mapped))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except ConnectionError as e:
            raise HTTPException(status_code=503, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Joint search failed: {str(e)}")
    else:
        raise HTTPException(status_code=400, detail=f"Invalid search type: {search_type}. Possible values are: 'elasticsearch', 'joint'")