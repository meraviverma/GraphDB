# GraphDB

# Member360: Knowledge Graph with Apache AGE (learning notes)

A hands-on project that resolves duplicate people in messy enrolment data, using **Apache AGE** (a graph extension for PostgreSQL), **Cypher**, **Python**, and **VS Code**.

**Result so far:** 16 messy records → 10 real people. Loading and resolving run with one click, and the pipeline is safe to re-run.

---

## 1. Core concepts

### What a graph database is
Data is stored as **things** and the **connections** between them, not only as rows in tables.

```
(Ravi Kumar Verma) ──ENROLLED_IN──▶ (DS101)
      NODE            RELATIONSHIP      NODE
```

| Term | Meaning | Example |
|---|---|---|
| **Node** | A thing | Person, Phone, Program |
| **Relationship (edge)** | A named, directed connection | `HAS_PHONE`, `ENROLLED_IN` |
| **Label / type** | What kind of node or edge it is | `:Person`, `:HAS_PHONE` |
| **Property** | A detail stored on a node or edge | `name: 'Ravi'`, `date: '2026-01-10'` |

### Cypher syntax is ASCII art

| Syntax | Means |
|---|---|
| `( )` | node |
| `(p:Person)` | a node of type Person, called `p` |
| `{ }` | properties: `{name: 'Ravi'}` |
| `-[:HAS_PHONE]->` | a relationship (arrow) with a type |
| `-[]->` | any relationship |
| `-[:SAME_AS*0..5]-` | follow SAME_AS 0 to 5 hops, either direction (variable-length path) |

### What Apache AGE is
- A **PostgreSQL extension** that adds graph features. It isn't a separate database.
- Queries use **openCypher**, wrapped inside SQL:
  ```sql
  SELECT * FROM cypher('graph_name', $$ <cypher here> $$) AS (col agtype, ...);
  ```
  - `$$ ... $$` is just quotes around the Cypher text.
  - `AS (...)` declares the returned columns, one per `RETURN` item. You need at least one column even when nothing is returned.
  - `agtype` is AGE's JSON-like data type. Strings come back **with quotes** (`"M001"`).

### How AGE stores a graph
| Graph concept | Stored as |
|---|---|
| Graph (`member360`) | A Postgres **schema** |
| Label (`Person`, `HAS_PHONE`) | A **table** in that schema |
| Node | A row: `id` + `properties` |
| Edge | A row: `id`, `start_id`, `end_id`, `properties` |

That's why graph data can be indexed, backed up, secured and **joined with normal SQL tables**.

### Why AGE is special
> Graph data and relational data live in the **same Postgres database**. Use Cypher where relationships matter (finding duplicates) and SQL where tables matter (reporting), and join them in one query.

---

## 2. Ontology design (the blueprint)

```
                 ┌──HAS_PHONE──▶ (Phone {number})
                 ├──HAS_EMAIL──▶ (Email {address})
(Person) ────────┼──LIVES_AT───▶ (Address {line, city, pin})
 {member_id,     ├──ENROLLED_IN──▶ (Program {code, name})
  name, dob,     ├──SAME_AS {rule}──▶ (Person)
  source}        └──RESOLVES_TO──▶ (Entity {entity_id})   ← the real human
```

**Design rule:**
> If a value can be **shared** by different records, and sharing it is a clue, make it a **node**. Otherwise keep it as a **property**.

| Stays a property on Person | Becomes its own node |
|---|---|
| `member_id`, `name`, `dob`, `source` | Phone, Email, Address, Program |
| Belongs to one record, or compared fuzzily | Shared exactly between records |

Other decisions:
- **Person = one source record**, not one human. The raw data is kept as it arrived.
- **The enrolment date goes on the `ENROLLED_IN` arrow**, because it describes the act of enrolling.
- A **shared Program is NOT a duplicate clue**, since many people take the same course, so it's excluded from matching.
- **`Entity`** = golden record, one per real human.

---

## 3. Environment setup

### Docker (Windows)
Install Docker Desktop (WSL 2 engine), then run as **one line**:
```
docker run --name age -p 5455:5432 -e POSTGRES_USER=age -e POSTGRES_PASSWORD=age -e POSTGRES_DB=agedb -v age_data:/var/lib/postgresql -d apache/age
```

| Part | Meaning |
|---|---|
| `--name age` | container name |
| `-p 5455:5432` | PC port 5455 → container port 5432 (avoids the clash with the local Windows Postgres on 5432) |
| `-e ...` | user, password, database created on first start |
| `-v age_data:...` | volume, so data survives container restarts |
| `-d` | run in the background |
| `apache/age` | Postgres image with AGE preinstalled |

Daily use: `docker start age` / `docker stop age` (or the Docker sidebar in VS Code).

**Connection details:** host `localhost`, port `5455`, user `age`, password `age`, database `agedb`.

### Session setup for AGE
```sql
LOAD 'age';
SET search_path = ag_catalog, "$user", public;
```
One-time permanent fix (then reconnect):
```sql
ALTER DATABASE agedb SET search_path = ag_catalog, "$user", public;
```

### Tools used
- **psql** inside the container: `docker exec -it age psql -U age -d agedb`
- **pgAdmin**: register a server with port **5455**
- **VS Code**: Python extension, Docker extension, **SQLTools** + **SQLTools PostgreSQL/Cockroach Driver**

### VS Code project structure
```
ProjectGraph/
├── data/members.csv        ← input data
├── sql/queries.sql         ← Cypher/SQL experiments (use -- @block separators)
├── src/
│   ├── db.py               ← connection + AGE session setup
│   ├── load_members.py     ← CSV → graph loader
│   ├── resolve.py          ← entity resolution queries
│   └── pipeline.py         ← load + resolve in one run
├── .env                    ← DB settings (not committed)
├── .gitignore              ← .venv/, .env, __pycache__/
└── requirements.txt        ← psycopg[binary], python-dotenv
```
Virtual env: `python -m venv .venv` → `.\.venv\Scripts\Activate.ps1` → `pip install -r requirements.txt`

