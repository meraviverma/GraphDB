# 🐘🕸️ Apache AGE: The Official Manual, Taught with Inputs & Outputs

> [!NOTE]
> **What this is:** a course that follows the **official Apache AGE manual** (https://age.apache.org/age-manual/master/) chapter by chapter.
> Every lesson has:
> 🎯 **Goal** · 📥 **Input** (the exact query to run) · 📤 **Output** (what you should get back) · 💡 **Why** (what happened)
>
> **Colours:** 🔵 note · 🟢 tip · 🟣 important · 🟡 warning · 🔴 caution. These render on GitHub, or in VS Code with `Ctrl+Shift+V`.

> [!IMPORTANT]
> **About the outputs:** they're worked out by hand from the practice graph below. Two things will differ on your machine:
> 1. **IDs** (like `844424930131969`): AGE generates them.
> 2. **Row order** when there's no `ORDER BY`, and **key order** inside printed maps.
> Everything else (values, number of rows) should match. If something doesn't, that's a great question to bring back.

---

## 📚 Course map (follows the manual's structure)

| Part | Chapters | Manual section |
|---|---|---|
| **A. Foundations** | 1 What AGE is · 2 Setup · 3 Graphs & labels · 4 The `cypher()` call · 5 agtype · 6 Comparisons · 7 Operators | Introduction |
| **B. Clauses** | 8 MATCH · 9 RETURN · 10 WITH · 11 ORDER BY / SKIP / LIMIT · 12 CREATE · 13 SET / REMOVE · 14 DELETE · 15 MERGE · 16 UNWIND | Clauses |
| **C. Functions** | 17 Aggregation rules · 18 Predicate · 19 Scalar · 20 List · 21 String · 22 Numeric · 23 Aggregate functions | Functions |
| **D. Beyond Cypher** | 24 Cypher in CTEs / JOINs / subqueries · 25 Prepared statements · 26 PL/pgSQL · 27 SQL functions inside Cypher | AGE Beyond Cypher |
| **E. Loading & internals** | 28 Bulk import from CSV · 29 Under the hood | Importing + Graphs |
| **F. Wrap-up** | 30 Cheat sheet · 31 How it maps to your member360 project | — |

---

## 🎬 Before you start: build the practice graph

The manual's examples use a small **movie graph** (Charlie Sheen, Oliver Stone, *Wall Street*...). We'll build one consistent version of it, so every output in this course is predictable, and you can compare with the manual.

```mermaid
flowchart LR
    C["🧑 Charlie Sheen<br/>New York · 1965"] -->|"ACTED_IN<br/>role: Bud Fox"| WS(["🎬 Wall Street · 1987"])
    MS["🧑 Martin Sheen<br/>Ohio · 1940"] -->|"ACTED_IN<br/>Carl Fox"| WS
    MD["🧑 Michael Douglas<br/>New Jersey · 1944"] -->|"ACTED_IN<br/>Gordon Gekko"| WS
    MS -->|"ACTED_IN<br/>A.J. MacInerney"| TAP(["🎬 The American President · 1995"])
    MD -->|"ACTED_IN<br/>President Andrew Shepherd"| TAP
    OS["🧑 Oliver Stone<br/>New York · 1946"] -->|DIRECTED| WS
    RR["🧑 Rob Reiner<br/>New York · 1947"] -->|DIRECTED| TAP
    style WS fill:#FAC775,stroke:#854F0B,color:#412402
    style TAP fill:#FAC775,stroke:#854F0B,color:#412402
```

**📥 Input: create the graph** (run each statement once)
```sql
LOAD 'age';
SET search_path = ag_catalog, "$user", public;

SELECT create_graph('movies');

SELECT * FROM cypher('movies', $$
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
         (rob)-[:DIRECTED]->(tap)
$$) AS (v agtype);
```

**📤 Output**
```
NOTICE:  graph "movies" has been created
 create_graph
--------------
(1 row)

 v
---
(0 rows)
```

**💡 Why:** `create_graph` makes an empty graph. The big `CREATE` draws **7 nodes** (5 Person, 2 Movie) and **7 edges** (5 ACTED_IN, 2 DIRECTED) in one go. It returns **0 rows** because CREATE without RETURN is a *terminal clause* (chapter 12).

**✅ Check:**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (n) RETURN label(n), count(*)
$$) AS (label agtype, total agtype);
```
```
  label   | total
----------+-------
 "Person" | 5
 "Movie"  | 2
```

---

# 🅰️ PART A: FOUNDATIONS

## 1. 🌱 What Apache AGE is
📖 Manual: *Introduction → Overview*

- **AGE = "A Graph Extension"** for PostgreSQL.
- Inspired by **AgensGraph**, a graph-enabled fork of PostgreSQL 10 by Bitnine.
- **Goal:** *one storage for both relational and graph data*, queried with **standard SQL** and **openCypher**.

```mermaid
flowchart TB
    subgraph PG["🐘 One PostgreSQL database"]
      direction LR
      T["📋 Normal tables<br/>(SQL)"]
      G["🕸️ Graphs<br/>(Cypher via AGE)"]
      V["🔢 Vectors<br/>(pgvector, optional)"]
    end
    App["Your app / Python / SQL tools"] --> PG
    style G fill:#CECBF6,stroke:#534AB7,color:#26215C
    style T fill:#9FE1CB,stroke:#0F6E56,color:#04342C
```

> [!TIP]
> **In one sentence for interviews:** *"AGE is a Postgres extension that lets me query graphs with openCypher, stored in the same database as my relational tables, so I can mix both in one query."*

---

## 2. ⚙️ Setup
📖 Manual: *Introduction → Setup*

### Two ways to install
| Way | Steps |
|---|---|
| **From source** | Install build tools (`gcc`, `flex`, `bison`, `readline`, `zlib`) → install PostgreSQL + dev headers → get the AGE source → `make install` (or `make PG_CONFIG=/path/to/pg_config install`) |
| **Docker** ✅ *(what you used)* | `docker pull apache/age` → `docker run --name ... -p 5455:5432 -e POSTGRES_USER=... -e POSTGRES_PASSWORD=... -e POSTGRES_DB=... -d apache/age` |

> [!NOTE]
> The setup page still lists PostgreSQL 11–15, but newer AGE releases target 16, 17 and 18. Always match the AGE build to your Postgres **major** version.

### Every session needs two lines

**📥 Input**
```sql
LOAD 'age';
SET search_path = ag_catalog, "$user", public;
```
**📤 Output**
```
LOAD
SET
```
**💡 Why:**
- `LOAD 'age'` loads the extension's code into **this connection**.
- `search_path` lets you write `cypher(...)` and `agtype` instead of `ag_catalog.cypher(...)` and `ag_catalog.agtype`.

> [!TIP]
> You made both permanent with `ALTER DATABASE agedb SET search_path ...`, and the Docker image preloads AGE. That's why SQLTools works without these lines now.

### Letting a non-superuser use AGE
```sql
-- 1) on the server: make the library loadable by non-superusers (path depends on PG version)
--    sudo ln -s /usr/lib/postgresql/15/lib/age.so /usr/lib/postgresql/15/lib/plugins/age.so
-- 2) in SQL:
GRANT USAGE ON SCHEMA ag_catalog TO db_user;
```
💡 In real teams, apps shouldn't connect as a superuser. These two steps let a normal role use AGE.

---

## 3. 🗂️ Graphs and labels
📖 Manual: *Introduction → Graphs*

### 🧠 Concepts
- A **graph** = a set of **vertices** and **edges**. Each has a **map of properties**.
- A vertex can stand alone. An edge is a **directed** connection between **two** vertices.
- Each graph is stored in **its own Postgres schema** (same name as the graph).

### 3.1 Create and drop a graph

**📥 Input**
```sql
SELECT create_graph('scratch');
```
**📤 Output**
```
NOTICE:  graph "scratch" has been created
 create_graph
--------------
(1 row)
```
💡 It returns `void`. **No error = success.** It also creates a schema called `scratch` with the base tables.

**📥 Input**
```sql
SELECT drop_graph('scratch', true);
```
**📤 Output**
```
NOTICE:  drop cascades to 2 other objects
DETAIL:  drop cascades to table scratch._ag_label_vertex
drop cascades to table scratch._ag_label_edge
NOTICE:  graph "scratch" has been dropped
 drop_graph
