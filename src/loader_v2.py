"""Config-driven loader: which identifier nodes to build comes from config/er_rules.json."""
import csv
import json
from db import get_conn


def lit(value):
    """Safe Cypher string literal."""
    return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"


def to_map(d):
    return "{" + ", ".join(f"{k}: {lit(v)}" for k, v in d.items()) + "}"


def cy(graph, body, cols="v agtype"):
    return f"SELECT * FROM cypher('{graph}', $cy$\n{body}\n$cy$) AS ({cols});"


def batches(items, size):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def ensure_graph(cur, graph):
    cur.execute("SELECT count(*) FROM ag_graph WHERE name = %s", (graph,))
    if cur.fetchone()[0] == 0:
        cur.execute("SELECT create_graph(%s)", (graph,))
        print(f"Created graph '{graph}'")


def load(csv_path, config_path="config/er_rules.json", batch_size=200):
    with open(config_path, encoding="utf-8") as f:
        cfg = json.load(f)
    graph = cfg["graph"]

    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    with get_conn() as conn, conn.cursor() as cur:
        ensure_graph(cur, graph)

        # 1. Person nodes + Program enrolments
        for chunk in batches(rows, batch_size):
            items = [{"id": r["member_id"], "name": r["name"], "dob": r["dob"],
                      "source": r["source"], "program": r["program"]} for r in chunk]
            body = f"""UNWIND [{", ".join(to_map(i) for i in items)}] AS r
MERGE (p:Person {{member_id: r.id, name: r.name, dob: r.dob, source: r.source}})
MERGE (pg:Program {{code: r.program}})
MERGE (p)-[:ENROLLED_IN]->(pg)"""
            cur.execute(cy(graph, body))
        print(f"  persons  -> {len(rows)} records")

        # 2. One identifier type at a time, straight from the config
        for name, idf in cfg["identifiers"].items():
            props = idf["props"]                      # node property -> CSV column
            usable = [r for r in rows
                      if all(r.get(col, "").strip() for col in props.values())]
            for chunk in batches(usable, batch_size):
                items = [{"id": r["member_id"], **{p: r[col] for p, col in props.items()}}
                         for r in chunk]
                node_props = ", ".join(f"{p}: r.{p}" for p in props)
                body = f"""UNWIND [{", ".join(to_map(i) for i in items)}] AS r
MERGE (p:Person {{member_id: r.id}})
MERGE (n:{idf['label']} {{{node_props}}})
MERGE (p)-[:{idf['rel']}]->(n)"""
                cur.execute(cy(graph, body))
            skipped = len(rows) - len(usable)
            print(f"  {name:<8} -> {len(usable)} links ({skipped} records had no value, skipped)")

        cur.execute(cy(graph, "MATCH (n) RETURN label(n), count(*)", "label agtype, total agtype"))
        print(f"Graph '{graph}' now contains:")
        for label, total in cur.fetchall():
            print(f"  {label}: {total}")