---

## 4. Steps completed

### Step 1: First graph by hand
```sql
SELECT create_graph('enrolment');

SELECT * FROM cypher('enrolment', $$
  CREATE (:Person {member_id:'M001', name:'Ravi Kumar Verma'})
         -[:ENROLLED_IN]->(:Program {code:'DS101'})
$$) AS (v agtype);

SELECT * FROM cypher('enrolment', $$
  MATCH (p:Person)-[:ENROLLED_IN]->(c:Program)
  RETURN p.name, c.code
$$) AS (name agtype, code agtype);
```
**Learned:** CREATE draws nodes and edges, MATCH finds patterns, RETURN picks the output. Inspected `\dt enrolment.*` to see graph = schema, label = table.

### Step 2: Finding a duplicate by hand
- `MATCH` the existing node, then `CREATE` the new part connected to it.
- Two people connected to the **same** Phone node:
  ```
  (Ravi Kumar Verma) ─HAS_PHONE─▶ (9810000001) ◀─HAS_PHONE─ (R. K. Verma)
  ```
- Query for "who shares a phone":
  ```sql
  MATCH (a:Person)-[:HAS_PHONE]->(ph:Phone)<-[:HAS_PHONE]-(b:Person)
  WHERE a.member_id < b.member_id      -- avoid showing each pair twice
  RETURN a.name, b.name, ph.number
  ```

### Step 3: Ontology design and practice
Added Email and Address nodes. **Mistake learned from:** a bare `CREATE (:Person {member_id:'M001', ...})` makes a **second** M001. To attach to an existing node, always **MATCH it first**.

| Want to... | Use |
|---|---|
| Add new things to an existing node | `MATCH` existing → `CREATE` new |
| Connect two existing nodes | `MATCH` both → `CREATE` only the arrow |
| Create only if missing | `MERGE` |

Verification habit: run a **check query after every write**, e.g. `MATCH (n) RETURN label(n), count(*)`.

### Step 4: Bulk load with UNWIND + MERGE
```sql
SELECT create_graph('member360');

SELECT * FROM cypher('member360', $$
  UNWIND [ {id:'M001', name:'...', dob:'...', phone:'...', ...}, ... ] AS r
  MERGE (p:Person {member_id: r.id, name: r.name, dob: r.dob, source: r.source})
  MERGE (ph:Phone {number: r.phone})
  MERGE (p)-[:HAS_PHONE]->(ph)
  MERGE (em:Email {address: r.email})
  MERGE (p)-[:HAS_EMAIL]->(em)
  MERGE (ad:Address {line: r.line, city: r.city, pin: r.pin})
  MERGE (p)-[:LIVES_AT]->(ad)
  MERGE (pg:Program {code: r.program})
  MERGE (p)-[:ENROLLED_IN]->(pg)
$$) AS (v agtype);
```
- **UNWIND** = a for-loop over a list.
- **MERGE** = "find it, or create it if missing". Shared phones and emails get **reused**, so matching records meet at the same node.
- **Idempotent:** running it twice changes nothing.
- Pattern per block: make sure the node exists → make sure the arrow exists.
- Better practice for real pipelines: `MERGE (p:Person {member_id: r.id}) SET p.name = r.name, ...` (merge on the key only).

Dataset: 12 records with 3 hidden duplicates and 2 traps (a household address, a family phone).

### Step 5: Entity resolution (find duplicates)
**5a: Blocking.** Candidate pairs that share any identifier:
```sql
MATCH (a:Person)-[]->(x)<-[]-(b:Person)
WHERE a.member_id < b.member_id
  AND label(x) IN ['Phone', 'Email', 'Address']   -- ignore shared Programs
```
**5b: Scoring.** Group per pair, compare dob:
```sql
WITH a, b, collect(label(x)) AS shared
RETURN a.name, b.name, shared, a.dob = b.dob AS same_dob
```
Result: real duplicates had `same_dob = true`. The household (Guptas) and the family phone (Sneha/Kavya) had `false`.
Comparisons are always **pair by pair**, within one row.

**5c (optional): Fuzzy names.** `CREATE EXTENSION fuzzystrmatch SCHEMA public;` then `levenshtein(a.name, b.name)` or `soundex(...)` inside Cypher.

**5d: Matching + linking.** Rule: shares an identifier **AND** same dob → `SAME_AS`:
```sql
SELECT * FROM cypher('member360', $$
  MATCH (a:Person)-[]->(x)<-[]-(b:Person)
  WHERE a.member_id < b.member_id
    AND label(x) IN ['Phone', 'Email', 'Address']
    AND a.dob = b.dob
  WITH DISTINCT a.member_id AS aid, b.member_id AS bid
  MATCH (p1:Person {member_id: aid}), (p2:Person {member_id: bid})
  MERGE (p1)-[:SAME_AS {rule:'shared_identifier_and_dob'}]->(p2)
  RETURN p1.name, p2.name
$$) AS (person1 agtype, person2 agtype);
```
**Lessons:**
- Never match on one type of evidence: Sneha/Kavya shared 2 identifiers but are different people.
- **Blocking** cuts work: 7 candidate pairs instead of 66 all-pairs comparisons.

### Step 6: Golden records (clustering)
**6a: See the clusters.** Variable-length path, where `*0` includes the person themselves:
```sql
MATCH (p:Person)-[:SAME_AS*0..5]-(q:Person)
RETURN p.name, collect(q.member_id)
```
**Transitive matching:** R. K. Verma = Ravi Varma **via** Ravi Kumar Verma (2 hops), even with no direct link.

