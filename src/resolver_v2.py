"""Config-driven entity resolution.

1. Mandatory (conflict) conditions: must ALL pass, otherwise never merge.
2. Match rules: tried in order; a pair is merged if ANY enabled rule matches.
   The first rule that matches a pair is recorded on its SAME_AS edge.
"""
import json
from db import get_conn


def load_config(path="config/er_rules.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def lit(value):
    return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"


def cy(graph, body, cols="v agtype"):
    return f"SELECT * FROM cypher('{graph}', $cy$\n{body}\n$cy$) AS ({cols});"


def clean(value):
    return str(value).strip('"')


# ---------- building the Cypher from the config ----------

def mandatory_conditions(cfg):
    """Each mandatory rule becomes one WHERE condition."""
    conditions = []
    for m in cfg.get("mandatory", []):
        f = m["field"]
        if m.get("check", "exact") == "first_letter":
            same = f"left(a.{f}, 1) = left(b.{f}, 1)"
        else:                                                    # "exact"
            same = f"a.{f} = b.{f}"
        if m.get("when_missing", "allow") == "allow":            # a missing value is not a conflict
            same = (f"({same} OR a.{f} IS NULL OR b.{f} IS NULL "
                    f"OR a.{f} = '' OR b.{f} = '')")
        conditions.append(same)
    return conditions


def rule_query(cfg, rule):
    """['phone', 'email'] -> both people share the SAME Phone node AND the SAME Email node."""
    patterns = []
    for i, name in enumerate(rule["all_of"]):
        idf = cfg["identifiers"][name]
        a = "(a:Person)" if i == 0 else "(a)"
        b = "(b:Person)" if i == 0 else "(b)"
        patterns.append(f"{a}-[:{idf['rel']}]->(:{idf['label']})<-[:{idf['rel']}]-{b}")

    where = ["a.member_id < b.member_id"] + mandatory_conditions(cfg)
    body = ("MATCH " + ",\n      ".join(patterns) +
            "\nWHERE " + "\n  AND ".join(where) +
            "\nRETURN DISTINCT a.member_id, b.member_id")
    return cy(cfg["graph"], body, "a_id agtype, b_id agtype")


RESET = [
    "MATCH (:Person)-[s:SAME_AS]->(:Person) DELETE s",
    "MATCH (e:Entity) DETACH DELETE e",
]

BUILD_ENTITIES = """MATCH (p:Person)-[:SAME_AS*0..5]-(q:Person)
WITH p.member_id AS pid, min(q.member_id) AS root
MATCH (person:Person {member_id: pid})
MERGE (e:Entity {entity_id: root})
MERGE (person)-[:RESOLVES_TO]->(e)
RETURN root, pid"""


def write_links(cur, graph, links, batch_size=200):
    items = list(links.items())
    for start in range(0, len(items), batch_size):
        chunk = items[start:start + batch_size]
        rows = ", ".join(f"{{a: {lit(a)}, b: {lit(b)}, rule: {lit(r)}}}" for (a, b), r in chunk)
        body = f"""UNWIND [{rows}] AS l
WITH l
MATCH (p1:Person {{member_id: l.a}}), (p2:Person {{member_id: l.b}})
MERGE (p1)-[:SAME_AS {{rule: l.rule}}]->(p2)"""
        cur.execute(cy(graph, body))


# ---------- the resolver ----------

def resolve(config_path="config/er_rules.json"):
    cfg = load_config(config_path)
    graph = cfg["graph"]
    links = {}                      # (id_a, id_b) -> name of the first rule that matched

    print("Mandatory conditions (all must pass):")
    for cond in mandatory_conditions(cfg):
        print(f"  {cond}")

    with get_conn() as conn, conn.cursor() as cur:
        for q in RESET:             # start clean, so a changed rule set is measured fairly
            cur.execute(cy(graph, q))

        print("\nMatch rules (in order, any one is enough):")
        for rule in cfg["match_rules"]:
            if not rule.get("enabled", True):
                print(f"  {rule['name']:<20} skipped (disabled)")
                continue
            cur.execute(rule_query(cfg, rule))
            found = [(clean(a), clean(b)) for a, b in cur.fetchall()]
            new = [pair for pair in found if pair not in links]
            for pair in new:
                links[pair] = rule["name"]
            print(f"  {rule['name']:<20} matched {len(found):>4} pairs, {len(new):>4} new")

        write_links(cur, graph, links)
        cur.execute(cy(graph, BUILD_ENTITIES, "entity agtype, member_id agtype"))
        cur.execute(cy(graph, "MATCH (e:Entity) RETURN count(e)", "n agtype"))
        print(f"\nSAME_AS links: {len(links)}   Entities: {cur.fetchone()[0]}")

    return links


if __name__ == "__main__":
    resolve()
