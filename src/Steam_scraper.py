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
LANGUAGE = "english"
FILTER = "recent"           
REVIEWS_PER_GAME = 3000

SLEEP_SECONDS = 1.0
MAX_RETRIES = 5
TIMEOUT_SECONDS = 30

GAMES = [
    {"appid": 1172620, "game_name": "Sea of thieves",      "genre": "Adventure"},
    {"appid": 2807960, "game_name": "Battlefield 6",       "genre": "FPS"},
    {"appid": 1245620, "game_name": "Elden Ring",          "genre": "RPG"},
    {"appid": 949230,  "game_name": "Cities: Skylines II", "genre": "Simulation"},
    {"appid": 2669320, "game_name": "EA Sports FC 25",     "genre": "Sports"},
    {"appid": 289070,  "game_name": "Civilization VI",     "genre": "Strategy"},
]

BASE_URL = "https://store.steampowered.com/appreviews/{appid}"


def word_count(text: str) -> int:
    return len(text.strip().split())


def fetch_reviews_page(appid: int, cursor: str) -> Dict[str, Any]:
    """
    Fetch one page of reviews from Steam API
    
    FIXES APPLIED:
    1. Better error handling for cursor issues
    2. Explicit validation of response structure
    3. More informative error messages
    """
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

            # ================================================================
            # FIX #1: Better validation of API response
            # ================================================================
            # WHY: Sometimes success=2 means "end of results" not an error
            success = data.get("success")
            if success not in (1, 2):  # 1=more results, 2=end of results
                raise RuntimeError(f"Steam API returned success={success}")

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
    
    MAJOR FIXES APPLIED:
    1. Better cursor handling
    2. Detection of "end of reviews"
    3. Fallback strategies when target not reached
    4. More detailed progress reporting
    """
    appid = int(game["appid"])
    game_name = str(game["game_name"])
    genre = str(game["genre"])

    cursor = "*"  # Always start fresh with asterisk
    collected = 0
    seen_review_ids = set()
    
    # ========================================================================
    # FIX #2: Track pagination issues
    # ========================================================================
    # WHY: Helps us understand when we're stuck
    pages_fetched = 0
    consecutive_empty_pages = 0
    MAX_EMPTY_PAGES = 3  # Stop after 3 empty pages in a row

    print(f"\n=== Crawling {game_name} (appid={appid}, genre={genre}) ===")

    while collected < REVIEWS_PER_GAME:
        # ====================================================================
        # FIX #3: Detect stuck pagination early
        # ====================================================================
        if consecutive_empty_pages >= MAX_EMPTY_PAGES:
            print(f"[WARN] Stopping early: {consecutive_empty_pages} consecutive empty pages")
            print(f"[WARN] Game likely has fewer than {REVIEWS_PER_GAME} valid reviews available")
            break

        try:
            data = fetch_reviews_page(appid, cursor)
        except RuntimeError as e:
            print(f"[ERROR] Failed to fetch page: {e}")
            break

        pages_fetched += 1
        
        # ====================================================================
        # FIX #4: Check for end-of-results signal from Steam
        # ====================================================================
        # WHY: success=2 explicitly means "no more reviews"
        success = data.get("success", 0)
        if success == 2:
            print(f"[INFO] Steam API indicates no more reviews available (success=2)")
            break

        # ====================================================================
        # FIX #5: Validate cursor progression
        # ====================================================================
        # WHY: If cursor doesn't change, we're stuck in a loop
        old_cursor = cursor
        new_cursor = data.get("cursor", "")
        
        # Steam returns cursor="*" when there are no more results
        if not new_cursor or new_cursor == "*":
            print(f"[INFO] Cursor exhausted (cursor={new_cursor})")
            break
        
        cursor = new_cursor
        
        # SAFETY CHECK: If cursor didn't change, we're stuck
        if cursor == old_cursor and old_cursor != "*":
            print(f"[WARN] Cursor not advancing (stuck at: {cursor[:50]}...)")
            consecutive_empty_pages += 1
        else:
            consecutive_empty_pages = 0  # Reset on successful progression

        # ====================================================================
        # PROCESS REVIEWS
        # ====================================================================
        reviews: List[Dict[str, Any]] = data.get("reviews", [])
        
        if not reviews:
            print(f"[INFO] Empty review batch (page {pages_fetched})")
            consecutive_empty_pages += 1
            time.sleep(SLEEP_SECONDS)
            continue
        
        # Reset empty page counter when we get results
        consecutive_empty_pages = 0
        
        valid_in_batch = 0  # Track how many valid reviews in this batch
        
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
                "Steam_Vote": bool(rv.get("voted_up")),
                "playtime_minutes": rv.get("author", {}).get("playtime_forever"),
                "timestamp_created": rv.get("timestamp_created"),
                "timestamp_updated": rv.get("timestamp_updated"),
            }

            append_jsonl(out_path, record)
            collected += 1
            valid_in_batch += 1

        # ====================================================================
        # FIX #6: Better progress reporting
        # ====================================================================
        # WHY: Helps you see if you're making progress or stuck
        print(f"[PROGRESS] {game_name}: {collected}/{REVIEWS_PER_GAME} "
              f"(page {pages_fetched}, +{valid_in_batch} this batch, "
              f"total seen: {len(seen_review_ids)})")
        
        time.sleep(SLEEP_SECONDS)

    # ========================================================================
    # FIX #7: Report why we stopped
    # ========================================================================
    if collected < REVIEWS_PER_GAME:
        print(f"[WARN] Only collected {collected}/{REVIEWS_PER_GAME} reviews for {game_name}")
        print(f"[WARN] This game likely doesn't have enough valid English reviews with {MIN_WORDS}+ words")
        print(f"[WARN] Total reviews seen (including invalid): {len(seen_review_ids)}")
    else:
        print(f"[DONE] {game_name}: collected {collected} valid reviews")
    
    return collected


def main():
    ensure_parent_dir(OUTPUT_RAW)

    if OUTPUT_RAW.exists():
        print(f"[INFO] Output exists: {OUTPUT_RAW}. Appending to it.")
        print("[INFO] If you want a fresh run, delete the file first.")

    total = 0
    successful_games = 0
    
    for idx, game in enumerate(GAMES, 1):
        print(f"\n{'='*70}")
        print(f"Game {idx}/{len(GAMES)}")
        print(f"{'='*70}")
        
        collected = crawl_game(game, OUTPUT_RAW)
        total += collected
        
        if collected >= REVIEWS_PER_GAME:
            successful_games += 1

    print(f"\n{'='*70}")
    print(f"✅ Finished crawling")
    print(f"{'='*70}")
    print(f"Total valid reviews collected: {total}")
    print(f"Games with full quota: {successful_games}/{len(GAMES)}")
    print(f"Raw JSONL saved to: {OUTPUT_RAW.resolve()}")


if __name__ == "__main__":
    main()