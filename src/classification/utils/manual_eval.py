import pandas as pd
import readchar
from pathlib import Path

# Ask user for their name
name = input("Enter your name: ").strip()

# Paths
BASE_DIR = Path(__file__).resolve().parents[2]  # Project root
OUTPUT_FILE_NAME = BASE_DIR / "src" / "classification" / "evaluation" / "data" / f"eval_labelled_{name}.jsonl"
INPUT_FILE_NAME = BASE_DIR / "src" / "classification" / "evaluation" / "data" / "eval.jsonl"

# Mapping for key presses
key_mapping = {
    '1': -1,   # Negative
    '2': 0,    # Neutral
    '3': 1     # Positive
}


# Create output file if it doesn't exist
if not OUTPUT_FILE_NAME.exists():
    df = pd.read_json(INPUT_FILE_NAME, lines=True)
    df.to_json(OUTPUT_FILE_NAME, orient='records', lines=True)

# Load the evaluation DataFrame
eval_df = pd.read_json(OUTPUT_FILE_NAME, lines=True)

# Column name for this evaluator
rating_name = f"rating_{name}"

# If the column doesn't exist yet, create it with NaN
if rating_name not in eval_df.columns:
    eval_df[rating_name] = pd.NA

# Identify rows that still need labeling
missing_mask = eval_df[rating_name].isna()
total_missing = missing_mask.sum()

print(f"Total rows to label: {total_missing}\n")

count = 0
try:
    for idx, row in eval_df[missing_mask].iterrows():
        print(row.review_text)
        print("Press 1 - Negative, 2 - Neutral, 3 - Positive")

        # Read key safely
        while True:
            key = readchar.readkey()
            if key in key_mapping:
                eval_df.at[idx, rating_name] = key_mapping[key]
                break

        count += 1
        print(f"{count}/{total_missing} done!\n")

finally:
    # Save progress at the end
    eval_df.to_json(OUTPUT_FILE_NAME, orient='records', lines=True)
    print("\nSaved evaluation file. Here are the first few rows:")
    print(eval_df.head())