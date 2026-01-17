def reciprocal_rank_fusion(
    rankings: list[list[str]],
    k: int = 60
) -> list[tuple[str, float]]:
    """
    Performs the Reciprocal Rank Fusion (RRF) algorithm on the given rankings.

    Args:
        rankings (list[list[str]]): A list of rankings, where each ranking is a list of document IDs.
        k (int, optional): The RRF parameter that controls the influence of lower-ranked documents.
            Higher values (e.g., 60) give more balanced weighting across ranks.
            Lower values (e.g., 10) favor top-ranked results more heavily.
            Defaults to 60 (per original RRF paper).

    Returns:
        list[tuple[str, float]]: The fused ranking as (doc_id, rrf_score) tuples, sorted by score descending.
    """
    all_doc_ids = set(doc_id for ranking in rankings for doc_id in ranking)
    scores = {doc_id: 0.0 for doc_id in all_doc_ids}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking):
            scores[doc_id] += 1 / (k + rank + 1)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)