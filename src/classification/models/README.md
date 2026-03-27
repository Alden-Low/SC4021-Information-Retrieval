# Models

## Production Models

This directory contains the best-performing models for production use.

### `bert_subjectivity/`

Fine-tuned DistilBERT model for **subjectivity classification** (subjective vs. objective).

**Details:**

- Model: DistilBertForSequenceClassification
- Task: Binary classification (0=Objective, 1=Subjective)
- Training data: Labeled reviews split into subjective/objective
- Usage: First stage of the two-stage pipeline

**Files:**

- `config.json` - Model configuration
- `model.safetensors` - Model weights
- `tokenizer.json` - Tokenizer vocabulary
- `tokenizer_config.json` - Tokenizer configuration

### `polarity_linear_svm_model.pkl`

Linear SVM model for **polarity classification** (positive vs. negative).

**Details:**

- Model: Linear SVM with sklearn
- Task: Binary classification (1=POSITIVE, -1=NEGATIVE)
- Input: Text features from subjective reviews only
- Training data: Labeled reviews with polarity sentiment
- Usage: Second stage of the two-stage pipeline

**Pipeline:**

1. Pass review through BERT subjectivity model
2. If classified as subjective (confidence >= threshold), pass to SVM for polarity
3. If objective, label as neutral (0)

## Experimental Results

Outputs from different pipeline experiments have been moved to `../archive/` for comparison and reference.
See archived files for results from:

- NER-based preprocessing (entity replacement)
- ABSA (Aspect-Based Sentiment Analysis)
- WSD (Word Sense Disambiguation)
- SenticNet knowledge base approach
- Stacked ensemble methods
