# 🕸️ Graph Databases & Apache AGE: The Deeper Guide

> [!NOTE]
> **How to read this guide.** Every concept has a 🧠 **idea**, a 🧪 **full runnable query** on your `member360` graph, and a 💡 **what it does** explanation.
> Colours: 🔵 notes · 🟢 tips · 🟣 important · 🟡 warnings · 🔴 cautions.
> **Viewing tip:** this renders fully coloured on **GitHub**. In **VS Code**, open it with `Ctrl+Shift+V` (preview); for the diagrams, install the extension **"Markdown Preview Mermaid Support"**.

---

## 📚 Contents

| # | Chapter | You'll learn |
|---|---|---|
| 1 | 🌍 Graph thinking | Why graphs, and when *not* to use them |
| 2 | 🧱 The property graph model | Nodes, edges, labels, properties, and the alternatives |
| 3 | 📐 Graph vocabulary | Degree, path, hop, component, supernode... |
| 4 | 🏗️ Graph data modelling | The design patterns professionals use |
| 5 | 🔍 Query patterns | Traversal, paths, aggregation, recommendations, fraud |
| 6 | ⚙️ How Apache AGE works inside | Catalog, graphid, tables, Cypher → SQL |
| 7 | 🚀 Performance | Indexes, EXPLAIN, supernodes, bulk loading |
| 8 | 🧰 More AGE features | OPTIONAL MATCH, CASE, paths, prepared statements |
| 9 | 🧮 Graph algorithms | Components, centrality, shortest path |
| 10 | 🌐 The graph landscape | Neo4j, Neptune, GQL, SQL/PGQ, Gremlin, SPARQL |
| 11 | 🤖 Knowledge graphs & GraphRAG | How graphs feed LLMs |
| 12 | 🏋️ Practice exercises | With hidden answers |
| 13 | 🎤 Interview Q&A | Ready-to-say answers |

---

## 1. 🌍 Graph thinking

### 🧠 The idea
A **relational database** is great at *rows*: "give me all payments over ₹10,000".
A **graph database** is great at *connections*: "who is connected to whom, how, and through what?"

```mermaid
flowchart LR
    R1["Ravi Kumar Verma"] -->|HAS_PHONE| P(("📞 9810000001"))
    R2["R. K. Verma"] -->|HAS_PHONE| P
    R1 -->|HAS_EMAIL| E(("✉️ ravi.verma@"))
    R3["Ravi Varma"] -->|HAS_EMAIL| E
    style P fill:#FAC775,stroke:#854F0B,color:#412402
    style E fill:#9FE1CB,stroke:#0F6E56,color:#04342C
    style R1 fill:#CECBF6,stroke:#534AB7,color:#26215C
    style R2 fill:#CECBF6,stroke:#534AB7,color:#26215C
    style R3 fill:#CECBF6,stroke:#534AB7,color:#26215C
```

### ✅ When a graph is the right tool

| 🟢 Use a graph when... | Example |
|---|---|
| Relationships are the **main question** | "Who shares an identifier with whom?" |
| You need **multi-hop** answers | "Friends of friends", "R. K. Verma → Ravi → Ravi Varma" |
| The **shape** varies | People with 0, 1 or 10 phones |
| You look for **patterns** | Rings, chains, triangles (fraud) |
| Data comes from **many sources** that must be linked | Member 360, Customer 360 |

### ❌ When it is NOT

| 🔴 Avoid a graph when... | Better choice |
|---|---|
| Mostly totals, sums, reports | Relational / warehouse (SQL, Delta) |
| Simple lookups by key | Relational / key-value |
| Huge append-only events | Event store, data lake |

> [!TIP]
> **The AGE superpower:** you don't have to choose. Graph *and* tables live in one Postgres, so you use each where it fits (chapter 6).

---

## 2. 🧱 The property graph model

### 🧠 The four building blocks

| Block | Symbol | Your example |
|---|---|---|
| 🟣 **Node** (vertex) | `( )` | `(p:Person)` |
| 🟠 **Relationship** (edge) | `-[ ]->` | `-[:HAS_PHONE]->` |
| 🏷️ **Label / type** | `:Name` | `:Person`, `:HAS_PHONE` |
| 📝 **Property** | `{key: value}` | `{name: 'Ravi', dob: '1993-04-12'}` |

