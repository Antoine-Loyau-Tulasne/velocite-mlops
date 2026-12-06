"""Prépare les données : encodage, découpage entraînement / test."""
import os

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

from predict import COLONNES, preparer

with open("params.yaml", encoding="utf-8") as f:
    params = yaml.safe_load(f)["prepare"]

df = pd.read_csv("data/raw/releves.csv")

# Même encodage qu'à la prédiction (une seule définition, dans predict.py)
X = preparer(df, COLONNES)
X["vide_dans_1h"] = df["vide_dans_1h"]

train, test = train_test_split(X, test_size=params["test_size"], stratify=X["vide_dans_1h"],
                               random_state=params["seed"])

os.makedirs("data/processed", exist_ok=True)
train.to_csv("data/processed/train.csv", index=False)
test.to_csv("data/processed/test.csv", index=False)
print("train :", train.shape, "test :", test.shape)
