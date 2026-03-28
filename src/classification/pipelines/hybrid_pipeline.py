"""
HYBRID PIPELINE
==============

Combines NER + SVM with fallback ABSA sentence-level voting.

Strategy:
1. Primary: NER preprocessing + SVM polarity (70.2% accuracy baseline)
2. Secondary: For low-confidence SVM predictions, use ABSA sentence voting
3. Override: If ABSA strongly disagrees with low-confidence SVM, use ABSA

Benefits:
- Leverages NER's strong overall performance (70.2%)
- Uses ABSA's strength at objective detection where NER struggles
- Validates uncertain predictions with independent voting mechanism
"""

import time
import io
import pandas as pd
import numpy as np
import torch
import joblib
import spacy
from transformers import DistilBertForSequenceClassification, DistilBertTokenizer, pipeline
import nltk

nltk.download('punkt', quiet=True)
nltk.download('punkt_tab', quiet=True)
from nltk.tokenize import sent_tokenize


INPUT_FILE = "../evaluation/data/eval_labelled_combined.jsonl"
OUTPUT_FILE = "../evaluation/results/hybrid_pipeline_output.jsonl"
TEXT_COLUMN = "review_text"

BERT_PATH = "../models/bert_subjectivity"
SVM_PATH = "../models/polarity_linear_svm_model.pkl"

# NER Settings
SUBJECTIVITY_THRESHOLD = 0.1

# SVM Confidence Settings
SVM_CONFIDENCE_THRESHOLD = 0.15
SVM_LOW_CONFIDENCE_THRESHOLD = 0.30  # Range for secondary validation

# ABSA Settings (for fallback validation)
SENTIMENT_MODEL = "cardiffnlp/twitter-roberta-base-sentiment-latest"
ABSA_NEUTRAL_MARGIN = 0.10

# Entity Placeholders for NER
ENTITY_PLACEHOLDERS = {
    "PERSON": "PERSON_ENTITY",
    "ORG": "ORG_ENTITY",
    "PRODUCT": "GAME_ENTITY",
    "WORK_OF_ART": "GAME_ENTITY",
    "GPE": "PLACE_ENTITY",
    "LOC": "PLACE_ENTITY",
    "FAC": "PLACE_ENTITY",
    "EVENT": "EVENT_ENTITY",
    "NORP": "GROUP_ENTITY",
}


def clean_text(s):
    s = s.lower()
    s = s.strip()
    return s


device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
device_id = 0 if torch.cuda.is_available() else -1

# Load models
print("Loading models...")
load_start = time.perf_counter()

tokenizer = DistilBertTokenizer.from_pretrained(BERT_PATH)
subjectivity_model = DistilBertForSequenceClassification.from_pretrained(BERT_PATH)
subjectivity_model.to(device)
subjectivity_model.eval()

pol_svm = joblib.load(SVM_PATH)

# Load spaCy NER model
nlp = spacy.load("en_core_web_sm")

# Load ABSA sentiment model for fallback
sentiment_pipe = pipeline(
    "text-classification",
    model=SENTIMENT_MODEL,
    device=device_id,
    truncation=True,
    max_length=512
)

load_end = time.perf_counter()
load_time = load_end - load_start
print(f"Model loading time: {load_time:.4f} s")


# ============================================================================
# BERT: Subjectivity Detection
# ============================================================================

def get_subjectivity_probs(texts, batch_size=16, max_length=256):
    """Returns BERT's subjectivity probability for each text."""
    all_probs = []

    for i in range(0, len(texts), batch_size):
        batch_texts = [str(x) for x in texts[i:i+batch_size]]

        enc = tokenizer(
            batch_texts,
            padding=True,
            truncation=True,
            max_length=max_length,
            return_tensors="pt"
        )

        enc.pop("token_type_ids", None)
        enc = {k: v.to(device) for k, v in enc.items()}

        with torch.no_grad():
            logits = subjectivity_model(**enc).logits
            probs = torch.softmax(logits, dim=1)
            all_probs.append(probs[:, 1].cpu().numpy())

    return np.concatenate(all_probs)


