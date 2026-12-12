from load_members import load
from resolve import resolve

if __name__ == "__main__":
    print("=== 1. LOAD ===")
    load("data/members.csv")
    print("\n=== 2. RESOLVE ===")
    resolve()