Rules of the **labelled property graph (LPG)**:
- Every edge has a **direction** and **exactly one type**.
- Edges always connect **two nodes**: no dangling edges.
- Both nodes **and** edges can carry properties (`ENROLLED_IN {date: ...}`).

> [!IMPORTANT]
> **AGE specific:** a node has **exactly one label**. Neo4j allows `(:Person:Customer)`; AGE does not. Model "multiple roles" as a property (`roles: ['customer','student']`) or as edges to role nodes.

### 🔁 The other graph model: RDF (triples)

| | Property graph (AGE, Neo4j) | RDF / triple store (SPARQL) |
|---|---|---|
| Unit | Nodes + edges with properties | **Triples**: subject → predicate → object |
| Example | `(Ravi)-[:HAS_PHONE]->(9810…)` | `:Ravi :hasPhone "9810…" .` |
| Properties on edges | ✅ Natural | ⚠️ Awkward (needs reification) |
| Strength | Apps, analytics, ER | Linked open data, ontologies, reasoning |
| Query language | Cypher / GQL | SPARQL |

> [!NOTE]
> In data-engineering jobs, "knowledge graph" usually means a **property graph** (Neo4j / AGE). RDF appears more in semantic-web, pharma and government data.

---

## 3. 📐 Graph vocabulary

| Term | Meaning | In member360 |
|---|---|---|
| **Degree** | Number of edges on a node | Phone `9810000006` has degree 2 (Sneha, Kavya) |
| **In / out degree** | Incoming / outgoing edges | Program DS101 has a high *in*-degree |
| **Hop** | One step along an edge | Person → Phone = 1 hop |
| **Path** | A chain of nodes + edges | R. K. Verma → Ravi → Ravi Varma |
| **Path length** | Number of hops | That path = 2 |
| **Neighbourhood** | Nodes within *n* hops | "Everything 2 hops from Ravi" |
| **Connected component** | A group where everyone can reach everyone | An Entity cluster is a SAME_AS component |
| **Cycle** | A path returning to its start | A → B → C → A (fraud rings) |
| **Supernode** | A node with a *huge* degree | `Program DS101`: every student points to it |
| **Bipartite graph** | Two node types, edges only between them | Person ↔ Phone |

### 🧪 Full query: degree of every identifier node

```sql
SELECT * FROM cypher('member360', $$
  MATCH (x)<-[r]-(p:Person)
  WHERE label(x) IN ['Phone', 'Email', 'Address', 'Program']
  RETURN label(x), count(r) AS degree, properties(x)
  ORDER BY degree DESC
  LIMIT 8
$$) AS (node_type agtype, degree agtype, details agtype);
```

### 💡 What it does
1. Finds every Phone / Email / Address / Program node `x` and every Person edge pointing into it.
2. `count(r)` = **in-degree**: how many people point at it.
3. Sorted highest first: **Programs top the list** (supernodes), then shared addresses and phones (households and duplicates).

> [!WARNING]
> High-degree identifier nodes are **suspicious**: one phone shared by 15 "different" people is either a call-centre number, a data-entry default like `0000000000`, or **fraud**. Real ER pipelines exclude such "hub" values from matching.

---

## 4. 🏗️ Graph data modelling

### 🧠 Pattern 1: property, node, or edge?

```mermaid
flowchart TD
    Q{"Is the value SHARED<br/>between records and is<br/>sharing meaningful?"}
    Q -->|Yes| N["🟢 Make it a NODE<br/>(Phone, Email, Address)"]
    Q -->|No| Q2{"Does it describe<br/>a CONNECTION?"}
    Q2 -->|Yes| E["🟠 Put it on the EDGE<br/>(ENROLLED_IN.date)"]
    Q2 -->|No| P["🔵 Keep it a PROPERTY<br/>(name, dob)"]
```

### 🧠 Pattern 2: records + entity (the identity-resolution pattern)
Keep **raw source records** untouched and add a **golden Entity** layer on top:

```mermaid
flowchart LR
    A["Person M001<br/>(form)"] -->|RESOLVES_TO| E{{"⭐ Entity M001"}}
    B["Person M007<br/>(crm)"] -->|RESOLVES_TO| E
    C["Person M011<br/>(fees)"] -->|RESOLVES_TO| E
    A -.SAME_AS.- B
    A -.SAME_AS.- C
    style E fill:#FAC775,stroke:#854F0B,color:#412402
```
✅ Auditable (you can always see *why* records were merged) · ✅ Reversible (delete one SAME_AS and re-cluster) · ✅ Source data never lost.

### 🧠 Pattern 3: edge or intermediate node?
`ENROLLED_IN` is an **edge**. But what if an enrolment has payments, a mentor and a status history? Then **promote it to a node**:

```
Simple:    (Person)-[:ENROLLED_IN {date}]->(Program)
Promoted:  (Person)-[:MADE]->(Enrolment {date, status})-[:FOR]->(Program)
                                   └──[:PAID_BY]->(Payment)
```
> [!TIP]
> **Rule of thumb:** if you want to connect *other things* to a relationship, it should be a **node**. This is called **reification**.

### 🧠 Pattern 4: time and history
Don't overwrite. Add validity to edges:
```
(Person)-[:LIVES_AT {from: '2022-01-01', to: '2025-06-30'}]->(Address A)
(Person)-[:LIVES_AT {from: '2025-07-01'}]->(Address B)
```
Query "where did Ravi live in 2024?" with `WHERE r.from <= '2024-06-01' AND (r.to IS NULL OR r.to >= '2024-06-01')`.

### 🧠 Pattern 5: avoid supernodes in hot paths
`Program DS101` is connected to *every* DS101 student. Patterns that pass **through** it (`(a)-[]->(x)<-[]-(b)` without a label filter) explode into thousands of pairs.
> [!CAUTION]
> Always filter the middle node: `label(x) IN ['Phone','Email','Address']`, or better, name the edge types directly, like the v2 rule engine does: `(a)-[:HAS_PHONE]->(:Phone)<-[:HAS_PHONE]-(b)`.

---

## 5. 🔍 Query patterns

### 🧭 5.1 Traversal: "what is around this node?"

```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person {member_id:'M001'})-[*1..2]-(x)
  RETURN DISTINCT label(x), properties(x)
$$) AS (node_type agtype, details agtype);
```
💡 Starts at Ravi (M001) and walks **1 to 2 hops in any direction** over **any edge type** (`[*1..2]` with no type). Returns everything within reach: his phone, email, address and program (1 hop), and the *people* who share them (2 hops).

> [!WARNING]
> `[*1..2]` with no type passes through the DS101 supernode, so you'll also get every DS101 student. Stay focused by naming the edge type (`[:SAME_AS*1..2]`), or filter the nodes you reach with `WHERE label(x) <> 'Program'`.

### 🛤️ 5.2 Path: "how are these two connected?"

```sql
SELECT * FROM cypher('member360', $$
  MATCH path = (a:Person {member_id:'M007'})-[:SAME_AS*1..5]-(b:Person {member_id:'M011'})
  RETURN length(path), [n IN nodes(path) | n.name]
  ORDER BY length(path)
  LIMIT 1
$$) AS (hops agtype, route agtype);
```
💡
1. `path = ...` stores the whole route in a variable.
2. Finds every SAME_AS route from R. K. Verma (M007) to Ravi Varma (M011), 1–5 hops.
3. `length(path)` = number of hops. `nodes(path)` = the nodes along the way, and `[n IN ... | n.name]` turns them into a list of names.
4. `ORDER BY length LIMIT 1` keeps the **shortest** route.

Expected: `2 | ["R. K. Verma", "Ravi Kumar Verma", "Ravi Varma"]`

> [!NOTE]
> AGE has no built-in `shortestPath()` function. The `ORDER BY length(path) LIMIT 1` trick above is the standard workaround for small graphs.

### 📊 5.3 Aggregation: "after ER, who really took several programs?"

```sql
SELECT * FROM cypher('member360', $$
  MATCH (e:Entity)<-[:RESOLVES_TO]-(:Person)-[:ENROLLED_IN]->(c:Program)
  WITH e, collect(DISTINCT c.code) AS programs
  WHERE size(programs) > 1
  RETURN e.entity_id, programs
$$) AS (person agtype, programs agtype);
```
💡 Walks Entity → its records → their programs, collects the **distinct** programs per real person, and keeps people with more than one.
🎯 **Insight:** before ER, every record had one program. **Only after resolution** can you see that Ravi (M001) is really enrolled in DS101, ML201 *and* GA301. That's the business value of a Member 360.