------------
(1 row)
```
💡 The second argument is **cascade**. `true` also drops all labels and data. The manual recommends `true`; otherwise you'd have to drop everything by hand.

### 3.2 Create labels explicitly (optional)

**📥 Input**
```sql
SELECT create_vlabel('movies', 'Studio');      -- vertex label
SELECT create_elabel('movies', 'PRODUCED');    -- edge label
```
**📤 Output**
```
NOTICE:  VLabel "Studio" has been created
NOTICE:  ELabel "PRODUCED" has been created
```
💡 Each call creates a **table** in the graph's schema. You rarely need this, because **CREATE and MERGE create missing labels automatically**. You *do* need it before bulk CSV loading (chapter 28).

### 3.3 Look inside the catalog

**📥 Input**
```sql
SELECT name, namespace FROM ag_catalog.ag_graph;
```
**📤 Output** (your list will include your other graphs)
```
     name      |   namespace
---------------+---------------
 member360     | member360
 member360_big | member360_big
 movies        | movies
```

**📥 Input**
```sql
SELECT name, kind, relation
FROM ag_catalog.ag_label
WHERE relation::text LIKE 'movies.%'
ORDER BY name;
```
**📤 Output**
```
       name       | kind |         relation
------------------+------+---------------------------
 ACTED_IN         | e    | movies."ACTED_IN"
 DIRECTED         | e    | movies."DIRECTED"
 Movie            | v    | movies."Movie"
 PRODUCED         | e    | movies."PRODUCED"
 Person           | v    | movies."Person"
 Studio           | v    | movies."Studio"
 _ag_label_edge   | e    | movies._ag_label_edge
 _ag_label_vertex | v    | movies._ag_label_vertex
```
💡 `kind` = **v**ertex or **e**dge. `relation` = the actual table. Every graph starts with two **parent tables** (`_ag_label_vertex`, `_ag_label_edge`), and each new label table is created as their **child**.

> [!CAUTION]
> The manual warns: **don't run your own DML/DDL directly inside a graph's schema** (e.g. `INSERT INTO movies."Person"`). Always go through Cypher or the AGE functions. Reading with `SELECT` is fine.

---

## 4. 🧩 The `cypher()` call: the format of every AGE query
📖 Manual: *Introduction → The AGE Cypher Query Format*

### 🧠 The signature
```
cypher(graph_name, query_string, parameters)
```
| Argument | Meaning |
|---|---|
| `graph_name` | Which graph to run against |
| `query_string` | The Cypher text (usually inside `$$ ... $$`) |
| `parameters` | **Optional** map, **only** for prepared statements (chapter 25). Default `NULL` |

It returns a **SETOF records**, so Postgres needs to be told the shape with `AS (...)`.

### 4.1 The column definition list

**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (m:Movie) RETURN m.title, m.released
$$) AS (title agtype, year agtype);
```
**📤 Output**
```
          title           | year
--------------------------+------
 "Wall Street"            | 1987
 "The American President" | 1995
```
💡 `AS (title agtype, year agtype)` gives **one column per RETURN item**. The names you choose here are the output column names.

### 4.2 Even "nothing returned" needs a column

**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (m:Movie {title:'Wall Street'}) SET m.genre = 'Drama'
$$) AS (v agtype);
```
**📤 Output**
```
 v
---
(0 rows)
```
💡 No RETURN means no rows, but AGE still requires one dummy column (`v agtype`).

### 4.3 ❌ What is NOT allowed

**📥 Input**
```sql
SELECT cypher('movies', $$ MATCH (n) RETURN n $$);
```
**📤 Output**
```
ERROR:  cypher(...) in expressions is not supported
HINT:  Use subquery instead if possible
```
💡 `cypher()` must sit in a **FROM** clause, not as a column in the SELECT list. To use it inside an expression, wrap it in a subquery (chapter 24).

> [!WARNING]
> Passing the third `parameters` argument **outside a prepared statement** raises an error. Use `PREPARE`/`EXECUTE` (chapter 25).

---

## 5. 🧬 Data types: agtype
📖 Manual: *Introduction → Data Types: An Introduction to agtype*

> [!IMPORTANT]
> **agtype** is AGE's one data type for everything: a **superset of JSON** that adds graph types (vertex, edge, path). Every Cypher value and every result column is agtype.

### 5.1 Simple types

**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  RETURN 1, 1.0, 1.0::numeric, true, 'This is a string', null
$$) AS (i agtype, f agtype, n agtype, b agtype, s agtype, z agtype);
```
**📤 Output**
```
 i |  f  |       n       |  b   |         s          | z
---+-----+---------------+------+--------------------+---
 1 | 1.0 | 1.0::numeric  | true | "This is a string" |
```

| Type | Notes from the manual |
|---|---|
| 🔢 **integer** | 64-bit. Out-of-range values are an error |
| 🌊 **float** | IEEE-754 (inexact). Special values: `'Infinity'::float`, `'-Infinity'::float`, `'NaN'::float` |
| 💰 **numeric** | **Exact** decimals, good for money. Needs an explicit `::numeric`. Output keeps the `::numeric` suffix |
| ✅ **bool** | Prints `true`/`false` (Postgres prints `t`/`f`) |
| 🔤 **string** | Written with **single** quotes, printed with **double** quotes. Escapes: `\t \b \n \r \f \' \" \\ \uXXXX` |
| ⭕ **null** | "Missing/unknown". Prints as an **empty cell** |

### 5.2 Lists: indexing and slicing

**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  WITH [0,1,2,3,4,5,6,7,8,9,10] AS lst
  RETURN lst[3], lst[-3], lst[0..3], lst[..4], lst[-5..], lst[15]
$$) AS (a agtype, b agtype, c agtype, d agtype, e agtype, f agtype);
```
**📤 Output**
```
 a | b |     c     |      d       |         e          | f
---+---+-----------+--------------+--------------------+---
 3 | 8 | [0, 1, 2] | [0, 1, 2, 3] | [6, 7, 8, 9, 10]   |
```
💡
- `lst[3]` is the element at position 3 (**0-based**).
- `lst[-3]` counts from the end → **8**.
- `lst[0..3]` is a **range that excludes the end** → `[0,1,2]`.
- `lst[..4]` and `lst[-5..]` are open-ended ranges.
- `lst[15]` is out of bounds → **null** (blank). An out-of-bounds *slice* is simply cut short.

### 5.3 Maps

**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  WITH {name:'Wall Street', cast:['Charlie','Martin','Michael'], info:{year:1987}} AS m
  RETURN m.name, m.cast[0], m.info.year
$$) AS (name agtype, first_actor agtype, year agtype);
```
**📤 Output**
```
     name      | first_actor | year
---------------+-------------+------
 "Wall Street" | "Charlie"   | 1987
```
💡 `.key` reads a map value. You can chain into nested lists and maps.

### 5.4 Graph types: vertex, edge, path

**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH p = (d:Person {name:'Oliver Stone'})-[r:DIRECTED]->(m:Movie)
  RETURN d, r, p
$$) AS (vertex agtype, edge agtype, path agtype);
```
**📤 Output** (one row, shown split for readability; your IDs will differ)
```
vertex:
{"id": 844424930131972, "label": "Person",
 "properties": {"born": 1946, "name": "Oliver Stone", "bornIn": "New York"}}::vertex

edge:
{"id": 1688849860263937, "label": "DIRECTED", "end_id": 1125899906842625,
 "start_id": 844424930131972, "properties": {}}::edge

path:
[{...Oliver Stone vertex...}::vertex, {...DIRECTED edge...}::edge, {...Wall Street vertex...}::vertex]::path
```
💡
- **vertex** = `id` + `label` + `properties`, tagged `::vertex`.
- **edge** = `id` + `label` + `start_id` + `end_id` + `properties`, tagged `::edge`. Edges **must** have exactly one label.
- **path** = an alternating list *vertex, edge, vertex, ...* that starts with a vertex, tagged `::path`.
- **graphid** (`id`) = **label id + a per-label sequence** (chapter 29). IDs can repeat across *different* graphs.
- Vertex label names and edge label names **can't overlap** in one graph.

---

## 6. ⚖️ Comparability, equality, orderability, equivalence
📖 Manual: *Introduction → Comparability, Equality, Orderability and Equivalence*

| Concept | Used by | Rule of thumb |
|---|---|---|
| **Comparability** | `<  <=  >  >=` | Compare two values |
| **Equality** | `=  <>  IN`, and map patterns `{...}` | Are they equal? |
| **Orderability** | `ORDER BY` | Any mix of types can be sorted, **never fails** |
| **Equivalence** | `DISTINCT`, grouping | Two nulls count as **the same** here |

**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  RETURN null = null, null IS NULL, 1 = 1.0, 'a' < 'aa', [1] < [1, 0], false < true
$$) AS (a agtype, b agtype, c agtype, d agtype, e agtype, f agtype);
```
**📤 Output**
```
 a |  b   |  c   |  d   |  e   |  f
---+------+------+------+------+------
   | true | true | true | true | true
```
💡
- `null = null` → **null** (blank), *not* true. Use `IS NULL`.
- `1 = 1.0` → true: integers, floats and numerics compare **numerically**.
- `'a' < 'aa'`: strings compare in dictionary order, and a shorter prefix is smaller.
- `[1] < [1, 0]`: lists compare element by element, and a shorter prefix is smaller.
- `false < true`.

