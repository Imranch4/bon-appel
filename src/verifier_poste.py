"""Vérifie que le PC a tout ce qu'il faut pour le projet.

Usage : python src/verifier_poste.py
"""
import shutil
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from boamp import compter

RACINE = Path(__file__).resolve().parent.parent
DOSSIERS = ["app", "data", "docs", "infra", "notebooks", "src", "tests"]
# Annonces, bibliothèques et image Docker : une marge choisie large.
DISQUE_MIN_GO = 20


def lancer(*commande: str) -> str:
    """Renvoie le texte affiché par la commande, ou "" si elle échoue."""
    try:
        r = subprocess.run(commande, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def etat_api() -> tuple[bool, str]:
    """Interroge l'API du BOAMP : (True, nombre d'annonces) ou (False, raison de l'échec)."""
    try:
        return True, f"{compter()} annonces"  # réessaie seul en cas de coupure passagère
    except (OSError, ValueError, KeyError) as erreur:
        return False, f"{type(erreur).__name__} : {erreur}"


def bibliotheques_attendues(fichier: str = "requirements.txt") -> dict[str, str]:
    """Renvoie {nom: version}. Une ligne « -r autre.txt » veut dire : lire aussi cet autre fichier."""
    attendues = {}
    for ligne in (RACINE / fichier).read_text(encoding="utf-8").splitlines():
        if ligne.startswith("-r "):
            attendues |= bibliotheques_attendues(ligne[3:].strip())
        elif "==" in ligne and not ligne.startswith("#"):
            nom, version_voulue = ligne.strip().split("==")
            attendues[nom] = version_voulue
    return attendues


def version_installee(nom: str) -> str:
    try:
        return version(nom)
    except PackageNotFoundError:
        return "absente"


def main() -> int:
    libre = shutil.disk_usage(RACINE).free / 1e9
    manquants = [d for d in DOSSIERS if not (RACINE / d).is_dir()]
    git = lancer("git", "--version")
    docker = lancer("docker", "info", "--format", "{{.ServerVersion}}")
    controles = {
        "Python 3.13": (sys.version_info[:2] == (3, 13), sys.version.split()[0]),
        "Git": (bool(git), git),
        "Docker Desktop": (bool(docker), docker or "à démarrer"),
        f"Disque : {DISQUE_MIN_GO} Go libres": (libre >= DISQUE_MIN_GO, f"{libre:.0f} Go"),
        "API du BOAMP": etat_api(),
        "Dossiers du projet": (not manquants, "manque : " + ", ".join(manquants) if manquants else ""),
    }
    for nom, attendue in bibliotheques_attendues().items():
        installee = version_installee(nom)
        controles[nom] = (installee == attendue, installee)

    for nom, (ok, detail) in controles.items():
        print(f"{'OK    ' if ok else 'MANQUE'}  {nom}  {detail}")
    return 0 if all(ok for ok, _ in controles.values()) else 1


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