# ============================================================================
# NER: Entity Replacement
# ============================================================================

def ner_replace(text):
    """Replace named entities with neutral placeholders."""
    doc = nlp(text)
    result = text

    for ent in reversed(doc.ents):
        placeholder = ENTITY_PLACEHOLDERS.get(ent.label_, None)
        if placeholder:
            result = result[:ent.start_char] + placeholder + result[ent.end_char:]

    return result


# ============================================================================
# ABSA: Sentence-Level Voting (Fallback)
# ============================================================================

def get_sentence_sentiment(sentence):
    """Get sentiment for a single sentence using RoBERTa."""
    try:
        result = sentiment_pipe(sentence)
        label = result[0]['label'].lower()
        if 'pos' in label:
            return 'Positive'
        elif 'neg' in label:
            return 'Negative'
        else:
            return 'Neutral'
    except Exception:
        return 'Neutral'


def absa_polarity(text, neutral_margin=ABSA_NEUTRAL_MARGIN):
    """
    Score a review by sentence-level voting.
    Returns 1 (positive), -1 (negative), or 0 (neutral).
    """
    sentences = sent_tokenize(str(text))

    pos_count = 0
    neg_count = 0

    for sentence in sentences:
        label = get_sentence_sentiment(sentence)
        if label == 'Positive':
            pos_count += 1
        elif label == 'Negative':
            neg_count += 1

    total = pos_count + neg_count

    if total == 0:
        return 0  # no sentiment found

    diff = abs(pos_count - neg_count) / total
    if diff <= neutral_margin:
        return 0  # balanced/neutral
    elif pos_count > neg_count:
        return 1
    else:
        return -1


# ============================================================================
# HYBRID PIPELINE
# ============================================================================

# Load data
df = pd.read_json(INPUT_FILE, lines=True)
df = df.dropna(subset=[TEXT_COLUMN])
df[TEXT_COLUMN] = df[TEXT_COLUMN].apply(clean_text)
texts = df[TEXT_COLUMN].astype(str).tolist()
num_samples = len(texts)

pipeline_start = time.perf_counter()

# Stage 1: BERT subjectivity
print("\nStage 1: Subjectivity detection...")
bert_start = time.perf_counter()
subj_probs = get_subjectivity_probs(texts)
bert_end = time.perf_counter()
bert_time = bert_end - bert_start

sentiments = np.array([0] * num_samples, dtype=object)
confidence_scores_array = np.zeros(num_samples)
absa_fallback_count = 0

subjective_idx = np.where(subj_probs >= SUBJECTIVITY_THRESHOLD)[0]
subjective_texts = [texts[i] for i in subjective_idx]

# Stage 2: NER replacement on subjective reviews
print(f"\nStage 2: NER preprocessing on {len(subjective_texts)} subjective reviews...")
ner_start = time.perf_counter()
ner_texts = []
for idx, text in enumerate(subjective_texts):
    if idx % 100 == 0:
        print(f"  NER processing {idx+1}/{len(subjective_texts)}...")
    ner_texts.append(ner_replace(text))
ner_end = time.perf_counter()
ner_time = ner_end - ner_start

# Stage 3: SVM polarity with confidence scoring
print(f"\nStage 3: SVM polarity classification...")
svm_start = time.perf_counter()
if len(ner_texts) > 0:
    pol_preds = pol_svm.predict(ner_texts)
    confidence_scores = pol_svm.decision_function(ner_texts)

    for i, (pol, score) in zip(subjective_idx, zip(pol_preds, confidence_scores)):
        confidence_scores_array[i] = score
        
        # Apply SVM confidence threshold
        if abs(score) < SVM_CONFIDENCE_THRESHOLD:
            sentiments[i] = 0  # Low confidence -> neutral
        else:
            sentiments[i] = 1 if pol == "POSITIVE" else -1

svm_end = time.perf_counter()
svm_time = svm_end - svm_start

