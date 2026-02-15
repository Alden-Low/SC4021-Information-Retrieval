import json
import re
from pathlib import Path

INPUT_PATH = Path("data/processed/Steam_Reviews_Improved.jsonl")   # improved input
OUTPUT_PATH = Path("data/processed/Steam_Reviews_Clean.jsonl")     # clean output

MIN_ENGLISH_RATIO = 0.80  # adjust if needed (0.70–0.85 typical)

def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()

def english_ratio(text: str) -> float:
    if not text:
        return 0.0
    total = len(text)
    ascii_chars = sum(1 for c in text if c.isascii())
    return ascii_chars / total

def main():
    if not INPUT_PATH.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT_PATH.resolve()}")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    seen_review_ids = set()

    total = 0
    kept = 0
    removed_dup = 0
    removed_empty = 0
    removed_lang = 0
    bad_json = 0

    with INPUT_PATH.open("r", encoding="utf-8") as infile, OUTPUT_PATH.open("w", encoding="utf-8") as outfile:
        for line in infile:
            total += 1
            line = line.strip()
            if not line:
                continue

            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                bad_json += 1
                continue

            review_id = obj.get("review_id")
            text = (obj.get("review_text") or "").strip()

            if not review_id:
                # If no review_id, cannot dedup reliably; drop it.
                removed_dup += 1
                continue

            if review_id in seen_review_ids:
                removed_dup += 1
                continue
            seen_review_ids.add(review_id)

            if not text:
                removed_empty += 1
                continue

            if english_ratio(text) < MIN_ENGLISH_RATIO:
                removed_lang += 1
                continue

            obj["review_text"] = normalize_whitespace(text)

            outfile.write(json.dumps(obj, ensure_ascii=False) + "\n")
            kept += 1

    print("\n=== Overall cleaning ===")
    print(f"Input records (lines): {total}")
    print(f"Kept: {kept}")
    print(f"Removed duplicates/missing-id: {removed_dup}")
    print(f"Removed empty: {removed_empty}")
    print(f"Removed non-English (ratio<{MIN_ENGLISH_RATIO}): {removed_lang}")
    print(f"Bad JSON lines skipped: {bad_json}")
    print(f"\nClean file saved to: {OUTPUT_PATH.resolve()}")

if __name__ == "__main__":
    main()
