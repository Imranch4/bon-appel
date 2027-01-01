"""Lit les règles fixées dans config/regles.toml et rend un verdict entre deux méthodes."""
import tomllib
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
REGLES = tomllib.loads((RACINE / "config" / "regles.toml").read_text(encoding="utf-8"))
CATEGORIES = {
    "data_ia": "Data et IA",
    "logiciel": "Développement logiciel",
    "infrastructure": "Infrastructure et cloud",
    "cybersecurite": "Cybersécurité",
    "conseil": "Conseil et assistance",
    "hors_sujet": "Hors sujet",
}


def juger(bas: float, haut: float, marge: float = REGLES["jugement"]["marge_aussi_bien"]) -> str:
    """Verdict sur la différence de note « méthode A moins méthode B ».

    `bas` et `haut` sont les limites de l'intervalle de confiance de cette différence.
    """
    if bas > haut:
        raise ValueError("la limite basse dépasse la limite haute")
    if bas > 0:
        return "A est meilleure"
    if haut < 0:
        return "A est moins bonne"
    if bas > -marge:
        return "A est à peu près aussi bonne"
    return "pas de conclusion"