### 🕵️ 5.4 Fraud-style pattern: "one phone, many real people"

```sql
SELECT * FROM cypher('member360', $$
  MATCH (ph:Phone)<-[:HAS_PHONE]-(:Person)-[:RESOLVES_TO]->(e:Entity)
  WITH ph, count(DISTINCT e) AS real_people, collect(DISTINCT e.entity_id) AS who
  WHERE real_people >= 2
  RETURN ph.number, real_people, who
$$) AS (phone agtype, real_people agtype, entities agtype);
```
💡 Counts how many **different real people** (entities, not records) use each phone. Two people → family phone (Sneha and Kavya). Ten people → investigate.

### 🎁 5.5 Recommendation: "people like you also took..."

```sql
SELECT * FROM cypher('member360', $$
  MATCH (me:Entity {entity_id:'M002'})<-[:RESOLVES_TO]-(:Person)-[:ENROLLED_IN]->(c:Program)
        <-[:ENROLLED_IN]-(:Person)-[:RESOLVES_TO]->(other:Entity)
  WHERE other.entity_id <> me.entity_id
  MATCH (other)<-[:RESOLVES_TO]-(:Person)-[:ENROLLED_IN]->(rec:Program)
  WITH rec, count(DISTINCT other) AS score
  RETURN rec.code, score
  ORDER BY score DESC
$$) AS (program agtype, score agtype);
```
💡 Finds people who share a program with Priya (M002), then looks at **all** their programs and ranks them by how many of those people took them. That's the classic "customers who bought X also bought Y", in one query.

---

## 6. ⚙️ How Apache AGE works inside

### 🧠 The big picture

```mermaid
flowchart LR
    Q["Your SQL with<br/>cypher('g', $$...$$)"] --> P["🔤 AGE parser<br/>reads the Cypher"]
    P --> T["🔁 Transform into a<br/>Postgres query tree<br/>(scans + joins)"]
    T --> O["🧮 Postgres planner<br/>picks indexes and join order"]
    O --> X["⚡ Executor runs it on<br/>ordinary tables"]
    X --> R["📤 Rows of agtype"]
    style P fill:#CECBF6,stroke:#534AB7,color:#26215C
    style T fill:#CECBF6,stroke:#534AB7,color:#26215C
    style O fill:#9FE1CB,stroke:#0F6E56,color:#04342C
    style X fill:#9FE1CB,stroke:#0F6E56,color:#04342C
```
> [!IMPORTANT]
> AGE does **not** have its own storage engine. Cypher is **translated** into normal Postgres plans. That's why Postgres indexes, transactions, backups and security all just work, and also why very deep traversals are slower than in a native graph DB (each hop is a join).

### 🗂️ The catalog: where AGE keeps track of graphs

```sql
SELECT * FROM ag_catalog.ag_graph;
```
💡 One row per graph (`enrolment`, `member360`, `member360_big`...) with the schema it lives in.

```sql
SELECT name, kind, relation FROM ag_catalog.ag_label ORDER BY relation;
```
💡 One row per label. `kind` = `v` (vertex) or `e` (edge). `relation` = the actual table, e.g. `member360."Person"`.

### 🧬 Table inheritance: why `MATCH (n)` sees everything
Inside each graph schema there are two hidden **parent tables**:

```mermaid
flowchart TD
    V["_ag_label_vertex<br/>(parent of all node tables)"] --> P["Person"]
    V --> PH["Phone"]
    V --> EM["Email"]
    V --> EN["Entity"]
    E["_ag_label_edge<br/>(parent of all edge tables)"] --> HP["HAS_PHONE"]
    E --> SA["SAME_AS"]
    E --> RT["RESOLVES_TO"]
    style V fill:#FAC775,stroke:#854F0B,color:#412402
    style E fill:#F5C4B3,stroke:#993C1D,color:#4A1B0C
```
Every label table **inherits** from a parent (a Postgres feature). `MATCH (n)` with **no label** scans the parent, which means **every node table**.
> [!WARNING]
> On big graphs, `MATCH (n)` without a label is a full scan of everything. Always add a label when you can.

