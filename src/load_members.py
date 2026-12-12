import csv
from db import get_conn, GRAPH

def lit(value):
    return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"

def row_to_map(r):
    return "{" + ", ".join(f"{k}: {lit(v)}" for k, v in r.items()) + "}"

def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    rows_literal = "[" + ", ".join(row_to_map(r) for r in rows) + "]"

    query = f"""
    SELECT * FROM cypher('{GRAPH}', $cy$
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
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(query)
        cur.execute(f"""SELECT * FROM cypher('{GRAPH}', $cy$
            MATCH (n) RETURN label(n), count(*) $cy$) AS (label agtype, total agtype)""")
        print(f"Loaded {len(rows)} rows. Graph now contains:")
        for label, total in cur.fetchall():
            print(f"  {label}: {total}")

if __name__ == "__main__":
    load("data/members.csv")