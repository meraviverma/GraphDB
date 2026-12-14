from loader_v2 import load
from resolver_v2 import resolve, load_config
from rule_report import rule_report
from evaluate import evaluate

CONFIG = "config/er_rules.json"
CSV = "data/generated_members_v2.csv"
RELOAD = True     # set to False after the first run: changing rules does not need a reload

if __name__ == "__main__":
    graph = load_config(CONFIG)["graph"]
    if RELOAD:
        print("=== 1. LOAD ===")
        load(CSV, CONFIG)
    print("\n=== 2. RESOLVE ===")
    links = resolve(CONFIG)
    print("\n=== 3. RULE REPORT ===")
    rule_report(links, CSV)
    print("\n=== 4. EVALUATE ===")
    evaluate(graph, CSV)
