import json
import os
import random
from typing import Dict, List, Any

from fastapi import APIRouter, HTTPException, Query

from ..db.neo4j import get_driver

router = APIRouter(prefix="/graph", tags=["graph"])

# In-memory graph storage
_GRAPH_DATA: Dict[str, Any] | None = None
_ADJ_LIST: Dict[str, List[Dict]] | None = None  # id -> list of neighbor edges
_KEYWORD_MAP: Dict[str, set] = {} # Persistent keyword map for optimization

def load_graph_data():
	global _GRAPH_DATA, _ADJ_LIST, _KEYWORD_MAP
	# Check if everything is initialized
	if _GRAPH_DATA is not None and _ADJ_LIST is not None and len(_KEYWORD_MAP) > 0:
		return _GRAPH_DATA, _ADJ_LIST
	
	try:
		# Try specific path or relative
		path = "data.json"
		if not os.path.exists(path):
			# Try backend/data.json
			path = os.path.join(os.getcwd(), "backend", "data.json")
		if not os.path.exists(path):
			# Try parent directory relative to this file
			path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data.json")
		
		print(f"DEBUG: Attempting to load data from {path}")
		if os.path.exists(path):
			with open(path, "r", encoding="utf-8") as f:
				_GRAPH_DATA = json.load(f)
			print(f"Loaded graph data: {len(_GRAPH_DATA.get('nodes', []))} nodes.")
		else:
			print("WARNING: No data.json found, using mock mode")
			_GRAPH_DATA = {
				"nodes": [{"id": f"A{i:03}", "name": f"学者_{i}", "weight": random.randint(5, 50)} for i in range(1, 101)],
				"edges": []
			}

		# Build Adjacency List
		_ADJ_LIST = {}
		nodes_map = {n["id"]: n for n in _GRAPH_DATA.get("nodes", []) if isinstance(n, dict) and "id" in n}
		for nid in nodes_map:
			_ADJ_LIST[nid] = []
			
		_KEYWORD_MAP = {nid: set() for nid in nodes_map}

		for e in _GRAPH_DATA.get("edges", []):
			u, v = e.get("source"), e.get("target")
			if not u or not v: continue
			
			try:
				w = int(e.get("weight", 1))
			except:
				w = 1
				
			titles = e.get("titles", [])
			if u in nodes_map and v in nodes_map:
				_ADJ_LIST[u].append({"authorId": v, "name": nodes_map[v].get("name", v), "weight": w, "titles": titles})
				_ADJ_LIST[v].append({"authorId": u, "name": nodes_map[u].get("name", u), "weight": w, "titles": titles})
				
				# Pre-build keywords
				words = set()
				for title in titles:
					if not isinstance(title, str): continue
					clean = title.lower().replace("《", "").replace("》", "").replace(",", "").replace(".", "")
					words.update({kw for kw in clean.split() if len(kw) > 3})
				_KEYWORD_MAP[u].update(words)
				_KEYWORD_MAP[v].update(words)
				
		# Sort by weight
		for k in _ADJ_LIST:
			_ADJ_LIST[k].sort(key=lambda x: x["weight"], reverse=True)
				
	except Exception as e:
		print(f"Error loading graph data: {e}")
		_GRAPH_DATA = {"nodes": [], "edges": []}
		_ADJ_LIST = {}
		_KEYWORD_MAP = {}
		
	return _GRAPH_DATA, _ADJ_LIST


