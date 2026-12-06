# VéloCité : la station de vélos de l'Accor Arena sera-t-elle vide dans l'heure ?

[![CI](https://github.com/Antoine-Loyau-Tulasne/velocite-mlops/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Antoine-Loyau-Tulasne/velocite-mlops/actions/workflows/ci.yml)

TP maison du cours MLOps (aivancity, PGE3, 2026-2027), **en binôme** :

- **Antoine Loyau-Tulasne** ([@Antoine-Loyau-Tulasne](https://github.com/Antoine-Loyau-Tulasne))
- **Ethan Orain** ([@Erazor48](https://github.com/Erazor48))

On part du prototype d'un data scientist, qui « marche sur son PC », pour en faire un service
versionné, reproductible, testé, vérifié par une CI, conteneurisé et livré en deux versions
(`v1.0.0`, `v1.1.0`).

## Le cas

VéloCité est une équipe **fictive** d'exploitation de vélos en libre-service. Elle s'occupe
d'une station bien réelle : celle de **Paris-Bercy, devant l'Accor Arena** (12e). À la sortie
d'un concert, des centaines de spectateurs cherchent un vélo en même temps et la station se vide
en quelques minutes ; le week-end, Bercy Village et le parc de Bercy attirent aussi du monde.
L'équipe veut prévoir **si la station sera vide dans l'heure** pour y envoyer un camion de vélos
à l'avance.

### Les données (`data/raw/`)

`releves.csv` : un relevé par heure, du 1er octobre au 25 novembre 2026 (1344 lignes).

- **Réel** : dates, vacances de la Toussaint (zone C), 1er et 11 Novembre, programmation de
  l'Accor Arena, météo heure par heure à Bercy (`meteo_bercy.csv`, Open-Meteo, CC BY 4.0).
- **Simulé** : le nombre de vélos et la cible (`src/generer_donnees.py` les recrée à
  l'identique). Ce ne sont **pas** des données d'un opérateur de vélos.

| Colonne | Signification |
|---|---|
| `date_heure` | date et heure du relevé (heure de Paris) |
| `heure` | 0 à 23 |
| `jour_semaine` | `lundi` … `dimanche` |
| `vacances_scolaires` | 1 pendant les vacances de la Toussaint |
| `jour_ferie` | 1 le 1er et le 11 novembre |
| `meteo` | `soleil`, `nuageux` ou `pluie` |
| `temperature` | température de l'heure, en °C |
| `velos_dispo` | vélos présents au moment du relevé (0 à 35) |
| `evenement_arena` | `aucun`, `concert` ou `spectacle` (18 h à 23 h les soirs d'événement) |
| `evenement_nom` | nom de l'artiste ou du spectacle (vide sinon) |
| `vide_dans_1h` | **cible** : 1 si la station a été vide dans l'heure suivante |

## Structure

```
data/raw/                  données brutes (empreintes md5 dans params.yaml)
params.yaml                graines, hyperparamètres, md5, seuils de qualité
run.sh                     toute la chaîne : md5 -> prepare -> train -> evaluate -> predict
src/verifier_donnees.py    contrôle md5 (hashlib : Linux, Mac, Windows, CI)
src/prepare.py             encodage + découpage -> data/processed/
src/train.py               entraînement -> models/model.pkl
src/evaluate.py            métriques -> metrics.json + porte de qualité
src/qualite.py             règle de la porte de qualité
src/predict.py             encodage partagé + prédiction sur un CSV
app/main.py                API FastAPI (/health, /predict), entrées validées
tests/                     tests pytest : données, qualité, API, encodage
Dockerfile, compose.yaml   image python:3.12-slim (non-root) + healthcheck
VERSION, CHANGELOG.md      version livrée et historique avec métriques
.github/workflows/         ci.yml (lint, run.sh, pytest), release.yml (GHCR)
```

## Tout relancer depuis un poste neuf

Prérequis : Git, Python 3.12, (Docker pour la partie conteneur). Sous Windows, lancer
`./run.sh` dans **Git Bash**.

```bash
git clone https://github.com/Antoine-Loyau-Tulasne/velocite-mlops.git
cd velocite-mlops
python -m venv .venv
source .venv/bin/activate              # Windows (Git Bash) : source .venv/Scripts/activate
pip install -r requirements.txt
./run.sh                               # md5, préparation, entraînement, évaluation + porte de qualité
pytest -v                              # 30 tests
uvicorn app.main:app --port 8000       # puis http://127.0.0.1:8000/docs
```

Avec Docker :

```bash
VELOCITE_VERSION=$(cat VERSION) docker compose up -d --build   # image velocite:<VERSION>, modèle entraîné par run.sh
docker compose ps                      # STATUS : healthy
curl http://127.0.0.1:8000/health
```

Outils de développement (lint) : `pip install -r requirements-dev.txt && pre-commit install`.

## Métriques et reproductibilité

Graines (`prepare.seed`, `train.seed`) lues dans `params.yaml`, versions épinglées (`==`),
empreinte md5 des données vérifiée avant chaque exécution. `metrics.json` est versionné :

| Version | Réglage | ROC AUC | F1 | Accuracy |
|---|---|---|---|---|
| v1.0.0 | `max_depth: 8` | 0.8588 | 0.5874 | 0.7807 |
| v1.1.0 | `max_depth: 4` | 0.8628 | 0.5882 | 0.7658 |

Preuve que les métriques ne changent plus : deux `./run.sh` de suite donnent le même
`metrics.json` (même empreinte), et `git status` reste propre. La CI le vérifie aussi à chaque
push (`git diff --exit-code metrics.json` après `./run.sh`).

```console
$ ./run.sh > /dev/null && md5sum metrics.json && ./run.sh > /dev/null && md5sum metrics.json
88250a75187cb71ab6f9b01c99ecf273 *metrics.json
88250a75187cb71ab6f9b01c99ecf273 *metrics.json
$ cat metrics.json
{
  "accuracy": 0.7807,
  "f1": 0.5874,
  "roc_auc": 0.8588
}
$ git status --short
$
```

## Porte de qualité (seuils justifiés)

`params.yaml` → `seuils: {roc_auc: 0.80, f1: 0.50}`. `src/evaluate.py` sort en erreur si une
métrique passe dessous, donc `./run.sh`, la CI et `docker build` échouent : un modèle moins bon
ne peut plus être livré sans qu'on le voie.

- **ROC AUC ≥ 0.80** : 0.5 = hasard. Sur 20 découpages train/test différents, le modèle obtient
  0.878 ± 0.028 (minimum 0.818). Le seuil est sous le pire découpage observé (pas de faux
  échec dû au hasard du découpage) mais rejette un modèle nettement dégradé.
- **F1 ≥ 0.50** : la classe « vide » ne représente que 20 % des relevés, donc l'accuracy est
  trompeuse (toujours prédire « pas vide » donne 80 %). Prédire « vide » partout donne un F1
  de 0.33. Sur 20 découpages, le modèle obtient 0.621 ± 0.047 (minimum 0.527) : 0.50 laisse
  la même marge.

## Défauts trouvés

| # | Défaut | Cause | Correction |
|---|---|---|---|
| 1 | Deux exécutions de `prepare → train → evaluate` donnent des métriques différentes (ex. ROC AUC 0.9073 puis 0.9121) | `train_test_split` sans `random_state` : le découpage change à chaque fois | `random_state=params["seed"]` (graine `prepare.seed` de `params.yaml`) |
| 2 | (même symptôme, 2e cause) | `RandomForestClassifier` sans `random_state` : les arbres changent à chaque fois. Les graines de `params.yaml` n'étaient pas lues | `random_state=params["seed"]` (graine `train.seed`) |
| 3 | Le projet ne s'installerait pas pareil dans six mois / sur une autre machine | `requirements.txt` sans versions | Versions épinglées avec `==` (y compris scipy, joblib, pydantic) |
| 4 | Rien ne garantit que les données sont celles attendues | Aucune empreinte | md5 dans `params.yaml`, vérifié en Python (`hashlib`) par `run.sh` et les tests ; `.gitattributes` empêche Git sous Windows de convertir les fins de ligne des CSV (sinon le md5 change) |
| 5 | `"meteo": "neige"` → **500 Internal Server Error** | Le `str` est accepté puis l'encodage fait `METEO["neige"]` → `KeyError` | Champs en `Literal[...]` dans le modèle Pydantic → **422** |
| 6 | `"heure": 25` → **200** et une prédiction | Aucune contrainte sur les entiers | `Field(ge=0, le=23)`, `velos_dispo` 0..35, indicateurs `Literal[0, 1]`, température bornée, champ inconnu interdit (`extra="forbid"`) → **422** |
| 7 | Rien n'empêche de livrer un modèle moins bon | Aucun seuil, `evaluate.py` affiche seulement | Porte de qualité (`seuils` dans `params.yaml`), `run.sh` s'arrête ; tests + CI |
| 8 | Encodage météo / jour / événement copié dans `prepare.py` et `predict.py` | Duplication : une modification d'un côté seulement casserait les prédictions sans erreur | Une seule définition dans `predict.py`, importée par `prepare.py` et l'API ; valeur inconnue → `ValueError` explicite |
| 9 | `/health` ne dit pas quelle version tourne | — | `/health` renvoie `{"status": "ok", "version": "…"}` lu dans `VERSION` |
| 10 | Pas de chaîne unique, pas de tests sur les données ni l'API (2 tests « skipped ») | — | `run.sh`, 30 tests (données, qualité, API), CI |
| 11 | L'API et les scripts ne marchent que lancés depuis la racine ; fichiers ouverts sans être fermés | Chemins relatifs, `open()` sans `with` | Chemins résolus depuis `__file__` dans l'API, `with open(...)` partout |

## Intégration continue

`.github/workflows/ci.yml`, à chaque push et chaque pull request :

1. **Lint** : `ruff check .`
2. **run.sh + pytest** : installation des versions épinglées, `./run.sh` (échoue si md5 ou
   porte de qualité KO), vérification que `metrics.json` est reproduit à l'identique, `pytest -v`.

État : voir le badge en haut de la page.

Historique des passages : [onglet Actions](https://github.com/Antoine-Loyau-Tulasne/velocite-mlops/actions).

## Docker et API

Le poste de développement n'a pas la virtualisation activée dans le BIOS : Docker Desktop
ne peut pas y tourner. Docker est donc exécuté dans GitHub Actions (workflow
[`docker.yml`](.github/workflows/docker.yml), à chaque push) : construction de l'image,
`docker compose up --wait` (attend le healthcheck), puis les appels ci-dessous. Chaque
appel est vérifié (`grep "HTTP 422"`…) : le workflow échoue si l'API répond autre chose.
Sortie réelle du [run Docker](https://github.com/Antoine-Loyau-Tulasne/velocite-mlops/actions/workflows/docker.yml) :

```console
$ VELOCITE_VERSION=$(cat VERSION) docker compose build
$ docker compose up -d --wait
 Container velocite-api Started
 Container velocite-api Waiting
 Container velocite-api Healthy

$ docker compose ps
NAME           IMAGE            COMMAND                  SERVICE   CREATED         STATUS                   PORTS
velocite-api   velocite:1.0.0   "uvicorn app.main:ap…"   api       7 seconds ago   Up 5 seconds (healthy)   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp

$ curl -s http://127.0.0.1:8000/health
{"status":"ok","version":"1.0.0"}

# Sortie de concert, mardi soir de pluie, 3 vélos restants
$ curl -s -w '
HTTP %{http_code}
' -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json"     -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"risque":0.74,"vide_dans_1h":true,"version":"1.0.0"}
HTTP 200

# Même relevé avec "meteo": "neige" : refusé (avant : 500)
$ curl -s -w '
HTTP %{http_code}
' -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json"     -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"neige","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"detail":[{"type":"literal_error","loc":["body","meteo"],"msg":"Input should be 'soleil', 'nuageux' or 'pluie'","input":"neige","ctx":{"expected":"'soleil', 'nuageux' or 'pluie'"}}]}
HTTP 422

# "heure": 25 : refusé (avant : accepté)
$ curl -s -o /dev/null -w 'HTTP %{http_code}
' -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json"     -d '{"heure":25,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
HTTP 422

# Bonus : le service ne tourne pas en root
$ docker exec velocite-api whoami
velocite
```

## Deux versions

**La v1.1.0 est-elle meilleure ?** Légèrement, sur les deux métriques de la porte de qualité (ROC AUC +0.004, F1 +0.001), au prix de 1,5 point d'accuracy ; l'écart reste faible sur 269 relevés de test.
**La garderions-nous en service ?** Oui : des arbres moins profonds donnent un modèle plus simple, moins exposé au surapprentissage, sans perte sur ce qui compte pour envoyer un camion à temps ; et le retour à `velocite:1.0.0` tient en une commande.

### Ce qui change entre les deux versions

| Version | Étiquette | Image | Réglage | ROC AUC | F1 | Accuracy |
|---|---|---|---|---|---|---|
| 1.0.0 | [`v1.0.0`](https://github.com/Antoine-Loyau-Tulasne/velocite-mlops/releases/tag/v1.0.0) | `velocite:1.0.0` | `max_depth: 8` | 0.8588 | 0.5874 | 0.7807 |
| 1.1.0 | [`v1.1.0`](https://github.com/Antoine-Loyau-Tulasne/velocite-mlops/releases/tag/v1.1.0) | `velocite:1.1.0` | `max_depth: 4` | 0.8628 | 0.5882 | 0.7658 |

Détail dans le [CHANGELOG](CHANGELOG.md). La v1.1.0 est passée par une branche et la pull
request [#9](https://github.com/Antoine-Loyau-Tulasne/velocite-mlops/pull/9) (Ethan), relue et
fusionnée par Antoine, CI verte : la porte de qualité l'accepte.

### Passer de l'une à l'autre

Chaque étiquette donne son image (le modèle est réentraîné à l'identique par `run.sh` pendant
le `docker build`), et `compose.yaml` choisit l'image avec `VELOCITE_VERSION` :

```bash
git worktree add ../v1.0.0 v1.0.0 && docker build -t velocite:1.0.0 ../v1.0.0
git worktree add ../v1.1.0 v1.1.0 && docker build -t velocite:1.1.0 ../v1.1.0
VELOCITE_VERSION=1.1.0 docker compose up -d --no-build --wait   # mise en service de la 1.1.0
VELOCITE_VERSION=1.0.0 docker compose up -d --no-build --wait   # retour arrière vers la 1.0.0
```

Les images sont aussi publiées sur GHCR à chaque étiquette :
`docker pull ghcr.io/antoine-loyau-tulasne/velocite:1.1.0` (ou `:1.0.0`).

Sortie réelle du job « Bascule v1.1.0 -> v1.0.0 » du
[workflow Docker](https://github.com/Antoine-Loyau-Tulasne/velocite-mlops/actions/workflows/docker.yml)
(lancé à chaque étiquette) :

```console
$ docker image ls velocite
IMAGE            ID             DISK USAGE   CONTENT SIZE
velocite:1.0.0   d3394f229c19        702MB          159MB
velocite:1.1.0   dcd65e8df0bf        697MB          159MB

$ VELOCITE_VERSION=1.1.0 docker compose up -d --no-build --wait
 Container velocite-api Healthy
$ docker compose ps
NAME           IMAGE            COMMAND                  SERVICE   CREATED         STATUS                   PORTS
velocite-api   velocite:1.1.0   "uvicorn app.main:ap…"   api       6 seconds ago   Up 6 seconds (healthy)   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
$ curl -s http://127.0.0.1:8000/health
{"status":"ok","version":"1.1.0"}

$ VELOCITE_VERSION=1.0.0 docker compose up -d --no-build --wait
 Container velocite-api Recreate
 Container velocite-api Recreated
 Container velocite-api Healthy
$ docker compose ps
NAME           IMAGE            COMMAND                  SERVICE   CREATED         STATUS                   PORTS
velocite-api   velocite:1.0.0   "uvicorn app.main:ap…"   api       6 seconds ago   Up 5 seconds (healthy)   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
$ curl -s http://127.0.0.1:8000/health
{"status":"ok","version":"1.0.0"}
```

## Bonus (hors programme)

| Bonus | Fichier | À quoi il sert |
|---|---|---|
| ruff + pre-commit | `.pre-commit-config.yaml`, job « Lint » de la CI | ruff vérifie le style et les erreurs courantes (imports inutilisés, variables non définies) à chaque `git commit`, avant même que le code parte ; la CI refait le contrôle pour ceux qui n'ont pas installé le hook. |
| Dependabot | `.github/dependabot.yml` | Comme les versions sont épinglées, elles vieillissent : Dependabot ouvre chaque semaine une PR de mise à jour (pip, actions GitHub, image Docker), que la CI teste avant qu'on la fusionne. |
| Image non-root | `Dockerfile` (`USER velocite`) | Si l'API était compromise, l'attaquant n'aurait pas les droits root dans le conteneur. Preuve : `docker exec velocite-api whoami` → `velocite`. |
| Publication GHCR | `.github/workflows/release.yml` | À chaque étiquette `v*`, l'image est construite et publiée sur `ghcr.io/antoine-loyau-tulasne/velocite` (onglet « Packages ») avec le jeton automatique `GITHUB_TOKEN` : n'importe qui peut la récupérer avec `docker pull`, sans la reconstruire. |
