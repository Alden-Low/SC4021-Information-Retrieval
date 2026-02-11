import json
import time
import random
from pathlib import Path
from typing import Dict, Any, List, Optional

import requests

# ----------------------------
# CONFIG
# ----------------------------
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

OUTPUT_RAW = Path("data/raw/Steam_Reviews_Raw.jsonl")

MIN_WORDS = 10
LANGUAGE = "english"     # Steam API accepts "english" or "all"
FILTER = "all"           # "all" for all-time, "recent" for recent
REVIEWS_PER_GAME = 3000  # EXACT target per game

SLEEP_SECONDS = 1.0      # polite rate limiting
MAX_RETRIES = 5
TIMEOUT_SECONDS = 30


GAMES = [
    {"appid": 2807960, "game_name": "Battlefield 6",       "genre": "FPS"},
    {"appid": 949230,  "game_name": "Cities: Skylines II", "genre": "Simulation"},
    {"appid": 2669320, "game_name": "EA Sports FC 25",     "genre": "Sports"},
    {"appid": 1245620, "game_name": "Elden Ring",          "genre": "RPG"},
    {"appid": 289070,  "game_name": "Civilization VI",     "genre": "Strategy"},
]


BASE_URL = "https://store.steampowered.com/appreviews/{appid}"


def word_count(text: str) -> int:
    return len(text.strip().split())


def fetch_reviews_page(appid: int, cursor: str) -> Dict[str, Any]:
    params = {
        "json": 1,
        "cursor": cursor,
        "num_per_page": 100,
        "filter": FILTER,
        "language": LANGUAGE,
        "purchase_type": "all",
        "review_type": "all",
    }

    url = BASE_URL.format(appid=appid)

    last_err: Optional[Exception] = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT_SECONDS)

            # Handle rate limiting explicitly
            if r.status_code == 429:
                wait_s = 15 + attempt * 5
                print(f"[WARN] 429 rate limit for appid={appid}. Sleeping {wait_s}s then retrying...")
                time.sleep(wait_s)
                continue

            r.raise_for_status()

            # Ensure it's JSON
            ctype = (r.headers.get("Content-Type") or "").lower()
            if "application/json" not in ctype:
                raise RuntimeError(f"Non-JSON response content-type={ctype}, status={r.status_code}")

            try:
                data = r.json()
            except ValueError as e:
                raise RuntimeError(f"JSON decode failed (status={r.status_code})") from e

            if data.get("success") != 1:
                raise RuntimeError(f"Steam API returned success={data.get('success')}")

            return data

        except Exception as e:
            last_err = e
            sleep_time = min(2 ** attempt, 20) + random.random()
            print(f"[WARN] Fetch failed (attempt {attempt}/{MAX_RETRIES}) appid={appid}: {e}")
            time.sleep(sleep_time)

    raise RuntimeError(f"Failed to fetch reviews for appid={appid} after {MAX_RETRIES} retries: {last_err}")


def ensure_parent_dir(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def append_jsonl(path: Path, obj: Dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def crawl_game(game: Dict[str, Any], out_path: Path) -> int:
    """
    Crawl exactly REVIEWS_PER_GAME valid reviews for one game and append to JSONL.
    Valid means: english, >= MIN_WORDS, has review_id, non-empty review text.
    Dedup by review_id for safety.
    """
    appid = int(game["appid"])
    game_name = str(game["game_name"])
    genre = str(game["genre"])

    cursor = "*"
    collected = 0
    seen_review_ids = set()

    print(f"\n=== Crawling {game_name} (appid={appid}, genre={genre}) ===")

    while collected < REVIEWS_PER_GAME:
        data = fetch_reviews_page(appid, cursor)
        cursor = data.get("cursor", cursor)

        reviews: List[Dict[str, Any]] = data.get("reviews", [])
        if not reviews:
            print("[INFO] No more reviews returned by Steam.")
            break

        for rv in reviews:
            if collected >= REVIEWS_PER_GAME:
                break

            review_id = rv.get("recommendationid")
            text = (rv.get("review") or "").strip()
            lang = (rv.get("language") or "").strip().lower()

            # Basic validity checks
            if not review_id or not text:
                continue
            if lang != "english":
                continue
            if word_count(text) < MIN_WORDS:
                continue
            if review_id in seen_review_ids:
                continue

            seen_review_ids.add(review_id)

            record = {
                "appid": appid,
                "game_name": game_name,
                "genre": genre,
                "language": lang,
                "review_id": str(review_id),
                "review_text": text,
                "Steam_Vote": bool(rv.get("voted_up")),  # True=positive, False=negative
                "playtime_minutes": rv.get("author", {}).get("playtime_forever"),
                "timestamp_created": rv.get("timestamp_created"),
                "timestamp_updated": rv.get("timestamp_updated"),
            }

            append_jsonl(out_path, record)
            collected += 1

        print(f"[PROGRESS] {game_name}: {collected}/{REVIEWS_PER_GAME} valid reviews collected")
        time.sleep(SLEEP_SECONDS)

    print(f"[DONE] {game_name}: collected {collected} valid reviews")
    return collected


def main():
    ensure_parent_dir(OUTPUT_RAW)

    # Optional: start fresh each run (comment out if you want to append)
    if OUTPUT_RAW.exists():
        print(f"[INFO] Output exists: {OUTPUT_RAW}. Appending to it.")
        print("[INFO] If you want a fresh run, delete the file first.")

    total = 0
    for game in GAMES:
        total += crawl_game(game, OUTPUT_RAW)

    print(f"\n✅ Finished crawling. Total valid reviews collected: {total}")
    print(f"Raw JSONL saved to: {OUTPUT_RAW.resolve()}")


if __name__ == "__main__":
    main()