**6b: Create Entity nodes.** Smallest member_id in the cluster = entity id:
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person)-[:SAME_AS*0..5]-(q:Person)
  WITH p.member_id AS pid, min(q.member_id) AS root
  MATCH (person:Person {member_id: pid})
  MERGE (e:Entity {entity_id: root})
  MERGE (person)-[:RESOLVES_TO]->(e)
  RETURN root, pid
$$) AS (entity agtype, member_id agtype);
```
**6c: Check.**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person)-[:RESOLVES_TO]->(e:Entity)
  RETURN e.entity_id, count(p), collect(p.name)
$$) AS (entity agtype, records agtype, names agtype);
```
Result: 12 records → **9 real people**.

**Full ER pipeline vocabulary:**
```
Blocking → Scoring → Matching → Linking (SAME_AS) → Clustering → Golden record (Entity)
```

### Step 7: Graph + SQL in one query (the AGE advantage)
Normal SQL table (always schema-qualify, because `ag_catalog` is first on the search path):
```sql
CREATE TABLE public.fee_payments (member_id text, amount numeric(10,2), paid_on date);
-- INSERT 12 payments keyed by member_id
```
Join graph output with the SQL table:
```sql
WITH g AS (
  SELECT * FROM cypher('member360', $$
    MATCH (p:Person)-[:RESOLVES_TO]->(e:Entity)
    RETURN e.entity_id, p.member_id
  $$) AS (entity_id agtype, member_id agtype)
)
SELECT trim(both '"' FROM g.entity_id::text) AS real_person,
       count(*) AS payments, sum(f.amount) AS total_paid
FROM g
JOIN public.fee_payments f
  ON f.member_id = trim(both '"' FROM g.member_id::text)
GROUP BY 1 ORDER BY total_paid DESC;
```
- `trim(both '"' ...)` strips agtype quotes so values match plain SQL text.
- A plain `GROUP BY member_id` gives one row **per record** (12). The graph supplies the **grouping key** (record → real person), giving one row **per human** (9).
- Finding: Ravi paid 3 times under 3 records, including a possible double payment on the same day.
- **"The graph does the resolving, SQL does the reporting."**

### Step 8: Python loader (CSV → graph)
- `src/db.py`: reads `.env`, connects with `psycopg`, runs `LOAD 'age'` + `SET search_path`.
- `src/load_members.py`: reads `data/members.csv` with `csv.DictReader`, builds a Cypher list literal, runs the same UNWIND + MERGE as step 4, and prints label counts.
- `lit()` escapes `\` and `'`, so names like `D'Souza` don't break the query (and can't inject Cypher).
- `$cy$ ... $cy$` = named dollar quoting. `{{ }}` = literal braces inside Python f-strings.
- Ran it twice → identical counts = **idempotency proven**.
- Re-ran 5d → 6b → 6c: the new "Ravi K. Verma" joined entity M001, and the Ananyas became new entity M014. This is **incremental resolution**.

### Step 9: One-click pipeline
- `src/resolve.py`: the 5d, 6b and 6c queries wrapped in Python (`__GRAPH__` placeholder replaced at runtime).
- `src/pipeline.py`: `load("data/members.csv")` then `resolve()`.
- Added `M016 Vikram R.` → after one run, **M010 has 2 records**, and the entity count stays **10**.

**Final state:** 16 records → **10 real people**
| Entity | Records |
|---|---|
| M001 | Ravi Kumar Verma, R. K. Verma, Ravi Varma, Ravi K. Verma |
| M002 | Priya Sharma, Priya Sharmaa |
| M010 | Vikram Rao, Vikram R. |
| M014 | Ananya Das, Ananya Dass |
| others | 1 record each (no false merges) |

---

## 4b. Cypher clause reference (everything we used)

Each clause below has three parts:
1. **Short pattern**: just the Cypher idea.
2. **Full query**: complete and runnable in SQLTools, pgAdmin or psql.
3. **What the full query does**: step by step, plus the expected result.

**Practice data:** the examples that change data use **test records** (`T001`, `T002`, `T003`, program `TEST1`) so your real `member360` data stays clean. The last section (**DELETE**) removes all of them. Run the sections in order.

**Before you start** (skip if you did the one-time `ALTER DATABASE` fix):
```sql
LOAD 'age';
SET search_path = ag_catalog, "$user", public;
```

### Quick map: Cypher vs SQL

| Cypher | Does | Closest SQL |
|---|---|---|
| `CREATE` | Always makes new nodes/edges | `INSERT` |
| `MATCH` | Finds a pattern | `SELECT ... FROM ... JOIN` |
| `WHERE` | Filters matches | `WHERE` |
| `RETURN` | Chooses the output | `SELECT col1, col2` |
| `MERGE` | Find, or create if missing | `INSERT ... ON CONFLICT DO NOTHING` |
| `SET` | Changes properties | `UPDATE ... SET` |
| `UNWIND` | Turns a list into rows | `unnest()` / a for-loop |
| `WITH` | Passes results on; groups | CTE / subquery / `GROUP BY` |
| `DELETE` / `DETACH DELETE` | Removes nodes/edges | `DELETE` |
| `ORDER BY`, `LIMIT` | Sort, cap the rows | same as SQL |

### How every full query is built

```sql
SELECT * FROM cypher('member360', $$     -- 1. run Cypher on graph "member360"
  MATCH ...                               -- 2. the Cypher itself
  RETURN x, y                             -- 3. what comes back
$$) AS (x agtype, y agtype);              -- 4. name + type of each returned column
```
The number of items in `RETURN` must equal the number of columns in `AS (...)`. With no RETURN, still write one column: `AS (v agtype)`.

---

### 1. CREATE: always make something new

**Short pattern**
```cypher
CREATE (:Person {member_id:'T001'})-[:ENROLLED_IN]->(:Program {code:'TEST1'})
```

**Full query**
```sql
SELECT * FROM cypher('member360', $$
  CREATE (p:Person {member_id:'T001', name:'Test User', dob:'2000-01-01', source:'test'})
         -[:ENROLLED_IN]->(c:Program {code:'TEST1', name:'Test Program'})
  RETURN p.name, c.code
$$) AS (person agtype, program agtype);
```

**What the full query does**
1. Creates a new **Person** node with 4 properties and names it `p`.
2. Creates a new **Program** node TEST1 and names it `c`.
3. Creates an **ENROLLED_IN** arrow from `p` to `c`.
4. `RETURN p.name, c.code` sends back what it just made, as 2 columns.

**Expected result**
```
   person    | program