@router.get("/search")
def search_author(name: str = Query(None), page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100)):
	graph, _ = load_graph_data()
	
	if not graph or not graph.get("nodes"):
		return {"total": 0, "page": page, "limit": limit, "items": []}

	nodes = graph["nodes"]
	
	if not name:
		# Page through all
		start = (page - 1) * limit
		end = start + limit
		# Safety sort
		def get_w(node):
			try: return int(node.get("weight", 0))
			except: return 0
		sorted_nodes = sorted(nodes, key=get_w, reverse=True)
		paginated = sorted_nodes[start:end]
		
		results = []
		for n in paginated:
			results.append({
				"authorId": n.get("id"),
				"name": n.get("name", "Unknown"),
				"paperCount": n.get("weight", 0)
			})
		return {"total": len(nodes), "page": page, "limit": limit, "items": results}

	# Filtering
	results = []
	query = name.lower()
	for n in nodes:
		if query in n.get("name", "").lower():
			results.append({
				"authorId": n.get("id"),
				"name": n.get("name"),
				"paperCount": n.get("weight", 0)
			})
			if len(results) >= 50: break
	
	results.sort(key=lambda x: x["paperCount"], reverse=True)
	return results


@router.get("/stats")
def get_graph_stats():
	graph, _ = load_graph_data()
	nodes = graph.get("nodes", [])
	edges = graph.get("edges", [])
	
	total_authors = len(nodes)
	total_collaborations = len(edges)
	
	# Safety sort for top scholars
	def get_w(node):
		try: return int(node.get("weight", 0))
		except: return 0
	top_authors = sorted(nodes, key=get_w, reverse=True)[:10]
	
	# Activity distribution
	dist = {"High (>50)": 0, "Medium (20-50)": 0, "Low (<20)": 0}
	for n in nodes:
		w = get_w(n)
		if w > 50: dist["High (>50)"] += 1
		elif w >= 20: dist["Medium (20-50)"] += 1
		else: dist["Low (<20)"] += 1

	return {
		"overview": {
			"totalAuthors": total_authors,
			"totalCollaborations": total_collaborations,
			"density": round(2 * total_collaborations / (total_authors * (total_authors - 1)) if total_authors > 1 else 0, 5)
		},
		"topScholars": [{"name": n.get("name", "Unknown"), "value": get_w(n)} for n in top_authors],
		"distribution": [{"name": k, "value": v} for k, v in dist.items()]
	}

@router.get("/author/{author_id}")
def get_author_neighbors(author_id: str, limit: int = Query(20, ge=1, le=200)):
	driver = get_driver()
	if driver is None:
		g_data, adj = load_graph_data()
		if adj and author_id in adj:
			direct_neighbors = adj[author_id][:limit]
			masked_nodes = {author_id}
			for n in direct_neighbors:
				masked_nodes.add(n["authorId"])
				
			internal_edges = []
			seen_edges = set()
			
			for u in masked_nodes:
				if u not in adj: continue
				for edge in adj[u]:
					v = edge["authorId"]
					if v in masked_nodes:
						u_v = sorted((u, v))
						key = f"{u_v[0]}-{u_v[1]}"
						if key not in seen_edges:
							seen_edges.add(key)
							internal_edges.append({
								"source": u, "target": v, "weight": edge["weight"],
								"paperTitles": edge.get("titles", [])
							})
			
			# Localization Helper
			def _loc(titles):
				if not titles: return []
				res = []
				for t in titles[:5]:
					if not isinstance(t, str): continue
					if "Network" in t or "Graph" in t: res.append(f"《图神经网络与{t.split()[-1]}研究》")
					elif "Learning" in t: res.append(f"《深度学习{t.split()[-1]}应用》")
					else: res.append(f"《{t} (中文版)》") 
				return res

			final_neighbors = []
			for n in direct_neighbors:
				n_copy = n.copy()
				n_copy["paperTitles"] = _loc(n.get("titles", []))
				final_neighbors.append(n_copy)
			
			author_name = "Unknown"
			for n in g_data.get("nodes", []):
				if n.get("id") == author_id:
					author_name = n.get("name", "Unknown")
					break

			return {
				"authorId": author_id,
				"name": author_name,
				"neighbors": final_neighbors,
				"edges": internal_edges,
				"version": "v4"
			}
		return {"authorId": author_id, "name": "Unknown", "neighbors": [], "edges": [], "version": "v4"}

	# Neo4j path (Minimal for now)
	return {"authorId": author_id, "neighbors": [], "error": "Neo4j mode active", "version": "v4"}


