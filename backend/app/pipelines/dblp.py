from __future__ import annotations

import time
from typing import Dict, Iterable, List

import requests

from ..db.neo4j import get_driver


DBLP_BASE = "https://dblp.org/search/publ/api"


def fetch_dblp_by_query(query: str, max_hits: int = 200) -> Iterable[Dict]:
	params = {"q": query, "h": max_hits, "f": 0, "format": "json"}
	r = requests.get(DBLP_BASE, params=params, timeout=40)
	r.raise_for_status()
	data = r.json()
	for rec in data.get("result", {}).get("hits", {}).get("hit", []) or []:
		yield rec.get("info", {})
		time.sleep(0.1)


def ingest_dblp_by_query(query: str):
	driver = get_driver()
	with driver.session() as session:
		for info in fetch_dblp_by_query(query):
			authors = info.get("authors", {}).get("author", [])
			if isinstance(authors, dict):
				authors = [authors]
			names: List[str] = [a.get("text") if isinstance(a, dict) else str(a) for a in authors]
			names = [n for n in names if n]
			if len(names) < 2:
				continue
			# 仅基于姓名建点，后续可与 OpenAlex ID 对齐
			for name in names:
				session.run("MERGE (n:Author {name:$name}) SET n.id = coalesce(n.id, $name)", {"name": name})
			for i in range(len(names)):
				for j in range(i + 1, len(names)):
					session.run(
						"""
						MATCH (a:Author {name:$a}),(b:Author {name:$b})
						MERGE (a)-[r:CO_AUTHOR]-(b)
						ON CREATE SET r.weight=1
						ON MATCH SET r.weight = coalesce(r.weight,0) + 1
						""",
						{"a": names[i], "b": names[j]},
					)


