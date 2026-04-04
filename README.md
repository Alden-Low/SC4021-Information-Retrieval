# Information-Retrieval-project
SC4021 Information Retrieval Project on Steam game reviews 

**Requirements**
- Crawling
    - Python 3.10+
    - Internet connection
    - Steam Web API key

**Crawling**\
Install dependencies
pip install -r requirements.txt

- Virtual environment setup\
    python -m venv .venv\
    .\.venv\Scripts\Activate.ps1

- Steam API Key
    1. Log into steam
    2. Go to https://steamcommunity.com/dev/apikey
    3. Enter localhost as the domain
    4. copy generated key
    5. Replace API_KEY = "YOUR STEAM API KEY HERE" in src/processing/ID_to_username.py

- Excecution
    1. Crawl steam reviews\
    python src/crawl/Steam_scraper.py\
    Output: python src/crawl/Steam_scraper.py

    2. Enrich reviewer username\
    python src/processing/ID_to_username.py\
    Output:
        1. data/processed/ID_to_username.json
        2. data/processed/Steam_Reviews_Improved.jsonl

    3. Clean dataset\
    python src/processing/clean.py\
    Output: data/processed/Steam_Reviews_Clean.jsonl

    4. Compute corpus statistics\
    python src/analysis/statistics.py\
    Output: data/processed/corpus_summary_by_game.csv

**Alternatively**, the Steam_Reviews_Clean.jsonl found in data/processed can be taken and used for the later steps