-------------+---------
 "Test User" | "TEST1"
(1 row)
```

**Run it only once.** CREATE never checks for existing data, so a second run makes a **second** T001 and a second TEST1. That's the trap from step 3.

---

### 2. MATCH: find a pattern

**Short pattern**
```cypher
MATCH (p:Person)-[:ENROLLED_IN]->(c:Program {code:'DS101'})
```

**Full query**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person)-[:ENROLLED_IN]->(c:Program {code:'DS101'})
  RETURN p.member_id, p.name
  ORDER BY p.member_id
$$) AS (member_id agtype, name agtype);
```

**What the full query does**
1. Looks at every Person in the graph.
2. Keeps only those with an **ENROLLED_IN** arrow pointing to the Program whose code is **DS101**.
3. Returns each one's member_id and name, sorted by member_id.

**Expected result:** 7 rows (everyone enrolled in DS101)
```
 member_id |       name
-----------+-------------------
 "M001"    | "Ravi Kumar Verma"
 "M002"    | "Priya Sharma"
 "M004"    | "Neha Gupta"
 "M007"    | "R. K. Verma"
 "M009"    | "Kavya Nair"
 "M010"    | "Vikram Rao"
 "M015"    | "Ananya Dass"
```

**Patterns you can use inside MATCH**

| Pattern | Finds |
|---|---|
| `(p:Person {member_id:'M001'})` | one specific person |
| `(p:Person)-[r]->(x)` | everything a person points to, any arrow type |
| `(a)-[:HAS_PHONE]->(ph)<-[:HAS_PHONE]-(b)` | two people sharing a phone |
| `(a)-[]->(x)<-[]-(b)` | two people sharing anything |
| `(p)-[:SAME_AS*0..5]-(q)` | everyone 0–5 SAME_AS hops away |
| `(a:Person), (b:Person)` | two separate nodes (comma = independent patterns) |

If MATCH finds nothing, the query returns **0 rows**. It doesn't error.

#### MATCH + CREATE: attach something new to an existing node

**Full query**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person {member_id:'T001'})
  CREATE (p)-[:HAS_PHONE]->(ph:Phone {number:'0000000001'})
  RETURN p.name, ph.number
$$) AS (person agtype, phone agtype);
```

**What the full query does**
1. **MATCH** finds the existing test person T001. Nothing new is created yet.
2. **CREATE** makes a new Phone node and an arrow from T001 to it.
3. Returns the person's name and the new phone number.

**Expected result**
```
   person    |    phone
-------------+--------------
 "Test User" | "0000000001"
```
If you ran section 1 twice, you'll see **2 rows**, because MATCH found two T001s and CREATE ran for each.

---

### 3. WHERE: filter the matches

**Short pattern**
```cypher
WHERE a.member_id < b.member_id AND a.dob = b.dob
```

**Full query**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (a:Person)-[]->(x)<-[]-(b:Person)
  WHERE a.member_id < b.member_id
    AND label(x) IN ['Phone', 'Email', 'Address']
    AND a.dob = b.dob
  RETURN DISTINCT a.name, b.name
$$) AS (person1 agtype, person2 agtype);
```

**What the full query does**
1. **MATCH** finds every pair of people `a` and `b` who both point to the same node `x`.
2. **WHERE** keeps only pairs that pass all 3 checks:
   - `a.member_id < b.member_id`: show each pair once (A–B, not also B–A).
   - `label(x) IN [...]`: the shared thing must be a phone, email or address, not a program.
   - `a.dob = b.dob`: same birthday.
3. **RETURN DISTINCT** removes repeats. Ravi & R. K. Verma share both a phone and an address, so without DISTINCT they'd appear twice.

**Expected result:** 7 rows, the likely duplicates
```
      person1       |    person2
--------------------+---------------
 "Ravi Kumar Verma" | "R. K. Verma"
 "Ravi Kumar Verma" | "Ravi Varma"
 "Ravi Kumar Verma" | "Ravi K. Verma"
 "R. K. Verma"      | "Ravi K. Verma"
 "Priya Sharma"     | "Priya Sharmaa"
 "Vikram Rao"       | "Vikram R."
 "Ananya Das"       | "Ananya Dass"
```

Operators: `=`, `<>`, `<`, `>`, `AND`, `OR`, `NOT`, `IN [list]`, `IS NULL`, `IS NOT NULL`.
Shortcut: `MATCH (p:Person {member_id:'M001'})` = `MATCH (p:Person) WHERE p.member_id = 'M001'`.

---

### 4. RETURN (with ORDER BY and LIMIT): choose the output

**Short pattern**
```cypher
RETURN p.name, a.city ORDER BY a.city LIMIT 5
```

**Full query**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person)-[:LIVES_AT]->(a:Address)
  WHERE p.source <> 'test'
  RETURN p.name, a.city
  ORDER BY a.city, p.name
  LIMIT 5
$$) AS (name agtype, city agtype);
```

**What the full query does**
1. Finds every person and the address they live at.
2. Skips test records.
3. Returns only 2 columns: name and city.
4. Sorts by city, then by name within each city.
5. Keeps only the first 5 rows.

**Expected result:** the first 5 alphabetically by city
```
      name       |    city
