from __future__ import annotations

import itertools
import time
from typing import Iterable, Dict, List

import requests

from ..db.neo4j import get_driver


OPENALEX_BASE = "https://api.openalex.org"


def _short_id(openalex_id: str) -> str:
	# e.g., https://openalex.org/A123 -> A123
	return openalex_id.split("/")[-1]


def fetch_works_by_query(query: str, from_year: int | None = None, to_year: int | None = None, per_page: int = 50, max_pages: int = 10) -> Iterable[Dict]:
	params: Dict[str, object] = {"search": query, "per-page": per_page, "page": 1}
	filters: List[str] = []
	if from_year:
		filters.append(f"from_publication_date:{from_year}-01-01")
	if to_year:
		filters.append(f"to_publication_date:{to_year}-12-31")
	if filters:
		params["filter"] = ",".join(filters)
	for page in range(1, max_pages + 1):
		params["page"] = page
		r = requests.get(f"{OPENALEX_BASE}/works", params=params, timeout=40)
		r.raise_for_status()
		data = r.json()
		for w in data.get("results", []):
			yield w
		time.sleep(0.6)


def _upsert_authors(session, authors: List[Dict]):
	for a in authors:
		if not a.get("author", {}).get("id"):
			continue
		aid = _short_id(a["author"]["id"])  # type: ignore
		name = a["author"].get("display_name")  # type: ignore
		session.run("MERGE (n:Author {id:$id}) SET n.name=coalesce($name, n.name)", {"id": aid, "name": name})


def _upsert_coauthor_edges(session, author_ids: List[str], paper_title: str):
	# For each unordered pair, MERGE an undirected edge and increase weight
	for i in range(len(author_ids)):
		for j in range(i + 1, len(author_ids)):
			u, v = sorted([author_ids[i], author_ids[j]])
			session.run(
				"""
				MATCH (a:Author {id:$a}),(b:Author {id:$b})
				MERGE (a)-[r:CO_AUTHOR]->(b)
				ON CREATE SET r.weight=1, r.titles=[$title]
				ON MATCH SET r.weight = coalesce(r.weight,0) + 1,
				             r.titles = CASE 
				                WHEN $title IN coalesce(r.titles, []) THEN r.titles 
				                ELSE coalesce(r.titles, []) + $title 
				             END
				""",
				{"a": u, "b": v, "title": paper_title},
			)


def ingest_openalex_by_query(query: str, from_year: int | None = None, to_year: int | None = None, max_pages: int = 10):
	driver = get_driver()
	with driver.session() as session:
		for work in fetch_works_by_query(query, from_year=from_year, to_year=to_year, max_pages=max_pages):
			authorships = work.get("authorships", [])
			if not authorships or len(authorships) < 2:
				continue
			_upsert_authors(session, authorships)
			author_ids = [
				_short_id(a.get("author", {}).get("id"))  # type: ignore
				for a in authorships
				if a.get("author", {}).get("id")
			]
			if len(author_ids) >= 2:
				title = work.get("title", "Untitled Paper")
				_upsert_coauthor_edges(session, author_ids, title)


def ingest_openalex_authors_by_institution(institution_id: str, max_pages: int = 5):
	# 拉取机构的作者再通过 /works?search=author.name 拓展合著可行但噪音较大；此处保留备用
	pass


