import time
import io
import pandas as pd
import numpy as np
import torch
import joblib

from transformers import DistilBertForSequenceClassification, DistilBertTokenizer


INPUT_FILE = "../evaluation/data/eval_labelled_combined.jsonl"
OUTPUT_FILE = "../evaluation/results/stacked_ensemble_output.jsonl"
TEXT_COLUMN = "review_text"

BERT_PATH = "../models/bert_subjectivity"
SVM_PATH = "../models/polarity_linear_svm_model.pkl"

# If BERT's subjectivity probability is below this, label as objective (0)
OBJECTIVE_THRESHOLD = 0.3

# SVM confidence threshold: predictions below this are treated as objective (0)
# LinearSVC decision_function scores further from 0 = more confident
SVM_CONFIDENCE_THRESHOLD = 0.15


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

load_end = time.perf_counter()
print(f"Model loading time: {load_end - load_start:.4f} s")


def get_subjectivity_probs(texts, batch_size=16, max_length=256):
    """Returns BERT's subjectivity probability for each text (0=objective, 1=subjective)"""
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
            # probs[:, 1] = probability of being subjective
            all_probs.append(probs[:, 1].cpu().numpy())

    return np.concatenate(all_probs)


# load data
with open(INPUT_FILE, "r", encoding="utf-8") as f:
    df = pd.read_json(io.StringIO(f.read()), lines=True)

df = df.dropna(subset=[TEXT_COLUMN])
df[TEXT_COLUMN] = df[TEXT_COLUMN].apply(clean_text)
texts = df[TEXT_COLUMN].astype(str).tolist()
num_samples = len(texts)


# TIMING
pipeline_start = time.perf_counter()

# BERT: get subjectivity probabilities
bert_start = time.perf_counter()
subj_probs = get_subjectivity_probs(texts)
bert_end = time.perf_counter()
bert_time = bert_end - bert_start

# SVM: get polarity predictions and decision scores for all texts
svm_start = time.perf_counter()
pol_preds = pol_svm.predict(texts)
confidence_scores = pol_svm.decision_function(texts)
svm_end = time.perf_counter()
svm_time = svm_end - svm_start

# STACKED ENSEMBLE: combine BERT probability with SVM prediction
# - If BERT subjectivity prob < OBJECTIVE_THRESHOLD -> label as 0 (objective)
# - Otherwise -> use SVM polarity with confidence check
sentiments = np.array([0] * num_samples, dtype=object)

for i, (subj_prob, pol_pred, conf_score) in enumerate(zip(subj_probs, pol_preds, confidence_scores)):
    if subj_prob >= OBJECTIVE_THRESHOLD:
        # subjective: use SVM polarity if confident enough
        if abs(conf_score) < SVM_CONFIDENCE_THRESHOLD:
            sentiments[i] = 0  # low confidence -> neutral
        elif pol_pred == "POSITIVE":
            sentiments[i] = 1
        else:
            sentiments[i] = -1
    # else: leave as 0 (objective)

pipeline_end = time.perf_counter()
pipeline_time = pipeline_end - pipeline_start

subjective_count = int(np.sum(subj_probs >= OBJECTIVE_THRESHOLD))


# SAVE
df["sentiment_label"] = sentiments
df["subjectivity_prob"] = subj_probs  # save BERT's probability for analysis
df.to_json(OUTPUT_FILE, orient="records", lines=True)


# METRICS
print(f"Number of samples: {num_samples}")
print()
print(f"BERT inference time: {bert_time:.4f} s")
print(f"SVM inference time: {svm_time:.4f} s")
print(f"Total inference time: {pipeline_time:.4f} s")
print()
print(f"BERT throughput: {num_samples / bert_time:.2f} samples/s")
print(f"SVM throughput: {num_samples / svm_time:.2f} samples/s")
print(f"Pipeline throughput: {num_samples / pipeline_time:.2f} samples/s")
print()
print(f"Objective threshold: {OBJECTIVE_THRESHOLD}")
print(f"Reviews classified as subjective: {subjective_count}")
print(f"Reviews classified as objective:  {num_samples - subjective_count}")
