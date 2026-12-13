from load_members_v2 import load
from resolve_v2 import resolve
from evaluate import evaluate

GRAPH = "member360_big"
CSV = "data/generated_members.csv"

if __name__ == "__main__":
    print("=== 1. LOAD ===");     load(CSV, graph=GRAPH)
    print("\n=== 2. RESOLVE ==="); resolve(graph=GRAPH)
    print("\n=== 3. EVALUATE ==="); evaluate(GRAPH, CSV)