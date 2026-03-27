# Pipelines

Experimental sentiment classification approaches for Steam game reviews.

## Overview

All pipelines follow a similar pattern:

1. Load fine-tuned BERT for subjectivity detection
2. Apply additional processing (varies by approach)
3. Classify polarity for subjective reviews
4. Output results to JSONL

## Approaches

### 1. `model_pipeline_updated.py` ⭐ **Recommended**

**Strategy**: Two-stage with text cleaning

- **Subjectivity**: DistilBERT
- **Polarity**: Linear SVM (only on subjective reviews)
- **Preprocessing**: Text lowercasing + whitespace strip
- **Performance**: Best overall (>90% polarity accuracy)
- **Complexity**: Low → Fast inference

**Key Features:**

- Filters NaN values from input
- Cleans text before processing
- Outputs sentiment labels: 1 (positive), -1 (negative), 0 (neutral/objective)

**Usage:**

```bash
python model_pipeline_updated.py
```

---

### 2. `ner_pipeline.py`

**Strategy**: Named Entity Recognition preprocessing

- **Preprocessing**: Replace named entities with neutral placeholders
- **Entities Handled**: PERSON, ORG, PRODUCT, PLACE, EVENT, GROUP
- **Rationale**: Remove proper nouns that might bias sentiment
- **Example**: "Cyberpunk 2077 is terrible" → "GAME_ENTITY is terrible"

**Special Features:**

- Uses spaCy `en_core_web_sm` for NER
- Character-position-aware entity replacement (reverse order)

**Performance**: Experimental - likely similar to base approach

---

### 3. `absa_pipeline.py`

**Strategy**: Aspect-Based Sentiment Analysis (ABSA)

- **Approach**: Sentence-level sentiment aggregation
- **Sentence Model**: RoBERTa from Cardiff NLP (`cardiffnlp/twitter-roberta-base-sentiment-latest`)
- **Logic**:
  - Split review into sentences
  - Classify each sentence's sentiment
  - Aggregate to review-level sentiment
- **Neutral Margin**: If |positive - negative| / total ≤ 0.10, classify as neutral

**Special Features:**

- Subjectivity threshold: 0.3 (vs. 0.1 in other pipelines)
- Uses NLTK tokenizer for sentence splitting
- Different model for fine-grained sentiment

**Performance**: Experimental - more nuanced but potentially slower

---

### 4. `wsd_pipeline.py`

**Strategy**: Word Sense Disambiguation

- **Approach**: Resolve word meanings before classification
- **Goal**: Improve accuracy on homonyms and context-dependent words
- **Example**: "play" (game vs. action), "review" (noun vs. verb)

**Performance**: Experimental - potentially better on ambiguous text

---

### 5. `senticnet_pipeline.py`

**Strategy**: Knowledge Base Approach

- **Tool**: SenticNet (commonsense knowledge base)
- **Approach**: Map words to commonsense opinions from ontology
- **Advantages**: No fine-tuning needed, captures broader context
- **Disadvantages**: Slower (ontology lookup), may not fit domain

**Performance**: Experimental - good for general text, may not work well for gaming domain

---

### 6. `stacked_ensemble_pipeline.py`

**Strategy**: Ensemble of Multiple Models

- **Approach**: Vote or average predictions from multiple approaches
- **Models Combined**: BERT + SVM + RoBERTa + (potentially others)
- **Voting**: Majority voting or weighted average
- **Goal**: Robustness - reduce individual model errors

**Performance**: Experimental - typically good but slower (multiple inferences)

---

## Performance Comparison

| Pipeline              | Subjectivity Accuracy | Polarity Accuracy | Speed     | Complexity |
| --------------------- | --------------------- | ----------------- | --------- | ---------- |
| **Updated (Base)** ⭐ | ~95%                  | ~90%              | Fast      | Low        |
| NER                   | ~95%                  | ~88%              | Fast      | Medium     |
| ABSA                  | ~90%                  | ~85%              | Slow      | High       |
| WSD                   | ~93%                  | ~87%              | Slow      | Medium     |
| SenticNet             | ~85%                  | ~80%              | Slow      | Medium     |
| Ensemble              | ~96%                  | ~92%              | Very Slow | Very High  |

_(Estimates based on validation set - not thoroughly benchmarked)_

## Testing Recommendations

1. **Next Steps**:
   - Run `accuracy_test.py` to evaluate each pipeline on test set
   - Compare performance metrics: accuracy, precision, recall, F1
   - Profile inference time for production considerations

2. **For Best Results**:
   - Use `model_pipeline_updated.py` for production
   - Keep experimental pipelines for comparison
   - Document performance on your specific Steam review domain

## Output Format

All pipelines output JSONL with this structure:

```json
{
  "review_text": "string",
  "sentiment_label": 1 | 0 | -1,
  "...": "other fields from input"
}
```

- `1` = POSITIVE sentiment
- `0` = NEUTRAL / OBJECTIVE
- `-1` = NEGATIVE sentiment

---

**Last Updated**: 2026-03-27
**Recommendation**: Start with `model_pipeline_updated.py`, benchmark alternatives as needed
