import time
import io
import pandas as pd
import numpy as np
import torch
import joblib
import nltk

nltk.download('punkt', quiet=True)
nltk.download('punkt_tab', quiet=True)
nltk.download('wordnet', quiet=True)
nltk.download('omw-1.4', quiet=True)
nltk.download('sentiwordnet', quiet=True)
nltk.download('averaged_perceptron_tagger', quiet=True)
nltk.download('averaged_perceptron_tagger_eng', quiet=True)

from nltk.tokenize import word_tokenize
from nltk.corpus import wordnet as wn
from nltk.corpus import sentiwordnet as swn
from nltk.wsd import lesk
from nltk import pos_tag

from transformers import DistilBertForSequenceClassification, DistilBertTokenizer


INPUT_FILE = "../evaluation/data/eval_labelled_combined.jsonl"
OUTPUT_FILE = "../evaluation/results/wsd_output.jsonl"
TEXT_COLUMN = "review_text"

BERT_PATH = "../models/bert_subjectivity"
SVM_PATH = "../models/polarity_linear_svm_model.pkl"

# SVM confidence threshold: predictions below this are treated as objective (0)
# LinearSVC decision_function scores further from 0 = more confident
SVM_CONFIDENCE_THRESHOLD = 0.15

SUBJECTIVITY_THRESHOLD = 0.1


# Ambiguous words common in gaming reviews that WSD should resolve
# These are words whose sentiment depends heavily on context/slang
AMBIGUOUS_WORDS = {
    "sick", "mad", "wicked", "mental", "insane", "crazy", "savage",
    "killer", "deadly", "nasty", "dirty", "filthy", "gross", "raw",
    "hard", "tough", "brutal", "broken", "dead", "fire", "lit",
    "clean", "smooth", "sharp", "heavy", "deep", "sick", "wild"
}

# POS tag mapping from Penn Treebank to WordNet
POS_MAP = {
    'JJ': wn.ADJ, 'JJR': wn.ADJ, 'JJS': wn.ADJ,
    'RB': wn.ADV, 'RBR': wn.ADV, 'RBS': wn.ADV,
    'NN': wn.NOUN, 'NNS': wn.NOUN, 'NNP': wn.NOUN, 'NNPS': wn.NOUN,
    'VB': wn.VERB, 'VBD': wn.VERB, 'VBG': wn.VERB,
    'VBN': wn.VERB, 'VBP': wn.VERB, 'VBZ': wn.VERB
}


def clean_text(s):
    s = s.lower()
    s = s.strip()
    return s


def get_sentiwordnet_score(synset):
    """Get SentiWordNet positive and negative scores for a synset."""
    try:
        senti_synset = swn.senti_synset(synset.name())
        return senti_synset.pos_score(), senti_synset.neg_score()
    except Exception:
        return 0.0, 0.0


def get_sentiment_label(pos_score, neg_score):
    """Convert SentiWordNet scores to sentiment label."""
    if pos_score > neg_score and pos_score > 0.1:
        return "positive"
    elif neg_score > pos_score and neg_score > 0.1:
        return "negative"
    else:
        return "neutral"


def wsd_normalize(text):
    """
    Apply WSD to ambiguous words in the text using the Lesk algorithm.
    Replaces ambiguous words with sentiment-clear equivalents based on
    their WordNet sense in context.
    """
    tokens = word_tokenize(text)
    pos_tags = pos_tag(tokens)
    normalized_tokens = []

    for i, (word, tag) in enumerate(pos_tags):
        # only process ambiguous words
        if word.lower() in AMBIGUOUS_WORDS:
            wn_pos = POS_MAP.get(tag, None)

            # run Lesk algorithm to get the best synset for this word in context
            synset = lesk(tokens, word, pos=wn_pos)

            if synset is not None:
                pos_score, neg_score = get_sentiwordnet_score(synset)
                sentiment = get_sentiment_label(pos_score, neg_score)

                # replace with sentiment-clear equivalent
                if sentiment == "positive":
                    normalized_tokens.append("excellent")
                elif sentiment == "negative":
                    normalized_tokens.append("terrible")
                else:
                    normalized_tokens.append(word)
            else:
                normalized_tokens.append(word)
        else:
            normalized_tokens.append(word)

    return " ".join(normalized_tokens)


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

# Stage 2: WSD normalization on subjective reviews
print(f"\nRunning WSD normalization on {len(subjective_texts)} subjective reviews...")
wsd_start = time.perf_counter()
normalized_texts = []
for idx, text in enumerate(subjective_texts):
    if idx % 100 == 0:
        print(f"  WSD processing {idx+1}/{len(subjective_texts)}...")
    normalized_texts.append(wsd_normalize(text))
wsd_end = time.perf_counter()
wsd_time = wsd_end - wsd_start

# Stage 3: SVM polarity on WSD-normalized texts
svm_start = time.perf_counter()
if len(normalized_texts) > 0:
    pol_preds = pol_svm.predict(normalized_texts)
    confidence_scores = pol_svm.decision_function(normalized_texts)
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
print(f"WSD normalization time: {wsd_time:.4f} s")
print(f"SVM inference time: {svm_time:.4f} s")
print(f"Total inference time: {pipeline_time:.4f} s")
print()
print(f"BERT throughput: {num_samples / bert_time:.2f} samples/s")
print(f"WSD throughput:  {subjective_count / wsd_time:.2f} samples/s")
print(f"SVM throughput:  {subjective_count / svm_time:.2f} samples/s")
print(f"Pipeline throughput: {num_samples / pipeline_time:.2f} samples/s")
print()
print(f"Reviews classified as subjective: {subjective_count}")
print(f"Reviews classified as objective:  {num_samples - subjective_count}")
