"""Vérifie ce qui part en ligne : les fichiers de l'image, les ports et les limites de coût."""
import ast
import re

from regles import RACINE

IMAGE = {l[1:] for l in (RACINE / ".dockerignore").read_text(encoding="utf-8").splitlines() if l.startswith("!")}
INFRA = (RACINE / "infra" / "main.tf").read_text(encoding="utf-8")


def programmes_utiles(depart: list[str]) -> set[str]:
    """Les programmes de départ et tous ceux de src qu'ils importent, de proche en proche."""
    a_lire, vus = list(depart), set()
    while a_lire:
        chemin = a_lire.pop()
        if chemin in vus:
            continue
        vus.add(chemin)
        for n in ast.walk(ast.parse((RACINE / chemin).read_text(encoding="utf-8"))):
            noms = [n.module] if isinstance(n, ast.ImportFrom) else [x.name for x in n.names] if isinstance(n, ast.Import) else []
            a_lire += [f"src/{nom}.py" for nom in noms if nom and (RACINE / "src" / f"{nom}.py").exists()]
    return vus


def test_l_image_contient_le_necessaire_et_rien_de_plus():
    programmes = {f for f in IMAGE if f.endswith(".py")}
    assert programmes == programmes_utiles(["app/page.py", "src/service.py"])
    assert IMAGE - programmes == {"requirements-application.txt", ".streamlit/config.toml", "config/regles.toml", "app/modele_tfidf.npz"}
    assert all((RACINE / f).is_file() for f in IMAGE)


def test_l_hebergement_ne_peut_pas_grossir():
    reglages = dict(re.findall(r"(\w+_replicas)\s*=\s*(\d+)", INFRA))
    assert reglages == {"min_replicas": "0", "max_replicas": "1"}
    assert [float(x) for x in re.findall(r"cpu\s*=\s*([\d.]+)", INFRA)] == [0.25, 0.25]
    assert re.findall(r'memory\s*=\s*"(\w.+?)"', INFRA) == ["0.5Gi", "0.5Gi"]


def test_seule_la_page_est_publique():
    assert re.findall(r"target_port\s*=\s*(\d+)", INFRA) == ["8501"]
    assert "STREAMLIT_SERVER_PORT=8501" in (RACINE / "Dockerfile").read_text(encoding="utf-8")


def test_l_essai_lance_le_service_comme_en_ligne():
    commande = " ".join(re.findall(r'"([^"]+)"', re.search(r"command = \[(.+)\]", INFRA)[1]))
    assert commande in (RACINE / "infra" / "essayer_image.sh").read_text(encoding="utf-8")
