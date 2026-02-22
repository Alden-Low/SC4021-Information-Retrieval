from itertools import count
import json
from pathlib import Path
from datetime import datetime, timezone
# from matplotlib import text
import requests

INPUT_JSONL = Path("data.jsonl")  
SOLR_UPDATE = "http://localhost:8983/solr/steam/update"
BATCH_SIZE = 500

def epoch_to_iso_z(ts):
    if ts is None:
        return None
    try:
        return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception:
        return None

import re

STOPWORDS = {
    "a","about","above","after","again","against","all","am","an","and","any",
    "are","aren","as","at","be","because","been","before","being","below",
    "between","both","but","by","can","cannot","could","couldn","did","didn",
    "do","does","doesn","doing","don","down","during","each","few","for",
    "from","further","had","hadn","has","hasn","have","haven","having","he",
    "her","here","hers","herself","him","himself","his","how","i","if",
    "in","into","is","isn","it","its","itself","just","ll","m","ma",
    "me","mightn","more","most","mustn","my","myself","needn","no","nor",
    "not","now","o","of","off","on","once","only","or","other","our",
    "ours","ourselves","out","over","own","re","s","same","shan","she",
    "should","shouldn","so","some","such","t","than","that","the","their",
    "theirs","them","themselves","then","there","these","they","this",
    "those","through","to","too","under","until","up","very","was","wasn",
    "we","were","weren","what","when","where","which","while","who",
    "whom","why","will","with","won","would","wouldn","you","your",
    "yours","yourself","yourselves", "game","games","fun","play","playing","played",
    "really","good","great","like","get","got","make","makes","made",
    "time","people","thing","things","one","also","even","much",
    "still","im","ive","cant","dont","didnt","doesnt","wont"
}

def make_tokens(text, max_tokens: int = 50):
    if not text:
        return []
    if not isinstance(text, str):
        text = str(text)

    # include digits, allow len>=2
    words = re.findall(r"[a-z0-9]{3,}", text.lower())
    seen = set()
    out = []
    for w in words:
        if w in STOPWORDS:
            continue
        if w in seen:
            continue
        seen.add(w)
        out.append(w)
        if len(out) >= max_tokens:
            break
    return out

def delete_all():
    r = requests.post(
        SOLR_UPDATE,
        params={"commit": "true", "wt": "json"},
        headers={"Content-Type": "application/json"},
        data=json.dumps({"delete": {"query": "*:*"}}),
        timeout=60,
    )
    r.raise_for_status()
    j = r.json()
    if j.get("responseHeader", {}).get("status", None) != 0:
        raise RuntimeError(f"Solr delete failed: {j}")

def post_batch(docs):
    r = requests.post(
        SOLR_UPDATE,
        params={"wt": "json"},
        headers={"Content-Type": "application/json"},
        data=json.dumps(docs, ensure_ascii=False).encode("utf-8"),
        timeout=60,
    )
    r.raise_for_status()

    j = r.json()
    status = j.get("responseHeader", {}).get("status", None)
    if status != 0:
        raise RuntimeError(f"Solr update failed: {j}")

def main():
    delete_all()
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
                "username": obj.get("username"),
                "steamid": str(obj.get("steamid")) if obj.get("steamid") is not None else None,
                "genre": obj.get("genre"),
                "language": obj.get("language"),
                "review_text": obj.get("review_text"),
                "review_tokens": make_tokens(obj.get("review_text")),
                "steam_vote": obj.get("Steam_Vote"),
                "playtime_minutes": obj.get("playtime_minutes"),
                "timestamp_created": epoch_to_iso_z(obj.get("timestamp_created")),
                "timestamp_updated": epoch_to_iso_z(obj.get("timestamp_updated")),
            }

            if count < 3:
                print("DEBUG review_id:", review_id)
                print("DEBUG snippet:", (obj.get("review_text") or "")[:120])
                print("DEBUG tokens:", doc["review_tokens"])

            batch.append(doc)

            if len(batch) >= BATCH_SIZE:
                post_batch(batch)
                count += len(batch)
                print(f"Indexed {count} documents...")
                batch = []

    if batch:
        post_batch(batch)
        count += len(batch)

    requests.get(SOLR_UPDATE, params={"commit": "true", "wt": "json"}).raise_for_status()    
    print(f"Finished indexing {count} documents!")

if __name__ == "__main__":
    main()