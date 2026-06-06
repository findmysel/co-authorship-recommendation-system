from fastapi import APIRouter, Query

from ..db.neo4j import get_driver
from ..ml.gnn import recommend_with_gnn


router = APIRouter(prefix="/ml", tags=["ml"])


@router.get("/recommend/{author_id}")
def recommend(author_id: str, top_k: int = Query(10, ge=1, le=50)):
	driver = get_driver()
	with driver.session() as session:
		res = recommend_with_gnn(session, author_id, top_k)
		return {"authorId": res.author_id, "recommendations": res.recommendations}


