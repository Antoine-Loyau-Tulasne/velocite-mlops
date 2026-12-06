"""Porte de qualité : compare les métriques aux seuils de params.yaml."""


def echecs(metriques, seuils):
    """Renvoie la liste des métriques sous leur seuil (vide si le modèle passe)."""
    return [f"{nom} = {metriques[nom]} < {minimum}"
            for nom, minimum in seuils.items() if metriques[nom] < minimum]
