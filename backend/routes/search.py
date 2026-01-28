from typing import Literal

from fastapi import APIRouter, HTTPException

from models.schemas import SearchRequest, SearchResponse, SearchResult
from services.embedding import embedding_service
from services.elasticsearch import es_service
from services.qdrant import qdrant_service
from utils import reciprocal_rank_fusion

router = APIRouter(tags=["search"])

SEARCH_TYPES = Literal["elasticsearch", "joint", "qdrant"]

@router.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest, search_type: SEARCH_TYPES = "elasticsearch"):
    """
    Search endpoint that performs hybrid search.

    - **query**: The search query text
    - **top_k**: Number of results to return (1-100)
    - **search_type**: Type of search to perform:
        - 'elasticsearch': Hybrid ES search (BM25 + dense vectors)
        - 'joint': ES keyword + Qdrant dense with RRF fusion
        - 'qdrant': Qdrant hybrid search (dense + sparse vectors with RRF)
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
                top_k=request.top_k*2  # fetch more to allow for hybrid reranking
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
            # fetch more candidates for better fusion results
            candidate_pool_size = request.top_k * 2

            es_results = es_service.search(
                query_text=request.query,
                top_k=candidate_pool_size
            )
            qdrant_results = qdrant_service.search(
                dense_vector=dense_embedding,
                top_k=candidate_pool_size
            )

            # extract scored results for RRF fusion (ranx needs {doc_id: score} dicts)
            es_scored = {result['_id']: result['_score'] for result in es_results['hits']['hits']}
            qdrant_scored = {result['_id']: result['_score'] for result in qdrant_results['hits']['hits']}

            # RRF returns list of (article_id, rrf_score) tuples
            rrf_results = reciprocal_rank_fusion([es_scored, qdrant_scored])

            # build lookup from article_id to result data
            # if an article appears in both sources, prefer ES result (has keyword match context)
            results_by_article_id = {}
            for result in qdrant_results['hits']['hits']:
                results_by_article_id[result['_id']] = result
            for result in es_results['hits']['hits']:
                results_by_article_id[result['_id']] = result

            # build final results using RRF ordering and scores
            results_ordered = []
            for article_id, rrf_score in rrf_results[:request.top_k]:
                if article_id in results_by_article_id:
                    result = results_by_article_id[article_id]
                    results_ordered.append((result, rrf_score))

            results_mapped = [SearchResult(
                id=result['_id'],
                score=rrf_score,  # use RRF score for transparency
                product_code=result['_source'].get('product_code'),
                prod_name=result['_source'].get('prod_name'),
                product_group_name=result['_source'].get('product_group_name'),
                colour_group_name=result['_source'].get('colour_group_name'),
                department_name=result['_source'].get('department_name'),
                section_name=result['_source'].get('section_name'),
                garment_group_name=result['_source'].get('garment_group_name'),
                detail_desc=result['_source'].get('detail_desc'),
                image_url=result['_source'].get('image_url')
            ) for result, rrf_score in results_ordered]

            return SearchResponse(results=results_mapped, total=len(results_mapped))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except ConnectionError as e:
            raise HTTPException(status_code=503, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Joint search failed: {str(e)}")

    elif search_type == "qdrant":
        try:
            # generate sparse embedding for hybrid search
            sparse_indices, sparse_values = embedding_service.get_sparse_embedding(request.query)

            # perform hybrid search using Qdrant's built-in RRF fusion
            qdrant_results = qdrant_service.hybrid_search(
                dense_vector=dense_embedding,
                sparse_indices=sparse_indices,
                sparse_values=sparse_values,
                top_k=request.top_k
            )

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
            ) for result in qdrant_results['hits']['hits']]

            return SearchResponse(results=results_mapped, total=len(results_mapped))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except ConnectionError as e:
            raise HTTPException(status_code=503, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Qdrant hybrid search failed: {str(e)}")

    else:
        raise HTTPException(status_code=400, detail=f"Invalid search type: {search_type}. Possible values are: 'elasticsearch', 'joint', 'qdrant'")