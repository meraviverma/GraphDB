## Start Docker

Fix
Start Docker Desktop from the Windows Start menu. Wait until it shows "Engine running" at the bottom-left.
Start the container, either way:
VS Code: Docker (whale) icon in the sidebar → Containers → right-click age → Start.
Or in the terminal: docker start age

## Output:
## Step 10: Scale test and accuracy baseline

**Dataset:** 500 real people → 831 generated records (331 duplicates with typos, initials, changed phones/emails, reformatted addresses, plus household traps)
**Graph:** `member360_big`
**Matching rule:** shares a Phone / Email / Address node **AND** exact same date of birth

### 1. Load

| Label | Count |
|---|---:|
| Person | 831 |
| Email | 614 |
| Phone | 584 |
| Address | 516 |
| Program | 3 |

Loaded in 5 batches (200 rows each).

### 2. Resolve

| Metric | Value |
|---|---:|
| SAME_AS links created | 420 |
| Records resolved | 831 |
| Entities (real people found) | 522 |

**Top 10 entities (4 records each):**

| Entity | Records | Names |
|---|---:|---|
| G00003 | 4 | Ananya Josshi, Ananya Joshi, Anany Joshi, Ananya Joshi |
| G00293 | 4 | V. Mehta, V. Mehta, Vivek Mehta, Vivek Mehta |
| G00012 | 4 | Anl Agarwal, Anil Agarwal, Anil Agarwal, Anl Agarwal |
| G00305 | 4 | S. Kumar, Sanjay Kuumar, Sanjay Kumar, Sanjay Kumar |
| G00443 | 4 | Gaurav Nair, G. Nair, Gaura Nair, Gaurav Nair |
| G00221 | 4 | D. Malhotra, Divya Malhotra, Divya Malhotra, Divya Malhottra |
| G00247 | 4 | S. Joshi, Swti Joshi, Swati Joshhi, Swati Joshi |
| G00464 | 4 | Rohit Nair, Rohit Naiir, Rohit Nair, Rohit Nair |
| G00318 | 4 | N. Mishra, Neha Mishra, N. Mishra, Neh Mishra |
| G00040 | 4 | Ajay DDas, A. Das, Ajay DDas, Ajay Das |

```
G00003,Ananya Josshi,1998-07-31,9470355261,ananya.joshi788@example.com,"D-74, Sector 19",Chennai,600017,DS101,crm,P0226
G00145,Ananya Joshi,1994-08-26,9655742829,ananya.joshi463@example.com,"A-32, Sector 58",Kolkata,700009,ML201,form,P0023
G00234,Ananya Joshi,1998-07-31,9541087900,ananya.joshi788@example.com,"D-74, Sector 19",Chennai,600017,GA301,web,P0226
G00719,Ananya Joshi,1998-07-31,9541087900,ananya.joshi788@example.com,"D-74, Sector 19",Chennai,600017,ML201,crm,P0226
```

### 3. Evaluate (baseline)

| Metric | Value |
|---|---:|
| Real people (answer key) | 500 |
| Entities found | 522 |
| True duplicate pairs | 469 |
| Predicted pairs | 432 |
| Correct pairs | 432 |
| **Precision** | **100.0%** |
| **Recall** | **92.1%** |
| **F1** | **95.9%** |

**Wrong merges:** none ✅ (all household and shared-phone traps avoided)

**Missed matches (sample):**

| Record A | Record B | Why missed |
|---|---|---|
| Mera Chopra (1990-04-05) | Meera CChopra (1990-04-06) | dob off by 1 day |
| Meera CChopra (1990-04-06) | Meera Chopra (1990-04-05) | dob off by 1 day |
| Kiran Mehta (2000-08-26) | Kiran Mehta (2000-08-25) | dob off by 1 day |
| Rai Singh (1981-02-01) | Ravi Singh (1981-02-01) | no shared phone / email / address node |
| Neha Rao (1980-03-31) | Neha Rao (1980-03-28) | dob typo |

### Findings

- **Precision 100%:** the exact-dob rule is strict, so different people are never merged.
- **Recall 92.1%:** 37 true pairs missed, for two reasons:
  1. **dob typos:** the records share a node, but the exact dob check fails.
  2. **No shared node:** phone, email and address all changed, so the pair is never a candidate.
- **Next (step 12):** allow a small dob difference when names are similar, normalise addresses before MERGE, and move to weighted scoring. Target: higher recall with precision kept at ~100%.

## Explain Output
This is a strong first result for 831 messy records, and these numbers are now your **baseline**:

| Metric | Result | Meaning |
|---|---|---|
| **Precision** | **100.0%** | Every merge was correct. No two different people were joined, and **all the family/household traps were avoided** |
| **Recall** | **92.1%** | Found 432 of 469 true duplicate pairs, and missed 37 |
| **F1** | **95.9%** | The overall score |
| Entities | 522 vs 500 real | 22 people are still split into 2 entities |

The top-10 list shows the matching handling real mess: *"Ananya Josshi", "Anany Joshi"*, *"S. Kumar", "Sanjay Kuumar"* were all correctly resolved through shared phones, emails or addresses.

### Why the 37 pairs were missed

Your sample shows the two weaknesses I predicted:

**1. The dob has a typo** (3 of the 5 samples):
```
Meera Chopra (1990-04-05)  vs  Meera CChopra (1990-04-06)   ← off by 1 day
Kiran Mehta  (2000-08-26)  vs  Kiran Mehta   (2000-08-25)
```
They probably share a phone or address, but the strict `a.dob = b.dob` check rejects them.

(Small quirk: *Neha Rao 03-31 vs 03-28* comes from the generator capping the typo at day 28. It's still a dob typo.)

**2. They share no node at all:**
```
Rai Singh (1981-02-01)  vs  Ravi Singh (1981-02-01)   ← same dob, but phone, email and address all changed
```
They never become a candidate pair, so the dob check never even runs.

### Record the baseline

Add this to your `README.md`. It's the "before" in your before/after story:
```
Baseline (rule: shared identifier + exact dob), 831 records / 500 people:
Precision 100.0% | Recall 92.1% | F1 95.9%
```
Then commit: *"Step 10: generated data + evaluation, baseline F1 95.9%"*.

### What's next

**Step 12: improve recall without losing precision.** It targets exactly these misses:
- Allow a **1–2 day dob difference** when the names are very similar (levenshtein), which fixes the Meera and Kiran cases.
- **Normalise addresses** before MERGE ("C12 Sec 45" = "C-12, Sector 45"), which creates more shared nodes and fixes some no-shared-node cases.
- **Weighted scoring:** phone +3, email +3, address +2, similar name +2, close dob +1, merging above a threshold.

The goal is something like *"recall 92% → 98%, precision kept at ~100%"*. That's a great interview line.

**Step 11: performance** (indexes, EXPLAIN). It matters more as the data grows, and it's quicker to do.

I'd do **step 12 first**, since it directly fixes what you can see in this output. Shall we?

### Query Output
```
"entity","member_id","name","dob"
"""G00003""","""G00234""","""Ananya Joshi""","""1998-07-31"""
"""G00003""","""G00710""","""Anany Joshi""","""1998-07-31"""
"""G00003""","""G00719""","""Ananya Joshi""","""1998-07-31"""

```

```


```