from fastapi import APIRouter, Query

from ..pipelines.openalex import ingest_openalex_by_query
from ..pipelines.dblp import ingest_dblp_by_query


router = APIRouter(prefix="/pipeline", tags=["pipeline"])


@router.post("/openalex/ingest_by_query")
def ingest_openalex(query: str = Query(..., description="关键词，如: graph neural networks"), from_year: int | None = None, to_year: int | None = None, max_pages: int = 10):
	ingest_openalex_by_query(query, from_year=from_year, to_year=to_year, max_pages=max_pages)
	return {"status": "ok"}


@router.post("/dblp/ingest_by_query")
def ingest_dblp(query: str = Query(..., description="关键词，如: knowledge graph"), max_hits: int = 200):
	ingest_dblp_by_query(query)
	return {"status": "ok"}


