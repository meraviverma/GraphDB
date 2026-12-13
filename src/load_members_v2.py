import csv
from db import get_conn, GRAPH

def lit(value):
    return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"

def row_to_map(r):
    return "{" + ", ".join(f"{k}: {lit(v)}" for k, v in r.items()) + "}"

def ensure_graph(cur, graph):
    cur.execute("SELECT count(*) FROM ag_graph WHERE name = %s", (graph,))
    if cur.fetchone()[0] == 0:
        cur.execute("SELECT create_graph(%s)", (graph,))
        print(f"Created graph '{graph}'")

def build_query(rows, graph):
    rows_literal = "[" + ", ".join(row_to_map(r) for r in rows) + "]"
    return f"""
    SELECT * FROM cypher('{graph}', $cy$
      UNWIND {rows_literal} AS r
      MERGE (p:Person {{member_id: r.member_id, name: r.name, dob: r.dob, source: r.source}})
      MERGE (ph:Phone {{number: r.phone}})
      MERGE (p)-[:HAS_PHONE]->(ph)
      MERGE (em:Email {{address: r.email}})
      MERGE (p)-[:HAS_EMAIL]->(em)
      MERGE (ad:Address {{line: r.line, city: r.city, pin: r.pin}})
      MERGE (p)-[:LIVES_AT]->(ad)
      MERGE (pg:Program {{code: r.program}})
      MERGE (p)-[:ENROLLED_IN]->(pg)
    $cy$) AS (v agtype);
    """

def load(path, graph=GRAPH, batch_size=200):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    with get_conn() as conn, conn.cursor() as cur:
        ensure_graph(cur, graph)
        for start in range(0, len(rows), batch_size):
            batch = rows[start:start + batch_size]
            cur.execute(build_query(batch, graph))
            print(f"  loaded rows {start + 1}-{start + len(batch)}")

        cur.execute(f"""SELECT * FROM cypher('{graph}', $cy$
            MATCH (n) RETURN label(n), count(*) $cy$) AS (label agtype, total agtype)""")
        print(f"Loaded {len(rows)} rows into '{graph}'. Graph now contains:")
        for label, total in cur.fetchall():
            print(f"  {label}: {total}")

if __name__ == "__main__":
    load("data/members.csv")