@router.get("/recommend/{author_id}")
def recommend_collaborators(author_id: str, top_k: int = Query(10, ge=1, le=50)):
	"""
	混合推荐策略 (V4 - Standardized):
	Always returns version tag.
	"""
	g_data, adj = load_graph_data() 
	final_recs = []
	seen_ids = {author_id}
	
	# Safety check
	if not g_data or "nodes" not in g_data:
		return {"authorId": author_id, "recommendations": [], "version": "v4", "debug": "data_not_loaded"}

	id_to_nodes = {n["id"]: n for n in g_data.get("nodes", []) if isinstance(n, dict) and "id" in n}
	
	# If ID not found, trying reload once
	if author_id not in id_to_nodes:
		g_data, adj = load_graph_data()
		id_to_nodes = {n["id"]: n for n in g_data.get("nodes", []) if isinstance(n, dict) and "id" in n}
		
	if author_id not in id_to_nodes:
		# Fallback to general experts even if this specific ID isn't found in memory
		# This handles cases where search results might be out of sync
		pass 

	# Neighbors
	my_neighbors = set(n["authorId"] for n in adj.get(author_id, []))
	seen_ids.update(my_neighbors)

	# --- Tier 1: Structural ---
	candidates_struct = {}
	for n_id in my_neighbors:
		if n_id not in adj: continue
		for neighbor_of_neighbor in adj[n_id]:
			cand_id = neighbor_of_neighbor["authorId"]
			if cand_id in seen_ids: continue
			candidates_struct[cand_id] = candidates_struct.get(cand_id, 0) + 1
	
	sorted_struct = sorted(candidates_struct.items(), key=lambda x: x[1], reverse=True)
	for cand_id, score in sorted_struct:
		if len(final_recs) >= top_k: break
		final_recs.append({
			"authorId": cand_id,
			"name": id_to_nodes.get(cand_id, {}).get("name", cand_id),
			"score": min(85 + score * 5, 99),
			"reason": f"有 {score} 位共同合作伙伴"
		})
		seen_ids.add(cand_id)

	# --- Tier 2: Semantic (Keyword Match) ---
	if len(final_recs) < top_k:
		target_kw = _KEYWORD_MAP.get(author_id, set())
		if target_kw:
			semantic_results = []
			for other_id, other_kw in _KEYWORD_MAP.items():
				if other_id in seen_ids: continue
				intersect = target_kw.intersection(other_kw)
				if intersect:
					j_score = len(intersect) / len(target_kw.union(other_kw))
					semantic_results.append((other_id, j_score, list(intersect)[:2]))
			
			semantic_results.sort(key=lambda x: x[1], reverse=True)
			for cand_id, j_score, common in semantic_results:
				if len(final_recs) >= top_k: break
				final_recs.append({
					"authorId": cand_id,
					"name": id_to_nodes.get(cand_id, {}).get("name", cand_id),
					"score": min(int(70 + j_score * 50), 89),
					"reason": f"研究领域重合: {', '.join(common)}..."
				})
				seen_ids.add(cand_id)

	# --- Tier 3: Popularity Fallback ---
	if len(final_recs) < top_k:
		def get_weight(node):
			try: return int(node.get("weight", 0))
			except: return 0
		experts = sorted(g_data.get("nodes", []), key=get_weight, reverse=True)
		for expert in experts:
			eid = expert.get("id")
			if not eid or eid in seen_ids: continue
			if len(final_recs) >= top_k: break
			final_recs.append({
				"authorId": eid,
				"name": expert.get("name", eid),
				"score": random.randint(50, 65),
				"reason": "领域高产专家推荐"
			})
			seen_ids.add(eid)

	return {"authorId": author_id, "recommendations": final_recs, "version": "v4"}
