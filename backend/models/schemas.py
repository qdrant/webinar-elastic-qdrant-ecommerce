from typing import List
from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., description="Search query text")
    top_k: int = Field(default=10, ge=1, le=100, description="Number of results to return")


class SearchResult(BaseModel):
    id: str
    score: float
    product_code: str | None = None
    prod_name: str | None = None
    product_group_name: str | None = None
    colour_group_name: str | None = None
    department_name: str | None = None
    section_name: str | None = None
    garment_group_name: str | None = None
    detail_desc: str | None = None
    image_url: str | None = None


class SearchResponse(BaseModel):
    results: List[SearchResult]
    total: int