-----------------+-------------
 "Kavya Nair"    | "Bengaluru"
 "Sneha Iyer"    | "Bengaluru"
 "Priya Sharma"  | "Gurugram"
 "Priya Sharmaa" | "Gurugram"
 "Vikram R."     | "Hyderabad"
```
You can also return whole nodes (`RETURN p`) or function results (`RETURN count(p)`).

---

### 5. MERGE: find or create (idempotent)

**Short pattern**
```cypher
MERGE (em:Email {address:'test.user@example.com'})
MERGE (p)-[:HAS_EMAIL]->(em)
```

**Full query**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person {member_id:'T001'})
  MERGE (em:Email {address:'test.user@example.com'})
  MERGE (p)-[:HAS_EMAIL]->(em)
  RETURN p.name, em.address
$$) AS (person agtype, email agtype);
```

**What the full query does**
1. **MATCH** finds test person T001.
2. **MERGE (em:Email ...)** looks for that email node. **1st run:** not found → creates it. **2nd run:** found → reuses it.
3. **MERGE (p)-[:HAS_EMAIL]->(em)** does the same for the arrow: creates it the first time, finds it afterwards.
4. Returns the person and email.

**Expected result** (the same on every run)
```
   person    |          email
-------------+-------------------------
 "Test User" | "test.user@example.com"
```

**Prove it's idempotent:** run the query above **3 times**, then:
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person {member_id:'T001'})-[:HAS_EMAIL]->(e:Email)
  RETURN count(e)
$$) AS (emails agtype);
```
Result: **1**. With CREATE instead of MERGE it would be 3.

**Gotcha:** MERGE matches on **all** listed properties. `MERGE (p:Person {member_id:'M001', name:'Ravi'})` won't find an M001 spelled differently, so it creates a duplicate. In real pipelines, merge on the key and SET the rest:
```cypher
MERGE (p:Person {member_id: r.id})
SET p.name = r.name, p.dob = r.dob
```

---

### 6. SET: change properties

**Short pattern**
```cypher
SET p.verified = false, p.note = 'practice record'
```

**Full query**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person {member_id:'T001'})
  SET p.verified = false, p.note = 'practice record'
  RETURN p.member_id, p.verified, p.note
$$) AS (member_id agtype, verified agtype, note agtype);
```

**What the full query does**
1. Finds test person T001.
2. Adds two new properties, `verified` and `note`. If they already existed, they'd be overwritten.
3. Returns the person's ID and the two new values.

**Expected result**
```
 member_id | verified |       note
-----------+----------+-------------------
 "T001"    | false    | "practice record"
```
Related: `SET p += {a: 1, b: 2}` merges a whole map. `REMOVE p.note` deletes one property.

---

### 7. UNWIND: turn a list into rows (a loop)

**Short pattern**
```cypher
UNWIND ['DS101', 'ML201', 'GA301'] AS code
RETURN code
```

**Full query (simple)**
```sql
SELECT * FROM cypher('member360', $$
  UNWIND ['DS101', 'ML201', 'GA301'] AS code
  RETURN code
$$) AS (code agtype);
```
**What it does:** takes a 3-item list and turns it into 3 rows. No data is read or changed.
```
  code
---------
 "DS101"
 "ML201"
 "GA301"
```

**Full query (bulk load, like the Python loader)**
```sql
SELECT * FROM cypher('member360', $$
  UNWIND [
    {id:'T002', name:'Test Two',   dob:'2001-02-02', phone:'0000000009'},
    {id:'T003', name:'Test Three', dob:'2001-02-02', phone:'0000000009'}
  ] AS r
  MERGE (p:Person {member_id: r.id, name: r.name, dob: r.dob, source: 'test'})
  MERGE (ph:Phone {number: r.phone})
  MERGE (p)-[:HAS_PHONE]->(ph)
  RETURN r.id, ph.number
$$) AS (member_id agtype, phone agtype);
```

**What the full query does**
1. **UNWIND** loops over the 2 maps, calling each one `r`.
2. **Row 1 (T002):** creates person T002, creates phone 0000000009, creates the arrow.
3. **Row 2 (T003):** creates person T003, **reuses** the existing phone 0000000009, creates the arrow.
4. Returns one row per input item.

**Expected result**
```
 member_id |    phone
-----------+--------------
 "T002"    | "0000000009"
 "T003"    | "0000000009"
```

**Check that the phone is shared (one node, two people):**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person)-[:HAS_PHONE]->(ph:Phone {number:'0000000009'})
  RETURN ph.number, collect(p.name)
$$) AS (phone agtype, people agtype);
```
Result: `"0000000009" | ["Test Two", "Test Three"]`

---

### 8. WITH: pass results along, group, and filter after grouping

**Short pattern**
```cypher
WITH a, count(p) AS people
WHERE people >= 3
```

**Full query 1: grouping + filtering** (like SQL `GROUP BY ... HAVING`)
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person)-[:LIVES_AT]->(a:Address)
  WITH a, count(p) AS people, collect(p.name) AS names
  WHERE people >= 3
  RETURN a.line, a.city, people, names
$$) AS (line agtype, city agtype, people agtype, names agtype);
```

**What the full query does**
1. **MATCH** produces one row per person–address pair (16 rows).
2. **WITH a, count(p), collect(p.name)** groups those rows **by address**: for each address, it counts the people and lists their names.
3. **WHERE people >= 3** keeps only addresses with 3 or more people. A WHERE after WITH works like SQL `HAVING`.
4. Returns the address, city, count and names.