### 🔢 graphid: the ID of every node and edge

```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person {member_id:'M001'}) RETURN id(p), p
$$) AS (internal_id agtype, person agtype);
```
💡 `id(p)` is a 64-bit **graphid**: the high bits hold the **label id**, the low bits a **sequence number**. That's how AGE knows which table a node lives in just from its id, and how edges point to nodes (`start_id`, `end_id`).

> [!CAUTION]
> Never use `id()` as a business key. It can differ after a reload. Use your own keys (`member_id`).

### 🧾 agtype: AGE's data type
- A **superset of JSON**: strings, numbers, booleans, null, lists, maps, plus `vertex`, `edge` and `path`.
- When you `RETURN p` you get the whole node: `{"id": ..., "label": "Person", "properties": {...}}::vertex`.
- Strings come back **quoted** (`"M001"`), hence the `trim(both '"' ...)` trick when joining with SQL.

---

## 7. 🚀 Performance

### 🧪 7.1 See the plan with EXPLAIN

```sql
EXPLAIN ANALYZE
SELECT * FROM cypher('member360_big', $$
  MATCH (p:Person) WHERE p.member_id = 'G00003' RETURN p.name
$$) AS (name agtype);
```
💡 Shows how Postgres executes the Cypher. Look for **`Seq Scan on "Person"`** (reads every row 🔴) vs **`Index Scan`** (jumps straight to the row 🟢), plus the actual time.

### 🧪 7.2 Add indexes on the keys you filter by

```sql
-- B-tree index: fast for WHERE p.member_id = '...'
CREATE INDEX person_member_id_idx
  ON member360_big."Person" (ag_catalog.agtype_access_operator(properties, '"member_id"'::agtype));

-- GIN index: fast for map patterns like MATCH (p:Person {member_id: '...'})
CREATE INDEX person_props_gin
  ON member360_big."Person" USING gin (properties);

-- Help MERGE find shared nodes quickly during loading
CREATE INDEX phone_number_idx
  ON member360_big."Phone" (ag_catalog.agtype_access_operator(properties, '"number"'::agtype));

ANALYZE member360_big."Person";
```
💡 Re-run the EXPLAIN from 7.1. The `Seq Scan` should become an `Index Scan`, and the time should drop. `ANALYZE` refreshes Postgres's statistics so the planner makes good choices.

> [!TIP]
> Edge tables benefit from indexes on `start_id` and `end_id` too:
> `CREATE INDEX ON member360_big."HAS_PHONE" (start_id);` and `... (end_id);`

### 📋 7.3 Performance checklist

| ✅ Do | ❌ Avoid |
|---|---|
| Always use labels: `(p:Person)` | `MATCH (n)` on big graphs |
| Name edge types: `-[:HAS_PHONE]->` | `-[]->` through supernodes |
| Bound path lengths: `*1..5` | Unbounded `*` |
| Index filtered properties | Filtering on unindexed properties at scale |
| Batch loads (200–1,000 rows per UNWIND) | One query per row |
| `ANALYZE` after big loads | Stale statistics |
| Bulk CSV loader for millions of rows | MERGE for initial bulk loads |

### 📦 7.4 Bulk loading for millions of rows
```sql
SELECT load_labels_from_file('member360_big', 'Person', '/data/persons.csv');
SELECT load_edges_from_file('member360_big', 'HAS_PHONE', '/data/has_phone.csv');
```
💡 Much faster than MERGE because it skips the "does it exist?" checks.
- The file path is on the **database server**, so with Docker copy it in first: `docker cp persons.csv age:/data/`.
- Vertex CSVs need an `id` column. Edge CSVs need `start_id, start_vertex_type, end_id, end_vertex_type`.
> [!WARNING]
> It **doesn't de-duplicate**. Use it for the first big load of clean data, and MERGE for incremental updates.

---

## 8. 🧰 More AGE features

### 🧪 8.1 OPTIONAL MATCH: keep rows even when part is missing (like LEFT JOIN)

