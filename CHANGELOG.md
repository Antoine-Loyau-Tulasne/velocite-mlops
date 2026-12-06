# Changelog

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions
[SemVer](https://semver.org/lang/fr/). Métriques mesurées sur le jeu de test (269 relevés,
`seed: 42`), identiques à chaque `./run.sh`.

## [1.0.0] - 2026-12-06

Le prototype du data scientist devient un service : versionné, reproductible, testé,
intégré en continu et conteneurisé.

Modèle : `RandomForestClassifier(n_estimators=200, max_depth=8, class_weight="balanced")`.

| Métrique | v1.0.0 |
|---|---|
| ROC AUC | 0.8588 |
| F1 | 0.5874 |
| Accuracy | 0.7807 |

### Ajouté
- `run.sh` : md5 des données → préparation → entraînement → évaluation → prédiction.
- Contrôle md5 des données brutes (`src/verifier_donnees.py`, empreintes dans `params.yaml`).
- Porte de qualité : ROC AUC ≥ 0.80 et F1 ≥ 0.50 (`params.yaml`), appliquée par `run.sh`.
- Tests pytest : données, porte de qualité, API (30 tests).
- CI GitHub Actions (lint ruff, `./run.sh`, `pytest`), badge dans le README.
- `Dockerfile` (python:3.12-slim, non-root), `compose.yaml` avec healthcheck.
- `/health` renvoie la version (fichier `VERSION`).
- Bonus : pre-commit + ruff, Dependabot, image non-root, publication GHCR.

### Corrigé
- Métriques différentes à chaque exécution (graines non lues dans `train_test_split` et
  `RandomForestClassifier`).
- Dépendances non épinglées.
- API : `"meteo": "neige"` → 500 et `"heure": 25` accepté ; désormais 422.
- Encodage dupliqué entre `prepare.py` et `predict.py`.
