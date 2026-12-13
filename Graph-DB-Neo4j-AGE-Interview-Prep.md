# 🎤 Interview Prep: Graph Databases, Neo4j & Apache AGE

> [!NOTE]
> **How to use this:** each question has a 🗣️ **say-it answer** (what you say out loud, 30–60 seconds), and where code helps, a 📥 **Input** query + 📤 **Output** + 💡 **why**.
> **Difficulty:** 🟢 basic · 🟡 intermediate · 🔴 advanced
> **Colours** render on GitHub, or in VS Code with `Ctrl+Shift+V` (install *"Markdown Preview Mermaid Support"* for the diagrams).

---

## 📚 Contents

| Part | Topic | Questions |
|---|---|---|
| 0 | 🧪 Practice setup (Neo4j + AGE) | — |
| 1 | 🌍 Graph database fundamentals | Q1–Q10 |
| 2 | 🔤 Cypher (works in both) | Q11–Q22 |
| 3 | 🟦 Neo4j deep dive | Q23–Q40 |
| 4 | 🐘 Apache AGE deep dive | Q41–Q52 |
| 5 | ⚖️ Neo4j vs AGE head-to-head | Q53–Q58 |
| 6 | 🏗️ System design scenarios | Q59–Q66 |
| 7 | 💻 Live coding round | C1–C8 |
| 8 | ⭐ Your project story (STAR) | — |
| 9 | ❓ Questions to ask them + last-minute cheat sheet | — |

---

## 0. 🧪 Practice setup

Both databases use the **same movie graph** as the AGE course, so you can run every answer yourself.

```mermaid
flowchart LR
    C["Charlie Sheen"] -->|"ACTED_IN · Bud Fox"| WS(["Wall Street 1987"])
    MS["Martin Sheen"] -->|"ACTED_IN · Carl Fox"| WS
    MD["Michael Douglas"] -->|"ACTED_IN · Gordon Gekko"| WS
    MS -->|"ACTED_IN · A.J. MacInerney"| TAP(["The American President 1995"])
    MD -->|"ACTED_IN · President Andrew Shepherd"| TAP
    OS["Oliver Stone"] -->|DIRECTED| WS
    RR["Rob Reiner"] -->|DIRECTED| TAP
    style WS fill:#FAC775,stroke:#854F0B,color:#412402
    style TAP fill:#FAC775,stroke:#854F0B,color:#412402
```

### 🟦 Neo4j (Docker)
```powershell
docker run --name neo4j -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/password123 -d neo4j:latest
```
Open **http://localhost:7474** (Neo4j Browser), log in with `neo4j` / `password123`, and run:

**📥 Input (Neo4j: plain Cypher, no SQL wrapper)**
```cypher
CREATE (charlie:Person {name:'Charlie Sheen',   bornIn:'New York',   born:1965}),
       (martin:Person  {name:'Martin Sheen',    bornIn:'Ohio',       born:1940}),
       (michael:Person {name:'Michael Douglas', bornIn:'New Jersey', born:1944}),
       (oliver:Person  {name:'Oliver Stone',    bornIn:'New York',   born:1946}),
       (rob:Person     {name:'Rob Reiner',      bornIn:'New York',   born:1947}),
       (ws:Movie  {title:'Wall Street',            released:1987}),
       (tap:Movie {title:'The American President', released:1995}),
       (charlie)-[:ACTED_IN {role:'Bud Fox'}]->(ws),
       (martin)-[:ACTED_IN  {role:'Carl Fox'}]->(ws),
       (michael)-[:ACTED_IN {role:'Gordon Gekko'}]->(ws),
       (martin)-[:ACTED_IN  {role:'A.J. MacInerney'}]->(tap),
       (michael)-[:ACTED_IN {role:'President Andrew Shepherd'}]->(tap),
       (oliver)-[:DIRECTED]->(ws),
       (rob)-[:DIRECTED]->(tap);
```
**📤 Output (Neo4j Browser summary)**
```
Added 7 labels, created 7 nodes, set 24 properties, created 7 relationships
```
💡 The "7 labels" count is one label per node created. The properties are 5 people × 3 + 2 movies × 2 + 5 roles = 24.

### 🐘 Apache AGE
Use the `movies` graph from the AGE course (**same Cypher**, wrapped in `SELECT * FROM cypher('movies', $$ ... $$) AS (v agtype);`).

> [!TIP]
> **The one syntax difference you'll see everywhere:**
> 🟦 Neo4j: `MATCH (p:Person) RETURN p.name`
> 🐘 AGE: `SELECT * FROM cypher('movies', $$ MATCH (p:Person) RETURN p.name $$) AS (name agtype);`

---

# 1. 🌍 Graph database fundamentals

### 🟢 Q1. What is a graph database?
🗣️ *"A database that stores data as **nodes** (entities) and **relationships** (connections), both with properties. Relationships are stored as first-class data, so following connections is cheap and natural, unlike relational joins that are computed at query time."*

### 🟢 Q2. What is the labelled property graph (LPG) model?
🗣️ *"Nodes have one or more **labels** (types) and **properties** (key–value). Relationships have exactly **one type**, a **direction**, and can also have properties. Neo4j, Apache AGE, Memgraph and Neptune's openCypher mode all use LPG."*

### 🟢 Q3. Property graph vs RDF triple store?
| | Property graph | RDF |
|---|---|---|
| Unit | Nodes + relationships with properties | Triples (subject–predicate–object) |
| Edge properties | ✅ Native | ⚠️ Needs reification |
| Query language | Cypher / GQL | SPARQL |
| Typical use | Apps, analytics, fraud, entity resolution | Linked data, ontologies, inference |

🗣️ *"For application and analytics work I'd choose a property graph. RDF shines when you need standard vocabularies and reasoning."*

### 🟢 Q4. When should you NOT use a graph database?
🗣️ *"When the workload is mostly aggregations over large tables, simple key lookups, or append-only event logs. A warehouse or relational DB is simpler and faster there. Graphs win when the **relationships are the question**: multi-hop, variable-depth, pattern-based."*

