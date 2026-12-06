"""Vérifie l'empreinte md5 des données brutes (valeurs attendues dans params.yaml).

En Python (hashlib) plutôt qu'avec md5sum : marche pareil sous Linux, Mac, Windows et en CI.
Usage : python src/verifier_donnees.py
"""
import hashlib
import sys

import yaml


def md5(chemin):
    h = hashlib.md5()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 16), b""):
            h.update(bloc)
    return h.hexdigest()


def verifier(attendues):
    """Renvoie la liste des fichiers dont l'empreinte ne correspond pas."""
    return [chemin for chemin, empreinte in attendues.items() if md5(chemin) != empreinte]


if __name__ == "__main__":
    with open("params.yaml", encoding="utf-8") as f:
        attendues = yaml.safe_load(f)["donnees"]["md5"]
    differents = verifier(attendues)
    for chemin in attendues:
        print(f"{'OK  ' if chemin not in differents else 'ÉCART'} {md5(chemin)}  {chemin}")
    if differents:
        sys.exit(f"Données modifiées : {', '.join(differents)}. Arrêt.")