### Sort order across types (smallest → largest)
```
Path < Edge < Vertex < Map < List < String < Bool < Number < NULL
```
> [!WARNING]
> The manual notes this **deviates from Postgres and openCypher**, especially in `WHERE`, and the order **may change** in future releases. Don't write logic that depends on comparing *different* types.

---

## 7. ➕ Operators
📖 Manual: *Introduction → Operators* and *Operator Precedence*

### 7.1 String matching

**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person)
  RETURN p.name,
         p.name STARTS WITH 'M'      AS starts_m,
         p.name CONTAINS 'Sheen'     AS has_sheen,
         p.name ENDS WITH 'one'      AS ends_one,
         p.name =~ '(?i).*DOUGLAS'   AS regex_douglas
  ORDER BY p.name
$$) AS (name agtype, starts_m agtype, has_sheen agtype, ends_one agtype, regex_douglas agtype);
```
**📤 Output**
```
       name        | starts_m | has_sheen | ends_one | regex_douglas
-------------------+----------+-----------+----------+---------------
 "Charlie Sheen"   | false    | true      | false    | false
 "Martin Sheen"    | true     | true      | false    | false
 "Michael Douglas" | true     | false     | false    | true
 "Oliver Stone"    | false    | false     | true     | false
 "Rob Reiner"      | false    | false     | false    | false
```
💡
- `STARTS WITH`, `CONTAINS` and `ENDS WITH` are **case-sensitive**.
- `=~` is a **regular expression**. `(?i)` makes it case-insensitive, `.` = any character, `*` = zero or more, `+` = one or more.

### 7.2 Arithmetic, IN, null checks

**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  RETURN 2026 - 1987, 7 / 2, 7.0 / 2, 7 % 2, 2 ^ 3,
         'Ohio' IN ['Ohio', 'New Jersey'], null IS NOT NULL
$$) AS (a agtype, b agtype, c agtype, d agtype, e agtype, f agtype, g agtype);
```
**📤 Output**
```
 a  | b |  c  | d |  e  |  f   |   g
----+---+-----+---+-----+------+-------
 39 | 3 | 3.5 | 1 | 8.0 | true | false
```
💡 `7 / 2` → **3**: integer ÷ integer = integer. Use `7.0 / 2` for 3.5. `^` (power) returns a float.

### 7.3 Precedence (highest first)
| Level | Operators |
|---|---|
| 1 | `.` property access, `[]` subscript |
| 2 | unary `-` |
| 3 | `IN`, `IS NULL`, `IS NOT NULL` |
| 4 | `^` |
| 5 | `*  /  %` |
| 6 | `+  -` |
| 7 | `=  <>  <  <=  >  >=` |
| 8 | `NOT` |
| 9 | `AND` |
| 10 | `OR` |

> [!TIP]
> When in doubt, use **parentheses**: `WHERE (a OR b) AND c`.

---

# 🅱️ PART B: CLAUSES

## 8. 🔍 MATCH: find patterns
📖 Manual: *Clauses → MATCH*

> [!IMPORTANT]
> A `WHERE` right after `MATCH` is **part of the pattern**, not a later filter. Cypher is **declarative**: you describe *what* to find, and AGE/Postgres decide *how*.

### 8.1 All vertices
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (v) RETURN label(v), coalesce(v.name, v.title)
$$) AS (label agtype, name agtype);
```
**📤 Output** (7 rows, any order)
```
  label   |           name
----------+--------------------------
 "Person" | "Charlie Sheen"
 "Person" | "Martin Sheen"
 "Person" | "Michael Douglas"
 "Person" | "Oliver Stone"
 "Person" | "Rob Reiner"
 "Movie"  | "Wall Street"
 "Movie"  | "The American President"
```
💡 `(v)` with no label matches **every** vertex. `coalesce` picks the first non-null value: `name` for people, `title` for movies.

### 8.2 Vertices with a label
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (movie:Movie) RETURN movie.title
$$) AS (title agtype);
```
**📤 Output**
```
          title
--------------------------
 "Wall Street"
 "The American President"
```

### 8.3 Related vertices (any direction)
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (:Person {name:'Oliver Stone'})-[]-(movie) RETURN movie.title
$$) AS (title agtype);
```
**📤 Output**
```
     title
---------------
 "Wall Street"
```
💡 `-[]-` = any edge type, **either direction**.

### 8.4 Direction + edge variable
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (:Person {name:'Oliver Stone'})-[r]->(movie) RETURN type(r), movie.title
$$) AS (rel agtype, title agtype);
```
**📤 Output**
```
    rel     |     title
------------+---------------
 "DIRECTED" | "Wall Street"
```
💡 `->` fixes the direction. `[r]` names the edge, so you can use `type(r)` or `r.property`.

### 8.5 Typed edges + edge properties
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (:Movie {title:'Wall Street'})<-[r:ACTED_IN]-(actor)
  RETURN actor.name, r.role
$$) AS (actor agtype, role agtype);
```
**📤 Output**
```
       actor       |      role
-------------------+----------------
 "Charlie Sheen"   | "Bud Fox"
 "Martin Sheen"    | "Carl Fox"
 "Michael Douglas" | "Gordon Gekko"
```
💡 `<-[r:ACTED_IN]-` = incoming edges of type ACTED_IN only. `r.role` reads the property stored **on the edge**.

### 8.6 Chained patterns
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (charlie {name:'Charlie Sheen'})-[:ACTED_IN]->(movie)<-[:DIRECTED]-(director)
  RETURN movie.title, director.name
$$) AS (title agtype, director agtype);
```
**📤 Output**
```
     title     |    director
---------------+----------------
 "Wall Street" | "Oliver Stone"
```
💡 Read it left to right: *Charlie → acted in → movie ← directed by ← director*. You can chain as many hops as you need.

### 8.7 Variable-length edges

| Syntax | Meaning |
|---|---|
| `-[*2]->` | exactly 2 edges (= `-[]->()-[]->`) |
| `-[*1..3]->` | 1 to 3 edges |
| `-[*2..]->` | 2 or more |
| `-[*..3]->` | up to 3 |
| `-[*]->` | any length ⚠️ |

**📥 Input: co-actors (2 hops through a movie)**
```sql
SELECT * FROM cypher('movies', $$
  MATCH p = (:Person {name:'Charlie Sheen'})-[:ACTED_IN*2]-(co)
  RETURN co.name, length(p)
$$) AS (co_actor agtype, hops agtype);
```
**📤 Output**
```
     co_actor      | hops
-------------------+------
 "Martin Sheen"    | 2
 "Michael Douglas" | 2
```
💡 Charlie → Wall Street ← Martin, and Charlie → Wall Street ← Michael. `p = ...` stores the whole path, and `length(p)` counts its edges. Charlie doesn't appear himself, because **an edge can't be used twice in one path**.

**📥 Input: everything within 1–4 hops**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (:Person {name:'Charlie Sheen'})-[:ACTED_IN*1..4]-(x)
  RETURN DISTINCT coalesce(x.name, x.title)
$$) AS (reachable agtype);
```
**📤 Output**
```
        reachable
--------------------------
 "Wall Street"
 "Martin Sheen"
 "Michael Douglas"
 "The American President"
```
💡 1 hop: Wall Street. 2 hops: Martin, Michael. 3 hops: The American President (through Martin or Michael). `DISTINCT` removes repeats, since several paths reach the same node.

### 8.8 WHERE inside MATCH
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person)
  WHERE p.bornIn = 'New York' AND p.born > 1946
  RETURN p.name, p.born
$$) AS (name agtype, born agtype);
```
**📤 Output**
```
      name       | born
-----------------+------
 "Charlie Sheen" | 1965
 "Rob Reiner"    | 1947
```
💡 Oliver Stone (1946) is excluded because `>` is strict.

---

## 9. 📤 RETURN: shape the output
📖 Manual: *Clauses → RETURN*

### 9.1 Return a whole node / edge / property
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person {name:'Rob Reiner'})-[r]->(m)
  RETURN p, r, m.title
