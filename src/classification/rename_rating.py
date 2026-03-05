import json

INPUT_FILE  = "data/eval_labelled_combined.jsonl"
OUTPUT_FILE = "data/eval_labelled_combined.jsonl"  # overwrites in place

updated = []
with open(INPUT_FILE, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        r["agreed_rating"] = r.get("joey_score")
        updated.append(r)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    for r in updated:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"Added 'agreed_rating' to {len(updated)} records.")