**Expected result**
```
       line        |  city   | people |                       names
-------------------+---------+--------+-----------------------------------------------------
 "C-45, Sector 18" | "Noida" | 3      | ["Amit Singh", "Neha Gupta", "Rahul Gupta"]
 "B-12, Sector 62" | "Noida" | 3      | ["Ravi Kumar Verma", "R. K. Verma", "Ravi K. Verma"]
```
Notice that an address alone can't tell a **household** (the Guptas, 3 different people) from **duplicates** (the Ravis, 1 person). That's why the matching rule also checks dob.

**Full query 2: chaining steps** (from 5d)
```sql
SELECT * FROM cypher('member360', $$
  MATCH (a:Person)-[]->(x)<-[]-(b:Person)
  WHERE a.member_id < b.member_id
    AND label(x) IN ['Phone', 'Email', 'Address']
    AND a.dob = b.dob
  WITH DISTINCT a.member_id AS aid, b.member_id AS bid
  MATCH (p1:Person {member_id: aid}), (p2:Person {member_id: bid})
  MERGE (p1)-[:SAME_AS {rule:'shared_identifier_and_dob'}]->(p2)
  RETURN p1.member_id, p2.member_id
$$) AS (id1 agtype, id2 agtype);
```

**What the full query does**
1. **Part 1 (MATCH + WHERE):** finds pairs that share an identifier and a birthday, as in section 3.
2. **WITH DISTINCT aid, bid:** passes **only the unique ID pairs** to the next part. Everything else (`a`, `b`, `x`) is dropped.
3. **Part 2 (MATCH):** looks the two people up again by ID.
4. **MERGE:** creates the SAME_AS arrow if it isn't there yet.
5. Returns the linked ID pairs.

**Expected result:** 8 rows, the 7 real pairs plus the test pair T002–T003 (same phone, same dob)
```
  id1   |  id2
--------+--------
 "M001" | "M007"
 "M001" | "M011"
 ...
 "T002" | "T003"
```
**Rule:** after a WITH, only the names listed in it exist. Using `a` after `WITH DISTINCT aid, bid` would error.

---

### 9. Variable-length paths: `*min..max`

**Short pattern**
```cypher
MATCH (p)-[:SAME_AS*0..5]-(q)
```

**Full query**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person {member_id:'M011'})-[:SAME_AS*0..5]-(q:Person)
  RETURN p.name, collect(DISTINCT q.member_id)
$$) AS (start_person agtype, reachable agtype);
```

**What the full query does**
1. Starts from **Ravi Varma (M011)**.
2. Follows SAME_AS arrows **0 to 5 hops**, in **either direction** (no arrowhead).
   - 0 hops → M011 itself
   - 1 hop → M001 (direct SAME_AS)
   - 2 hops → M007 and M013 (through M001)
3. `collect(DISTINCT ...)` gathers everyone reached into one list, without repeats.

**Expected result**
```
 start_person |           reachable
--------------+-------------------------------
 "Ravi Varma" | ["M011", "M001", "M007", "M013"]
```
Ravi Varma has **no direct link** to R. K. Verma (M007), but the path finds him through M001. That's **transitive matching**.
Other forms: `*2` (exactly 2 hops), `*1..` (1 or more), `*` (any number, risky on big graphs).

---

### 10. Functions: label, type, properties, count, collect, min

**Full query** (everything connected to Ravi)
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person {member_id:'M001'})-[r]->(x)
  RETURN type(r), label(x), properties(x)
$$) AS (relationship agtype, node_type agtype, details agtype);
```

**What the full query does**
1. Finds every arrow `r` going **out** of M001, of any type, and the node `x` at its end.
2. `type(r)` gives the arrow's name. `label(x)` gives the node's type. `properties(x)` gives all its details as a map.

**Expected result:** 8 rows
```
 relationship  | node_type |                details
---------------+-----------+----------------------------------------------
 "HAS_PHONE"   | "Phone"   | {"number": "9810000001"}
 "HAS_EMAIL"   | "Email"   | {"address": "ravi.verma@example.com"}
 "LIVES_AT"    | "Address" | {"pin": "201309", "city": "Noida", "line": "B-12, Sector 62"}
 "ENROLLED_IN" | "Program" | {"code": "DS101", "name": "Foundations of Data Science"}
 "SAME_AS"     | "Person"  | {"member_id": "M007", ...}
 "SAME_AS"     | "Person"  | {"member_id": "M011", ...}
 "SAME_AS"     | "Person"  | {"member_id": "M013", ...}
 "RESOLVES_TO" | "Entity"  | {"entity_id": "M001"}
```

**Full query** (fuzzy name check on matched pairs; needs `CREATE EXTENSION IF NOT EXISTS fuzzystrmatch SCHEMA public;` once)
```sql
SELECT * FROM cypher('member360', $$
  MATCH (a:Person)-[:SAME_AS]->(b:Person)
  WHERE a.source <> 'test'
  RETURN a.name, b.name, levenshtein(a.name, b.name), soundex(a.name) = soundex(b.name)
$$) AS (name1 agtype, name2 agtype, letters_different agtype, sounds_alike agtype);
```
**What it does:** for each SAME_AS pair, counts how many letters differ between the names (`levenshtein`) and whether they sound alike (`soundex`). For example, "Priya Sharma" vs "Priya Sharmaa" → **1** letter different, sounds alike = **true**.

| Function | Returns | Example → result |
|---|---|---|
| `label(n)` | a node's type | `"Phone"` |
| `type(r)` | an arrow's type | `"HAS_EMAIL"` |
| `properties(n)` | all properties as a map | `{"number": "9810000001"}` |
| `count(x)` | how many | `4` |
| `collect(x)` | gather into a list | `["Ravi Kumar Verma", ...]` |
| `min(x)` / `max(x)` | smallest / largest | `"M001"` |
| `levenshtein(a, b)` | letters to change | `1` |
| `soundex(s)` | sound code | names that sound alike match |

