import time
import io
import pandas as pd
import numpy as np
import torch
import nltk

nltk.download('punkt', quiet=True)
nltk.download('punkt_tab', quiet=True)
nltk.download('stopwords', quiet=True)

from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from transformers import DistilBertForSequenceClassification, DistilBertTokenizer


INPUT_FILE = "../evaluation/data/eval_labelled_combined.jsonl"
OUTPUT_FILE = "../evaluation/results/senticnet_output.jsonl"
SENTICNET_FILE = "../archive/senticnet.csv"
TEXT_COLUMN = "review_text"

BERT_PATH = "../models/bert_subjectivity"

SUBJECTIVITY_THRESHOLD = 0.1

# If average polarity score is within this margin of 0, classify as neutral
NEUTRAL_MARGIN = 0.05

STOP_WORDS = set(stopwords.words("english"))


def clean_text(s):
    s = s.lower()
    s = s.strip()
    return s


def load_senticnet(filepath):
    """Load SenticNet from tab-separated CSV into a concept -> polarity dict."""
    df = pd.read_csv(filepath, sep=",")
    # normalise concept: lowercase, replace spaces with underscores
    df["CONCEPT"] = df["CONCEPT"].str.lower().str.strip().str.replace(" ", "_")
    senticnet_dict = dict(zip(df["CONCEPT"], df["POLARITY INTENSITY"]))
    print(f"Loaded {len(senticnet_dict)} concepts from SenticNet")
    return senticnet_dict


def get_polarity_score(text, senticnet_dict):
    """
    Score a review using SenticNet polarity intensities.
    Tokenizes text, looks up each word/bigram in SenticNet,
    and returns the average polarity score.
    Returns 1 (positive), -1 (negative), or 0 (neutral).
    """
    tokens = word_tokenize(text)
    tokens = [t for t in tokens if t.isalpha() and t not in STOP_WORDS]

    scores = []

    # check unigrams
    for token in tokens:
        if token in senticnet_dict:
            scores.append(senticnet_dict[token])

    # check bigrams (SenticNet has multi-word concepts like "game_play")
    for i in range(len(tokens) - 1):
        bigram = f"{tokens[i]}_{tokens[i+1]}"
        if bigram in senticnet_dict:
            scores.append(senticnet_dict[bigram])

    if not scores:
        return 0  # no concepts found in SenticNet

    avg_score = np.mean(scores)

    if avg_score > NEUTRAL_MARGIN:
        return 1
    elif avg_score < -NEUTRAL_MARGIN:
        return -1
    else:
        return 0


device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")


# load models
load_start = time.perf_counter()

tokenizer = DistilBertTokenizer.from_pretrained(BERT_PATH)
subjectivity_model = DistilBertForSequenceClassification.from_pretrained(BERT_PATH)
subjectivity_model.to(device)
subjectivity_model.eval()

senticnet_dict = load_senticnet(SENTICNET_FILE)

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


# load data
with open(INPUT_FILE, "r", encoding="utf-8") as f:
    df = pd.read_json(io.StringIO(f.read()), lines=True)

df = df.dropna(subset=[TEXT_COLUMN])
df[TEXT_COLUMN] = df[TEXT_COLUMN].apply(clean_text)
texts = df[TEXT_COLUMN].astype(str).tolist()
num_samples = len(texts)


# TIMING
pipeline_start = time.perf_counter()

# Stage 1: BERT subjectivity (subsymbolic)
bert_start = time.perf_counter()
subj_probs = get_subjectivity_probs(texts)
bert_end = time.perf_counter()
bert_time = bert_end - bert_start

sentiments = np.array([0] * num_samples, dtype=object)

subjective_idx = np.where(subj_probs >= SUBJECTIVITY_THRESHOLD)[0]
subjective_texts = [texts[i] for i in subjective_idx]

# Stage 2: SenticNet polarity scoring (symbolic)
print(f"\nRunning SenticNet scoring on {len(subjective_texts)} subjective reviews...")
senticnet_start = time.perf_counter()

for idx, (i, text) in enumerate(zip(subjective_idx, subjective_texts)):
    if idx % 100 == 0:
        print(f"  Scoring review {idx+1}/{len(subjective_texts)}...")
    sentiments[i] = get_polarity_score(text, senticnet_dict)

senticnet_end = time.perf_counter()
senticnet_time = senticnet_end - senticnet_start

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
print(f"BERT inference time:     {bert_time:.4f} s")
print(f"SenticNet scoring time:  {senticnet_time:.4f} s")
print(f"Total inference time:    {pipeline_time:.4f} s")
print()
print(f"BERT throughput:      {num_samples / bert_time:.2f} samples/s")
print(f"SenticNet throughput: {subjective_count / senticnet_time:.2f} samples/s")
print(f"Pipeline throughput:  {num_samples / pipeline_time:.2f} samples/s")
print()
print(f"Reviews classified as subjective: {subjective_count}")
print(f"Reviews classified as objective:  {num_samples - subjective_count}")
