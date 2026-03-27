import time
import io
import pandas as pd
import numpy as np
import torch
import joblib
import spacy

from transformers import DistilBertForSequenceClassification, DistilBertTokenizer


INPUT_FILE = "../evaluation/data/eval_labelled_combined.jsonl"
OUTPUT_FILE = "../evaluation/results/ner_output.jsonl"
TEXT_COLUMN = "review_text"

BERT_PATH = "../models/bert_subjectivity"
SVM_PATH = "../models/polarity_linear_svm_model.pkl"

SUBJECTIVITY_THRESHOLD = 0.1

# SVM confidence threshold: predictions below this are treated as objective (0)
# LinearSVC decision_function scores further from 0 = more confident
SVM_CONFIDENCE_THRESHOLD = 0.15

# Mapping from spaCy entity types to neutral placeholders
ENTITY_PLACEHOLDERS = {
    "PERSON":   "PERSON_ENTITY",
    "ORG":      "ORG_ENTITY",
    "PRODUCT":  "GAME_ENTITY",
    "WORK_OF_ART": "GAME_ENTITY",
    "GPE":      "PLACE_ENTITY",    # countries, cities
    "LOC":      "PLACE_ENTITY",    # non-GPE locations
    "FAC":      "PLACE_ENTITY",    # facilities
    "EVENT":    "EVENT_ENTITY",
    "NORP":     "GROUP_ENTITY",    # nationalities, groups
}


def clean_text(s):
    s = s.lower()
    s = s.strip()
    return s


device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")


# load models
load_start = time.perf_counter()

tokenizer = DistilBertTokenizer.from_pretrained(BERT_PATH)
subjectivity_model = DistilBertForSequenceClassification.from_pretrained(BERT_PATH)
subjectivity_model.to(device)
subjectivity_model.eval()

pol_svm = joblib.load(SVM_PATH)

# load spaCy NER model
nlp = spacy.load("en_core_web_sm")

load_end = time.perf_counter()
print(f"Model loading time: {load_end - load_start:.4f} s")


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


def ner_replace(text):
    """
    Run spaCy NER on text and replace named entities with neutral placeholders.
    e.g. "Cyberpunk 2077 is a disaster" -> "GAME_ENTITY is a disaster"
    """
    doc = nlp(text)
    result = text

    # replace entities in reverse order to preserve character positions
    for ent in reversed(doc.ents):
        placeholder = ENTITY_PLACEHOLDERS.get(ent.label_, None)
        if placeholder:
            result = result[:ent.start_char] + placeholder + result[ent.end_char:]

    return result


# load data
with open(INPUT_FILE, "r", encoding="utf-8") as f:
    df = pd.read_json(io.StringIO(f.read()), lines=True)

df = df.dropna(subset=[TEXT_COLUMN])
df[TEXT_COLUMN] = df[TEXT_COLUMN].apply(clean_text)
texts = df[TEXT_COLUMN].astype(str).tolist()
num_samples = len(texts)


# TIMING
pipeline_start = time.perf_counter()

# Stage 1: BERT subjectivity
bert_start = time.perf_counter()
subj_probs = get_subjectivity_probs(texts)
bert_end = time.perf_counter()
bert_time = bert_end - bert_start

sentiments = np.array([0] * num_samples, dtype=object)

subjective_idx = np.where(subj_probs >= SUBJECTIVITY_THRESHOLD)[0]
subjective_texts = [texts[i] for i in subjective_idx]

# Stage 2: NER replacement on subjective reviews
print(f"\nRunning NER on {len(subjective_texts)} subjective reviews...")
ner_start = time.perf_counter()
ner_texts = []
for idx, text in enumerate(subjective_texts):
    if idx % 100 == 0:
        print(f"  NER processing {idx+1}/{len(subjective_texts)}...")
    ner_texts.append(ner_replace(text))
ner_end = time.perf_counter()
ner_time = ner_end - ner_start

# Stage 3: SVM polarity on NER-normalized texts
svm_start = time.perf_counter()
if len(ner_texts) > 0:
    pol_preds = pol_svm.predict(ner_texts)
    confidence_scores = pol_svm.decision_function(ner_texts)
    for i, (pol, score) in zip(subjective_idx, zip(pol_preds, confidence_scores)):
        if abs(score) < SVM_CONFIDENCE_THRESHOLD:
            sentiments[i] = 0  # low confidence -> treat as objective
        elif pol == "POSITIVE":
            sentiments[i] = 1
        else:
            sentiments[i] = -1
svm_end = time.perf_counter()
svm_time = svm_end - svm_start

pipeline_end = time.perf_counter()
pipeline_time = pipeline_end - pipeline_start


# SAVE
df["sentiment_label"] = sentiments
df["subjectivity_prob"] = subj_probs
df.to_json(OUTPUT_FILE, orient="records", lines=True)


# METRICS
subjective_count = len(subjective_idx)
print(f"\nNumber of samples: {num_samples}")
print()
print(f"BERT inference time: {bert_time:.4f} s")
print(f"NER processing time: {ner_time:.4f} s")
print(f"SVM inference time:  {svm_time:.4f} s")
print(f"Total inference time: {pipeline_time:.4f} s")
print()
print(f"BERT throughput: {num_samples / bert_time:.2f} samples/s")
print(f"NER throughput:  {subjective_count / ner_time:.2f} samples/s")
print(f"SVM throughput:  {subjective_count / svm_time:.2f} samples/s")
print(f"Pipeline throughput: {num_samples / pipeline_time:.2f} samples/s")
print()
print(f"Reviews classified as subjective: {subjective_count}")
print(f"Reviews classified as objective:  {num_samples - subjective_count}")
