# Classification Module

Two-stage sentiment classification system for Steam game reviews: **Subjectivity Detection** → **Polarity Classification**

## Directory Structure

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

## Quick Start

### Run Production Pipeline

```bash
cd classification
python pipelines/model_pipeline_updated.py
```

### Evaluate Latest Results

```bash
cd evaluation
python accuracy_test.py
```

## Pipelines

See `pipelines/README.md` for detailed comparison of all approaches.

### Active Pipeline: `model_pipeline_updated.py`

- **Subjectivity**: DistilBERT (fine-tuned in `models/bert_subjectivity/`)
- **Polarity**: Linear SVM on subjective reviews only
- **Input**: Review text from eval_labelled_combined.jsonl
- **Output**: JSON with sentiment labels (1=pos, 0=neutral, -1=neg)

### Experimental Pipelines (in `pipelines/`)

1. `ner_pipeline.py` - NER-based entity replacement
2. `absa_pipeline.py` - Aspect-Based Sentiment Analysis
3. `wsd_pipeline.py` - Word Sense Disambiguation
4. `senticnet_pipeline.py` - Knowledge base (SenticNet)
5. `stacked_ensemble_pipeline.py` - Ensemble methods

## Data

### Training Data

- Location: `training/data/train.jsonl`
- Used for: Fine-tuning BERT and training SVM models

### Evaluation Data

- Location: `evaluation/data/`
- Files:
  - `eval.jsonl` - Raw evaluation set
  - `eval_labelled_combined.jsonl` - Combined manual labels from annotators
  - `eval_labelled_alden.jsonl`, `eval_labelled_joey.jsonl` - Individual annotations
- Contains: Review text + manual sentiment labels

### Test Arrays

- Location: `evaluation/results/`
- `.npy` files for reproducible evaluation

## Utilities

Helper scripts in `utils/`:

- `combine_sentiment_evals.py` - Merge different annotator labels
- `refine_eval.py` - Clean and validate evaluation data
- `manual_eval.py` - Generate manual evaluation interface
- `rename_rating.py` - Standardize rating fields

## Model Selection

**Best performers:**

- **Subjectivity**: DistilBERT (>95% accuracy)
- **Polarity**: Linear SVM (>90% accuracy on subjective reviews)

See `evaluation/accuracy_test.py` for metrics.

## Archive

Old versions and experimental outputs:

- `archive/model_pipeline.py` - Original pipeline version
- `archive/deprecated_models/` - Earlier SVM/NB variants
- `archive/` - Pipeline outputs from all experiments

---

**Last Updated**: 2026-03-27
**Status**: Production-ready (two-stage approach)
**Owner**: Team experimenting with different sentiment analysis approaches
