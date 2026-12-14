## 🧩 Step 12: Config-Driven Rule Engine (v2)

> Rules defined in JSON instead of code: **mandatory conflict rules** (all must pass) plus **ordered match rules** (any one is enough). Every merge records the rule that created it.

### 📁 Files

| File | Role |
|---|---|
| `config/er_rules.json` | Identifiers, mandatory rules, and match rules |
| `src/generate_data_v2.py` | Generates synthetic test data with a hidden answer key (`true_id`) |
| `src/loader_v2.py` | Loads CSV → graph; builds identifier nodes from the config; skips blank values |
| `src/resolver_v2.py` | Turns rules into Cypher, runs them in order, writes `SAME_AS {rule}`, builds `Entity` nodes |
| `src/rule_report.py` | Precision per rule, checked against the answer key |
| `src/evaluate.py` | Overall pair-level precision / recall / F1 |
| `src/pipeline_v2.py` | One-click run: load → resolve → rule report → evaluate |

### 📊 Data

| Item | Value |
|---|---:|
| Input file | `data/generated_members_v2.csv` |
| Real people (answer key) | **500** |
| Records generated | **828** |
| Duplicate records | **328** |
| Twins (same dob + household, different first name) | **15** |
| Graph | `member360_v2` |

### ⚙️ Rule configuration

| Type | Rule | Condition |
|---|---|---|
| 🔒 Mandatory | dob | Must be equal (a missing value is allowed) |
| ✅ Match | R1_phone_email | Phone **and** Email shared |
| ✅ Match | R2_phone_ssn | Phone **and** SSN shared |
| ✅ Match | R3_phone_hsid | Phone **and** HSID shared |
| ✅ Match | R4_email_ssn | Email **and** SSN shared |
| ✅ Match | R5_ssn_hsid | SSN **and** HSID shared |
| ⚪ Match | R6_phone_address | Phone **and** Address shared: **disabled** (twins risk) |

> **Logic:** a pair is merged if **all mandatory rules pass** AND **any one match rule fires**. The first rule that matches is stored on the `SAME_AS` edge.

---

### 1️⃣ Load

| Identifier | Links created | Skipped (blank) |
|---|---:|---:|
| Person records | 828 | — |
| Phone | 828 | 0 |
| Email | 828 | 0 |
| Address | 828 | 0 |
| SSN | 736 | 92 |
| HSID | 744 | 84 |

| Node label | Count |
|---|---:|
| Person | 828 |
| Email | 607 |
| Phone | 583 |
| Address | 511 |
| SSN | 500 |
| HSID | 500 |
| Program | 3 |

> Blank SSN/HSID values are **skipped** rather than stored as one shared empty node. That prevents unrelated records from being merged through a "blank" hub.

### 2️⃣ Resolve

**Mandatory condition applied:**
```cypher
(a.dob = b.dob OR a.dob IS NULL OR b.dob IS NULL OR a.dob = '' OR b.dob = '')
```

| Rule | Matched pairs | New pairs (links written) |
|---|---:|---:|
| R1_phone_email | 154 | **154** |
| R2_phone_ssn | 170 | **63** |
| R3_phone_hsid | 187 | **34** |
| R4_email_ssn | 193 | **86** |
| R5_ssn_hsid | 216 | **34** |
| R6_phone_address | — | skipped (disabled) |
| **Total** | | **371** |

| Result | Value |
|---|---:|
| `SAME_AS` links | **371** |
| Entities (real people found) | **551** |

> **Matched** = every pair the rule found. **New** = pairs not already claimed by an earlier rule. Every rule adds unique matches, so none is redundant.

### 3️⃣ Rule report

| Rule | Links | Correct | Precision |
|---|---:|---:|---:|
| R1_phone_email | 154 | 154 | ✅ 100.0% |
| R2_phone_ssn | 63 | 63 | ✅ 100.0% |
| R3_phone_hsid | 34 | 34 | ✅ 100.0% |
| R4_email_ssn | 86 | 86 | ✅ 100.0% |
| R5_ssn_hsid | 34 | 34 | ✅ 100.0% |

### 4️⃣ Evaluation

| Metric | Value |
|---|---:|
| Real people | 500 |
| Entities found | 551 |
| True duplicate pairs | 484 |
| Predicted pairs | 391 |
| Correct pairs | 391 |
| **Precision** | **100.0%** |
| **Recall** | **80.8%** |
| **F1** | **89.4%** |

✅ **Wrong merges: none.** All twins and households were kept apart.

**Missed matches (sample):**

| Record A | Record B | Cause |
|---|---|---|
| Kavya Verma (2000-12-05) | Kavya Verma (2000-12-04) | dob typo: blocked by the mandatory rule |
| Karan Redddy (1994-02-02) | Karan Redddy (1994-02-01) | dob typo: blocked by the mandatory rule |
| Shrey Singh (1999-08-27) | Shreya Singh (1999-08-27) | Only one shared identifier: no 2-identifier rule fires |
| Rahul Siingh (1994-07-01) | Rahul Singh (1994-07-01) | Only one shared identifier |
| Anil Pandey (2002-05-18) | A. Pandey (2002-05-18) | Only one shared identifier |

### 💡 Key findings

- **Precision 100%:** requiring two shared identifiers, including at least one personal identifier (email / SSN / HSID), keeps twins and households apart.
- **391 predicted pairs vs 371 links:** 20 correct pairs were found **transitively** (A–B and B–C ⇒ A–C) during clustering.
- **Recall 80.8%** is lost in two ways:
  1. **dob typos:** the strict mandatory dob check blocks true matches.
  2. **Single shared identifier:** duplicates whose other identifiers changed or are blank.

### 🧪 Experiment log

| # | Change | Precision | Recall | F1 | Entities |
|---|---|---:|---:|---:|---:|
| 1 | R1–R5 (2 identifiers + exact dob) | 100.0% | 80.8% | 89.4% | 551 |
| 2 | + single strong-ID rules (SSN only, HSID only) | | | | |
| 3 | + R6 phone + address (twins test) | | | | |
| 4 | dob tolerance when names are similar | | | | |

### ▶️ How to run

```powershell
# 1. generate test data
python src/generate_data_v2.py
# 2. load + resolve + report + evaluate
python src/pipeline_v2.py
# 3. to test a rule change: edit config/er_rules.json, set RELOAD = False in pipeline_v2.py, re-run
```