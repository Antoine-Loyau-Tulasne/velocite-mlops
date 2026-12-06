"""Prédit le risque « station vide dans l'heure » pour un fichier CSV de relevés.

Usage : python src/predict.py data/raw/releves.csv
"""
import pickle
import sys

import pandas as pd

# Encodage unique, partagé par prepare.py, predict.py et l'API (app/main.py)
METEO = {"soleil": 0, "nuageux": 1, "pluie": 2}
JOURS = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4,
         "samedi": 5, "dimanche": 6}
EVENEMENT = {"aucun": 0, "concert": 1, "spectacle": 2}
COLONNES = ["heure", "jour_semaine", "vacances_scolaires", "jour_ferie", "meteo",
            "temperature", "velos_dispo", "evenement_arena"]


def _encoder(valeurs, table, nom):
    inconnues = sorted(set(valeurs) - set(table))
    if inconnues:
        raise ValueError(f"{nom} : valeur(s) inconnue(s) {inconnues}, attendu {list(table)}")
    return [table[v] for v in valeurs]


def preparer(df, colonnes_modele):
    """Encode un DataFrame de relevés comme à l'entraînement."""
    X = df.drop(columns=["date_heure", "evenement_nom", "vide_dans_1h"], errors="ignore").copy()
    X["meteo"] = _encoder(X["meteo"], METEO, "meteo")
    X["jour_semaine"] = _encoder(X["jour_semaine"], JOURS, "jour_semaine")
    X["evenement_arena"] = _encoder(X["evenement_arena"], EVENEMENT, "evenement_arena")
    return X[list(colonnes_modele)]


def charger_modele(chemin="models/model.pkl"):
    with open(chemin, "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    model = charger_modele()
    df = pd.read_csv(sys.argv[1])
    X = preparer(df, model.feature_names_in_)
    df["risque"] = model.predict_proba(X)[:, 1].round(3)
    print(df[["date_heure", "evenement_nom", "velos_dispo", "risque"]]
          .sort_values("risque", ascending=False).head(10).to_string(index=False))
