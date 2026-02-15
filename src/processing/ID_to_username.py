import json
import requests
from pathlib import Path
from time import sleep

API_KEY = "10569F75C6EF4CC84D7CD4B30A5D7433"

INPUT_PATH = Path("data/raw/Steam_Reviews_Raw.jsonl")
OUTPUT_MAPPING = Path("data/processed/ID_to_username.json")

BASE_URL = "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/"

BATCH_SIZE = 100
SLEEP_SECONDS = 1


def chunk_list(lst, size):
    for i in range(0, len(lst), size):
        yield lst[i:i + size]


def main():
    if not INPUT_PATH.exists():
        raise FileNotFoundError("Input JSONL not found.")

    steamids = set()

    # Collect unique steamids
    with INPUT_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            obj = json.loads(line)
            sid = obj.get("steamid")
            if sid:
                steamids.add(sid)

    steamids = list(steamids)
    print(f"Total unique steamids: {len(steamids)}")

    persona_map = {}

    for batch in chunk_list(steamids, BATCH_SIZE):
        ids_string = ",".join(batch)

        params = {
            "key": API_KEY,
            "steamids": ids_string
        }

        response = requests.get(BASE_URL, params=params)
        data = response.json()

        players = data.get("response", {}).get("players", [])

        for player in players:
            persona_map[player["steamid"]] = player.get("personaname")

        print(f"Processed batch of {len(batch)}")
        sleep(SLEEP_SECONDS)

    OUTPUT_MAPPING.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_MAPPING.open("w", encoding="utf-8") as f:
        json.dump(persona_map, f, indent=2)

    print("Persona mapping saved successfully.")

    IMPROVED_OUTPUT = Path("data/processed/Steam_Reviews_Improved.jsonl")

    with INPUT_PATH.open("r", encoding="utf-8") as infile, \
         IMPROVED_OUTPUT.open("w", encoding="utf-8") as outfile:

        for line in infile:
            obj = json.loads(line)
            sid = obj.get("steamid")

            obj["username"] = persona_map.get(sid)

            outfile.write(json.dumps(obj, ensure_ascii=False) + "\n")

    print("Improved dataset saved successfully.")

if __name__ == "__main__":
    main()
