import csv
import random
from datetime import date, timedelta

random.seed(42)      # same "random" data every run, so results are comparable
N_PEOPLE = 500

FIRST = ["Ravi","Priya","Amit","Neha","Rahul","Sneha","Kavya","Arjun","Vikram","Ananya",
         "Rohit","Pooja","Karan","Divya","Suresh","Meera","Anil","Ritu","Sanjay","Nisha",
         "Manish","Swati","Deepak","Shreya","Gaurav","Anjali","Vivek","Kiran","Ajay","Sunita"]
LAST = ["Verma","Sharma","Singh","Gupta","Iyer","Nair","Mehta","Rao","Das","Kumar",
        "Patel","Reddy","Joshi","Malhotra","Chopra","Bansal","Agarwal","Mishra","Pandey","Saxena"]
CITIES = [("Noida","2013"),("Gurugram","1220"),("Bengaluru","5600"),("Pune","4110"),
          ("Hyderabad","5000"),("Kolkata","7000"),("Mumbai","4000"),("Chennai","6000")]
PROGRAMS = ["DS101", "ML201", "GA301"]
SOURCES = ["form", "crm", "fees", "web"]

def random_dob():
    return (date(1975, 1, 1) + timedelta(days=random.randint(0, 30 * 365))).isoformat()

def new_phone():
    return "9" + str(random.randint(100000000, 999999999))

def new_ssn():                       # synthetic only, not real SSNs
    return f"{random.randint(100, 899)}-{random.randint(10, 99)}-{random.randint(1000, 9999)}"

def new_hsid():                      # synthetic health-system id
    return f"HS{random.randint(1000000, 9999999)}"

def make_email(first, last):
    return f"{first.lower()}.{last.lower()}{random.randint(1, 999)}@example.com"

def new_person(pid):
    first, last = random.choice(FIRST), random.choice(LAST)
    city, pin_prefix = random.choice(CITIES)
    return {
        "true_id": f"P{pid:04d}", "first": first, "last": last,
        "dob": random_dob(), "phone": new_phone(), "email": make_email(first, last),
        "ssn": new_ssn(), "hsid": new_hsid(),
        "line": f"{random.choice('ABCDEF')}-{random.randint(1, 99)}, Sector {random.randint(1, 150)}",
        "city": city, "pin": pin_prefix + f"{random.randint(1, 99):02d}",
    }

# ---- ways a duplicate record gets messy ----
def messy_name(first, last):
    r = random.random()
    if r < 0.25:
        return f"{first[0]}. {last}"                            # R. Verma
    if r < 0.45:
        i = random.randrange(1, len(last))
        return f"{first} {last[:i]}{last[i-1]}{last[i:]}"       # Sharmma (doubled letter)
    if r < 0.60:
        i = random.randrange(1, len(first))
        return f"{first[:i]}{first[i+1:]} {last}"               # Rvi Verma (dropped letter)
    return f"{first} {last}"

def messy_address(line):
    return line.replace("Sector", "Sec").replace("-", "").replace(",", "")   # B12 Sec 62

def messy_dob(dob):
    y, m, d = dob.split("-")
    return f"{y}-{m}-{min(int(d) + 1, 28):02d}"                 # typo in the day

# ---- 1. real people ----
people = [new_person(i) for i in range(1, N_PEOPLE + 1)]

# ---- 2. traps: ~15% live with someone else (same address + surname, often same home phone) ----
#         ~20% of those are TWINS of the household head: same dob, different first name
twins = 0
for p in people[50:]:
    if random.random() < 0.15:
        head = random.choice(people[:50])
        p.update(line=head["line"], city=head["city"], pin=head["pin"], last=head["last"])
        p["email"] = make_email(p["first"], p["last"])
        if random.random() < 0.5:
            p["phone"] = head["phone"]
        if random.random() < 0.20:
            p["dob"] = head["dob"]
            while p["first"] == head["first"]:
                p["first"] = random.choice(FIRST)
            twins += 1

# ---- 3. records: each person appears 1-4 times; extra copies are messy ----
rows = []
for p in people:
    n_records = random.choices([1, 2, 3, 4], weights=[55, 25, 15, 5])[0]
    for k in range(n_records):
        rec = {"name": f"{p['first']} {p['last']}", "dob": p["dob"], "phone": p["phone"],
               "email": p["email"], "ssn": p["ssn"], "hsid": p["hsid"],
               "line": p["line"], "city": p["city"], "pin": p["pin"]}
        if k > 0:
            rec["name"] = messy_name(p["first"], p["last"])
            if random.random() < 0.35: rec["phone"] = new_phone()
            if random.random() < 0.35: rec["email"] = make_email(p["first"], p["last"])
            if random.random() < 0.30: rec["line"] = messy_address(p["line"])
            if random.random() < 0.05: rec["dob"] = messy_dob(p["dob"])
            if random.random() < 0.25: rec["ssn"] = ""          # SSN not captured on this record
            if random.random() < 0.25: rec["hsid"] = ""         # HSID not captured on this record
        rec.update(program=random.choice(PROGRAMS), source=random.choice(SOURCES), true_id=p["true_id"])
        rows.append(rec)

random.shuffle(rows)                       # so record order gives no hints
for i, rec in enumerate(rows, 1):
    rec["member_id"] = f"G{i:05d}"

cols = ["member_id", "name", "dob", "phone", "email", "ssn", "hsid",
        "line", "city", "pin", "program", "source", "true_id"]
with open("data/generated_members_v2.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=cols)
    writer.writeheader()
    writer.writerows(rows)

print(f"{len(people)} real people -> {len(rows)} records "
      f"({len(rows) - len(people)} duplicates, {twins} twins)")