$$) AS (person agtype, rel agtype, title agtype);
```
**📤 Output** (IDs will differ)
```
person: {"id": 844424930131973, "label": "Person", "properties": {"born": 1947, "name": "Rob Reiner", "bornIn": "New York"}}::vertex
rel:    {"id": 1688849860263938, "label": "DIRECTED", "end_id": 1125899906842626, "start_id": 844424930131973, "properties": {}}::edge
title:  "The American President"
```

### 9.2 Aliasing: the column list names the output
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (m:Movie) RETURN m.title
$$) AS (my_custom_column_name agtype);
```
**📤 Output**
```
  my_custom_column_name
--------------------------
 "Wall Street"
 "The American President"
```

### 9.3 Missing properties are null
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (n) RETURN coalesce(n.name, n.title), n.released
$$) AS (name agtype, released agtype);
```
**📤 Output** (people have no `released`)
```
           name           | released
--------------------------+----------
 "Charlie Sheen"          |
 ...                      |
 "Wall Street"            | 1987
 "The American President" | 1995
```

### 9.4 Any expression
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (m:Movie {title:'Wall Street'})
  RETURN m.released > 1990, 'a literal', 2026 - m.released, id(m)
$$) AS (after_1990 agtype, lit agtype, age_years agtype, internal_id agtype);
```
**📤 Output**
```
 after_1990 |     lit     | age_years |   internal_id
------------+-------------+-----------+------------------
 false      | "a literal" | 39        | 1125899906842625
```

### 9.5 DISTINCT
**📥 Input (without, then with)**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person)-[:ACTED_IN]->() RETURN p.name
$$) AS (name agtype);

SELECT * FROM cypher('movies', $$
  MATCH (p:Person)-[:ACTED_IN]->() RETURN DISTINCT p.name
$$) AS (name agtype);
```
**📤 Output**
```
first: 5 rows (Martin and Michael appear twice, once per movie)
second: 3 rows → "Charlie Sheen", "Martin Sheen", "Michael Douglas"
```

### 9.6 Odd variable names: use backticks
```sql
SELECT * FROM cypher('movies', $$
  MATCH (`the director`:Person {name:'Oliver Stone'}) RETURN `the director`.bornIn
$$) AS (born_in agtype);
```
📤 `"New York"`

> [!WARNING]
> The manual notes that **pattern expressions inside RETURN** (e.g. `RETURN (a)-[:KNOWS]->()`) run like an EXISTS check **for every row**, which is costly on big results. Filter with WHERE first.

---

## 10. 🔗 WITH: pipe results to the next part
📖 Manual: *Clauses → WITH*

### 🧠 What WITH is for
1. **Filter on aggregates** (like SQL `HAVING`).
2. **Sort / limit before collect**.
3. **Limit branching** before continuing a search.
4. Separate **reading** from **writing** parts of a query.

### 10.1 Filter on an aggregate
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person)-[:ACTED_IN]->(m:Movie)
  WITH p, count(m) AS movies
  WHERE movies > 1
  RETURN p.name, movies
$$) AS (name agtype, movies agtype);
```
**📤 Output**
```
       name        | movies
-------------------+--------
 "Martin Sheen"    | 2
 "Michael Douglas" | 2
```
💡 You can't put `count(m) > 1` in the MATCH's WHERE. Aggregate first in `WITH`, then filter.

### 10.2 Sort before collect
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person)
  WITH p ORDER BY p.born DESC LIMIT 3
  RETURN collect(p.name)
$$) AS (youngest_three agtype);
```
**📤 Output**
```
                  youngest_three
--------------------------------------------------
 ["Charlie Sheen", "Rob Reiner", "Oliver Stone"]
```
💡 The `ORDER BY ... LIMIT` inside WITH runs **before** `collect`, so the list comes out sorted (1965, 1947, 1946).

### 10.3 Limit branching, then continue
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (m:Movie)
  WITH m ORDER BY m.released DESC LIMIT 1
  MATCH (m)<-[:ACTED_IN]-(a)
  RETURN m.title, a.name
$$) AS (latest_movie agtype, actor agtype);
```
**📤 Output**
```
       latest_movie       |       actor
--------------------------+-------------------
 "The American President" | "Martin Sheen"
 "The American President" | "Michael Douglas"
```
💡 First keep only the newest movie, then expand from it. This is a classic way to stop a search exploding.

---

## 11. 🔢 ORDER BY, SKIP, LIMIT
📖 Manual: *Clauses → ORDER BY / SKIP / LIMIT*

### 11.1 Sort by one / several properties, descending
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person) RETURN p.bornIn, p.name ORDER BY p.bornIn, p.name
$$) AS (born_in agtype, name agtype);
```
**📤 Output**
```
   born_in    |       name
--------------+-------------------
 "New Jersey" | "Michael Douglas"
 "New York"   | "Charlie Sheen"
 "New York"   | "Oliver Stone"
 "New York"   | "Rob Reiner"
 "Ohio"       | "Martin Sheen"
```
💡 Sorted by `bornIn` first; ties broken by `name`. Add `DESC` (or `DESCENDING`) to reverse a key.

### 11.2 Nulls in sorting
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (n) RETURN coalesce(n.name, n.title), n.released ORDER BY n.released
$$) AS (name agtype, released agtype);
```
**📤 Output**
```
           name           | released
--------------------------+----------
 "Wall Street"            | 1987
 "The American President" | 1995
 (5 people)               |          ← nulls come LAST when ascending
```
💡 Nulls sort **last** ascending and **first** descending.

> [!WARNING]
> You **can't ORDER BY a whole node or edge**. Sort by a property. With DISTINCT or aggregation, only *returned* values can be used in ORDER BY.

### 11.3 SKIP + LIMIT = paging
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person) RETURN p.name ORDER BY p.name SKIP 1 LIMIT 2
$$) AS (name agtype);
```
**📤 Output**
```
       name
-------------------
 "Martin Sheen"
 "Michael Douglas"
```
💡 Sorted names: Charlie, **Martin, Michael**, Oliver, Rob. Skip 1, take 2. Without ORDER BY, which rows you skip isn't guaranteed. SKIP and LIMIT accept expressions (e.g. `LIMIT toInteger(3 * rand()) + 1`), but **not** ones that reference variables from the query.

---

## 12. ✏️ CREATE
📖 Manual: *Clauses → CREATE*

> [!NOTE]
> **Terminal clause:** a CREATE with nothing after it returns **0 rows**, but still needs a dummy column. The same goes for SET, REMOVE and DELETE.

### 12.1 Create a node (terminal)
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  CREATE (:Person {name:'Martin Scorsese', bornIn:'New York', born:1942})
$$) AS (v agtype);
```
**📤 Output**
```
 v
---
(0 rows)
```

### 12.2 Create and return
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  CREATE (m:Movie {title:'The Departed', released:2006}) RETURN m
$$) AS (m agtype);
```
**📤 Output**
```
{"id": 1125899906842627, "label": "Movie", "properties": {"title": "The Departed", "released": 2006}}::vertex
```

### 12.3 Edge between existing nodes
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (a:Person {name:'Martin Scorsese'}), (b:Movie {title:'The Departed'})
  CREATE (a)-[r:DIRECTED]->(b)
  RETURN type(r), a.name, b.title
$$) AS (rel agtype, director agtype, title agtype);
```
**📤 Output**
```
    rel     |     director      |     title
------------+-------------------+----------------
 "DIRECTED" | "Martin Scorsese" | "The Departed"
```

### 12.4 Edge property from an expression
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (a:Person {name:'Martin Sheen'}), (b:Person {name:'Charlie Sheen'})
  CREATE (a)-[r:FATHER_OF {note: a.name + ' -> ' + b.name}]->(b)
  RETURN r.note
$$) AS (note agtype);
```
**📤 Output**
```
              note
--------------------------------
 "Martin Sheen -> Charlie Sheen"
```
💡 `+` concatenates strings. The new label `FATHER_OF` is created automatically.

### 12.5 Create a whole path
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  CREATE p = (:Temp {name:'A'})-[:KNOWS]->(:Temp {name:'B'})<-[:KNOWS]-(:Temp {name:'C'})
  RETURN length(p)
$$) AS (edges agtype);
```
**📤 Output**
```
 edges
-------
 2
```
💡 Three new nodes and two edges in one statement. (We delete the `Temp` nodes in chapter 14.)

---

## 13. 🛠️ SET and REMOVE
📖 Manual: *Clauses → SET / REMOVE*