### 🟡 Q5. Why are multi-hop queries faster in a native graph?
🗣️ *"In a relational DB each hop is a **join**: an index lookup whose cost grows with table size. A native graph like Neo4j uses **index-free adjacency**: each node record points directly to its relationships, so a hop is pointer-chasing, and cost depends on the **part of the graph you touch**, not the total size."*

```mermaid
flowchart LR
    subgraph REL["🐘 Relational / AGE: hop = join"]
      A1["Person row"] -- "index lookup on edge table" --> E1["Edge row"] -- "index lookup" --> B1["Movie row"]
    end
    subgraph NAT["🟦 Native (Neo4j): hop = pointer"]
      A2["Person record"] -- "direct pointer" --> E2["Rel record"] -- "direct pointer" --> B2["Movie record"]
    end
```

### 🟢 Q6. Define degree, path, hop, connected component, supernode.
| Term | One-liner |
|---|---|
| Degree | Number of relationships on a node |
| Hop | One step across a relationship |
| Path | An alternating chain node–rel–node... |
| Connected component | A group where every node can reach every other |
| Supernode | A node with a huge degree (e.g. a `Country` node connected to millions of people) |

### 🟡 Q7. What is a supernode and how do you handle it?
🗣️ *"A node with millions of relationships. Traversing through it explodes the result. I handle it by: (1) **modelling**: splitting it (e.g. by year), or turning a low-value property into a property instead of a node; (2) **querying**: filtering on relationship **type and direction** so you never fan out through it; (3) in entity resolution, **excluding hub identifiers** like a default phone `0000000000` from matching."*

### 🟢 Q8. Node, relationship, or property: how do you decide?
🗣️ *"If a value is **shared** and the sharing is meaningful (a phone used by two records), it's a **node**. If it describes a **connection** (role in a movie, enrolment date), it goes on the **relationship**. Otherwise it's a **property** on the node."*

### 🟡 Q9. When should a relationship become a node (reification)?
🗣️ *"When you need to connect **other things to the relationship itself**. For example, an `ENROLLED_IN` edge that needs payments and a mentor attached becomes an `Enrolment` node: `(Person)-[:MADE]->(Enrolment)-[:FOR]->(Program)`."*

### 🟡 Q10. What is a knowledge graph?
🗣️ *"A graph whose structure follows an **ontology**, an agreed schema of entity types and relationship types, so the data carries meaning that both people and machines (including LLMs) can reason over. My Member360 project is a small one: Person records, shared identifiers, and resolved Entity nodes."*

---

# 2. 🔤 Cypher (works in both Neo4j and AGE)

> [!NOTE]
> Queries are shown in **Neo4j form**. For AGE, wrap them in `SELECT * FROM cypher('movies', $$ ... $$) AS (col agtype, ...);`, using one column per RETURN item. Outputs are the same.

### 🟢 Q11. Find all actors in *Wall Street* and their roles.
**📥 Input**
```cypher
MATCH (a:Person)-[r:ACTED_IN]->(m:Movie {title:'Wall Street'})
RETURN a.name AS actor, r.role AS role
ORDER BY actor;
```
**📤 Output**
```
actor              | role
"Charlie Sheen"    | "Bud Fox"
"Martin Sheen"     | "Carl Fox"
"Michael Douglas"  | "Gordon Gekko"
```
💡 A pattern match with a property filter in the map `{title: ...}` and a property read from the **relationship** (`r.role`).

### 🟢 Q12. Difference between `CREATE` and `MERGE`?
🗣️ *"`CREATE` always creates new data, so running it twice gives duplicates. `MERGE` matches the **whole pattern** if it exists, otherwise creates **the whole pattern**. It's idempotent, so it's the right choice for pipelines."*

### 🟡 Q13. ⚠️ The MERGE whole-pattern trap. What does this do?
**📥 Input**
```cypher
MERGE (:Person {name:'Charlie Sheen'})-[:ACTED_IN]->(:Movie {title:'Platoon'});
MATCH (p:Person {name:'Charlie Sheen'}) RETURN count(p) AS charlies;
```
**📤 Output**
```
charlies
2
```
💡 The full pattern didn't exist, so MERGE created **all of it**, including a **second Charlie**.