---

### 11. DELETE and DETACH DELETE: remove things (cleanup of all test data)

**Short pattern**
```cypher
DELETE r                 -- remove an arrow
DETACH DELETE n          -- remove a node and all its arrows
```

**Full query 1: delete one arrow only**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (p:Person {member_id:'T001'})-[r:HAS_EMAIL]->(e:Email)
  DELETE r
  RETURN p.name, e.address
$$) AS (person agtype, email_unlinked agtype);
```
**What it does:** finds the HAS_EMAIL arrow from T001 and deletes **just the arrow**. The person and the email node both still exist, they're just no longer connected.
```
   person    |     email_unlinked
-------------+-------------------------
 "Test User" | "test.user@example.com"
```

**Full query 2: preview before deleting (always do this first)**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (n)
  WHERE n.member_id IN ['T001', 'T002', 'T003']
     OR n.entity_id IN ['T001', 'T002', 'T003']
     OR n.code = 'TEST1'
     OR n.number IN ['0000000001', '0000000009']
     OR n.address = 'test.user@example.com'
  RETURN label(n), properties(n)
$$) AS (node_type agtype, details agtype);
```
**What it does:** lists every test node: 3 persons, 1 program, 2 phones, 1 email, plus any test entities if you ran the pipeline. Nothing is deleted. Check that **no real data** (M-numbers) appears.

**Full query 3: delete all test data**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (n)
  WHERE n.member_id IN ['T001', 'T002', 'T003']
     OR n.entity_id IN ['T001', 'T002', 'T003']
     OR n.code = 'TEST1'
     OR n.number IN ['0000000001', '0000000009']
     OR n.address = 'test.user@example.com'
  DETACH DELETE n
$$) AS (v agtype);
```
**What the full query does**
1. Same MATCH + WHERE as the preview, so it finds exactly the test nodes.
2. **DETACH DELETE** removes each node **and every arrow attached to it** (HAS_PHONE, ENROLLED_IN, SAME_AS between T002–T003, and so on).
3. Returns nothing, so 0 rows is normal.

**Why DETACH?** Plain `DELETE n` fails if the node still has arrows, because Postgres won't leave arrows pointing at nothing. DETACH removes the arrows first.

**Confirm the cleanup:**
```sql
SELECT * FROM cypher('member360', $$
  MATCH (n) RETURN label(n), count(*)
$$) AS (label agtype, total agtype);
```
You should be back to your real counts: Person **16**, Program **3**, and so on.

**Danger:** `MATCH (n) DETACH DELETE n` with no WHERE wipes the whole graph. To delete an entire graph on purpose: `SELECT drop_graph('member360', true);`.

---

### 12. SQL around Cypher (AGE-specific)

| Statement | Does |
|---|---|
| `LOAD 'age';` | Loads AGE in this session |
| `SET search_path = ag_catalog, "$user", public;` | Lets you write `cypher(...)` instead of `ag_catalog.cypher(...)` |
| `SELECT create_graph('member360');` | Creates an empty graph (a schema) |
| `SELECT drop_graph('member360', true);` | Deletes a graph and everything in it |
| `SELECT * FROM ag_graph;` | Lists all graphs |
| `trim(both '"' FROM x::text)` | Strips agtype quotes to compare with SQL text |

**Full query: Cypher inside normal SQL** (from step 7)
```sql
WITH g AS (
  SELECT * FROM cypher('member360', $$
    MATCH (p:Person)-[:RESOLVES_TO]->(e:Entity)
    RETURN e.entity_id, p.member_id
  $$) AS (entity_id agtype, member_id agtype)
)
SELECT trim(both '"' FROM g.entity_id::text) AS real_person,
       count(*)                              AS payments,
       sum(f.amount)                         AS total_paid
FROM g
JOIN public.fee_payments f
  ON f.member_id = trim(both '"' FROM g.member_id::text)
