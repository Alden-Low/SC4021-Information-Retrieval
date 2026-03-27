import io
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report

with open("senticnet_output.jsonl", "r", encoding="utf-8") as f:
    df_output = pd.read_json(io.StringIO(f.read()), lines=True)

with open(r"C:\Users\alden\Documents\GitHub\Information-Retrieval-project\src\classification\data\eval_labelled_combined.jsonl", "r", encoding="utf-8") as f:
    df_labels = pd.read_json(io.StringIO(f.read()), lines=True)

true_labels = df_labels["agreed_rating"].astype(int).tolist()
pred_labels = df_output["sentiment_label"].astype(int).tolist()

print("\n--- Accuracy Evaluation ---")
print(f"Accuracy: {accuracy_score(true_labels, pred_labels):.4f}")
print(classification_report(true_labels, pred_labels, labels=[-1, 0, 1], target_names=["Negative", "Objective", "Positive"]))

# Breakdown 
df_output["true"] = df_labels["agreed_rating"].astype(int)
df_output["pred"] = df_output["sentiment_label"].astype(int)

print(f"Predicted objective (0): {(df_output['pred'] == 0).sum()}")
print(f"True objective (0):      {(df_output['true'] == 0).sum()}")
print()

wrongly_zeroed = df_output[(df_output["true"] != 0) & (df_output["pred"] == 0)]
print(f"Subjective reviews wrongly filtered as objective: {len(wrongly_zeroed)}")
print()

reached_svm = df_output[df_output["pred"] != 0]
print(f"Reviews that reached SVM: {len(reached_svm)}")
print(f"SVM accuracy on those:    {accuracy_score(reached_svm['true'], reached_svm['pred']):.4f}")