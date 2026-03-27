import time
import io
import pandas as pd
import numpy as np
import torch
import spacy
import nltk

nltk.download('punkt', quiet=True)
nltk.download('punkt_tab', quiet=True)

from nltk.tokenize import sent_tokenize
from transformers import DistilBertForSequenceClassification, DistilBertTokenizer, pipeline


INPUT_FILE = "../evaluation/data/eval_labelled_combined.jsonl"
OUTPUT_FILE = "../evaluation/results/final_output.jsonl"
TEXT_COLUMN = "review_text"

BERT_PATH = "../models/bert_subjectivity"

# Sentence-level sentiment model for ABSA
SENTIMENT_MODEL = "cardiffnlp/twitter-roberta-base-sentiment-latest"

SUBJECTIVITY_THRESHOLD = 0.3

# Neutral margin: if |pos - neg| / total <= this, classify as neutral (0)
NEUTRAL_MARGIN = 0.10

# NER: mapping from spaCy entity types to neutral placeholders
ENTITY_PLACEHOLDERS = {
    "PERSON":      "PERSON_ENTITY",
    "ORG":         "ORG_ENTITY",
    "PRODUCT":     "GAME_ENTITY",
    "WORK_OF_ART": "GAME_ENTITY",
    "GPE":         "PLACE_ENTITY",
    "LOC":         "PLACE_ENTITY",
    "FAC":         "PLACE_ENTITY",
    "EVENT":       "EVENT_ENTITY",
    "NORP":        "GROUP_ENTITY",
}


def clean_text(s):
    s = s.lower()
    s = s.strip()
    return s


# --- NER ---
def ner_replace(text, nlp):
    """
    Run spaCy NER on text and replace named entities with neutral placeholders.
    e.g. "Cyberpunk 2077 is a disaster" -> "GAME_ENTITY is a disaster"
    """
    doc = nlp(text)
    result = text

    # replace in reverse order to preserve character positions
    for ent in reversed(doc.ents):
        placeholder = ENTITY_PLACEHOLDERS.get(ent.label_, None)
        if placeholder:
            result = result[:ent.start_char] + placeholder + result[ent.end_char:]

    return result


# --- ABSA ---
def get_sentence_sentiment(sentence, sentiment_pipe):
    """Get sentiment for a single sentence. Returns 'Positive', 'Negative', or 'Neutral'."""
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


def absa_polarity(text, sentiment_pipe):
    """
    Split review into sentences, score each sentence for sentiment,
    then majority vote. Returns 1 (positive), -1 (negative), or 0 (neutral).
    """
    sentences = sent_tokenize(str(text))

    pos_count = 0
    neg_count = 0

    for sentence in sentences:
        label = get_sentence_sentiment(sentence, sentiment_pipe)
        if label == 'Positive':
            pos_count += 1
        elif label == 'Negative':
            neg_count += 1

    total = pos_count + neg_count

    if total == 0:
        return 0  # no sentiment found

    diff = abs(pos_count - neg_count) / total
    if diff <= NEUTRAL_MARGIN:
        return 0
    elif pos_count > neg_count:
        return 1
    else:
        return -1


device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
device_id = 0 if torch.cuda.is_available() else -1


# load models
load_start = time.perf_counter()

tokenizer = DistilBertTokenizer.from_pretrained(BERT_PATH)
subjectivity_model = DistilBertForSequenceClassification.from_pretrained(BERT_PATH)
subjectivity_model.to(device)
subjectivity_model.eval()

sentiment_pipe = pipeline(
    "text-classification",
    model=SENTIMENT_MODEL,
    device=device_id,
    truncation=True,
    max_length=512
)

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
    ner_texts.append(ner_replace(text, nlp))
ner_end = time.perf_counter()
ner_time = ner_end - ner_start

# Stage 3: ABSA polarity on NER-processed texts
print(f"\nRunning ABSA on {len(ner_texts)} NER-processed reviews...")
absa_start = time.perf_counter()
for idx, (i, text) in enumerate(zip(subjective_idx, ner_texts)):
    if idx % 50 == 0:
        print(f"  ABSA processing {idx+1}/{len(ner_texts)}...")
    sentiments[i] = absa_polarity(text, sentiment_pipe)
absa_end = time.perf_counter()
absa_time = absa_end - absa_start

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
print(f"ABSA inference time: {absa_time:.4f} s")
print(f"Total inference time: {pipeline_time:.4f} s")
print()
print(f"BERT throughput: {num_samples / bert_time:.2f} samples/s")
print(f"NER throughput:  {subjective_count / ner_time:.2f} samples/s")
print(f"ABSA throughput: {subjective_count / absa_time:.2f} samples/s")
print(f"Pipeline throughput: {num_samples / pipeline_time:.2f} samples/s")
print()
print(f"Reviews classified as subjective: {subjective_count}")
print(f"Reviews classified as objective:  {num_samples - subjective_count}")