GROUP BY 1
ORDER BY total_paid DESC;
```
**What the full query does**
1. **`WITH g AS (...)`:** the Cypher part returns a small table mapping each record ID to its real-person (entity) ID.
2. **`trim(...)`:** removes the quotes AGE puts around strings, so `"M001"` becomes `M001`.
3. **`JOIN public.fee_payments`:** a normal SQL join on member_id.
4. **`GROUP BY ... sum(...)`:** totals the payments **per real person**, not per record.

**Expected:** M001 at the top, with 3 payments totalling 90,000 (Ravi paid under 3 different records). Records added later (like M013) won't have payments, so they don't change the totals.

---

## 5. Errors hit and fixes

| Error / problem | Cause | Fix |
|---|---|---|
| `invalid reference format` (docker run) | PowerShell backtick line breaks used in cmd, or with trailing spaces | Run the command on **one line** |
| `extension "age" already exists` | Image creates it automatically | Just a NOTICE, ignore it |
| pgAdmin: `password authentication failed for user "age"` | Port 5432 = local Windows Postgres | Use port **5455** |
| Duplicate M001 / DS101 nodes | Used `CREATE` for an existing node | `MATCH` first; clean up with `DETACH DELETE` |
| `type with OID ... does not exist` | AGE quirk: `WITH DISTINCT a, b` (whole nodes) before `MERGE` | De-duplicate on keys (`a.member_id AS aid`), then re-`MATCH` |
| `function cypher(unknown, unknown) does not exist` | `ag_catalog` not on search_path for that connection | `ALTER DATABASE ... SET search_path`, then reconnect; or prefix `ag_catalog.` |
| SQLTools ran ALTER + query together | Whole file treated as one block | Use `-- @block` separators, or select text + **Ctrl+E, Ctrl+E** |
| New CSV row not loaded | File not saved in VS Code | `Ctrl+S`; enable **File → Auto Save** |
| PowerShell: running scripts is disabled | Execution policy | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |

---

## 6. Apache AGE: strengths and limits

**Strengths**
- Graph + relational (+ vectors via pgvector) in one Postgres.
- All of Postgres for free: transactions, backups, roles, indexes, managed cloud (Azure Database for PostgreSQL supports AGE).
- Works with other extensions, e.g. `fuzzystrmatch` inside Cypher.

**Limits**
- Deep traversals are slower than Neo4j (joins vs index-free adjacency).
- No built-in graph algorithm library (use NetworkX via the Python driver).
- Some openCypher gaps and quirks (e.g. the `WITH DISTINCT` node issue).
- One label per node.
- Parameters need prepared statements or a driver.
- Each AGE build targets a specific Postgres major version.

**AGE vs Neo4j:** *AGE is the pragmatic choice when the graph sits next to relational data; Neo4j is the specialist choice when the graph is the product.*

---

## 7. Interview pitch (30 seconds)

> "I built an entity resolution pipeline on PostgreSQL with Apache AGE. Enrolment records are loaded from CSV by an idempotent Python loader that uses Cypher MERGE, with phones, emails and addresses modelled as shared nodes. I find candidate duplicates through shared identifiers (blocking), confirm them with date of birth and fuzzy name matching, link them with SAME_AS edges, and cluster them into golden Entity nodes using variable-length paths, which handles transitive matches. New data resolves incrementally with one command. Because AGE is just Postgres, I join entities directly with relational tables. For example, I found one person who'd paid fees three times under three different records."

**Likely questions to prepare for**
1. How does AGE store a graph? (schema per graph, table per label, agtype properties)
2. Why AGE over Neo4j here? (ER output must join with relational data; one system to run on Azure)
3. How do you make loads re-runnable? (MERGE on business keys = idempotent)
4. How do you avoid false merges? (multiple evidence types; dob separated households and family phones)
5. How do you speed up Cypher? (index the filtered property keys; check with EXPLAIN)

---
# How recrods was resolved

The resolving uses **exactly the same logic you ran by hand in steps 5 and 6**, just on more data. The pipeline never looks at the `true_id` column. That column is only used afterwards to grade the result.

## The rule the pipeline follows

> **Two records are the same person if they share a phone, email or address node AND have the same date of birth.**

Then it **chains** those links together, and each chain becomes one Entity.

That's all it knows. No names, no answer key.

## Walking through one generated person

Say the generator created this real person (only the generator knows this):
```
true_id P0042: Rohit Mehta, dob 1988-03-14, phone 9123456789,
               email rohit.mehta77@..., address "C-12, Sector 45", Noida
```
And wrote 3 records for him into the CSV, two of them messy:

| Record | Name | Phone | Email | Address | dob |
|---|---|---|---|---|---|
| G00103 | Rohit Mehta | 9123456789 | rohit.mehta77@ | C-12, Sector 45 | 1988-03-14 |
| G00418 | R. Mehta | 9123456789 | rohit.mehta512@ (new) | C-12, Sector 45 | 1988-03-14 |
| G00777 | Rhit Mehta | 9876543210 (new) | rohit.mehta903@ (new) | C12 Sec 45 (reformatted) | 1988-03-14 |

### What the pipeline does with them

**1. Loading (MERGE)** builds shared nodes automatically:
```
G00103 ─┬─HAS_PHONE─▶ (9123456789) ◀─HAS_PHONE─ G00418
        └─LIVES_AT──▶ (C-12, Sector 45) ◀─LIVES_AT─ G00418

G00777 ──▶ (9876543210)        ← its own phone, nobody else's
       ──▶ (C12 Sec 45)        ← a DIFFERENT address node, because the text differs
```

**2. Linking (5d):**
- G00103 + G00418 share a phone and an address, same dob → **SAME_AS ✅**
- G00777 shares **no node** with either → it's never even a candidate → **no link ❌**

**3. Clustering (6b):**
- Entity G00103 = {G00103, G00418}
- Entity G00777 = {G00777} ← the pipeline thinks this is a different person

### Now the grading (evaluate.py)

The answer key says all 3 records are P0042, so there are **3 true pairs**:
```
G00103–G00418   ✅ found
G00103–G00777   ❌ missed
G00418–G00777   ❌ missed
```
That person contributes 1 correct pair and 2 missed pairs. Across all ~500 people this adds up to:
- **Recall** = correct pairs ÷ all true pairs → *"how many real duplicates did I find?"*
- **Precision** = correct pairs ÷ all pairs I merged → *"how many of my merges were right?"*

## The traps (why precision stays high)

The generator also created **Pooja Mehta**, who lives at C-12, Sector 45 with Rohit and shares his home phone:
```
Pooja ─▶ (9123456789) ◀─ Rohit      shares phone + address
dob: 1992-07-01  vs  1988-03-14     different → NO link ✅
```
The dob check stops the wrong merge, exactly like Sneha and Kavya earlier.

A wrong merge would only happen if two different people share a node **and** happen to have the same birthday (twins in one house, for example). That's rare, so precision should be high.

## Why recall will be lower, and what step 12 fixes

The rule misses duplicates when:
1. **Every identifier changed** (new phone + new email + reformatted address): they share no node, like G00777.
2. **The dob has a typo** (1988-03-15 vs 1988-03-14): they share a node, but `a.dob = b.dob` fails.
3. **The address text differs slightly** ("C12 Sec 45" vs "C-12, Sector 45"): it becomes two separate nodes.

Step 12 fixes these with **address normalisation** (clean the text before MERGE, so both become one node), **fuzzy dob and name matching** (allow 1-day differences if the name is very similar), and **weighted scoring** instead of one strict rule.

**In short:** the pipeline resolves records using only the graph (shared nodes + dob + chains), and `true_id` is the exam paper's answer key, used only to calculate the score.