```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person)
  OPTIONAL MATCH (p)-[:SAME_AS]-(dup:Person)
  RETURN p.name, count(dup) AS duplicates
  ORDER BY duplicates DESC
$$) AS (name agtype, duplicates agtype);
```
💡 Lists **every** person, including those with no SAME_AS links. With a plain MATCH, people without duplicates would disappear. Here they show `0`.

### 🧪 8.2 CASE: if/else inside a query

```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person)-[:RESOLVES_TO]->(e:Entity)
  WITH e, count(p) AS records
  RETURN e.entity_id, records,
         CASE WHEN records >= 3 THEN 'high duplication'
              WHEN records = 2  THEN 'duplicate'
              ELSE 'unique' END AS status
$$) AS (entity agtype, records agtype, status agtype);
```
💡 Labels each real person by how many records they had.

### 🧪 8.3 List comprehension and keys()

```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person {member_id:'M001'})
  RETURN keys(p), [k IN keys(p) WHERE k <> 'source'] AS useful_keys
$$) AS (all_keys agtype, useful_keys agtype);
```
💡 `keys(p)` lists the property names. The `[x IN list WHERE condition]` form filters a list, like a Python list comprehension.

### 🧪 8.4 UNION: combine two results

```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Phone)  RETURN 'phone'  AS kind, count(p) AS total
  UNION
  MATCH (e:Email)  RETURN 'email'  AS kind, count(e) AS total
$$) AS (kind agtype, total agtype);
```

### 🧪 8.5 Prepared statements: safe parameters (no string building)

```sql
PREPARE find_person(agtype) AS
SELECT * FROM cypher('member360', $$
  MATCH (p:Person {member_id: $id})-[:RESOLVES_TO]->(e:Entity)
  RETURN p.name, e.entity_id
$$, $1) AS (name agtype, entity agtype);

EXECUTE find_person('{"id": "M007"}');
```
💡
1. `PREPARE` defines a reusable query with **one parameter**, `$1`, of type agtype.
2. Inside the Cypher, `$id` reads the `id` key from that parameter.
3. `EXECUTE` passes the parameters as a JSON map.

> [!TIP]
> This is the **safe** way to pass user input. It avoids the manual escaping (`lit()`) your loader does, and it protects against injection.

### 🧪 8.6 Edge helpers: startNode, endNode, type

```sql
SELECT * FROM cypher('member360', $$
  MATCH ()-[s:SAME_AS]->()
  WITH s, startNode(s) AS a, endNode(s) AS b
  RETURN a.name, type(s), b.name, s.rule
$$) AS (from_person agtype, rel agtype, to_person agtype, rule agtype);
```

---

## 9. 🧮 Graph algorithms

| Algorithm | Question it answers | How in AGE |
|---|---|---|
| 🔗 **Connected components** | Which records form one group? | ✅ You built it: `SAME_AS*0..5` + `min()` |
| ⭐ **Degree centrality** | Who / what is most connected? | ✅ `count()` of edges (chapter 3) |
| 🛤️ **Shortest path** | Closest route between two nodes | ✅ VLE + `ORDER BY length(path) LIMIT 1` |
| 🌐 **PageRank** | Who is most *influential*? | 🐍 Python + NetworkX |
| 👥 **Community detection** (Louvain) | Natural clusters / households / rings | 🐍 Python + NetworkX |
| 🔺 **Triangle count** | Tightly-knit groups (fraud) | ✅ Cypher pattern `(a)--(b)--(c)--(a)` |

### 🐍 Export to NetworkX for heavier algorithms

```python
import networkx as nx
from db import get_conn

G = nx.Graph()
with get_conn() as conn, conn.cursor() as cur:
    cur.execute("""SELECT * FROM cypher('member360', $cy$
        MATCH (a:Person)-[r]->(x) WHERE label(x) IN ['Phone','Email','Address']
        RETURN a.member_id, x.number, x.address, x.line $cy$)
        AS (person agtype, phone agtype, email agtype, line agtype)""")
    for person, phone, email, line in cur.fetchall():
        node = phone or email or line
        G.add_edge(str(person), str(node))

print("Components:", nx.number_connected_components(G))
print("Top PageRank:", sorted(nx.pagerank(G).items(), key=lambda kv: -kv[1])[:5])
```
💡 Pulls Person–identifier edges out of AGE into a NetworkX graph in Python memory, then runs algorithms AGE doesn't have built in. Needs `pip install networkx`.

