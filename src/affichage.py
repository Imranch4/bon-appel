"""Petites fonctions d'écriture pour les pages."""
import re
from datetime import date, datetime

MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")


def texte_simple(texte: str) -> str:
    """Un signe * ou # dans une annonce doit rester un simple signe.

    Seuls les signes du clavier anglais ont un sens spécial : « ’ » et « – » restent tels quels.
    """
    return re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", " ".join(texte.split()))


def jour(d: date) -> str:
    return f"{'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]} {d.year}"


def ordre(limite: str | None, maintenant: datetime) -> tuple[int, str]:
    """La date la plus proche d'abord, puis les annonces sans date, puis celles dont la date est passée."""
    if not limite:
        return 1, ""
    return (2 if datetime.fromisoformat(limite) < maintenant else 0), limite


def date_limite(limite: str | None, maintenant: datetime) -> str:
    """Le jour, l'heure de Paris, et le temps qui reste."""
    if not limite:
        return "Date limite : voir l'annonce officielle"
    instant = datetime.fromisoformat(limite)
    if instant < maintenant:
        return f"Date limite passée ({jour(instant)}) : à vérifier sur l'annonce officielle"
    jours = (instant.date() - maintenant.date()).days
    reste = {0: "aujourd'hui", 1: "demain"}.get(jours, f"dans {jours} jours")
    heure = f"{instant.hour} h {instant.minute:02}" if instant.minute else f"{instant.hour} h"
    return f"À rendre avant le {jour(instant)} à {heure} ({reste})"
