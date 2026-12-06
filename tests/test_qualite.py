"""Tests de la porte de qualité."""
import json
import sys

import pytest
import yaml

sys.path.insert(0, "src")
from qualite import echecs  # noqa: E402

SEUILS = {"roc_auc": 0.80, "f1": 0.50}


def test_modele_au_dessus_des_seuils_passe():
    assert echecs({"roc_auc": 0.86, "f1": 0.59, "accuracy": 0.78}, SEUILS) == []


@pytest.mark.parametrize("metriques", [
    {"roc_auc": 0.79, "f1": 0.59},     # ROC AUC trop faible
    {"roc_auc": 0.86, "f1": 0.40},     # F1 trop faible
    {"roc_auc": 0.50, "f1": 0.33},     # modèle au hasard
])
def test_modele_sous_un_seuil_est_refuse(metriques):
    assert echecs(metriques, SEUILS) != []


def test_seuils_definis_dans_params():
    with open("params.yaml", encoding="utf-8") as f:
        seuils = yaml.safe_load(f)["seuils"]
    assert set(seuils) == {"roc_auc", "f1"}
    assert seuils["roc_auc"] > 0.5                  # mieux que le hasard


def test_modele_courant_passe_la_porte():
    with open("params.yaml", encoding="utf-8") as f:
        seuils = yaml.safe_load(f)["seuils"]
    with open("metrics.json", encoding="utf-8") as f:
        assert echecs(json.load(f), seuils) == []