🧹 Clean up the duplicate first (it's the one without `bornIn`):
```cypher
MATCH (c:Person {name:'Charlie Sheen'}) WHERE c.bornIn IS NULL DETACH DELETE c;
```
✅ The fix is one MERGE per element:
```cypher
MERGE (c:Person {name:'Charlie Sheen'})
MERGE (m:Movie {title:'Platoon'})
MERGE (c)-[:ACTED_IN]->(m);
```
🗣️ *"In Neo4j you'd also add a **uniqueness constraint** on the key, so the duplicate is impossible rather than just avoided."*

### 🟢 Q14. What does `WITH` do?
🗣️ *"It ends one part of a query and pipes chosen values into the next, like a CTE. I use it to **filter on aggregates** (like HAVING), to sort or limit before `collect`, and to control which variables continue."*

**📥 Input**
```cypher
MATCH (p:Person)-[:ACTED_IN]->(m:Movie)
WITH p, count(m) AS movies
WHERE movies > 1
RETURN p.name AS actor, movies;
```
**📤 Output**
```
actor              | movies
"Martin Sheen"     | 2
"Michael Douglas"  | 2
```

### 🟢 Q15. How does grouping work without GROUP BY?
🗣️ *"Any returned column **without** an aggregate is automatically a grouping key."*

**📥 Input**
```cypher
MATCH (p:Person)
RETURN p.bornIn AS place, count(*) AS people
ORDER BY people DESC;
```
**📤 Output**
```
place         | people
"New York"    | 3
"Ohio"        | 1
"New Jersey"  | 1
```

### 🟢 Q16. `OPTIONAL MATCH`?
🗣️ *"Like a LEFT JOIN: rows survive even if the optional pattern isn't found, with nulls instead."*

**📥 Input**
```cypher
MATCH (p:Person)
OPTIONAL MATCH (p)-[:DIRECTED]->(m:Movie)
RETURN p.name AS person, m.title AS directed
ORDER BY person;
```
**📤 Output**
```
person             | directed
"Charlie Sheen"    | null
"Martin Sheen"     | null
"Michael Douglas"  | null
"Oliver Stone"     | "Wall Street"
"Rob Reiner"       | "The American President"
```

### 🟡 Q17. Variable-length paths: find co-actors two hops away.
**📥 Input**
```cypher
MATCH (:Person {name:'Charlie Sheen'})-[:ACTED_IN*2]-(co:Person)
RETURN DISTINCT co.name AS co_actor;
```
**📤 Output**
```
co_actor
"Martin Sheen"
"Michael Douglas"
```
💡 `*2` = exactly 2 relationships (Charlie → Wall Street ← co-actor). Charlie doesn't appear himself because **a relationship can't be reused within one path** (relationship isomorphism).

### 🟡 Q18. `DELETE` vs `DETACH DELETE`?
🗣️ *"`DELETE` fails on a node that still has relationships. `DETACH DELETE` removes the relationships first, then the node."*

### 🟢 Q19. `UNWIND` and why it matters for loading?
🗣️ *"`UNWIND` turns a list into rows. For loading, I send **one batch of hundreds of rows as a list parameter** and `UNWIND` + `MERGE` it in one transaction, which is far faster than one query per row."*

**📥 Input**
```cypher
UNWIND [{name:'Emilio Estevez', born:1962}, {name:'Ramon Estevez', born:1963}] AS row
MERGE (p:Person {name: row.name})
SET p.born = row.born
RETURN p.name, p.born;
```
**📤 Output**
```
p.name             | p.born
"Emilio Estevez"   | 1962
"Ramon Estevez"    | 1963
```

### 🟡 Q20. What are parameters and why use them?
🗣️ *"Values passed separately from the query text (`$name`). They prevent **injection**, and in Neo4j they let the **query plan be cached** and reused. In AGE you use them through **prepared statements**."*

🟦 Neo4j Browser:
```cypher
:param name => 'Michael Douglas';
MATCH (p:Person {name: $name})-[r:ACTED_IN]->(m) RETURN m.title, r.role;
```
🐘 AGE:
```sql
PREPARE movies_of(agtype) AS
SELECT * FROM cypher('movies', $$
  MATCH (p:Person)-[r:ACTED_IN]->(m) WHERE p.name = $name RETURN m.title, r.role
$$, $1) AS (title agtype, role agtype);
EXECUTE movies_of('{"name": "Michael Douglas"}');
```
**📤 Output (both)**
```
"Wall Street"            | "Gordon Gekko"
"The American President" | "President Andrew Shepherd"
```

### 🟡 Q21. String matching options?
🗣️ *"`STARTS WITH`, `ENDS WITH`, `CONTAINS` (case-sensitive), and `=~` for regex, e.g. `=~ '(?i).*sheen'` for case-insensitive."*

### 🔴 Q22. What does "declarative" mean for Cypher, and why does it matter?
🗣️ *"You describe **what** pattern you want, and the planner decides **how** (start node, index, join order). That's why `EXPLAIN`/`PROFILE` matter: you check the planner's choice and guide it with indexes, labels and selective starting points."*

---

# 3. 🟦 Neo4j deep dive

### 🟢 Q23. What is Neo4j?
🗣️ *"The most widely used **native** graph database. It's ACID-transactional, stores the property graph natively with index-free adjacency, and is queried with Cypher. It's available self-managed (Community / Enterprise) or fully managed as **Neo4j Aura**."*

### 🟡 Q24. Neo4j versioning: what changed recently?
🗣️ *"After **5.x LTS**, Neo4j moved to **calendar versioning**: `YYYY.MM.patch`, starting with 2025.01. The **Cypher language** is now versioned separately: **Cypher 5** is frozen, and **Cypher 25**, introduced with 2025.06, gets all new features. You can choose the version per database or per query (`CYPHER 25 MATCH ...`). New deployments from 2026.02 default to Cypher 25."*

> [!IMPORTANT]
> Mentioning this shows you're **current**. Many candidates still talk about "Neo4j 5 vs 4".

### 🟡 Q25. How does Neo4j store data on disk?
🗣️ *"In separate **store files** with **fixed-size records**: nodes, relationships, properties, labels. A node record points to its first relationship; relationships form **doubly-linked chains** per node. A fixed size means a record's location is computed from its ID, so traversal is direct. Hot data sits in the **page cache** (memory-mapped). Writes go to the **transaction log** first, for durability."*

### 🟢 Q26. Community vs Enterprise?
| | Community | Enterprise |
|---|---|---|
| Clustering / HA | ❌ | ✅ |
| Fine-grained security (RBAC) | ❌ | ✅ |
| Online backup | ❌ | ✅ |
| Multiple user databases | Limited | ✅ |
| Licence | Open source (GPLv3) | Commercial |

### 🟡 Q27. Constraints in Neo4j: create a uniqueness constraint.
**📥 Input**
```cypher
CREATE CONSTRAINT person_name_unique IF NOT EXISTS
FOR (p:Person) REQUIRE p.name IS UNIQUE;

SHOW CONSTRAINTS YIELD name, type, labelsOrTypes, properties;
```
**📤 Output**
```
name                  | type          | labelsOrTypes | properties
"person_name_unique"  | "UNIQUENESS"  | ["Person"]    | ["name"]
```
💡 A uniqueness constraint also creates a **backing index**. If the Q13 duplicate Charlie still exists, creation **fails** until you clean the duplicates, which is a common interview follow-up. Other constraint types: **existence** (`IS NOT NULL`), **property type** (`IS :: STRING`), and **node key** (several properties unique together; Enterprise).

### 🟡 Q28. Indexes in Neo4j: which types exist?
| Index | Syntax example | Use |
|---|---|---|
| **Range** (default) | `CREATE INDEX movie_title FOR (m:Movie) ON (m.title)` | equality, ranges, prefix |
| **Text** | `CREATE TEXT INDEX FOR (p:Person) ON (p.name)` | `CONTAINS` / `ENDS WITH` |
| **Full-text** (Lucene) | `CREATE FULLTEXT INDEX names FOR (p:Person) ON EACH [p.name]` | fuzzy / keyword search |
| **Point** | `CREATE POINT INDEX ...` | geospatial |
| **Vector** | `CREATE VECTOR INDEX ...` (below) | embeddings / similarity (GraphRAG) |
| **Lookup** | built-in | find nodes by label / rels by type |

**📥 Input: full-text fuzzy search** (great for entity resolution)
```cypher
CREATE FULLTEXT INDEX person_names IF NOT EXISTS FOR (p:Person) ON EACH [p.name];

CALL db.index.fulltext.queryNodes('person_names', 'Sheen~') YIELD node, score
RETURN node.name AS name, round(score, 2) AS score;
```
**📤 Output** (scores vary)
```
name             | score
"Charlie Sheen"  | 0.9
"Martin Sheen"   | 0.9
```
💡 The `~` makes it a **fuzzy** Lucene match, so typos like "Shean" also hit. Give the index a moment to populate after creating it.

### 🔴 Q29. Vector index: how would you support GraphRAG in Neo4j?
```cypher
CREATE VECTOR INDEX movie_embeddings IF NOT EXISTS
FOR (m:Movie) ON m.embedding
OPTIONS {indexConfig: {`vector.dimensions`: 1536, `vector.similarity_function`: 'cosine'}};

CALL db.index.vector.queryNodes('movie_embeddings', 5, $questionEmbedding)
YIELD node, score
MATCH (node)<-[:ACTED_IN]-(a:Person)
RETURN node.title, score, collect(a.name) AS cast;
```
🗣️ *"Vector search finds the **starting nodes** semantically, then normal Cypher **expands** through the graph to gather connected facts for the LLM. That's GraphRAG in one query. In Postgres, the equivalent is **pgvector + AGE**."*

### 🟡 Q30. MERGE with ON CREATE / ON MATCH?
**📥 Input**
```cypher
MERGE (p:Person {name:'Rob Reiner'})
ON CREATE SET p.createdAt = timestamp(), p.source = 'import'
ON MATCH  SET p.lastSeenAt = timestamp()
RETURN p.name, p.createdAt IS NULL AS existed_before;
```
**📤 Output**
```
p.name        | existed_before
"Rob Reiner"  | true
```
💡 Rob already existed, so only `ON MATCH` ran. This is the standard way to track first-seen and last-seen in pipelines.

### 🟡 Q31. How do you bulk load data into Neo4j?
| Method | When | Notes |
|---|---|---|
| `LOAD CSV` | Up to millions of rows, **online** | Cypher-driven, MERGE-able |
| `CALL { ... } IN TRANSACTIONS` | Large LOAD CSV | Commits in batches, avoids memory blow-up |
| `neo4j-admin database import` | Initial load of **huge** datasets | **Offline**, very fast, empty DB only |
| Drivers + `UNWIND` batches | From apps / Spark / Python | 1k–10k rows per transaction |
| **Neo4j Spark Connector** | Databricks / Spark pipelines | DataFrame → graph |

**📥 Input**
```cypher
LOAD CSV WITH HEADERS FROM 'file:///members.csv' AS row
CALL (row) {
  MERGE (p:Member {member_id: row.member_id})
  SET p.name = row.name, p.dob = row.dob
  MERGE (ph:Phone {number: row.phone})
  MERGE (p)-[:HAS_PHONE]->(ph)
} IN TRANSACTIONS OF 1000 ROWS;
```
💡 The file goes in Neo4j's `import/` folder. In Neo4j Browser, prefix with `:auto` when using `IN TRANSACTIONS`. On older 5.x versions the subquery is written `CALL { WITH row ... }`.

### 🟡 Q32. EXPLAIN vs PROFILE?
🗣️ *"`EXPLAIN` shows the plan **without running** it. `PROFILE` **runs** it and shows **db hits** and rows per operator. I look for `AllNodesScan` or `NodeByLabelScan` where I expected `NodeIndexSeek`, and for operators with huge row counts (Cartesian products, expanding through supernodes)."*

**📥 Input**
```cypher
PROFILE MATCH (m:Movie {title:'Wall Street'})<-[:ACTED_IN]-(a) RETURN a.name;
```
**📤 Output (plan shape)**
```
ProduceResults
  Expand(All) (m)<-[:ACTED_IN]-(a)
    NodeIndexSeek :Movie(title)      ← ✅ uses the index (after Q28)
```

### 🟡 Q33. Shortest path in Neo4j?
**📥 Input (modern GQL-style syntax)**
```cypher
MATCH p = SHORTEST 1 (a:Person {name:'Charlie Sheen'})-[]-+(b:Person {name:'Rob Reiner'})
RETURN length(p) AS hops, [n IN nodes(p) | coalesce(n.name, n.title)] AS route;
```
**📤 Output**
```
hops | route
4    | ["Charlie Sheen", "Wall Street", "Martin Sheen", "The American President", "Rob Reiner"]
```
(The middle person may be Michael Douglas instead, since both routes are 4 hops.)

💡 `SHORTEST k` replaces and extends the older `shortestPath()` / `allShortestPaths()` functions, which still work but aren't GQL-conformant. Variants: `ALL SHORTEST`, `SHORTEST k GROUPS`, `ANY`. `-[]-+` is a **quantified relationship**: one or more hops.

### 🔴 Q34. What are quantified path patterns (QPP)?
🗣️ *"Newer Cypher syntax for repeating a **whole sub-pattern** with filters inside it, not just a single relationship. E.g. `((a)-[:LINK]->(b) WHERE b.active){1,5}`. It's more expressive than `[*1..5]`, because you can filter on every step."*

### 🟡 Q35. What is APOC?
🗣️ *"Neo4j's standard procedure library (**A**wesome **P**rocedures **o**n **C**ypher): batching (`apoc.periodic.iterate`), dynamic labels, JSON/CSV import and export, path expansion with configs, refactoring (merge nodes). Very common in real projects. AGE has no equivalent; you'd use SQL functions or Python."*

### 🔴 Q36. What is GDS and how do you use it?
🗣️ *"The **Graph Data Science** library: 60+ algorithms (PageRank, Louvain communities, WCC, node similarity, embeddings). Workflow: **project** an in-memory graph, run the algorithm in **stream / mutate / write** mode, then **drop** the projection."*

**📥 Input**
```cypher
CALL gds.graph.project('castGraph', ['Person','Movie'], {ACTED_IN: {orientation:'UNDIRECTED'}});

CALL gds.wcc.stream('castGraph') YIELD nodeId, componentId
RETURN componentId, collect(coalesce(gds.util.asNode(nodeId).name, gds.util.asNode(nodeId).title)) AS members;

CALL gds.graph.drop('castGraph');
```
**📤 Output** (component IDs vary)
```
componentId | members
0           | ["Charlie Sheen", "Martin Sheen", "Michael Douglas", "Wall Street", "The American President", "Platoon"]
5           | ["Oliver Stone"]
6           | ["Rob Reiner"]
...         | (one single-member component for each other person you added, e.g. the Estevez brothers)
```
💡 **WCC** (weakly connected components) is exactly what your entity resolution does with `SAME_AS*0..5` + `min()`. In Neo4j, GDS does it at scale in one call. The directors are separate here only because the projection includes `ACTED_IN` edges alone.

### 🟡 Q37. Transactions and ACID in Neo4j?
🗣️ *"Fully ACID. Writes take **locks** on nodes/relationships, and a **deadlock** is detected and one transaction retried. Default isolation is **read-committed**. Drivers offer **managed transactions** (`execute_write`) that retry transient errors automatically."*

### 🔴 Q38. How does Neo4j scale and stay highly available?
🗣️ *"Enterprise clustering uses **primaries**, which take writes via **Raft** consensus, and **secondaries**, read replicas that scale reads. Drivers route automatically with `neo4j://` URIs. For data too big for one graph: **composite databases** / Fabric query across several. Vertical scaling (RAM for the page cache) matters most."*

### 🟢 Q39. How do apps talk to Neo4j?
🗣️ *"Over the **Bolt** binary protocol (port 7687), with official drivers (Python, Java, JS, .NET, Go). The HTTP port 7474 serves the Browser. I'd use the Python driver with `execute_read` / `execute_write` and parameters."*

```python
from neo4j import GraphDatabase
driver = GraphDatabase.driver("neo4j://localhost:7687", auth=("neo4j", "password123"))
with driver.session() as s:
    rows = s.execute_read(lambda tx: tx.run(
        "MATCH (p:Person {name:$n})-[:ACTED_IN]->(m) RETURN m.title AS t", n="Martin Sheen").data())
print(rows)   # [{'t': 'Wall Street'}, {'t': 'The American President'}]
```

### 🟢 Q40. Neo4j tooling worth naming?
**Browser** (query + visualise), **Bloom** (business exploration), **Aura** (managed cloud), **Data Importer** (UI-based CSV modelling), **Neo4j Desktop**, **Spark / Kafka connectors**.

---

# 4. 🐘 Apache AGE deep dive

### 🟢 Q41. What is Apache AGE?
🗣️ *"A PostgreSQL **extension** ('A Graph Extension') that adds openCypher graph queries to Postgres. Graph and relational data share one database, so you can join Cypher results with SQL tables, use Postgres indexes, transactions, backups and security, and run it managed on **Azure Database for PostgreSQL**."*

### 🟡 Q42. How does AGE store a graph?
🗣️ *"Each graph is a **schema**. Each label is a **table** that inherits from `_ag_label_vertex` or `_ag_label_edge`. A vertex row is `id` + `properties` (agtype). An edge row adds `start_id` and `end_id`. The `ag_catalog.ag_graph` and `ag_label` tables track it all. A graphid encodes **label id + sequence number**."*

### 🟡 Q43. How is a Cypher query executed in AGE?
🗣️ *"The `cypher()` call is parsed by AGE and **translated into a Postgres query tree**: label scans plus **joins on `start_id`/`end_id`**. The normal Postgres planner and executor then run it. So `EXPLAIN` shows ordinary hash and nested-loop joins."*

### 🟢 Q44. Why the `AS (col agtype)` column list?
🗣️ *"`cypher()` returns a SETOF record, and Postgres needs the shape up front. One column per RETURN item, and at least one even with no RETURN."*

### 🟢 Q45. What is agtype?
🗣️ *"AGE's single data type: a superset of JSON that adds `vertex`, `edge` and `path`. Strings come back **quoted**, so when joining with SQL text I trim the quotes or cast."*

### 🟡 Q46. Show a Cypher + SQL join.
**📥 Input**
```sql
CREATE TABLE public.actor_fees (name text, fee_usd bigint);
INSERT INTO public.actor_fees VALUES
  ('Charlie Sheen',100000), ('Martin Sheen',150000), ('Michael Douglas',250000);

SELECT trim(both '"' FROM g.title::text) AS movie, sum(f.fee_usd) AS cast_fees
FROM cypher('movies', $$
  MATCH (p:Person)-[:ACTED_IN]->(m:Movie) RETURN p.name, m.title
$$) AS g(name agtype, title agtype)
JOIN public.actor_fees f ON f.name = trim(both '"' FROM g.name::text)
GROUP BY 1 ORDER BY 2 DESC;
```
**📤 Output** (demo numbers)
```
movie                  | cast_fees
Wall Street            | 500000
The American President | 400000
Platoon                | 100000      ← only if you did chapter 15 of the AGE course
```
🗣️ *"This is the main reason to pick AGE: graph traversal + relational join + aggregation in **one statement**, in **one transaction**, on **one database**."*

### 🟡 Q47. How do you index in AGE?
```sql
-- equality on a property (WHERE p.name = '...')
CREATE INDEX person_name_idx ON movies."Person"
  (ag_catalog.agtype_access_operator(properties, '"name"'::agtype));
-- map patterns like MATCH (p:Person {name:'...'}) use containment (@>), so GIN helps
CREATE INDEX person_props_gin ON movies."Person" USING gin (properties);
-- traversals join on these
CREATE INDEX ON movies."ACTED_IN" (start_id);
CREATE INDEX ON movies."ACTED_IN" (end_id);
```
🗣️ *"There's no Cypher `CREATE INDEX` or constraint syntax. You use **Postgres indexes** on the label tables, including a **unique** expression index to act as a uniqueness constraint."*

### 🟡 Q48. How do you pass parameters safely in AGE?
🗣️ *"**Prepared statements**: a Cypher `$name` inside, a Postgres `$1` as the third argument of `cypher()`, and `EXECUTE` with an agtype map. Passing parameters outside a prepared statement errors."* (See Q20.)

### 🟡 Q49. How do you bulk load into AGE?
🗣️ *"`load_labels_from_file` / `load_edges_from_file` for big first loads from **server-side** CSVs (after `create_vlabel` / `create_elabel`). For incremental loads, batched `UNWIND` + `MERGE`. With Docker, copy the files into the container first."*

### 🔴 Q50. Known AGE limitations or gotchas?
| Gotcha | Workaround |
|---|---|
| One label per vertex | Role as a property, or role nodes |
| No built-in shortest-path function | Variable-length path + `ORDER BY length(p) LIMIT 1` |
| No GDS / APOC equivalent | NetworkX / Spark, or SQL functions |
| No Cypher constraints | Postgres unique expression indexes |
| No Neo4j-style temporal types | ISO strings or epoch numbers |
| CREATE/SET/REMOVE not allowed inside SQL JOINs | Wrap in a CTE |
| `UNWIND NULL` returns one null row | Filter nulls first |
| Some clause combinations hit bugs (e.g. `WITH DISTINCT` on whole vertices before `MERGE`) | De-duplicate on keys, then re-`MATCH` |
| Version pinned to the Postgres major version | Upgrade AGE together with Postgres |

🗣️ *"I've hit some of these myself, for example the WITH DISTINCT + MERGE issue, and solved it by de-duplicating on member IDs and re-matching."* (A real story, from your project.)

### 🟡 Q51. Can AGE call SQL from Cypher?
🗣️ *"Not raw SQL, but you can call **scalar SQL functions** from inside Cypher, schema-qualified, e.g. `public.get_fee(p.name)` or `pg_catalog.sqrt(25)`. Set-returning functions aren't supported."*

### 🟢 Q52. Where can AGE run in the cloud?
🗣️ *"Any Postgres where you can install extensions, and as a managed option on **Azure Database for PostgreSQL Flexible Server**, where you add it to `shared_preload_libraries` and allow-list it. That pairs naturally with pgvector there for GraphRAG."*

---

# 5. ⚖️ Neo4j vs AGE head-to-head

### 🟡 Q53. Side-by-side comparison
| Dimension | 🟦 Neo4j | 🐘 Apache AGE |
|---|---|---|
| Type | Native graph DB | Postgres extension |
| Storage | Native records, index-free adjacency | Postgres tables, joins per hop |
| Deep traversals (5+ hops, huge graphs) | 🟢 Excellent | 🟡 Slower |
| Mixing with relational data | 🟡 Separate system / ETL | 🟢 Same DB, SQL joins |
| Query language | Cypher 5 / Cypher 25 (GQL-aligned) | openCypher subset inside SQL |
| Labels per node | Many | One |
| Constraints | Cypher constraints | Postgres indexes / constraints |
| Algorithms | GDS (60+) | None built in (NetworkX / Spark) |
| Shortest path | `SHORTEST k`, `shortestPath()` | Manual VLE workaround |
| Vector search | Native vector index | pgvector in the same DB |
| Tooling | Browser, Bloom, Aura, APOC | Postgres tools, AGE Viewer |
| Managed cloud | Aura | Azure Database for PostgreSQL |
| Licence | Community GPLv3 / Enterprise commercial | Apache 2.0 |
| Ops skills | Neo4j-specific | Existing Postgres skills |

### 🟡 Q54. When would you choose AGE over Neo4j?
🗣️ *"When the graph **sits next to relational data**, the team already runs Postgres, queries are mostly 1–4 hops, and I want **one system** for transactions, security and backups, plus pgvector for embeddings. My Member360 entity-resolution project is exactly that case."*

### 🟡 Q55. When would you choose Neo4j over AGE?
🗣️ *"When the graph **is** the product: deep or variable-depth traversals at scale, heavy graph algorithms (GDS), multiple labels, rich tooling like Bloom for business users, or a team standardised on Neo4j."*

### 🔴 Q56. How would you migrate from Neo4j to AGE (or back)?
🗣️ *"Export nodes and relationships to CSV per label/type (APOC export or Cypher), keep a stable business key, `create_vlabel` / `create_elabel`, bulk load with `load_labels_from_file` / `load_edges_from_file`, then rebuild indexes as Postgres indexes. Rewrite queries: wrap in `cypher()`, replace multi-labels, `shortestPath` and APOC/GDS calls. Validate with **count checks per label** and **sample path queries** on both sides."*

### 🟡 Q57. Same question, both syntaxes: "who directed movies Michael Douglas acted in?"
🟦 Neo4j
```cypher
MATCH (:Person {name:'Michael Douglas'})-[:ACTED_IN]->(m)<-[:DIRECTED]-(d)
RETURN m.title AS movie, d.name AS director ORDER BY movie;
```
🐘 AGE
```sql
SELECT * FROM cypher('movies', $$
  MATCH (:Person {name:'Michael Douglas'})-[:ACTED_IN]->(m)<-[:DIRECTED]-(d)
  RETURN m.title, d.name ORDER BY m.title
$$) AS (movie agtype, director agtype);
```
**📤 Output (both)**
```
"The American President" | "Rob Reiner"
"Wall Street"            | "Oliver Stone"
```

### 🔴 Q58. What is GQL, and why does it matter for both?
🗣️ *"**GQL** is the ISO standard graph query language, published in 2024 and heavily based on Cypher. Neo4j's Cypher 25 is moving toward it (e.g. `SHORTEST k`). SQL/PGQ brings graph pattern matching into SQL itself. Cypher skills transfer across Neo4j, AGE, Memgraph and Neptune, and toward the standard."*

---

# 6. 🏗️ System design scenarios

### 🔴 Q59. Design a Customer 360 / entity resolution graph.
🗣️ *"Raw **source records** stay as `Record` nodes, never overwritten. **Identifiers** (phone, email, address, government or health IDs) become **shared nodes**, so duplicates meet at the same node. A **rule engine** (config-driven) applies **mandatory conflict rules** (e.g. dob must match) and ordered **match rules** (phone+email, phone+ssn...), writing `SAME_AS` edges tagged with the rule. **Connected components** become golden `Entity` nodes. I measure **precision and recall** against labelled data, and keep hub identifiers out of matching."*

```mermaid
flowchart LR
    S["📥 Sources<br/>CRM · forms · fees"] --> L["⚙️ Loader<br/>batched UNWIND + MERGE"]
    L --> G["🕸️ Records + shared<br/>identifier nodes"]
    G --> R["📏 Rule engine<br/>mandatory + match rules"]
    R --> SA["🔗 SAME_AS {rule}"]
    SA --> CC["🧩 Connected components"]
    CC --> E["⭐ Entity (golden record)"]
    E --> Q["📊 SQL / BI / GraphRAG"]
    style E fill:#FAC775,stroke:#854F0B,color:#412402
```

### 🔴 Q60. Detect fraud rings.
🗣️ *"Model accounts, devices, IPs, phones and addresses as nodes. Look for **many entities sharing few identifiers**, **cycles** of money transfers, and **dense communities** (Louvain / WCC). Score by size and recency. Watch for supernodes like shared Wi-Fi IPs."*
```cypher
MATCH (d:Device)<-[:USED]-(a:Account)
WITH d, count(DISTINCT a) AS accounts
WHERE accounts >= 5
RETURN d.id, accounts ORDER BY accounts DESC;
```

### 🟡 Q61. Build a recommendation query ("people who watched X also watched...").
```cypher
MATCH (me:User {id:$id})-[:WATCHED]->(:Movie)<-[:WATCHED]-(peer:User)-[:WATCHED]->(rec:Movie)
WHERE NOT (me)-[:WATCHED]->(rec)
RETURN rec.title, count(DISTINCT peer) AS score
ORDER BY score DESC LIMIT 10;
```
🗣️ *"Collaborative filtering in one pattern. At scale I'd precompute similarity with GDS node similarity, or limit peers with WITH ... LIMIT."*

### 🔴 Q62. How do you keep a graph in sync with source systems?
🗣️ *"**CDC** (Debezium / Kafka / Event Hubs) → a streaming job (Spark Structured Streaming or the Neo4j Kafka connector) → idempotent **MERGE** batches keyed on business keys. Deletes become soft-delete flags or DETACH DELETE. Re-run entity resolution **incrementally** for affected records only."*

### 🔴 Q63. A query got slow as data grew. How do you debug it?
🗣️ *"1) `PROFILE` / `EXPLAIN ANALYZE` to find the expensive operator; 2) check for **label scans** where an **index seek** should be; 3) look for **supernode** expansion and unbounded `*` paths; 4) add indexes and constraints, filter early, use `WITH ... LIMIT` to cut branching; 5) rerun and compare db hits / timings."*

### 🟡 Q64. How do you model time-changing relationships?
🗣️ *"Put validity on the relationship (`{from, to}`) instead of overwriting, or create versioned nodes for heavy histories. Then query as-of a date with a WHERE on `from`/`to`."*

### 🔴 Q65. Graph + LLM: how would you build GraphRAG?
🗣️ *"Embed entities or text chunks and store vectors (Neo4j vector index or pgvector). At question time: vector search → the top starting nodes → a Cypher expansion to collect connected facts → serialise them as context → the LLM answers, citing node IDs. Optionally the LLM generates Cypher (text-to-Cypher) with **schema guardrails** and read-only roles."*

### 🟡 Q66. How do you test a graph pipeline?
🗣️ *"**Idempotency** (run twice, counts unchanged), **count reconciliation** per label vs source, **golden test cases** (known duplicates, twins, households), **precision/recall** against labelled data, and **query regression** timings."*

---

# 7. 💻 Live coding round (try first, then open the answer)

**C1 🟢 Count nodes per label.**
<details><summary>Answer</summary>

🟦 `MATCH (n) RETURN labels(n) AS label, count(*) AS total;`
🐘 `SELECT * FROM cypher('movies', $$ MATCH (n) RETURN label(n), count(*) $$) AS (label agtype, total agtype);`
📤 Person 5 · Movie 2 (plus anything you added). Note: Neo4j's `labels()` returns a **list**, while AGE's `label()` returns **one string**.
</details>

**C2 🟢 Movies released before 1990.**
<details><summary>Answer</summary>

```cypher
MATCH (m:Movie) WHERE m.released < 1990 RETURN m.title;
```
📤 `"Wall Street"`
</details>

**C3 🟡 People who both acted in and were born in New York.**
<details><summary>Answer</summary>

```cypher
MATCH (p:Person {bornIn:'New York'})-[:ACTED_IN]->() RETURN DISTINCT p.name;
```
📤 `"Charlie Sheen"` (Oliver Stone and Rob Reiner only directed).
</details>

**C4 🟡 For each movie: the director and the number of actors.**
<details><summary>Answer</summary>

```cypher
MATCH (d:Person)-[:DIRECTED]->(m:Movie)
OPTIONAL MATCH (m)<-[:ACTED_IN]-(a:Person)
RETURN m.title, d.name, count(a) AS actors ORDER BY actors DESC;
```
📤 `Wall Street | Oliver Stone | 3` · `The American President | Rob Reiner | 2`
</details>

**C5 🟡 The oldest actor in each movie.**
<details><summary>Answer</summary>

```cypher
MATCH (a:Person)-[:ACTED_IN]->(m:Movie)
WITH m, a ORDER BY a.born
WITH m, collect(a.name)[0] AS oldest
RETURN m.title, oldest;
```
📤 `Wall Street | Martin Sheen` · `The American President | Martin Sheen`
💡 Sort, then `collect(...)[0]` is the classic "top-1 per group" trick.
</details>

**C6 🟡 Pairs of actors who worked together, with no duplicate pairs.**
<details><summary>Answer</summary>

```cypher
MATCH (a:Person)-[:ACTED_IN]->(m)<-[:ACTED_IN]-(b:Person)
WHERE a.name < b.name
RETURN a.name, b.name, collect(m.title) AS movies;
```
📤
```
Charlie Sheen   | Martin Sheen    | ["Wall Street"]
Charlie Sheen   | Michael Douglas | ["Wall Street"]
Martin Sheen    | Michael Douglas | ["Wall Street", "The American President"]
```
💡 `a.name < b.name` removes mirrored pairs. It's the same trick as `a.member_id < b.member_id` in your ER queries.
</details>

**C7 🔴 Safely add a movie and its cast from a list (idempotent).**
<details><summary>Answer</summary>

```cypher
WITH {title:'Platoon', released:1986, cast:['Charlie Sheen','Willem Dafoe']} AS data
MERGE (m:Movie {title: data.title})
SET m.released = data.released
WITH m, data
UNWIND data.cast AS actorName
MERGE (a:Person {name: actorName})
MERGE (a)-[:ACTED_IN]->(m)
RETURN m.title, collect(a.name) AS cast;
```
📤 `"Platoon" | ["Charlie Sheen", "Willem Dafoe"]`. Run it twice and nothing is duplicated.
</details>

**C8 🔴 Find the shortest connection between Charlie Sheen and Rob Reiner, in both databases.**
<details><summary>Answer</summary>

🟦 Neo4j: see Q33 (`SHORTEST 1 ... -[]-+`).
🐘 AGE (no shortest-path function):
```sql
SELECT * FROM cypher('movies', $$
  MATCH p = (:Person {name:'Charlie Sheen'})-[*1..6]-(:Person {name:'Rob Reiner'})
  RETURN length(p) ORDER BY length(p) LIMIT 1
$$) AS (hops agtype);
```
📤 `4`
💡 Explain the trade-off: AGE enumerates the paths, then sorts them, which is fine for small bounded depths. Neo4j's planner uses a bidirectional search.
</details>

---

# 8. ⭐ Your project story (STAR)

> [!IMPORTANT]
> Interviewers remember **stories with numbers**. Practise this until it takes under 2 minutes.

**🟣 Situation:** *"Enrolment data arrives from several systems (forms, CRM, fees), and the same person appears with typos, initials, changed phones and reformatted addresses. Reporting was per record, not per real person."*

**🟣 Task:** *"Build a graph-based entity resolution pipeline: a golden record per person, auditable, re-runnable, and joinable with relational data."*

**🟣 Action:**
- *"Chose **Apache AGE** on Postgres, because the resolved entities must join with relational tables like payments."*
- *"Modelled **shared identifier nodes** (phone, email, address, SSN, HSID), so duplicates meet at the same node."*
- *"Wrote an idempotent **Python loader** (batched UNWIND + MERGE, skipping blank identifiers)."*
- *"Built a **config-driven rule engine** (JSON): **mandatory conflict rules** like the date of birth, and **ordered match rules** like phone+email and phone+SSN. Each `SAME_AS` edge records which rule fired."*
- *"Clustered with variable-length paths into **Entity** nodes (connected components)."*
- *"Generated 831 synthetic records for 500 people with a hidden answer key, including **household and twin traps**, and measured **precision and recall per rule**."*
- *"Joined entities with a payments table in one SQL + Cypher query."*

**🟣 Result:** *"Baseline **precision 100%, recall 92.1%, F1 95.9%**. Analysis showed the misses were date-of-birth typos and records sharing no identifier, which drove the rule-engine design. I also worked around an AGE limitation with `WITH DISTINCT` + `MERGE` by de-duplicating on keys."*

> [!TIP]
> Add your rule-engine (v2) numbers here once you've run `pipeline_v2.py`. A **before → after** comparison is the strongest line you can say.

---

# 9. ❓ Questions to ask them + ⚡ last-minute cheat sheet

### Ask the interviewer
1. *"Is the graph the system of record, or derived from a warehouse / lakehouse?"*
2. *"Neo4j, AGE, or something else? Self-managed or managed (Aura / Azure)?"*
3. *"How big is the graph, and how deep are typical traversals?"*
4. *"How do you keep it in sync: batch, CDC, or streaming?"*
5. *"Are you using graphs for GenAI (GraphRAG, text-to-Cypher) yet?"*

### ⚡ Cheat sheet
```text
CYPHER     MATCH · OPTIONAL MATCH · WHERE · WITH · RETURN · ORDER BY · SKIP · LIMIT
WRITE      CREATE · MERGE (whole pattern!) · SET · REMOVE · DELETE · DETACH DELETE · UNWIND
GROUPING   non-aggregated columns = keys · count(*) vs count(x) skips nulls
PATHS      [*1..3] · p = (...) · length(p) · nodes(p)
NEO4J      constraints/indexes in Cypher · ON CREATE/ON MATCH SET · LOAD CSV + IN TRANSACTIONS
           EXPLAIN/PROFILE (db hits) · SHORTEST k · APOC · GDS (project → stream/write → drop)
           CalVer YYYY.MM · Cypher 5 frozen, Cypher 25 evolving · Bolt 7687 · Aura
AGE        SELECT * FROM cypher('g',$$...$$) AS (c agtype) · LOAD 'age' + search_path
           graph = schema · label = table · agtype · Postgres indexes (expr/GIN, start_id/end_id)
           PREPARE + $param + $1 · load_labels/edges_from_file · Cypher in CTE/JOIN/IN
           one label/vertex · no shortestPath/GDS/APOC · Azure Postgres managed
CHOOSE     AGE: graph next to relational, 1–4 hops, one system · Neo4j: graph is the product
```

> [!NOTE]
> 🍀 **Final tip:** when you don't know an answer, reason out loud from first principles ("each hop in AGE is a join, so...") and link it to something you built. That's more convincing than a memorised definition.