# Stage 4: ABSA Fallback Validation (for medium-confidence predictions)
print(f"\nStage 4: ABSA fallback validation for uncertain predictions...")
absa_start = time.perf_counter()

# Find medium-confidence predictions that could benefit from validation
medium_confidence_idx = [
    i for i in subjective_idx
    if 0 < abs(confidence_scores_array[i]) < SVM_LOW_CONFIDENCE_THRESHOLD
]

if medium_confidence_idx:
    print(f"  Found {len(medium_confidence_idx)} medium-confidence predictions...")
    print(f"  Running ABSA validation on {len(medium_confidence_idx)} reviews...")
    
    for idx_count, i in enumerate(medium_confidence_idx):
        if idx_count % 50 == 0:
            print(f"    ABSA validation {idx_count+1}/{len(medium_confidence_idx)}...")
        
        original_pred = sentiments[i]
        absa_pred = absa_polarity(texts[i])
        
        # Check if ABSA strongly disagrees with SVM
        # If ABSA classifies as neutral but SVM had weak polarity signal, trust ABSA
        if absa_pred == 0 and original_pred != 0:
            # ABSA says neutral, SVM was uncertain - trust ABSA
            sentiments[i] = 0
            absa_fallback_count += 1
        elif absa_pred != original_pred and absa_pred != 0:
            # ABSA has strong opinion opposite to SVM's weak signal
            # Only override if we're very uncertain about SVM prediction
            if abs(confidence_scores_array[i]) < (SVM_CONFIDENCE_THRESHOLD + 0.1):
                sentiments[i] = absa_pred
                absa_fallback_count += 1

absa_end = time.perf_counter()
absa_time = absa_end - absa_start

pipeline_end = time.perf_counter()
pipeline_time = pipeline_end - pipeline_start

# SAVE
df["sentiment_label"] = sentiments
df["svm_confidence"] = confidence_scores_array
df.to_json(OUTPUT_FILE, orient="records", lines=True)

# METRICS
subjective_count = len(subjective_idx)
print(f"\n{'='*80}")
print(f"HYBRID PIPELINE RESULTS")
print(f"{'='*80}")
print(f"\nNumber of samples: {num_samples}")
print()
print(f"TIMING:")
print(f"  BERT inference time: {bert_time:.4f} s")
print(f"  NER processing time: {ner_time:.4f} s")
print(f"  SVM inference time:  {svm_time:.4f} s")
print(f"  ABSA fallback time:  {absa_time:.4f} s")
print(f"  Total inference time: {pipeline_time:.4f} s")
print()
print(f"THROUGHPUT:")
print(f"  BERT throughput: {num_samples / bert_time:.2f} samples/s")
print(f"  NER throughput:  {subjective_count / ner_time:.2f} samples/s")
print(f"  SVM throughput:  {subjective_count / svm_time:.2f} samples/s")
print(f"  Pipeline throughput: {num_samples / pipeline_time:.2f} samples/s")
print()
print(f"CLASSIFICATION:")
print(f"  Reviews classified as subjective: {subjective_count}")
print(f"  Reviews classified as objective:  {num_samples - subjective_count}")
print()
print(f"HYBRID FEATURES:")
print(f"  SVM confidence threshold: {SVM_CONFIDENCE_THRESHOLD}")
print(f"  Medium-confidence range: [{SVM_CONFIDENCE_THRESHOLD}, {SVM_LOW_CONFIDENCE_THRESHOLD}]")
print(f"  ABSA fallback validations triggered: {absa_fallback_count}")
print(f"  % predictions overridden by ABSA fallback: {absa_fallback_count/subjective_count*100:.2f}%")
print()
print(f"OUTPUT PREDICTIONS:")
print(f"  Positive: {(sentiments == 1).sum()}")
print(f"  Negative: {(sentiments == -1).sum()}")
print(f"  Neutral/Objective: {(sentiments == 0).sum()}")
print(f"\n✅ Results saved to: {OUTPUT_FILE}")
