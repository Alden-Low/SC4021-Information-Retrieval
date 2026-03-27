import pandas as pd
from sklearn.model_selection import train_test_split
from pathlib import Path

directory_path = Path("data")
directory_path.mkdir(parents=True, exist_ok=True)
df = pd.read_json('../../data/raw/Steam_Reviews_Raw.jsonl', lines=True)


print(df.head())
eval_df = df.sample(n=1000, random_state=123)
train_df = df.drop(eval_df.index)

eval_df.to_json('data/eval.jsonl', orient='records', lines=True)
train_df.to_json('data/train.jsonl', orient='records', lines=True)