# 🧩 Step 12: Config-Driven Rule Engine (v2) · Run Report

> [!NOTE]
> **Project:** Member360 / ProjectGraph · **Graph:** `member360_v2` · **Engine:** Apache AGE on PostgreSQL (Docker, port 5455)
> **Goal:** replace the single hard-coded matching rule with **rules defined in JSON**: *mandatory conflict rules* that must all pass, and *match rules* that are tried in order, where any one is enough.

---

## 📚 Contents
1. [What we built](#1--what-we-built)
2. [Files used](#2--files-used)
3. [The rule configuration](#3--the-rule-configuration)
4. [How the pipeline runs](#4--how-the-pipeline-runs)
5. [Results: load](#5--results-load)
6. [Results: resolution per rule](#6--results-resolution-per-rule)
7. [Results: accuracy](#7--results-accuracy)
8. [Why records were missed](#8--why-records-were-missed)
9. [Inspect the results yourself (SQL)](#9--inspect-the-results-yourself-sql)
10. [Experiment log and next steps](#10--experiment-log-and-next-steps)

---

## 1. 🎯 What we built

| Before (step 10) | After (step 12, v2) |
|---|---|
| One rule hard-coded in Python: *shares any identifier AND same dob* | Rules live in **`config/er_rules.json`**, so you change rules without changing code |
| 3 identifier types (phone, email, address) | **5 identifier types**: phone, email, address, **SSN**, **HSID** |
| No idea which rule caused a merge | Every `SAME_AS` edge stores **which rule fired**: `{rule: 'R2_phone_ssn'}` |
| Overall precision/recall only | **Precision per rule**, plus overall precision, recall and F1 |
| Blank values never existed | **Blank identifiers are skipped** at load, so no fake "empty SSN" hub node |
| No twins in the test data | **Twins added** (same dob, same household, different first name) to test precision |

### 🧠 The decision logic

```mermaid
flowchart TD
    P["Pair of records (a, b)"] --> M{"🔒 MANDATORY rules<br/>ALL must pass<br/>(dob must match)"}
    M -->|any fails| NO["❌ Never merge"]
    M -->|all pass| R1{"R1: phone + email<br/>shared?"}
    R1 -->|yes| Y["✅ SAME_AS {rule:'R1...'}"]
    R1 -->|no| R2{"R2: phone + ssn?"}
    R2 -->|yes| Y2["✅ SAME_AS {rule:'R2...'}"]
    R2 -->|no| R3{"R3 → R4 → R5 ..."}
    R3 -->|one matches| Y3["✅ SAME_AS {rule: first match}"]
    R3 -->|none| N2["⚪ Not linked"]
    style NO fill:#F7C1C1,stroke:#A32D2D,color:#501313
    style Y fill:#C0DD97,stroke:#3B6D11,color:#173404
    style Y2 fill:#C0DD97,stroke:#3B6D11,color:#173404
    style Y3 fill:#C0DD97,stroke:#3B6D11,color:#173404
```

> [!IMPORTANT]
> **First match wins.** If a pair satisfies R1 *and* R4, its edge says `R1_phone_email`. That's why each rule reports **matched** (everything it found) and **new** (pairs no earlier rule had claimed).

---

## 2. 📁 Files used

```
ProjectGraph/
├── config/
│   └── er_rules.json          🆕 identifiers, mandatory rules, match rules
├── data/
│   └── generated_members.csv  🔄 828 records, now with ssn, hsid and twins
├── src/
│   ├── db.py                  ✅ reused: connection + LOAD 'age' + search_path
│   ├── generate_data.py       🔄 updated: adds ssn, hsid, blanks, twins
│   ├── loader_v2.py           🆕 builds identifier nodes FROM the config
│   ├── resolver_v2.py         🆕 turns rules into Cypher, runs them in order
│   ├── rule_report.py         🆕 precision per rule
│   ├── evaluate.py            ✅ reused: overall precision / recall / F1
│   └── pipeline_v2.py         🆕 load → resolve → rule report → evaluate
└── .env                       ✅ DB settings
```

| File | Role | Key idea |
|---|---|---|
| `config/er_rules.json` | The **brain**: what to match | Change rules → re-run, no code change |
| `generate_data.py` | Test data with a hidden answer key (`true_id`) | 500 people → 828 records, ~25% of copies have SSN/HSID blank, twins added |
| `loader_v2.py` | CSV → graph | For each identifier in the config: `MERGE` the node + edge, **skipping blanks** |
| `resolver_v2.py` | Rules → Cypher → `SAME_AS` → `Entity` | Resets old links first, so every run is a fair, clean measurement |
| `rule_report.py` | Checks each `SAME_AS` against `true_id` | Shows exactly which rule causes wrong merges |
| `evaluate.py` | Pair-level precision / recall / F1 | Compares entities with the answer key |
| `pipeline_v2.py` | One-click runner | `RELOAD = False` re-runs the rules without reloading |

---

## 3. ⚙️ The rule configuration

**`config/er_rules.json`** (as run)
```json
{
  "graph": "member360_v2",

  "identifiers": {
    "phone":   {"label": "Phone",   "rel": "HAS_PHONE", "props": {"number": "phone"}},
    "email":   {"label": "Email",   "rel": "HAS_EMAIL", "props": {"address": "email"}},
    "address": {"label": "Address", "rel": "LIVES_AT",  "props": {"line": "line", "city": "city", "pin": "pin"}},
    "ssn":     {"label": "SSN",     "rel": "HAS_SSN",   "props": {"value": "ssn"}},
    "hsid":    {"label": "HSID",    "rel": "HAS_HSID",  "props": {"value": "hsid"}}
  },

  "mandatory": [
    {"field": "dob", "check": "exact", "when_missing": "allow"}
  ],

  "match_rules": [
    {"name": "R1_phone_email",   "all_of": ["phone", "email"],   "enabled": true},
    {"name": "R2_phone_ssn",     "all_of": ["phone", "ssn"],     "enabled": true},
    {"name": "R3_phone_hsid",    "all_of": ["phone", "hsid"],    "enabled": true},
    {"name": "R4_email_ssn",     "all_of": ["email", "ssn"],     "enabled": true},
    {"name": "R5_ssn_hsid",      "all_of": ["ssn", "hsid"],      "enabled": true},
    {"name": "R6_phone_address", "all_of": ["phone", "address"], "enabled": false}
  ]
}
```

| Section | Meaning |
|---|---|
| `identifiers` | Which CSV columns become **shared nodes**, and with what label / relationship |
| `mandatory` | 🔒 **Conflict rules**: if dob differs, never merge. A missing dob isn't a conflict (`when_missing: allow`) |
| `match_rules` | ✅ Tried **top to bottom**. Within a rule, **all** listed identifiers must be shared (AND). Across rules, **any one** is enough (OR) |

### 🔍 Example: the Cypher the engine generated for R2
```cypher
MATCH (a:Person)-[:HAS_PHONE]->(:Phone)<-[:HAS_PHONE]-(b:Person),
      (a)-[:HAS_SSN]->(:SSN)<-[:HAS_SSN]-(b)
WHERE a.member_id < b.member_id
  AND (a.dob = b.dob OR a.dob IS NULL OR b.dob IS NULL OR a.dob = '' OR b.dob = '')
RETURN DISTINCT a.member_id, b.member_id
```
💡 `a` and `b` must point at the **same** Phone node **and** the **same** SSN node, and pass the dob check.

---

## 4. 🔄 How the pipeline runs

```mermaid
flowchart LR
    G["🎲 generate_data.py<br/>→ generated_members.csv"] --> L["📥 loader_v2.py<br/>persons + 5 identifier types"]
    L --> R["🧠 resolver_v2.py<br/>reset → rules R1..R5 → SAME_AS → Entity"]
    R --> RR["📋 rule_report.py<br/>precision per rule"]
    RR --> E["📊 evaluate.py<br/>precision · recall · F1"]
    C["⚙️ er_rules.json"] -.-> L
    C -.-> R
    style C fill:#FAC775,stroke:#854F0B,color:#412402
```

| Stage | What it does |
|---|---|
| **Load** | `Person` + `Program` nodes, then one `UNWIND`/`MERGE` pass per identifier type, in batches of 200 |
| **Reset** | Deletes old `SAME_AS` edges and `Entity` nodes, so each run starts clean |
| **Match** | Runs each enabled rule's query in order. Python keeps the **first rule** per pair |
| **Write** | Writes all `SAME_AS {rule}` edges in batches |
| **Cluster** | `SAME_AS*0..5` + `min(member_id)` → one `Entity` per connected group |
| **Score** | Per-rule precision, then overall pair-level precision / recall / F1 |

---

## 5. 📥 Results: load

| Item | Count | Note |
|---|---:|---|
| Records (`Person`) | **828** | from 500 real people |
| Phone links | 828 | every record has a phone |
| Email links | 828 | |
| Address links | 828 | |
| SSN links | 736 | **92 skipped** (blank on the record) |
| HSID links | 744 | **84 skipped** (blank on the record) |

| Node label | Count | Insight |
|---|---:|---|
| Person | 828 | |
| Email | 607 | |
| Phone | 583 | fewer than records, because duplicates and families share phones |
| Address | 511 | households and duplicates share addresses |
| **SSN** | **500** | exactly one per real person: copies keep it or leave it blank |
| **HSID** | **500** | same |
| Program | 3 | |

> [!TIP]
> **Why skipping blanks matters:** without it, all 92 blank-SSN records would point at **one** `SSN {value: ''}` node, and any rule using SSN would merge them all together. A classic real-world **hub-value** bug, avoided.

---

## 6. 🔗 Results: resolution per rule

| Rule | Identifiers (all must be shared) | Matched pairs | **New pairs (links written)** | Correct | Precision | Share of links |
|---|---|---:|---:|---:|---:|---:|
| R1_phone_email | phone + email | 154 | **154** | 154 | 🟢 100.0% | 41.5% |
| R2_phone_ssn | phone + ssn | 170 | **63** | 63 | 🟢 100.0% | 17.0% |
| R3_phone_hsid | phone + hsid | 187 | **34** | 34 | 🟢 100.0% | 9.2% |
| R4_email_ssn | email + ssn | 193 | **86** | 86 | 🟢 100.0% | 23.2% |
| R5_ssn_hsid | ssn + hsid | 216 | **34** | 34 | 🟢 100.0% | 9.2% |
| R6_phone_address | phone + address | — | — | — | ⚪ disabled | — |
| **Total** | | | **371** | **371** | **100.0%** | 100% |

```mermaid
pie showData title SAME_AS links by the rule that created them (371)
    "R1 phone+email" : 154
    "R2 phone+ssn" : 63
    "R3 phone+hsid" : 34
    "R4 email+ssn" : 86
    "R5 ssn+hsid" : 34
```

### 🧠 What each rule contributed
| Rule | Catches duplicates where... |
|---|---|
| **R1** | Phone and email are both unchanged: the easy cases |
| **R2** | The **email changed**, but phone and SSN stayed |
| **R3** | The email changed **and** the SSN is blank, but phone and HSID stayed |
| **R4** | The **phone changed**, but email and SSN stayed |
| **R5** | Phone **and** email changed, but SSN and HSID stayed |

> [!NOTE]
> **"Matched" grows down the table** (154 → 216) because later rules re-find many pairs that earlier rules already claimed. **"New"** is the real contribution. No rule is redundant here: every one adds at least 34 pairs.

### 📦 From links to entities

| Metric | Value | Meaning |
|---|---:|---|
| `SAME_AS` links written | 371 | direct rule matches |
| Entities created | **551** | real people the pipeline thinks exist (truth: 500) |
| Records merged into another record's entity | 828 − 551 = **277** | out of 328 true duplicate records (828 − 500) |
| **Record-level recall** | 277 / 328 = **84.5%** | share of duplicate records successfully absorbed |
| Predicted pairs (after clustering) | 391 | **20 more than links**: pairs joined **transitively** (A–B and B–C ⇒ A–C) |

> [!TIP]
> **Transitive matching paid off:** 20 correct pairs were never matched by a rule directly. They were connected **through** a third record by the `SAME_AS*0..5` clustering.

---

## 7. 📊 Results: accuracy

| Metric | Value |
|---|---:|
| Real people (answer key) | 500 |
| Entities found | 551 |
| True duplicate pairs | 484 |
| Predicted pairs | 391 |
| Correct pairs | 391 |
| 🟢 **Precision** | **100.0%** |
| 🟡 **Recall** | **80.8%** |
| **F1** | **89.4%** |
| Wrong merges | **0** (twins and households all kept apart ✅) |

> [!IMPORTANT]
> **Precision stayed perfect even with twins in the data.** Twins share the household phone, the address **and** the dob, but none of R1–R5 can fire on phone + address alone. They need email, SSN or HSID, which are personal. That's exactly why **R6 (phone + address) is disabled**.

### Compared with step 10
| | Step 10 (1 identifier + dob) | Step 12 v2 (2 identifiers + dob) |
|---|---:|---:|
| Precision | 100.0% | 100.0% |
| Recall | 92.1% | 80.8% |
| F1 | 95.9% | 89.4% |
| Twins in data | ❌ no | ✅ yes |

> [!WARNING]
> Not a perfectly fair comparison: the dataset changed (831 vs 828 records, plus twins, SSN and HSID). The recall drop comes mainly from requiring **two** shared identifiers instead of one. **Experiment 2** (below) re-adds single **strong** identifiers.

---

## 8. 🔎 Why records were missed

| Missed pair | Same dob? | Cause | Fixed by |
|---|---|---|---|
| Kavya Verma (2000-12-05) ↔ Kavya Verma (2000-12-04) | ❌ 1-day typo | Mandatory dob rule blocks it | Experiment 4: dob tolerance |
| Karan Redddy (1994-02-02) ↔ Karan Redddy (1994-02-01) | ❌ 1-day typo | Mandatory dob rule blocks it | Experiment 4 |
| Shrey Singh ↔ Shreya Singh (1999-08-27) | ✅ | Shares **only one** identifier, so no 2-identifier rule fires | Experiment 2: single strong ID |
| Rahul Siingh ↔ Rahul Singh (1994-07-01) | ✅ | Shares only one identifier | Experiment 2 |
| Anil Pandey ↔ A. Pandey (2002-05-18) | ✅ | Shares only one identifier | Experiment 2 |

---

## 9. 🧪 Inspect the results yourself (SQL)

Run these in SQLTools against `agedb`.

### 9.1 Links per rule
**📥 Input**
```sql
SELECT * FROM cypher('member360_v2', $$
  MATCH (:Person)-[s:SAME_AS]->(:Person)
  RETURN s.rule, count(*) AS links
  ORDER BY links DESC
$$) AS (rule agtype, links agtype);
```
**📤 Expected output**
```
       rule        | links
-------------------+-------
 "R1_phone_email"  | 154
 "R4_email_ssn"    | 86
 "R2_phone_ssn"    | 63
 "R3_phone_hsid"   | 34
 "R5_ssn_hsid"     | 34
```
💡 Counts the stored `rule` property on every `SAME_AS` edge. It must match the "new" column in section 6.

### 9.2 Records touched by each rule
**📥 Input**
```sql
SELECT * FROM cypher('member360_v2', $$
  MATCH (a:Person)-[s:SAME_AS]->(b:Person)
  WITH s.rule AS rule, collect(a.member_id) + collect(b.member_id) AS ids
  UNWIND ids AS id
  WITH rule, count(DISTINCT id) AS records
  RETURN rule, records
  ORDER BY records DESC
$$) AS (rule agtype, records agtype);
```
**📤 Output:** one row per rule with the number of **distinct records** involved in its links (numbers not shown in the run log, so run it to see them).
💡 For each rule, it gathers both ends of its links, unwinds them, and counts distinct member_ids. A record can appear under several rules if it has several links.

### 9.3 Entity sizes
**📥 Input**
```sql
SELECT * FROM cypher('member360_v2', $$
  MATCH (p:Person)-[:RESOLVES_TO]->(e:Entity)
  WITH e, count(p) AS records
  RETURN records, count(e) AS entities
  ORDER BY records
$$) AS (records_per_entity agtype, entities agtype);
```
**📤 Output:** e.g. `1 | ...`, `2 | ...`, `3 | ...`, `4 | ...`. The entities column **adds up to 551**.
💡 A health check: an entity with 8+ records would suggest an over-merge.

### 9.4 One merged person and the rules that joined them
**📥 Input**
```sql
SELECT * FROM cypher('member360_v2', $$
  MATCH (e:Entity)<-[:RESOLVES_TO]-(p:Person)
  WITH e, count(p) AS n WHERE n = 4
  WITH e LIMIT 1
  MATCH (e)<-[:RESOLVES_TO]-(a:Person)-[s:SAME_AS]->(b:Person)
  RETURN e.entity_id, a.name, b.name, s.rule
$$) AS (entity agtype, from_rec agtype, to_rec agtype, rule agtype);
```
**📤 Output:** the links inside one 4-record entity, e.g.
```
 "G00012" | "Anil Agarwal" | "Anl Agarwal"  | "R1_phone_email"
 "G00012" | "Anil Agarwal" | "Anil Agarwal" | "R4_email_ssn"
 ...
```
💡 Shows **how** a golden record was assembled, rule by rule. This is the audit trail.

### 9.5 Prove no twins were merged
**📥 Input**
```sql
SELECT * FROM cypher('member360_v2', $$
  MATCH (a:Person)-[:HAS_PHONE]->(:Phone)<-[:HAS_PHONE]-(b:Person),
        (a)-[:LIVES_AT]->(:Address)<-[:LIVES_AT]-(b)
  WHERE a.member_id < b.member_id AND a.dob = b.dob
    AND NOT split(a.name, ' ')[0] = split(b.name, ' ')[0]
  OPTIONAL MATCH (a)-[s:SAME_AS]-(b)
  RETURN a.name, b.name, a.dob, s.rule
$$) AS (person1 agtype, person2 agtype, dob agtype, linked_by agtype);
```
**📤 Output:** twin-like pairs (same phone, address and dob, different first names) with `linked_by` **empty**. That's evidence R1–R5 kept them apart.
💡 A few rows may be a real duplicate with a dropped-letter first name (e.g. "Rvi" vs "Ravi"); those may show a rule. True twins should show none.

---

## 10. 🧪 Experiment log and next steps

| # | Change | Precision | Recall | F1 | Entities | Status |
|---|---|---:|---:|---:|---:|---|
| 1 | R1–R5 (2 identifiers + exact dob) | 100.0% | 80.8% | 89.4% | 551 | ✅ done |
| 2 | + **R7 ssn only**, **R8 hsid only** | ? | ? | ? | ? | ▶️ next |
| 3 | + **R6 phone + address** (twins test) | ? | ? | ? | ? | ⏳ |
| 4 | **dob tolerance** (±1–2 days if names are similar) | ? | ? | ? | ? | ⏳ |

> [!TIP]
> **How to run an experiment:** edit `config/er_rules.json` → in `pipeline_v2.py` set `RELOAD = False` → save → ▷ run. The resolver resets the links each run, so every row in this table is a clean, comparable measurement.

**🎤 Interview line from this step:**
> *"I made entity resolution **config-driven**: mandatory conflict rules plus ordered match rules in JSON, with every merge tagged by the rule that fired. On 828 synthetic records with twins and households, it reached **100% precision**, and per-rule reporting showed exactly where recall was lost: date-of-birth typos and records sharing only one identifier. That drove the next experiments."*
