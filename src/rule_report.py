"""How good is each rule on its own? Checks every SAME_AS link against the answer key."""
import csv
from collections import defaultdict


def rule_report(links, csv_path, samples=3):
    truth, names = {}, {}
    with open(csv_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            truth[r["member_id"]] = r["true_id"]
            names[r["member_id"]] = f"{r['name']} ({r['dob']})"

    stats = defaultdict(lambda: {"links": 0, "correct": 0, "wrong": []})
    for (a, b), rule in links.items():
        s = stats[rule]
        s["links"] += 1
        if truth[a] == truth[b]:
            s["correct"] += 1
        else:
            s["wrong"].append(f"{names[a]}  <->  {names[b]}")

    print(f"\n{'Rule':<20} {'Links':>6} {'Correct':>8} {'Precision':>10}")
    for rule, s in stats.items():
        precision = s["correct"] / s["links"] if s["links"] else 0
        print(f"{rule:<20} {s['links']:>6} {s['correct']:>8} {precision:>9.1%}")
        for w in s["wrong"][:samples]:
            print(f"    wrong: {w}")
