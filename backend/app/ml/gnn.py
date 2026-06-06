from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

try:
	import torch
	from torch import nn
	import torch.nn.functional as F
	try:
		from torch_geometric.nn import SAGEConv
	except ImportError:
		SAGEConv = None
except ImportError:
	torch = None
	nn = None
	F = None
	SAGEConv = None
	class MockModule:
		pass
	class MockSAGE(MockModule):
		def __init__(self, *args, **kwargs): pass
		def __call__(self, *args, **kwargs): return None
	# If torch is missing, we can't define GraphSAGE inheriting from nn.Module properly at top level if nn is None
	# We will handle this by redefining GraphSAGE conditionally or making it a simple class.


if torch is not None:
	class GraphSAGE(nn.Module):
		def __init__(self, in_channels: int, hidden_channels: int = 64, out_channels: int = 64):
			super().__init__()
			self.conv1 = SAGEConv(in_channels, hidden_channels) if SAGEConv else nn.Linear(in_channels, hidden_channels)
			self.act = nn.ReLU()
			self.conv2 = SAGEConv(hidden_channels, out_channels) if SAGEConv else nn.Linear(hidden_channels, out_channels)

		def forward(self, x, edge_index):
			if SAGEConv:
				x = self.conv1(x, edge_index)
				x = self.act(x)
				x = self.conv2(x, edge_index)
				return x
			# Fallback: no graph aggregation, just MLP
			x = self.act(self.conv1(x))
			x = self.conv2(x)
			return x
else:
	class GraphSAGE:
		def __init__(self, *args, **kwargs): pass
		def __call__(self, *args, **kwargs): return None
		def eval(self): pass


@dataclass
class RecoResult:
	author_id: str
	recommendations: List[Dict]


def _build_induced_subgraph(session, author_id: str, max_nodes: int = 512) -> Tuple[List[str], List[Tuple[int, int]]]:
	# Fetch nodes and edges around anchor author
	q = (
		"""
		MATCH (a:Author {id: $id})-[:CO_AUTHOR]-(b:Author)
		WITH collect(distinct a) + collect(distinct b) AS nodes
		WITH nodes[0..$max] AS sub
		UNWIND sub AS n
		MATCH (n)-[r:CO_AUTHOR]-(m)
		WHERE m IN sub
		RETURN sub AS nodes, collect(distinct [elementId(n), elementId(m)]) AS edges, collect(distinct n.id) AS ids
		"""
	)
	rec = session.run(q, {"id": author_id, "max": max_nodes}).single()
	if not rec:
		return [], []
	ids: List[str] = rec["ids"] or []
	edges_elem: List[List[str]] = rec["edges"] or []
	index_of = {nid: i for i, nid in enumerate(ids)}
	edges: List[Tuple[int, int]] = []
	for a, b in edges_elem:
		ia = index_of.get(session.run("MATCH (n) WHERE elementId(n)=$e RETURN n.id", {"e": a}).single()[0])
		ib = index_of.get(session.run("MATCH (n) WHERE elementId(n)=$e RETURN n.id", {"e": b}).single()[0])
		if ia is not None and ib is not None:
			edges.append((ia, ib))
	return ids, edges


def recommend_with_common_neighbors(session, author_id: str, top_k: int = 10) -> RecoResult:
	q = (
		"""
		MATCH (a:Author {id: $id})-[:CO_AUTHOR]-(:Author)-[:CO_AUTHOR]-(cand:Author)
		WHERE a <> cand AND NOT (a)-[:CO_AUTHOR]-(cand)
		RETURN cand.id AS author_id, cand.name AS name, count(*) AS score
		ORDER BY score DESC
		LIMIT $k
		"""
	)
	rows = session.run(q, {"id": author_id, "k": top_k})
	recs = [{"authorId": r["author_id"], "name": r["name"], "score": int(r["score"]) } for r in rows]
	return RecoResult(author_id=author_id, recommendations=recs)


def recommend_with_gnn(session, author_id: str, top_k: int = 10) -> RecoResult:
	# For MVP: fall back to common-neighbor if torch-geometric not available
	if SAGEConv is None:
		return recommend_with_common_neighbors(session, author_id, top_k)
	# Minimal heuristic using degree as feature and SAGE to produce embeddings; then score by dot product
	ids, edges = _build_induced_subgraph(session, author_id)
	if not ids:
		return RecoResult(author_id=author_id, recommendations=[])
	index_of = {nid: i for i, nid in enumerate(ids)}
	deg_map = {nid: 0 for nid in ids}
	for s, t in edges:
		deg_map[ids[s]] += 1
		deg_map[ids[t]] += 1

	if torch is None:
		return recommend_with_common_neighbors(session, author_id, top_k)

	# import torch # Already imported globally or None
	# import torch.nn.functional as F

	x = torch.tensor([[math.log1p(deg_map[nid])] for nid in ids], dtype=torch.float32)
	if edges:
		edge_index = torch.tensor(list(zip(*edges)), dtype=torch.long)
	else:
		edge_index = torch.empty((2,0), dtype=torch.long)

	model = GraphSAGE(in_channels=1, hidden_channels=32, out_channels=32)
	model.eval()
	with torch.no_grad():
		emb = model(x, edge_index)

	anchor_idx = index_of.get(author_id)
	if anchor_idx is None:
		return RecoResult(author_id=author_id, recommendations=[])
	
	if emb is None: # Should not happen if torch is present
		return recommend_with_common_neighbors(session, author_id, top_k)

	anchor = F.normalize(emb[anchor_idx].unsqueeze(0), dim=-1)
	all_emb = F.normalize(emb, dim=-1)
	scores = torch.matmul(all_emb, anchor.T).squeeze(-1)

	# Exclude self and already connected neighbors
	connected = set()
	rows = session.run(
		"MATCH (a:Author {id:$id})-[:CO_AUTHOR]-(b:Author) RETURN b.id AS id",
		{"id": author_id},
	)
	for r in rows:
		connected.add(r["id"])  # type: ignore

	cand = []
	for nid, s in zip(ids, scores.tolist()):
		if nid == author_id or nid in connected:
			continue
		cand.append((nid, float(s)))
	
	cand.sort(key=lambda x: x[1], reverse=True)
	selected = cand[:top_k]
	results: List[Dict] = []
	for nid, s in selected:
		name_row = session.run("MATCH (n:Author {id:$id}) RETURN n.name AS name", {"id": nid}).single()
		results.append({"authorId": nid, "name": name_row["name"] if name_row else None, "score": round(s, 4)})
	return RecoResult(author_id=author_id, recommendations=results)


