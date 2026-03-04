import argparse
import json
import sys
from pathlib import Path


def load_jsonl(filepath):
    records = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                print(f"  Warning: Skipping malformed line {line_num} in {filepath}: {e}", file=sys.stderr)
    return records


def combine_evals(file1, file2, output, key="id", name1="evaluator1", name2="evaluator2",
                  score_field1="sentiment", score_field2=None):
    if score_field2 is None:
        score_field2 = score_field1

    print(f"Loading '{file1}' (score field: '{score_field1}') ...")
    records1 = load_jsonl(file1)
    print(f"  -> {len(records1)} records loaded.")

    print(f"Loading '{file2}' (score field: '{score_field2}') ...")
    records2 = load_jsonl(file2)
    print(f"  -> {len(records2)} records loaded.")

    # Validate scores
    valid_scores = {-1, 0, 1}
    for label, records, sf in [(name1, records1, score_field1), (name2, records2, score_field2)]:
        for r in records:
            if sf in r and r[sf] not in valid_scores:
                print(f"  Warning: [{label}] record '{r.get(key, '?')}' has "
                      f"unexpected score '{r[sf]}' (expected -1, 0, or 1).", file=sys.stderr)

    # Index file2 by key
    index2 = {}
    for r in records2:
        k = r.get(key)
        if k is None:
            print(f"  Warning: A record in '{file2}' is missing key field '{key}'. Skipping.", file=sys.stderr)
            continue
        index2[k] = r

    combined = []
    unmatched = []

    for r1 in records1:
        k = r1.get(key)
        if k is None:
            print(f"  Warning: A record in '{file1}' is missing key field '{key}'. Skipping.", file=sys.stderr)
            continue

        r2 = index2.get(k)
        if r2 is None:
            unmatched.append(k)
            continue

        # Start with all fields from r1 except its score field
        merged = {fk: fv for fk, fv in r1.items() if fk != score_field1}

        score1 = r1.get(score_field1)
        score2 = r2.get(score_field2)

        merged[f"{name1}_score"] = score1
        merged[f"{name2}_score"] = score2
        merged["agreement"] = score1 == score2

        # Carry over extra fields from r2 not already present
        for fk, fv in r2.items():
            if fk not in merged and fk != score_field2 and fk != key:
                merged[f"{name2}_{fk}"] = fv

        combined.append(merged)

    # Write output
    out_path = Path(output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for record in combined:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    if combined:
        scores1 = [r[f"{name1}_score"] for r in combined]
        scores2 = [r[f"{name2}_score"] for r in combined]

        # Cohen's Kappa = (p_o - p_e) / (1 - p_e)
        # p_o: observed agreement rate
        # p_e: expected agreement rate by chance
        categories = [-1, 0, 1]
        n = len(combined)
        p_o = sum(s1 == s2 for s1, s2 in zip(scores1, scores2)) / n
        p_e = sum(
            (scores1.count(c) / n) * (scores2.count(c) / n)
            for c in categories
        )
        kappa = (p_o - p_e) / (1 - p_e) if p_e < 1 else 1.0

        print(f"  Observed agreement: {p_o * 100:.1f}%")
        print(f"  Cohen's Kappa:      {kappa:.4f}", end="  ")
        if kappa >= 0.8:
            print("(Almost perfect)")
        elif kappa >= 0.6:
            print("(Substantial)")
        elif kappa >= 0.4:
            print("(Moderate)")
        elif kappa >= 0.2:
            print("(Fair)")
        else:
            print("(Slight or worse)")

def main():
    parser = argparse.ArgumentParser(description="Combine two sentiment evaluation JSONL files into one.")
    parser.add_argument("--file1",        required=True,             help="Path to first evaluator's JSONL file")
    parser.add_argument("--file2",        required=True,             help="Path to second evaluator's JSONL file")
    parser.add_argument("--output",       required=True,             help="Path for the combined output JSONL file")
    parser.add_argument("--key",          default="review_id",              help="Field used to match records (default: 'id')")
    parser.add_argument("--name1",        default="joey",      help="Label for first evaluator (default: 'evaluator1')")
    parser.add_argument("--name2",        default="alden",      help="Label for second evaluator (default: 'evaluator2')")
    parser.add_argument("--score-field1", default="rating_joey",       help="Score field name in file1 (default: 'sentiment')")
    parser.add_argument("--score-field2", default="rating_alden",              help="Score field name in file2 (default: same as --score-field1)")

    args = parser.parse_args()
    combine_evals(
        file1=args.file1, 
        file2=args.file2, 
        output=args.output,
        key=args.key, 
        name1=args.name1, 
        name2=args.name2,
        score_field1=args.score_field1, 
        score_field2=args.score_field2,
    )


if __name__ == "__main__":
    main()
