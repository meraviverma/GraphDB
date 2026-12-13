import csv
from collections import defaultdict
from itertools import combinations
from db import get_conn

def pairs(groups):
    """All record pairs that sit in the same group."""
    out = set()
    for members in groups.values():
        out.update(combinations(sorted(members), 2))
    return out

def evaluate(graph, csv_path):
    truth, names = defaultdict(list), {}
    with open(csv_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            truth[r["true_id"]].append(r["member_id"])
            names[r["member_id"]] = f"{r['name']} ({r['dob']})"

    predicted = defaultdict(list)
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(f"""SELECT * FROM cypher('{graph}', $cy$
            MATCH (p:Person)-[:RESOLVES_TO]->(e:Entity)
            RETURN e.entity_id, p.member_id $cy$) AS (entity agtype, member agtype)""")
        for entity, member in cur.fetchall():
            predicted[str(entity).strip('"')].append(str(member).strip('"'))

    true_pairs, pred_pairs = pairs(truth), pairs(predicted)
    correct = len(true_pairs & pred_pairs)
    precision = correct / len(pred_pairs) if pred_pairs else 0
    recall = correct / len(true_pairs) if true_pairs else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0

    print(f"\nReal people: {len(truth)}   Entities found: {len(predicted)}")
    print(f"True duplicate pairs: {len(true_pairs)}   Predicted pairs: {len(pred_pairs)}   Correct: {correct}")
    print(f"PRECISION: {precision:.1%}   RECALL: {recall:.1%}   F1: {f1:.1%}")

    print("\nWrong merges (sample):")
    for a, b in list(pred_pairs - true_pairs)[:5]:
        print(f"  {names[a]}  <->  {names[b]}")
    print("\nMissed matches (sample):")
    for a, b in list(true_pairs - pred_pairs)[:5]:
        print(f"  {names[a]}  <->  {names[b]}")