### 13.1 Set a property and return
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person {name:'Rob Reiner'})
  SET p.verified = true
  RETURN p.name, p.verified
$$) AS (name agtype, verified agtype);
```
**📤 Output**
```
     name     | verified
--------------+----------
 "Rob Reiner" | true
```

### 13.2 Several at once, and `+=` to merge a map
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person {name:'Rob Reiner'})
  SET p.nickname = 'Rob', p.active = true
  SET p += {country: 'USA'}
  RETURN p.nickname, p.active, p.country
$$) AS (nickname agtype, active agtype, country agtype);
```
**📤 Output**
```
 nickname | active | country
----------+--------+---------
 "Rob"    | true   | "USA"
```
💡 Commas set several properties. `+=` **adds or updates** the keys in a map and keeps the others.

### 13.3 Remove a property: `SET ... = null` or `REMOVE`
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person {name:'Rob Reiner'})
  SET p.verified = null
  REMOVE p.nickname, p.active, p.country
  RETURN p
$$) AS (p agtype);
```
**📤 Output**
```
{"id": ..., "label": "Person", "properties": {"born": 1947, "name": "Rob Reiner", "bornIn": "New York"}}::vertex
```
💡 Cypher **never stores null** in properties. Setting a property to null removes it. The manual says `REMOVE` is the normal way, and `SET x = null` is handy when the value comes from a parameter that might be null.

---

## 14. 🗑️ DELETE and DETACH DELETE
📖 Manual: *Clauses → DELETE*

### 14.1 Delete an edge only
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (:Person {name:'Martin Sheen'})-[r:FATHER_OF]->()
  DELETE r
$$) AS (v agtype);
```
**📤 Output** → `(0 rows)`. Both people still exist, only the link is gone.

### 14.2 ❌ Delete a node that still has edges
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person {name:'Martin Scorsese'}) DELETE p
$$) AS (v agtype);
```
**📤 Output**
```
ERROR:  Cannot delete a vertex that has edge(s). Delete the edge(s) first, or try DETACH DELETE.
```
💡 The exact wording may vary by version. The rule is fixed: **a vertex can't be deleted while edges point to or from it**.

### 14.3 ✅ DETACH DELETE
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person {name:'Martin Scorsese'})-[:DIRECTED]->(m:Movie)
  DETACH DELETE p, m
$$) AS (v agtype);
```
**📤 Output** → `(0 rows)`. Scorsese, *The Departed*, and the DIRECTED edge between them are gone.

### 14.4 Delete and return what was deleted
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (t:Temp) DETACH DELETE t RETURN t.name
$$) AS (deleted agtype);
```
**📤 Output**
```
 deleted
---------
 "A"
 "B"
 "C"
```
💡 You can RETURN the deleted things in the same statement, which is useful for audit logs.

> [!CAUTION]
> `MATCH (n) DETACH DELETE n` deletes the **entire graph's data**. Always run the MATCH with `RETURN` first.

---

## 15. 🔄 MERGE: match or create
📖 Manual: *Clauses → MERGE*

> [!IMPORTANT]
> **The #1 rule of MERGE:** it works on the **whole pattern**. Either the *entire* pattern already exists and is matched, or the *entire* pattern is created. It **never** reuses part of a pattern. To reuse parts, **split it into several MERGEs**.

### 15.1 MERGE an existing node → matched, nothing created
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MERGE (p:Person {name:'Charlie Sheen'}) RETURN p.bornIn
$$) AS (born_in agtype);
```
**📤 Output**
```
  born_in
------------
 "New York"
```
💡 The existing Charlie has *at least* these properties, so he's matched. `bornIn` proves it's the original node.

### 15.2 MERGE a new node → created
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MERGE (p:Person {name:'Emilio Estevez'}) RETURN p.name
$$) AS (name agtype);
```
**📤 Output** → `"Emilio Estevez"` (created, because it didn't exist). Run it again and nothing new is created.

### 15.3 ⚠️ The whole-pattern trap
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MERGE (:Person {name:'Charlie Sheen'})-[:ACTED_IN]->(:Movie {title:'Platoon'})
$$) AS (v agtype);

SELECT * FROM cypher('movies', $$
  MATCH (p:Person {name:'Charlie Sheen'}) RETURN count(p)
$$) AS (charlies agtype);
```
**📤 Output**
```
 charlies
----------
 2           ← 😱 a SECOND Charlie Sheen!
```
💡 The **full** pattern (Charlie → ACTED_IN → Platoon) didn't exist, so MERGE created **all of it**, including a brand-new Charlie node. It did *not* reuse the existing one.

**🧹 Clean up the duplicate** (the new one has no `bornIn`):
```sql
SELECT * FROM cypher('movies', $$
  MATCH (c:Person {name:'Charlie Sheen'}) WHERE c.bornIn IS NULL DETACH DELETE c
$$) AS (v agtype);
```

### 15.4 ✅ The right way: one MERGE per piece
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MERGE (c:Person {name:'Charlie Sheen'})
  MERGE (m:Movie {title:'Platoon'})
  MERGE (c)-[r:ACTED_IN {role:'Chris Taylor'}]->(m)
  RETURN c.bornIn, m.title, r.role
$$) AS (born_in agtype, title agtype, role agtype);
```
**📤 Output**
```
  born_in   |   title   |      role
------------+-----------+----------------
 "New York" | "Platoon" | "Chris Taylor"
```
💡 Node 1 is matched (the original Charlie, with bornIn), node 2 is matched or created, and the edge is created once. **This is exactly the pattern your member360 loader uses.**

> [!NOTE]
> MERGE matches a node that **contains** the given properties. `MERGE (p:Person {name:'Charlie Sheen', age:10})` would **not** match the existing Charlie (he has no `age:10`), so it would create a new one.

---

## 16. 📦 UNWIND: a list becomes rows
📖 Manual: *Clauses → UNWIND*

### 16.1 Basic
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  UNWIND [1, 2, 3] AS i RETURN i
$$) AS (i agtype);
```
**📤 Output** → three rows: `1`, `2`, `3`

### 16.2 Nested lists (unwind twice)
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  WITH [[1, 2], [3, 4], 5] AS nested
  UNWIND nested AS x
  UNWIND x AS y
  RETURN y
$$) AS (y agtype);
```
**📤 Output** → five rows: `1, 2, 3, 4, 5`

### 16.3 Unwind the nodes of a path
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH p = (:Person {name:'Oliver Stone'})-[:DIRECTED]->(:Movie)<-[:ACTED_IN]-(:Person {name:'Charlie Sheen'})
  UNWIND nodes(p) AS n
  RETURN coalesce(n.name, n.title)
$$) AS (step agtype);
```
**📤 Output**
```
      step
-----------------
 "Oliver Stone"
 "Wall Street"
 "Charlie Sheen"
```

### 16.4 ⚠️ NULL vs empty list
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$ UNWIND NULL AS i RETURN i $$) AS (i agtype);
SELECT * FROM cypher('movies', $$ UNWIND [] AS i RETURN i $$) AS (i agtype);
```
**📤 Output**
```
first:   1 row containing null
second:  0 rows
```
> [!WARNING]
> **AGE-specific:** the manual says `UNWIND NULL` gives **one null row**, while an empty list gives **no rows**. Other Cypher databases may return zero rows for NULL. Guard with `WHERE x IS NOT NULL` when it matters.

---

# 🅲 PART C: FUNCTIONS

## 17. 🧮 How aggregation works
📖 Manual: *Introduction → Aggregation*

> [!IMPORTANT]
> **There's no GROUP BY in Cypher.** Any RETURN/WITH column **without** an aggregate automatically becomes a **grouping key**.

### 17.1 Implicit grouping
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person) WHERE p.born IS NOT NULL
  RETURN p.bornIn, count(*) ORDER BY count(*) DESC
$$) AS (born_in agtype, people agtype);
```
**📤 Output**
```
   born_in    | people
--------------+--------
 "New York"   | 3
 "Ohio"       | 1
 "New Jersey" | 1
```
💡 `p.bornIn` has no aggregate → it's the grouping key. The filter skips Emilio Estevez (added in chapter 15 without details). Note that `count(*)` appears in RETURN **and** in ORDER BY: **an aggregate used for sorting must also be returned**.

### 17.2 DISTINCT inside an aggregate, and nulls
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person)
  RETURN count(DISTINCT p.bornIn), count(p.bornIn), count(*)
$$) AS (distinct_places agtype, non_null_places agtype, all_people agtype);
```
**📤 Output**
```
 distinct_places | non_null_places | all_people
