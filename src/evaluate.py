"""Évalue le modèle sur le jeu de test, écrit metrics.json et applique la porte de qualité."""
import json
import pickle
import sys

import pandas as pd
import yaml
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score

from qualite import echecs

with open("params.yaml", encoding="utf-8") as f:
    seuils = yaml.safe_load(f)["seuils"]
with open("models/model.pkl", "rb") as f:
    model = pickle.load(f)

test = pd.read_csv("data/processed/test.csv")
X = test.drop(columns=["vide_dans_1h"])
y = test["vide_dans_1h"]

pred = model.predict(X)
proba = model.predict_proba(X)[:, 1]
metrics = {
    "accuracy": round(float(accuracy_score(y, pred)), 4),
    "f1": round(float(f1_score(y, pred)), 4),
    "roc_auc": round(float(roc_auc_score(y, proba)), 4),
}
with open("metrics.json", "w", encoding="utf-8", newline="\n") as f:
    json.dump(metrics, f, indent=2)
    f.write("\n")
print(metrics)

problemes = echecs(metrics, seuils)
if problemes:
    sys.exit("Porte de qualité FERMÉE : " + " ; ".join(problemes))
print(f"Porte de qualité ouverte (seuils : {seuils})")
