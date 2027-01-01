"""Vérifie que ni secret, ni donnée personnelle, ni fichier lourd ne peut partir sur GitHub."""
import re
import subprocess
from pathlib import Path

import numpy as np
import pytest

RACINE = Path(__file__).resolve().parent.parent
TAILLE_MAX_MO = 5
EMAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)*\.[a-z]{2,})", re.IGNORECASE)
# Seul domaine permis dans les fichiers publiés : il sert aux exemples inventés.
DOMAINE_EXEMPLE = "exemple.fr"
# Lus comme du texte, leurs octets forment parfois un faux e-mail par hasard. Leur contenu se contrôle en les regardant.
COMPRESSES = {".png", ".mp4"}


def est_ignore(chemin: str) -> bool:
    r = subprocess.run(["git", "check-ignore", "-q", "--no-index", chemin], cwd=RACINE)
    assert r.returncode in (0, 1), "git check-ignore n'a pas fonctionné"
    return r.returncode == 0


def fichiers_publies() -> list[Path]:
    """Fichiers suivis par Git, plus les nouveaux fichiers non ignorés."""
    noms = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout.split("\0")
    return [RACINE / n for n in noms if n and (RACINE / n).is_file()]


@pytest.mark.parametrize(
    "chemin",
    [".env", ".env.local", ".streamlit/secrets.toml",
     "infra/terraform.tfstate", "infra/terraform.tfstate.backup", "infra/secret.tfvars",
     "infra/.terraform/providers/x", "data/raw/annonces.jsonl", "data/bon_appel.duckdb",
     "mlruns/0/meta.yaml", "mlflow.db", "modeles/config.json", "src/modele.onnx",
     "notebooks/model.safetensors", "src/tfidf.joblib"],
)
def test_fichier_bloque(chemin):
    assert est_ignore(chemin)


@pytest.mark.parametrize(
    "chemin",
    [".env.example", "README.md", "data/README.md", "src/verifier_poste.py", "infra/main.tf",
     "infra/.terraform.lock.hcl", "notebooks/entrainement.ipynb", "docs/resultats/mesures.csv"],
)
def test_fichier_autorise(chemin):
    assert not est_ignore(chemin)


def test_modele_env_sans_valeur():
    """Dans .env.example, toutes les valeurs doivent rester vides."""
    lignes = (RACINE / ".env.example").read_text(encoding="utf-8").splitlines()
    variables = [l for l in lignes if l.strip() and not l.startswith("#")]
    assert variables, "aucune variable trouvée"
    assert all(l.endswith("=") for l in variables)


def test_aucun_email_publie():
    """Les annonces contiennent des e-mails : aucun ne doit se retrouver dans le dépôt."""
    fautifs = []
    for fichier in fichiers_publies():
        if fichier.suffix == ".npz":  # compressé : ses octets ne veulent rien dire, on lit ce qu'il contient
            with np.load(fichier, allow_pickle=False) as modele:
                texte = "\n".join(str(mot) for cle in modele.files if modele[cle].dtype.kind == "U" for mot in modele[cle])
            assert "@" not in texte and max(map(len, texte.split("\n"))) <= 5, "Le modèle contient plus que des morceaux de mots"
        elif fichier.suffix in COMPRESSES:
            continue
        else:
            texte = fichier.read_text(encoding="utf-8", errors="ignore")
        if any(domaine.lower() != DOMAINE_EXEMPLE for domaine in EMAIL.findall(texte)):
            fautifs.append(fichier.name)
    assert not fautifs, f"E-mail trouvé dans : {fautifs}"


def test_aucun_fichier_lourd():
    lourds = [f.name for f in fichiers_publies() if f.stat().st_size > TAILLE_MAX_MO * 1e6]
    assert not lourds, f"Fichiers de plus de {TAILLE_MAX_MO} Mo : {lourds}"