> [!NOTE]
> **Neo4j** ships a full algorithm library (GDS). With **AGE**, the pattern is *store and query in AGE, compute heavy algorithms in Python or Spark*. Be ready to say this in interviews.

---

## 10. 🌐 The graph landscape

### 🗣️ Query languages

| Language | Style | Where |
|---|---|---|
| **Cypher / openCypher** | ASCII-art patterns | Neo4j, **AGE**, Memgraph, Neptune |
| **GQL** | ISO standard graph query language (published 2024), Cypher-like | The future common standard |
| **SQL/PGQ** | Graph pattern matching *inside SQL* (SQL:2023) | Relational DBs adding graph features |
| **Gremlin** | Step-by-step traversal (`g.V().out()...`) | Apache TinkerPop, Neptune, JanusGraph |
| **SPARQL** | Triple patterns | RDF stores |

### 🏢 Databases

| Database | Type | 🟢 Known for |
|---|---|---|
| **Apache AGE** | Postgres extension | Graph + SQL + vectors in one DB; Azure managed |
| **Neo4j** | Native graph DB | Most popular; GDS algorithms; Bloom visualisation |
| **Amazon Neptune** | Managed cloud graph | AWS; property graph + RDF |
| **TigerGraph** | Distributed native graph | Very large-scale analytics |
| **Memgraph** | In-memory graph | Real-time streaming graphs |
| **ArangoDB** | Multi-model | Documents + graph together |

> [!TIP]
> Because AGE speaks **openCypher**, most of what you learned transfers directly to Neo4j, Memgraph and Neptune.

---

## 11. 🤖 Knowledge graphs & GraphRAG

### 🧠 Knowledge graph = graph + meaning
A **knowledge graph** is a property graph whose structure follows an **ontology** (the agreed types of things and relationships), so both humans and machines can reason over it. Your `member360` ontology (Person, Phone, Entity, SAME_AS...) makes it a small knowledge graph.

### 🧠 GraphRAG: how graphs help LLMs

```mermaid
flowchart LR
    Q["❓ 'What has Ravi<br/>paid and enrolled in?'"] --> V["🔎 Vector search<br/>(pgvector) finds<br/>the starting entity"]
    V --> G["🕸️ Graph expansion<br/>(AGE Cypher):<br/>records, programs, payments"]
    G --> C["📄 Context:<br/>facts as text"]
    C --> L["🤖 LLM (Claude)<br/>writes the answer"]
    style V fill:#9FE1CB,stroke:#0F6E56,color:#04342C
    style G fill:#CECBF6,stroke:#534AB7,color:#26215C
    style L fill:#FAC775,stroke:#854F0B,color:#412402
```
1. **Find** the right starting node (by embedding similarity or a key).
2. **Expand** through the graph to collect connected facts.
3. **Hand** those facts to the LLM as context.

> [!IMPORTANT]
> **Why graphs beat plain RAG here:** plain RAG retrieves *similar text chunks*. GraphRAG retrieves *connected facts* ("Ravi has 4 records, 3 programs, 90k paid"), which gives fewer hallucinations and multi-hop answers. With AGE + pgvector, **both live in one Postgres**.

---

## 12. 🏋️ Practice exercises

Try each one before opening the answer.

**🥉 1. List every person and their email, including people with no email.**
<details><summary>Show answer</summary>

```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person)
  OPTIONAL MATCH (p)-[:HAS_EMAIL]->(e:Email)
  RETURN p.name, e.address
$$) AS (name agtype, email agtype);
```
OPTIONAL MATCH keeps people without an email (shown as null).
</details>

**🥉 2. Count records per source system (form, crm, fees, web).**
<details><summary>Show answer</summary>

```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person)
  RETURN p.source, count(*) AS records
  ORDER BY records DESC
$$) AS (source agtype, records agtype);
```
</details>

**🥈 3. Find addresses where 2+ *real people* (entities, not records) live.**
<details><summary>Show answer</summary>

