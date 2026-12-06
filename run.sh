#!/usr/bin/env bash
# Enchaîne toute la chaîne : données vérifiées -> préparation -> entraînement -> évaluation.
# S'arrête à la première erreur (données modifiées, modèle sous les seuils...).
# Usage, depuis la racine du projet : ./run.sh
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python}"
export PYTHONHASHSEED=0

echo "== 1/5 Empreinte md5 des données"
"$PYTHON" src/verifier_donnees.py
echo "== 2/5 Préparation"
"$PYTHON" src/prepare.py
echo "== 3/5 Entraînement"
"$PYTHON" src/train.py
echo "== 4/5 Évaluation et porte de qualité"
"$PYTHON" src/evaluate.py
echo "== 5/5 Prédiction (10 relevés les plus à risque)"
"$PYTHON" src/predict.py data/raw/releves.csv
echo "== Chaîne terminée"
