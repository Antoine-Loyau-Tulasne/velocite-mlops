"""Tests sur les données brutes et préparées (schéma, domaines, empreinte)."""
import sys

import pandas as pd
import pytest
import yaml

sys.path.insert(0, "src")
from verifier_donnees import verifier  # noqa: E402

COLONNES_BRUTES = ["date_heure", "heure", "jour_semaine", "vacances_scolaires", "jour_ferie",
                   "meteo", "temperature", "velos_dispo", "evenement_arena", "evenement_nom",
                   "vide_dans_1h"]


@pytest.fixture(scope="module")
def params():
    with open("params.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


@pytest.fixture(scope="module")
def releves():
    return pd.read_csv("data/raw/releves.csv")


def test_empreintes_md5_conformes(params):
    assert verifier(params["donnees"]["md5"]) == []


def test_schema(releves):
    assert list(releves.columns) == COLONNES_BRUTES
    assert len(releves) == 1344                     # 56 jours x 24 h


def test_un_releve_par_heure_sans_trou(releves):
    dates = pd.to_datetime(releves["date_heure"])
    assert dates.is_unique and dates.is_monotonic_increasing
    assert (dates.diff().dropna() == pd.Timedelta(hours=1)).all()


def test_pas_de_valeur_manquante_hors_nom_evenement(releves):
    assert releves.drop(columns=["evenement_nom"]).isna().sum().sum() == 0


def test_domaines(releves):
    assert releves["heure"].between(0, 23).all()
    assert releves["velos_dispo"].between(0, 35).all()
    assert set(releves["meteo"]) <= {"soleil", "nuageux", "pluie"}
    assert set(releves["evenement_arena"]) <= {"aucun", "concert", "spectacle"}
    for col in ["vacances_scolaires", "jour_ferie", "vide_dans_1h"]:
        assert set(releves[col]) <= {0, 1}


def test_cible_ni_vide_ni_triviale(releves):
    assert 0.05 < releves["vide_dans_1h"].mean() < 0.5


def test_donnees_preparees(params):
    train = pd.read_csv("data/processed/train.csv")
    test = pd.read_csv("data/processed/test.csv")
    assert len(train) + len(test) == 1344
    assert len(test) == pytest.approx(1344 * params["prepare"]["test_size"], abs=1)
    assert "date_heure" not in train.columns and "evenement_nom" not in train.columns