```sql
SELECT * FROM cypher('member360', $$
  MATCH (a:Address)<-[:LIVES_AT]-(:Person)-[:RESOLVES_TO]->(e:Entity)
  WITH a, count(DISTINCT e) AS people
  WHERE people >= 2
  RETURN a.line, a.city, people
$$) AS (line agtype, city agtype, people agtype);
```
Counting **entities** separates households (Guptas = 3) from duplicates (the Ravi address = 1 real person).
</details>

**🥈 4. For each SAME_AS link, show the name edit distance.**
<details><summary>Show answer</summary>

```sql
SELECT * FROM cypher('member360', $$
  MATCH (a:Person)-[:SAME_AS]->(b:Person)
  RETURN a.name, b.name, levenshtein(a.name, b.name)
  ORDER BY levenshtein(a.name, b.name) DESC
$$) AS (name1 agtype, name2 agtype, distance agtype);
```
Needs `CREATE EXTENSION IF NOT EXISTS fuzzystrmatch SCHEMA public;` once. The biggest distances show the riskiest merges to review.
</details>

**🥇 5. Which entity has the most distinct phones across its records?**
<details><summary>Show answer</summary>

```sql
SELECT * FROM cypher('member360', $$
  MATCH (e:Entity)<-[:RESOLVES_TO]-(:Person)-[:HAS_PHONE]->(ph:Phone)
  WITH e, collect(DISTINCT ph.number) AS phones
  RETURN e.entity_id, size(phones) AS phone_count, phones
  ORDER BY phone_count DESC
  LIMIT 3
$$) AS (entity agtype, phone_count agtype, phones agtype);
```
This is a "golden record" view: all known phones of one real person, gathered from every source.
</details>

**🏆 6. Write the EXPLAIN for exercise 5 on `member360_big`, add an index, and compare times.**
<details><summary>Hint</summary>

Prefix the query with `EXPLAIN ANALYZE`, note the time, create indexes on `"RESOLVES_TO"(start_id)`, `"RESOLVES_TO"(end_id)` and `"HAS_PHONE"(start_id)`, run `ANALYZE`, and run it again.
</details>

---

## 13. 🎤 Interview Q&A

> [!TIP]
> Short, confident answers. Each one backed by something **you actually built**.

**Q1. What is a property graph?**
🗣️ *"Nodes and directed, typed relationships, both carrying key–value properties. In my project, Person records connect to shared Phone, Email and Address nodes, and SAME_AS edges carry the rule that created them."*

**Q2. How does Apache AGE store and query a graph?**
🗣️ *"Each graph is a Postgres schema and each label is a table inheriting from a vertex or edge parent table. Properties are agtype. Cypher is parsed and translated into a normal Postgres query plan, so indexes, transactions and security all apply."*

**Q3. AGE vs Neo4j?**
🗣️ *"Neo4j is a native graph engine with index-free adjacency and a big algorithm library, so it's best when the graph is the product and traversals are deep. AGE is best when the graph sits next to relational data: I joined resolved entities with a payments table in one SQL query, on one managed Postgres."*

**Q4. How did you model entity resolution?**
🗣️ *"Records stay as Person nodes. Shared identifiers are nodes, so duplicates meet at the same node. Matches become SAME_AS edges tagged with the rule, and connected components become golden Entity nodes. It's auditable and reversible."*

**Q5. How do you avoid wrong merges?**
🗣️ *"Mandatory conflict rules (like the dob must match), multi-identifier match rules from a JSON config, and measurement: I generate data with a hidden answer key and track precision and recall per rule. Households and twins were my test traps."*

**Q6. What is a supernode and why does it matter?**
🗣️ *"A node with a huge degree, like a Program every student links to. Patterns passing through it explode, so I name edge types explicitly and exclude hub nodes from matching."*

**Q7. How do you make Cypher fast?**
🗣️ *"Labels and edge types in every pattern, bounded path lengths, expression or GIN indexes on the filtered properties, ANALYZE after loads, and EXPLAIN ANALYZE to confirm index scans."*

**Q8. How do graphs help LLMs?**
🗣️ *"GraphRAG: find a starting entity, expand through the graph to collect connected facts, and give them to the LLM. With AGE and pgvector, vector search and graph expansion happen in the same Postgres."*

---

> [!NOTE]
> **Next in the project:** run the v2 rule engine (`pipeline_v2.py`), compare rule sets with the scorecard, then performance tuning (chapter 7) on `member360_big`.
