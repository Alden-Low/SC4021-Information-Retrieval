import pandas as pd
import readchar

name = input("Enter your name: ")

OUTPUT_FILE_NAME = 'data/eval_labelled_' + name + ".jsonl"

key_mapping = {
    '1': -1,
    '2': 0,
    '3': 1
}
try:
    with open(OUTPUT_FILE_NAME, 'r') as file:
        pass # File exists
except FileNotFoundError:
    df = pd.read_json('data/eval.jsonl', lines=True)
    df.to_json(OUTPUT_FILE_NAME, orient='records', lines=True)

eval_df = pd.read_json(OUTPUT_FILE_NAME, lines=True)
print()
rating_name = 'rating_' + name
count = 0
try:
    for row in eval_df.itertuples():

        if not hasattr(row, rating_name) or pd.isna(getattr(row, rating_name, None)):
            print(row.review_text)
            print("Press 1 - Negative, 2 - Neutral, 3 - Positive")
            key = readchar.readkey()
            print()
            eval_df.loc[row.Index, rating_name] = key_mapping[key]
        count += 1
        print(str(count) + "/1000 done!")
finally:
    eval_df.to_json(OUTPUT_FILE_NAME, orient='records', lines=True)
    print(eval_df.head())


    