-----------------+-----------------+------------
 3               | 5               | 6
```
💡 `count(*)` counts **every row** (6 people, including Emilio). `count(expr)` **skips nulls** (Emilio has no bornIn → 5). `DISTINCT` then removes duplicates → 3 places.

### 17.3 ❌ Ambiguous grouping
**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person) RETURN p.born + count(*)
$$) AS (x agtype);
```
**📤 Output**
```
ERROR:  "p" must be either part of an explicitly listed key or used inside an aggregate function
```
💡 Mixing a non-grouped variable with an aggregate in one column is ambiguous. Fix it by returning `p.born` as its own column (making it a key), or by putting expression keys in **parentheses**.

> [!TIP]
> To **hide** a grouping key from the output, aggregate in a `WITH`, then RETURN only what you need.

---

## 18. ❓ Predicate functions
📖 Manual: *Functions → Predicate Functions*

**📥 Input: property exists?**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person) WHERE exists(p.bornIn) RETURN count(p)
$$) AS (with_birthplace agtype);
```
**📤 Output** → `5` (Emilio Estevez has no bornIn)

**📥 Input: pattern exists?**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person) WHERE exists((p)-[:DIRECTED]->()) RETURN p.name
$$) AS (director agtype);
```
**📤 Output**
```
    director
----------------
 "Oliver Stone"
 "Rob Reiner"
```

---

## 19. 🔧 Scalar functions
📖 Manual: *Functions → Scalar Functions*

| Function | 📥 Example input | 📤 Output |
|---|---|---|
| `id(x)` | `id(m)` for Wall Street | `1125899906842625` (varies) |
| `start_id(e)` / `end_id(e)` | on a DIRECTED edge | graphids of director / movie |
| `type(e)` | `type(r)` | `"DIRECTED"` |
| `properties(x)` | `properties(m)` | `{"title": "Wall Street", "released": 1987}` |
| `head(list)` | `head(['one','two','three'])` | `"one"` |
| `last(list)` | `last(['one','two','three'])` | `"three"` |
| `length(path)` | `length(p)` | `2` |
| `size(list)` | `size(['Alice','Bob'])` | `2` |
| `startNode(e)` / `endNode(e)` | `startNode(r)` | the director vertex |
| `timestamp()` | `timestamp()` | ms since 1970, e.g. `1797061735200` |
| `toBoolean(x)` | `toBoolean('TRUE')` · `toBoolean('nope')` | `true` · null |
| `toFloat(x)` | `toFloat('11.5')` | `11.5` |
| `toInteger(x)` | `toInteger('42')` | `42` |
| `coalesce(a, b, ...)` | `coalesce(p.nickname, p.name)` | first non-null |

**📥 Input: a combined example**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (d:Person)-[r:DIRECTED]->(m:Movie {title:'Wall Street'})
  WITH r, m, startNode(r) AS director
  RETURN type(r), director.name, properties(m), toInteger('42') + 1
$$) AS (rel agtype, director agtype, movie_props agtype, n agtype);
```
**📤 Output**
```
    rel     |    director    |                 movie_props                  | n
------------+----------------+----------------------------------------------+----
 "DIRECTED" | "Oliver Stone" | {"genre": "Drama", "title": "Wall Street", "released": 1987} | 43
```
💡 `genre` is there because chapter 4.2 set it.

---

## 20. 📋 List functions
📖 Manual: *Functions → List Functions*

| Function | 📥 Input | 📤 Output |
|---|---|---|
| `keys(x)` | `keys(m)` (Wall Street) | `["genre", "title", "released"]` (order may vary) |
| `range(a, b)` | `range(0, 5)` | `[0, 1, 2, 3, 4, 5]` (end **included**) |
| `range(a, b, step)` | `range(2, 18, 3)` | `[2, 5, 8, 11, 14, 17]` |
| `labels(v)` | `labels(m)` | `["Movie"]` |
| `nodes(path)` | `nodes(p)` | list of vertices |
| `relationships(path)` | `relationships(p)` | list of edges |
| `toBooleanList(list)` | `toBooleanList(["true","false","x"])` | `[true, false, null]` |

**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH p = (:Person {name:'Charlie Sheen'})-[:ACTED_IN*2]-(:Person {name:'Martin Sheen'})
  RETURN size(nodes(p)), size(relationships(p)), labels(last(nodes(p))), range(2, 18, 3)
$$) AS (n_nodes agtype, n_edges agtype, last_label agtype, r agtype);
```
**📤 Output**
```
 n_nodes | n_edges | last_label |           r
---------+---------+------------+------------------------
 3       | 2       | ["Person"] | [2, 5, 8, 11, 14, 17]
```

> [!NOTE]
> Watch the two different range rules: `range(0,5)` **includes** 5, but the slice `lst[0..5]` **excludes** index 5.

---

## 21. 🔤 String functions
📖 Manual: *Functions → String Functions*

| Function | 📥 Input | 📤 Output |
|---|---|---|
| `replace` | `replace('hello', 'l', 'w')` | `"hewwo"` |
| `split` | `split('one,two', ',')` | `["one", "two"]` |
| `left` | `left('Hello', 3)` | `"Hel"` |
| `right` | `right('hello', 3)` | `"llo"` |
| `substring` | `substring('hello', 1, 3)` · `substring('hello', 2)` | `"ell"` · `"llo"` (start is **0-based**) |
| `lTrim` / `rTrim` / `trim` | `trim(' hello ')` | `"hello"` |
| `toLower` / `toUpper` | `toUpper('hello')` | `"HELLO"` |
| `reverse` | `reverse('hello')` | `"olleh"` |
| `toString` | `toString(11.5)` · `toString(true)` | `"11.5"` · `"true"` |

**📥 Input: a practical one**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person) WHERE p.bornIn IS NOT NULL
  RETURN toUpper(left(p.name, 1)) + '.' AS initial,
         split(p.name, ' ')[1] AS surname,
         p.name + ' (' + toString(p.born) + ')' AS label
  ORDER BY surname
$$) AS (initial agtype, surname agtype, label agtype);
```
**📤 Output**
```
 initial |  surname  |           label
---------+-----------+---------------------------
 "M."    | "Douglas" | "Michael Douglas (1944)"
 "R."    | "Reiner"  | "Rob Reiner (1947)"
 "C."    | "Sheen"   | "Charlie Sheen (1965)"
 "M."    | "Sheen"   | "Martin Sheen (1940)"
 "O."    | "Stone"   | "Oliver Stone (1946)"
```
💡 This is the kind of normalisation you'd use in entity resolution, e.g. comparing initials (`R. Verma` vs `Ravi Verma`). The two Sheens tie on surname, so their order may vary.

---

## 22. 🔢 Numeric functions (+ log & trig)
📖 Manual: *Functions → Numeric / Logarithmic / Trigonometric*

| Function | 📥 Input | 📤 Output |
|---|---|---|
| `rand()` | `rand()` | random float in [0, 1), e.g. `0.3586...` |
| `abs` | `abs(1940 - 1965)` | `25` |
| `ceil` | `ceil(0.1)` | `1.0` |
| `floor` | `floor(0.1)` | `0.0` |
| `round` | `round(3.141592)` | `3.0` |
| `sign` | `sign(-17)` · `sign(0)` | `-1` · `0` |

> [!NOTE]
> The manual has separate pages for **logarithmic** functions (e.g. `sqrt`, `log`, `exp`) and **trigonometric** functions (`sin`, `cos`, ...). They work the same way: `RETURN sqrt(25)` → `5.0`.

---

## 23. 📊 Aggregate functions
📖 Manual: *Functions → Aggregation Functions*

**📥 Input**
```sql
SELECT * FROM cypher('movies', $$
  MATCH (p:Person) WHERE p.born IS NOT NULL
  RETURN count(p), min(p.born), max(p.born), sum(p.born), avg(p.born),
         percentileDisc(p.born, 0.5), collect(p.name)
$$) AS (n agtype, oldest agtype, youngest agtype, total agtype, average agtype,
        median agtype, names agtype);
```
**📤 Output**
```
 n | oldest | youngest | total | average | median | names
---+--------+----------+-------+---------+--------+---------------------------------------------
 5 | 1940   | 1965     | 9742  | 1948.4  | 1946   | ["Charlie Sheen", "Martin Sheen", ...]
