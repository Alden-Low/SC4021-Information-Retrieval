# Information-Retrieval-project
SC4021 Information Retrieval Project on Steam game reviews 

**Requirements**
- Crawling
    - Python 3.10+
    - Internet connection
    - Steam Web API key

## Crawling
Install dependencies
```bash
pip install -r requirements.txt
```
### Module stucture
```
src/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── src/
│   ├── analysis/
│   │   └── statistics.py
│   ├── crawl/
│   │   └── Steam_scraper.py
│   └── processing/
│       ├── clean.py
│       └── ID_to_username.py
```

### Virtual environment setup
```bash
    python -m venv .venv\
    .\.venv\Scripts\Activate.ps1
```
### Steam API Key
    1. Log into steam
    2. Go to https://steamcommunity.com/dev/apikey
    3. Enter localhost as the domain
    4. copy generated key
    5. Replace API_KEY = "YOUR STEAM API KEY HERE" in src/processing/ID_to_username.py

### Excecution
#### 1. Crawl steam reviews
##### Run
```bash
python src/crawl/Steam_scraper.py
``` 
##### Output
    Output: data/raw/Steam_Reviews_Raw.jsonl

#### 2. Enrich reviewer username
##### Run
```bash
python src/processing/ID_to_username.py
```
##### Output
    Output:
        1. data/processed/ID_to_username.json
        2. data/processed/Steam_Reviews_Improved.jsonl

#### 3. Clean dataset
##### Run
```bash
python src/processing/clean.py
```
##### Output
    Output: data/processed/Steam_Reviews_Clean.jsonl

#### 4. Compute corpus statistics
##### Run
```bash
python src/analysis/statistics.py
```
##### Output
    Output: data/processed/corpus_summary_by_game.csv

## Alternative
**Alternatively**, the Steam_Reviews_Clean.jsonl found in data/processed can be taken and used for the later steps directly

## Indexing

UI:
```bash
cd src/website
npm install
npm run dev
```

Solr server:
```bash
docker compose up -d solr
docker compose run --rm solr-schema-setup
docker compose run --rm solr-indexer
```

## Classification

Two-stage sentiment classification system for Steam game reviews: **Subjectivity Detection** → **Polarity Classification**

### Classification Module Directory Structure

```
classification/
├── pipelines/              # Classification pipeline implementations
├── models/                 # Production models
├── evaluation/             # Evaluation scripts and test data
├── training/               # Training scripts and training data
├── utils/                  # Utility scripts for data processing
├── archive/                # Old versions and experimental results
├── data/                   # Active dataset directory (raw/processed)
└── bert.ipynb             # Root notebook (top-level)
```

### Quick Start

#### Run Production Pipeline

```bash
cd classification
python pipelines/model_pipeline_updated.py
```

#### Evaluate Latest Results

```bash
cd evaluation
python accuracy_test.py
```

### Pipelines

See `classification/pipelines/README.md` for detailed comparison of all approaches.

#### Active Pipeline: `model_pipeline_updated.py`

- **Subjectivity**: DistilBERT (fine-tuned in `models/bert_subjectivity/`)
- **Polarity**: Linear SVM on subjective reviews only
- **Input**: Review text from eval_labelled_combined.jsonl
- **Output**: JSON with sentiment labels (1=pos, 0=neutral, -1=neg)

#### Experimental Pipelines (in `classification/pipelines/`)

1. `ner_pipeline.py` - NER-based entity replacement
2. `absa_pipeline.py` - Aspect-Based Sentiment Analysis
3. `wsd_pipeline.py` - Word Sense Disambiguation
4. `senticnet_pipeline.py` - Knowledge base (SenticNet)
5. `stacked_ensemble_pipeline.py` - Ensemble methods

### Data

#### Training Data

- Location: `classification/training/data/train.jsonl`
- Used for: Fine-tuning BERT and training SVM models

#### Evaluation Data

- Location: `classification/evaluation/data/`
- Files:
  - `eval.jsonl` - Raw evaluation set
  - `eval_labelled_combined.jsonl` - Combined manual labels from annotators
  - `eval_labelled_alden.jsonl`, `eval_labelled_joey.jsonl` - Individual annotations
- Contains: Review text + manual sentiment labels

#### Test Arrays

- Location: `classification/evaluation/results/`
- `.npy` files for reproducible evaluation

### Utilities

Helper scripts in `classification/utils/`:

- `combine_sentiment_evals.py` - Merge different annotator labels
- `refine_eval.py` - Clean and validate evaluation data
- `manual_eval.py` - Generate manual evaluation interface
- `rename_rating.py` - Standardize rating fields

### Model Selection

**Best performers:**

- **Subjectivity**: DistilBERT (>95% accuracy)
- **Polarity**: Linear SVM (>90% accuracy on subjective reviews)

See `classification/evaluation/accuracy_test.py` for metrics.
