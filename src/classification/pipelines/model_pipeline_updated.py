import time
import pandas as pd
import numpy as np
import torch
import joblib

from transformers import AutoTokenizer, AutoModelForSequenceClassification


INPUT_FILE = "../evaluation/data/eval_labelled_combined.jsonl"
OUTPUT_FILE = "../evaluation/results/output.jsonl"
TEXT_COLUMN = "review_text"

BERT_PATH = "../models/bert_subjectivity"
SVM_PATH = "../models/polarity_linear_svm_model.pkl"

# SVM confidence threshold: predictions below this are treated as objective (0)
# LinearSVC decision_function scores further from 0 = more confident
SVM_CONFIDENCE_THRESHOLD = 0.15
def clean_text(s):
    s = s.lower()
    s = s.strip()
    return s

# TODO: change according to what you using - mps is for MacOS
device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")


# load models
load_start = time.perf_counter()

tokenizer = AutoTokenizer.from_pretrained(BERT_PATH)
subjectivity_model = AutoModelForSequenceClassification.from_pretrained(BERT_PATH)
subjectivity_model.to(device)
subjectivity_model.eval()

pol_svm = joblib.load(SVM_PATH)

load_end = time.perf_counter()
load_time = load_end - load_start

print(f"Model loading time: {load_time:.4f} s")


# BERT predictions
# TODO: change batch_size if your computer can handle it 16,32,64,etc.
def predict_distilbert(texts, batch_size=16, max_length=256, threshold=0.1):
    preds = []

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
            batch_preds = (probs[:, 1] >= threshold).long()

        preds.append(batch_preds.cpu().numpy())

    return np.concatenate(preds)


# load data
df = pd.read_json(INPUT_FILE, lines=True)
df = df.dropna(subset=[TEXT_COLUMN])
df[TEXT_COLUMN] = df[TEXT_COLUMN].apply(clean_text)
texts = df[TEXT_COLUMN].astype(str).tolist()
num_samples = len(texts)


# TIMING
pipeline_start = time.perf_counter()

bert_start = time.perf_counter()
subj_preds = predict_distilbert(texts)
bert_end = time.perf_counter()
bert_time = bert_end - bert_start

sentiments = np.array([0] * len(texts), dtype=object)

subjective_idx = np.where(subj_preds == 1)[0]
subjective_texts = [texts[i] for i in subjective_idx]

svm_start = time.perf_counter()

if len(subjective_texts) > 0:
    pol_preds = pol_svm.predict(subjective_texts)
    confidence_scores = pol_svm.decision_function(subjective_texts)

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
df.to_json(OUTPUT_FILE, orient="records", lines=True)


# METRICS
print(f"Number of samples: {num_samples}")
print()
print(f"BERT inference time: {bert_time:.4f} s")
print(f"SVM inference time: {svm_time:.4f} s")
print(f"Total inference time: {pipeline_time:.4f} s")
print()
print(f"BERT throughput: {num_samples / bert_time:.2f} samples/s")

if len(subjective_texts) > 0:
    print(f"Subjective samples sent to SVM: {len(subjective_texts)}")
    print(f"SVM throughput: {len(subjective_texts) / svm_time:.2f} samples/s")
else:
    print("Subjective samples sent to SVM: 0")

print(f"Pipeline throughput: {num_samples / pipeline_time:.2f} samples/s")

