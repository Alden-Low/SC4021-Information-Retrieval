import json

INPUT_FILE = "../evaluation/data/eval_labelled_joey.jsonl"

seen = set()
kept = []
total = 0

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        record = json.loads(line)
        total += 1
        rid = record["review_id"]
        if rid not in seen:
            seen.add(rid)
            kept.append(record)

with open(INPUT_FILE, "w", encoding="utf-8") as f:
    for record in kept:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

print(f"Total records:      {total}")
print(f"Duplicates removed: {total - len(kept)}")
print(f"Records remaining:  {len(kept)}")