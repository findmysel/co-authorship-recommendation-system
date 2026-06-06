
import requests
import sys

BASE_URL = "http://127.0.0.1:8000/api"

def check_endpoint(endpoint):
    url = f"{BASE_URL}{endpoint}"
    print(f"Checking {url}...")
    try:
        resp = requests.get(url, timeout=5)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list):
                print(f"Response: List with {len(data)} items")
                if len(data) > 0:
                    print(f"Sample: {data[0]}")
            elif isinstance(data, dict):
                print(f"Response: Dict with keys {list(data.keys())}")
                if "nodes" in data:
                     print(f"Nodes count: {len(data['nodes'])}")
            else:
                print("Response:", data)
        else:
            print("Error:", resp.text)
    except Exception as e:
        print(f"Failed to connect: {e}")

if __name__ == "__main__":
    check_endpoint("/graph/stats")
    check_endpoint("/graph/search?limit=5")
    check_endpoint("/forum/posts")