```
💡 The birth years are 1940, 1944, 1946, 1947 and 1965. Sum = 9742, average = 1948.4, median (`percentileDisc` at 0.5) = 1946.

| Function | Notes from the manual |
|---|---|
| `count(*)` / `count(x)` | `*` counts rows; `count(x)` skips nulls; `count(null)` = 0 |
| `min` / `max` | skip nulls; null if nothing left |
| `sum` / `avg` | skip nulls |
| `stDev` / `stDevP` | sample (N-1) / population (N) standard deviation |
| `percentileCont(x, p)` | interpolated percentile, `p` from 0.0 to 1.0 |
| `percentileDisc(x, p)` | nearest actual value at that percentile |
| `collect(x)` | gathers values into a list (skips nulls) |

---

# 🅳 PART D: AGE BEYOND CYPHER *(what makes AGE special)*

> [!IMPORTANT]
> This part is why you'd pick AGE over a standalone graph DB: **Cypher and SQL working together**.

**Setup: a normal SQL table** (fictional demo numbers)
```sql
CREATE TABLE public.actor_fees (name text, fee_usd bigint);
INSERT INTO public.actor_fees VALUES
  ('Charlie Sheen', 100000), ('Martin Sheen', 150000), ('Michael Douglas', 250000);
```

## 24. 🤝 Cypher inside SQL: CTEs, JOINs, subqueries
📖 Manual: *AGE Beyond Cypher → Using Cypher in a CTE / JOIN / SQL expressions*

### 24.1 Cypher in a CTE
**📥 Input**
```sql
WITH graph_query AS (
  SELECT * FROM cypher('movies', $$
    MATCH (p:Person) WHERE p.born IS NOT NULL RETURN p.name, p.born
  $$) AS (name agtype, born agtype)
)
SELECT * FROM graph_query
WHERE born::text::int > 1945
ORDER BY born;
```
**📤 Output**
```
      name       | born
-----------------+------
 "Oliver Stone"  | 1946
 "Rob Reiner"    | 1947
 "Charlie Sheen" | 1965
```
💡 The manual says there are **no restrictions** on Cypher inside CTEs. `born::text::int` turns the agtype number into a Postgres integer.

### 24.2 Cypher in a JOIN
**📥 Input**
```sql
SELECT trim(both '"' FROM g.title::text) AS movie,
       sum(f.fee_usd)                    AS total_cast_fees
FROM cypher('movies', $$
       MATCH (p:Person)-[:ACTED_IN]->(m:Movie) RETURN p.name, m.title
     $$) AS g(name agtype, title agtype)
JOIN public.actor_fees f
  ON f.name = trim(both '"' FROM g.name::text)
GROUP BY 1
ORDER BY 2 DESC;
```
**📤 Output**
```
         movie          | total_cast_fees
------------------------+-----------------
 Wall Street            |          500000
 The American President |          400000
 Platoon                |          100000
```
💡 Wall Street = 100k + 150k + 250k. The American President = 150k + 250k. Platoon = Charlie only (added in chapter 15). One query: **graph walk + relational join + aggregation**.

> [!CAUTION]
> The manual's restriction: Cypher with **CREATE, SET or REMOVE** can't be used in a SQL query with **JOINs** (it conflicts with the transaction handling). Wrap writing queries in a **CTE** instead.

### 24.3 Cypher in a WHERE ... IN subquery
**📥 Input**
```sql
SELECT name, fee_usd
FROM public.actor_fees
WHERE name IN (
  SELECT trim(both '"' FROM a::text)
  FROM cypher('movies', $$
    MATCH (p:Person)-[:ACTED_IN]->(:Movie {title:'The American President'}) RETURN p.name
  $$) AS (a agtype)
);
```
**📤 Output**
```
      name       | fee_usd
-----------------+---------
 Martin Sheen    |  150000
 Michael Douglas |  250000
```
💡 The manual's three subquery styles:
- **`=`**: the Cypher returns exactly 1 column and 1 row (use `ORDER BY ... LIMIT 1`).
- **`IN`**: 1 column, many rows (this example).
- **`EXISTS`**: many columns and rows, correlated with the outer table.

### 24.4 Several graphs in one SQL statement
```sql
SELECT *
FROM cypher('movies',    $$ MATCH (p:Person) RETURN count(p) $$) AS a(people agtype),
     cypher('member360', $$ MATCH (p:Person) RETURN count(p) $$) AS b(members agtype);
```
📤 One row, e.g. `6 | 16`. The manual says there's **no limit** on how many graphs one SQL statement can query.

---

## 25. 🛡️ Prepared statements (safe parameters)
📖 Manual: *AGE Beyond Cypher → Prepared Statements*

**📥 Input**
```sql
PREPARE movies_of(agtype) AS
SELECT * FROM cypher('movies', $$
  MATCH (p:Person)-[r:ACTED_IN]->(m:Movie)
  WHERE p.name = $name
  RETURN m.title, r.role
$$, $1) AS (title agtype, role agtype);

EXECUTE movies_of('{"name": "Michael Douglas"}');
```
**📤 Output**
```
          title           |            role
--------------------------+-----------------------------
 "Wall Street"            | "Gordon Gekko"
 "The American President" | "President Andrew Shepherd"
```
💡
1. `$name` is a **Cypher parameter**: a `$` followed by a name.
2. `$1` is the **Postgres parameter**, passed as the **3rd argument** of `cypher()`.
3. `EXECUTE` passes an **agtype map**. Its keys are the parameter names **without** the `$`.
4. Run `DEALLOCATE movies_of;` to reuse the name.

> [!TIP]
> This is the injection-safe way to pass user input. Your loader currently escapes strings by hand (`lit()`), and prepared statements are the professional upgrade.

---

## 26. 🧱 Cypher inside PL/pgSQL functions
📖 Manual: *AGE Beyond Cypher → PL/pgSQL Functions*

**📥 Input: create a reusable function**
```sql
CREATE OR REPLACE FUNCTION public.get_all_actor_names()
RETURNS TABLE(actor agtype)
LANGUAGE plpgsql
AS $func$
BEGIN
    LOAD 'age';
    SET search_path TO ag_catalog;
    RETURN QUERY
    SELECT * FROM ag_catalog.cypher('movies', $$
        MATCH (p:Person)-[:ACTED_IN]->() RETURN DISTINCT p.name
    $$) AS (a agtype);
END
$func$;

SELECT * FROM public.get_all_actor_names();
```
**📤 Output**
```
       actor
-------------------
 "Charlie Sheen"
 "Martin Sheen"
 "Michael Douglas"
```
💡 The outer function body uses `$func$ ... $func$` so it doesn't clash with the inner `$$ ... $$`. The manual recommends `LOAD` and `search_path` inside the function so it works consistently.

> [!NOTE]
> For **dynamic** queries, the manual builds the Cypher text with `format()` and runs `RETURN QUERY EXECUTE sql`. Be careful: text pasted into a query must be escaped. Prepared statements are safer.

---

## 27. 🔁 SQL functions called from Cypher
📖 Manual: *AGE Beyond Cypher → SQL In Cypher* and *Functions → User Defined Functions*

> [!IMPORTANT]
> You **can't write SQL inside Cypher**. You can **call a SQL function** from Cypher by **schema-qualifying** it (`schema.function`). Only **void and scalar** functions work, not set-returning ones.

**📥 Input: built-in Postgres function**
```sql
SELECT * FROM cypher('movies', $$
  RETURN pg_catalog.sqrt(25)
$$) AS (result agtype);
```
**📤 Output** → `5.0`. (The manual's sample output shows 25, which looks like a typo.)

**📥 Input: your own SQL function, used inside Cypher**
```sql
CREATE OR REPLACE FUNCTION public.get_fee(actor agtype)
RETURNS agtype
LANGUAGE sql
AS $$
  SELECT f.fee_usd::agtype
  FROM public.actor_fees f
  WHERE f.name = trim(both '"' FROM actor::text)
$$;

SELECT * FROM cypher('movies', $$
  MATCH (p:Person)-[:ACTED_IN]->(:Movie {title:'Wall Street'})
  RETURN p.name, public.get_fee(p.name)
$$) AS (actor agtype, fee agtype);
```
**📤 Output**
```
       actor       |  fee
-------------------+--------
 "Charlie Sheen"   | 100000
 "Martin Sheen"    | 150000
 "Michael Douglas" | 250000
