import json
from pathlib import Path
from datetime import datetime, timezone
import requests

INPUT_JSONL = Path("Steam_Reviews_Raw.jsonl")  # change if needed
SOLR_UPDATE = "http://localhost:8983/solr/steam/update"
BATCH_SIZE = 500

def epoch_to_iso_z(ts):
    if ts is None:
        return None
    try:
        return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception:
        return None

def post_batch(docs):
    r = requests.post(
        SOLR_UPDATE,
        params={"wt": "json"},
        headers={"Content-Type": "application/json"},
        data=json.dumps(docs, ensure_ascii=False).encode("utf-8"),
    )
    r.raise_for_status()

def main():
    batch = []
    count = 0

    with INPUT_JSONL.open("r", encoding="utf-8") as f:
        for line in f:
            obj = json.loads(line)

            review_id = str(obj.get("review_id"))
            if not review_id:
                continue

            doc = {
                "id": review_id,
                "review_id": review_id,
                "appid": obj.get("appid"),
                "game_name": obj.get("game_name"),
                "genre": obj.get("genre"),
                "language": obj.get("language"),
                "review_text": obj.get("review_text"),
                "steam_vote": obj.get("Steam_Vote"),
                "playtime_minutes": obj.get("playtime_minutes"),
                "timestamp_created": epoch_to_iso_z(obj.get("timestamp_created")),
                "timestamp_updated": epoch_to_iso_z(obj.get("timestamp_updated")),
            }

            batch.append(doc)

            if len(batch) >= BATCH_SIZE:
                post_batch(batch)
                count += len(batch)
                print(f"Indexed {count} documents...")
                batch = []

    if batch:
        post_batch(batch)
        count += len(batch)

    # Final commit
    requests.post(f"{SOLR_UPDATE}?commit=true")
    print(f"Finished indexing {count} documents.")

if __name__ == "__main__":
    main()