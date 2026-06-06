import json
import os
import sys
# Add parent dir to path to allow imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.pipelines.openalex import fetch_works_by_query, _short_id

def ingest_to_json(query="Artificial Intelligence", max_pages=8, output_file="data.json"):
    print(f"Fetching data for query: {query} (Filtering for CN institutions)...")
    
    nodes = {}  # id -> {id, name, weight}
    edges = {}  # source_target -> {source, target, weight}
    
    count = 0
    # Increase max_pages because we are filtering
    for work in fetch_works_by_query(query, max_pages=max_pages * 2):
        authorships = work.get("authorships", [])
        if not authorships or len(authorships) < 2:
            continue
            
        # Check for Chinese Institution
        has_cn = False
        for a in authorships:
            for inst in a.get("institutions", []):
                if inst.get("country_code") == "CN":
                    has_cn = True
                    break
            if has_cn:
                break
        
        if not has_cn:
            continue

        # Extract authors
        author_ids = []
        for a in authorships:
            author = a.get("author", {})
            if not author.get("id"):
                continue
            aid = _short_id(author["id"])
            name = author.get("display_name", "Unknown")
            
            # Simple heuristic: prioritize Chinese names if possible? 
            # No, just take all authors on these CN papers (collaboration network involves intl authors too)
            
            author_ids.append(aid)
            
            if aid not in nodes:
                nodes[aid] = {"id": aid, "name": name, "weight": 0} # weight = paper count
            nodes[aid]["weight"] += 1
            
        # Create edges
        for i in range(len(author_ids)):
            for j in range(i + 1, len(author_ids)):
                u, v = sorted([author_ids[i], author_ids[j]])
                key = f"{u}-{v}"
                if key not in edges:
                    edges[key] = {"source": u, "target": v, "weight": 0, "titles": []}
                edges[key]["weight"] += 1
                
                title = work.get("title", "Untitled")
                if title and title not in edges[key]["titles"]:
                     edges[key]["titles"].append(title)
        
        count += 1
        if count % 10 == 0:
            print(f"Processed {count} CN papers...")
            
        if count >= 200: # Target 200 papers
            break

    print(f"Finished. Total CN papers: {count}")
    print(f"Total Authors: {len(nodes)}")
    print(f"Total Edges: {len(edges)}")
    
    data = {
        "nodes": list(nodes.values()),
        "edges": list(edges.values())
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Saved to {output_file}")

if __name__ == "__main__":
    # Query for broad topic to find many CN papers
    ingest_to_json(query="Artificial Intelligence", max_pages=10)
