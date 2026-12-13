from db import get_conn, GRAPH

LINK_DUPLICATES = """
SELECT * FROM cypher('__GRAPH__', $cy$
  MATCH (a:Person)-[]->(x)<-[]-(b:Person)
  WHERE a.member_id < b.member_id
    AND label(x) IN ['Phone', 'Email', 'Address']
    AND a.dob = b.dob
  WITH DISTINCT a.member_id AS aid, b.member_id AS bid
  MATCH (p1:Person {member_id: aid}), (p2:Person {member_id: bid})
  MERGE (p1)-[:SAME_AS {rule:'shared_identifier_and_dob'}]->(p2)
  RETURN p1.member_id, p2.member_id
$cy$) AS (id1 agtype, id2 agtype);
"""

BUILD_ENTITIES = """
SELECT * FROM cypher('__GRAPH__', $cy$
  MATCH (p:Person)-[:SAME_AS*0..5]-(q:Person)
  WITH p.member_id AS pid, min(q.member_id) AS root
  MATCH (person:Person {member_id: pid})
  MERGE (e:Entity {entity_id: root})
  MERGE (person)-[:RESOLVES_TO]->(e)
  RETURN root, pid
$cy$) AS (entity agtype, member_id agtype);
"""

REPORT = """
SELECT * FROM cypher('__GRAPH__', $cy$
  MATCH (p:Person)-[:RESOLVES_TO]->(e:Entity)
  RETURN e.entity_id, count(p), collect(p.name)
$cy$) AS (entity agtype, records agtype, names agtype);
"""

def clean(value):
    return str(value).strip('"')

def resolve(graph=GRAPH, show=10):
    q = lambda sql: sql.replace("__GRAPH__", graph)
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(q(LINK_DUPLICATES))
        print(f"SAME_AS links: {len(cur.fetchall())}")

        cur.execute(q(BUILD_ENTITIES))
        print(f"Records resolved: {len(cur.fetchall())}")

        cur.execute(q(REPORT))
        entities = sorted(cur.fetchall(), key=lambda r: -int(str(r[1])))
        print(f"\nReal people (entities): {len(entities)}  (showing top {show})")
        for entity, records, names in entities[:show]:
            print(f"  {clean(entity)}  ({records} records)  {names}")

if __name__ == "__main__":
    resolve()