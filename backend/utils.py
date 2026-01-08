#TODO: look at the tpuf RRF implementation for optimizations
def reciprocal_rank_fusion(rankings: list[list[str]], k: int = 10) -> list[str]:
    """
    Performs the Reciprocal Rank Fusion (RRF) algorithm on the given rankings.

    Args:
        rankings (list[list[str]]): A list of rankings, where each ranking is a list of document IDs.
        k (int, optional): The RRF parameter that controls the influence of lower-ranked documents. Defaults to 10.

    Returns:
        list[str]: The fused ranking of document IDs.
    """
    all_doc_ids = set(doc_id for ranking in rankings for doc_id in ranking)
    scores = {doc_id: 0.0 for doc_id in all_doc_ids}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking):
            scores[doc_id] += 1 / (k + rank + 1)
    return [doc_id for doc_id, _ in sorted(scores.items(), key=lambda item: item[1], reverse=True)]