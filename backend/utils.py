from ranx import Run, fuse


def reciprocal_rank_fusion(
    scored_results: list[dict[str, float]],
    k: int = 60
) -> list[tuple[str, float]]:
    """
    Performs Reciprocal Rank Fusion (RRF) using the ranx library.

    Args:
        scored_results: A list of dictionaries, where each dict maps doc_id -> score
            from a different retrieval source (e.g., Elasticsearch, Qdrant).
        k (int, optional): The RRF parameter that controls the influence of lower-ranked documents.
            Higher values (e.g., 60) give more balanced weighting across ranks.
            Lower values (e.g., 10) favor top-ranked results more heavily.
            Defaults to 60 (per original RRF paper).

    Returns:
        list[tuple[str, float]]: The fused ranking as (doc_id, rrf_score) tuples, sorted by score descending.
    """
    # ranx expects {query_id: {doc_id: score}}; use placeholder query ID for single query
    query_id = "q1"
    runs = [Run({query_id: scores}) for scores in scored_results]

    fused_run = fuse(runs=runs, method="rrf", params={"k": k})

    # extract results from fused run
    fused_scores = fused_run.run[query_id]
    return sorted(fused_scores.items(), key=lambda item: item[1], reverse=True)