```
💡 The **graph walk** finds the actors, and the **SQL function** looks up each fee in a relational table, all inside one Cypher query. Unqualified function names are looked up in `ag_catalog`, which is why the `public.` prefix is required.

> [!WARNING]
> If `fee_usd::agtype` errors on your AGE version, try `fee_usd::text::agtype`.

---

# 🅴 PART E: LOADING & INTERNALS

## 28. 📥 Bulk import from CSV
📖 Manual: *Introduction → Importing Graph from Files*

### 🧠 The two functions
```
load_labels_from_file('<graph>', '<vertex label>', '<file path>' [, false])
load_edges_from_file ('<graph>', '<edge label>',   '<file path>')
```
- The label **must already exist**: create it with `create_vlabel` / `create_elabel`.
- The **file path is on the database server**. With Docker, that means *inside the container*.
- 4th argument `false` → the file has **no id column** (AGE generates ids).

### 📄 CSV formats
```
countries.csv  (vertices: id first, then properties)
id,name,iso2
1,India,IN
2,Belgium,BE

cities.csv
id,name
1,Noida
2,Bengaluru
3,Brussels

has_city.csv  (edges: these four columns first, then properties)
start_id,start_vertex_type,end_id,end_vertex_type
1,Country,1,City
1,Country,2,City
2,Country,3,City
```
💡 Vertex `id`s must be **positive integers**. Edge `start_id`/`end_id` refer to the ids **in the vertex files**, and `*_vertex_type` names their labels.

### 📥 Input: the full run
```powershell
# 1) copy the files into the container (PowerShell, in the folder with the CSVs)
docker exec age mkdir -p /data
docker cp countries.csv age:/data/
docker cp cities.csv    age:/data/
docker cp has_city.csv  age:/data/
```
```sql
-- 2) in SQL
SELECT create_graph('geo');
SELECT create_vlabel('geo', 'Country');
SELECT create_vlabel('geo', 'City');
SELECT create_elabel('geo', 'has_city');

SELECT load_labels_from_file('geo', 'Country',  '/data/countries.csv');
SELECT load_labels_from_file('geo', 'City',     '/data/cities.csv');
SELECT load_edges_from_file ('geo', 'has_city', '/data/has_city.csv');

-- 3) verify
SELECT * FROM cypher('geo', $$
  MATCH (c:Country)-[:has_city]->(ci:City)
  RETURN c.name, collect(ci.name)
$$) AS (country agtype, cities agtype);
```
**📤 Output**
```
 country  |         cities
----------+--------------------------
 "India"  | ["Noida", "Bengaluru"]
 "Belgium"| ["Brussels"]
```

> [!WARNING]
> The bulk loader **doesn't check for duplicates** the way MERGE does. Use it for a big **first load of clean data**, and MERGE for incremental updates.

---

## 29. 🔬 Under the hood
📖 Manual: *Graphs* + *Data Types*

### 29.1 Label tables inherit from two parents
```mermaid
flowchart TD
    V["movies._ag_label_vertex"] --> P["movies.&quot;Person&quot;"]
    V --> M["movies.&quot;Movie&quot;"]
    E["movies._ag_label_edge"] --> A["movies.&quot;ACTED_IN&quot;"]
    E --> D["movies.&quot;DIRECTED&quot;"]
    style V fill:#FAC775,stroke:#854F0B,color:#412402
    style E fill:#F5C4B3,stroke:#993C1D,color:#4A1B0C
```
💡 `MATCH (n)` with no label reads the **parent** table, which means every child table. That's why unlabeled matches are slow on big graphs.

### 29.2 Look at the raw rows
**📥 Input**
```sql
SELECT id, properties FROM movies."Movie";
SELECT id, start_id, end_id, properties FROM movies."ACTED_IN" LIMIT 2;
```
**📤 Output**
```
        id        |                    properties
------------------+-----------------------------------------------
 1125899906842625 | {"genre": "Drama", "title": "Wall Street", "released": 1987}
 1125899906842626 | {"title": "The American President", "released": 1995}
 ...

        id        |     start_id     |      end_id      |        properties
------------------+------------------+------------------+---------------------------
 1407374883553281 | 844424930131969  | 1125899906842625 | {"role": "Bud Fox"}
 1407374883553282 | 844424930131970  | 1125899906842625 | {"role": "Carl Fox"}
```
💡 A node is **just a row**: `id` + `properties`. An edge is a row with `start_id` and `end_id` pointing at node ids. **Traversing an edge = a join on these columns.**

### 29.3 Decode a graphid
**📥 Input**
```sql
SELECT id,
       id::text::bigint >> 48                  AS label_id,
       id::text::bigint & 281474976710655      AS entry_number
FROM movies."Person" LIMIT 3;
```
**📤 Output** (typical)
```
       id        | label_id | entry_number
-----------------+----------+--------------
 844424930131969 |        3 |            1
 844424930131970 |        3 |            2
 844424930131971 |        3 |            3
```
💡 graphid = **label id** (top 16 bits) + **entry number** (lower 48 bits). Label ids 1 and 2 are the parent tables, so `Person` (the first label created) got **3**. From any id, AGE knows exactly **which table** the node lives in.

### 29.4 Cypher becomes a Postgres plan
**📥 Input**
```sql
EXPLAIN
SELECT * FROM cypher('movies', $$
  MATCH (a:Person)-[:ACTED_IN]->(m:Movie {title:'Wall Street'}) RETURN a.name
$$) AS (name agtype);
```
**📤 Output** (shape; details vary)
```
 Hash Join
   Hash Cond: (_age_default_alias_0.end_id = m.id)
   ->  Hash Join
         Hash Cond: (_age_default_alias_0.start_id = a.id)
         ->  Seq Scan on "ACTED_IN" _age_default_alias_0
         ->  Hash  ->  Seq Scan on "Person" a
   ->  Hash
         ->  Seq Scan on "Movie" m
               Filter: (properties @> '{"title": "Wall Street"}'::agtype)
```
💡 Here's the proof: a Cypher pattern turns into **joins** between the label tables on `start_id`/`end_id`, and the `{title: ...}` map becomes a **containment filter** (`@>`), which a **GIN index** on `properties` can speed up.

---

# 🅵 PART F: WRAP-UP

## 30. 🧾 Cheat sheet

```text
SETUP      LOAD 'age';  SET search_path = ag_catalog, "$user", public;
GRAPH      SELECT create_graph('g');   SELECT drop_graph('g', true);
LABELS     SELECT create_vlabel('g','L');   SELECT create_elabel('g','R');
QUERY      SELECT * FROM cypher('g', $$ <cypher> $$) AS (c1 agtype, ...);

READ       MATCH (a:L {k:v})-[r:R*1..3]->(b) WHERE ... RETURN DISTINCT ...
           OPTIONAL MATCH ...   WITH ... WHERE ...   ORDER BY x DESC SKIP n LIMIT m
WRITE      CREATE (...)   MERGE (...)   SET x.k = v / x += {...}   REMOVE x.k
           DELETE r   DETACH DELETE n
LISTS      UNWIND list AS x    collect(x)    size()  head()  last()  range()
STRINGS    STARTS WITH  ENDS WITH  CONTAINS  =~ regex   toUpper  split  substring
PATHS      p = (...)   length(p)  nodes(p)  relationships(p)
AGG        count  sum  avg  min  max  collect  stDev  percentileCont/Disc
SQL MIX    CTE / JOIN / IN-subquery around cypher()   ·   schema.func() inside Cypher
SAFE PARAM PREPARE q(agtype) AS SELECT * FROM cypher('g', $$ ... $p ... $$, $1) AS (...);
           EXECUTE q('{"p": "value"}');
BULK       load_labels_from_file / load_edges_from_file  (server-side file paths)
```

## 31. 🔗 How this maps to your member360 project

| Manual chapter | Where you already used it |
|---|---|
| Graphs (3) | `create_graph('member360')`, `member360_big`, `member360_v2` |
| cypher() format (4) | Every query, including the `$cy$` dollar-quoting in Python |
| agtype (5) | `trim(both '"' ...)` to strip string quotes when joining |
| MATCH (8) | Shared-identifier pattern `(a)-[]->(x)<-[]-(b)` |
| WITH (10) | `WITH DISTINCT a.member_id AS aid ...`, then re-MATCH |
| MERGE (15) | The loader: **one MERGE per piece** (15.4), never one big pattern |
| UNWIND (16) | Batch loading 200 rows per query |
| Aggregation (17) | `min(q.member_id)` to pick the entity id |
| Beyond Cypher (24) | Joining entities with `fee_payments` |
| Prepared statements (25) | 🔜 Next upgrade for the loader |
| Bulk import (28) | 🔜 For loading millions of records |
| Under the hood (29) | 🔜 Indexing & EXPLAIN for `member360_big` |

> [!TIP]
> **Next:** run the v2 rule engine (`pipeline_v2.py`), then we'll apply chapter 29 (EXPLAIN + indexes) to `member360_big` and measure the speed-up.
