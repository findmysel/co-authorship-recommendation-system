
import sys
import os
import json

# Add backend to path so we can import app modules
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(current_dir, "backend")
sys.path.append(backend_dir)

print("="*50)
print("DIAGNOSTIC TOOL - CO-AUTHORSHIP SYSTEM")
print("="*50)

# 1. Check Python
print(f"[1] Python: {sys.version.split()[0]}")
print(f"[1] Path: {sys.executable}")

# 2. Check Data File
data_path = os.path.join(backend_dir, "data.json")
if os.path.exists(data_path):
    print(f"[2] data.json FOUND at: {data_path}")
    try:
        size = os.path.getsize(data_path)
        print(f"    Size: {size/1024:.2f} KB")
    except:
        print("    Error reading size")
else:
    print(f"[2] ERROR: data.json NOT FOUND at {data_path}")

# 3. Check Backend Import & Data Loading
print("[3] Attempting to load Backend Logic...")
try:
    from app.routers.graph import load_graph_data
    print("    Import Successful.")
    
    print("    Loading Graph Data...")
    graph, adj = load_graph_data()
    
    if graph:
        nodes = graph.get("nodes", [])
        edges = graph.get("edges", [])
        print(f"    SUCCESS! Loaded {len(nodes)} nodes and {len(edges)} edges.")
    else:
        print("    FAIL: Graph data is None or empty.")

except ImportError as e:
    print(f"    IMPORT ERROR: {e}")
    print("    (Did you install requirements.txt?)")
except Exception as e:
    print(f"    RUNTIME ERROR: {e}")
    import traceback
    traceback.print_exc()

print("="*50)
print("DIAGNOSIS COMPLETE")
print("Press Enter to exit...")
input()
