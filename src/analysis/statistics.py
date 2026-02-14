print("Statistics module loaded successfully")
import json
import re
from pathlib import Path
from collections import defaultdict

import pandas as pd

# ---------
# CONFIG
# ---------
INPUT_JSONL = Path("data/raw/Steam_Reviews_Raw.jsonl")
OUTPUT_SUMMARY_CSV = Path("data/processed/corpus_summary_by_game.csv")

# Simple tokenizer: keeps words/numbers, splits on non-alphanumerics
TOKEN_RE = re.compile(r"[A-Za-z0-9']+")


def tokenize(text: str):
    # Lowercase for consistent vocab counting
    return [t.lower() for t in TOKEN_RE.findall(text)]


def main():
    if not INPUT_JSONL.exists():
        raise FileNotFoundError(f"Cannot find input file: {INPUT_JSONL.resolve()}")

    total_records = 0
    total_words = 0
    vocab = set()

    # Overall sentiment counts
    total_pos = 0
    total_neg = 0

    # Per-game accumulators
    # Key by (appid, game_name, genre)
    game_stats = defaultdict(lambda: {
        "records": 0,
        "words": 0,
        "pos": 0,
        "neg": 0
    })

    # Optional: track how many lines failed JSON parsing (should be 0)
    bad_lines = 0

    with INPUT_JSONL.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue

            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                bad_lines += 1
                continue

            # Pull required fields (defensive defaults)
            text = (obj.get("review_text") or "").strip()
            appid = obj.get("appid")
            game_name = obj.get("game_name") or "UNKNOWN"
            genre = obj.get("genre") or "UNKNOWN"
            steam_vote = obj.get("Steam_Vote")  # True/False

            # If a record somehow has no text, skip it for word/vocab stats
            if not text:
                continue

            tokens = tokenize(text)
            wc = len(tokens)

            # Update overall stats
            total_records += 1
            total_words += wc
            vocab.update(tokens)

            # Update sentiment totals
            # Only count if Steam_Vote is actually boolean
            if steam_vote is True:
                total_pos += 1
            elif steam_vote is False:
                total_neg += 1

            # Update per-game stats
            key = (appid, game_name, genre)
            game_stats[key]["records"] += 1
            game_stats[key]["words"] += wc
            if steam_vote is True:
                game_stats[key]["pos"] += 1
            elif steam_vote is False:
                game_stats[key]["neg"] += 1

    # Print core corpus statistics
    print("\n=== CORPUS OVERALL STATS ===")
    print(f"Input file: {INPUT_JSONL}")
    print(f"Valid records counted: {total_records}")
    print(f"Total words: {total_words}")
    print(f"Total types (unique tokens): {len(vocab)}")
    print(f"Positive reviews: {total_pos}")
    print(f"Negative reviews: {total_neg}")
    if bad_lines > 0:
        print(f"[WARN] Bad JSON lines skipped: {bad_lines}")

    # Build a per-game summary table
    rows = []
    for (appid, game_name, genre), s in game_stats.items():
        rec = s["records"]
        words = s["words"]
        pos = s["pos"]
        neg = s["neg"]
        avg_len = (words / rec) if rec else 0.0
        pos_rate = (pos / (pos + neg)) if (pos + neg) else None

        rows.append({
            "appid": appid,
            "game_name": game_name,
            "genre": genre,
            "records": rec,
            "total_words": words,
            "avg_words_per_review": round(avg_len, 2),
            "pos_count": pos,
            "neg_count": neg,
            "pos_rate": round(pos_rate, 4) if pos_rate is not None else None
        })

    df = pd.DataFrame(rows).sort_values(by="records", ascending=False)

    print("\n=== PER-GAME SUMMARY (Top to Bottom) ===")
    # Print a readable subset to console
    if not df.empty:
        print(df[["game_name", "genre", "records", "avg_words_per_review", "pos_count", "neg_count", "pos_rate"]].to_string(index=False))
    else:
        print("[INFO] No game stats computed.")

    # Save summary CSV (useful for report)
    OUTPUT_SUMMARY_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_SUMMARY_CSV, index=False)
    print(f"\nSaved per-game summary CSV to: {OUTPUT_SUMMARY_CSV.resolve()}")


if __name__ == "__main__":
    main()
