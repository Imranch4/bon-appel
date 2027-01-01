"""Fait répondre le petit modèle spécialisé, au format ONNX, sur un processeur ordinaire.

Le même programme sert au contrôle sur Colab, au test et à l'application : le texte est donc toujours
préparé de la même façon. Il n'a besoin ni de PyTorch ni de Transformers.
"""
import json
from pathlib import Path

import numpy as np


def charger_decoupage(fichier: Path, longueur_max: int):
    """Découpe un texte en morceaux de mots, avec le fichier publié par les auteurs du modèle."""
    from tokenizers import Tokenizer

    decoupage = Tokenizer.from_file(str(fichier))
    decoupage.no_padding()
    # Si le texte est trop long, la fin de la partie la plus longue (presque toujours la description) est coupée.
    decoupage.enable_truncation(longueur_max, strategy="longest_first")
    return decoupage


def decouper(decoupage, annonces: list[dict]) -> list[list[int]]:
    """Chaque annonce devient une suite de numéros : le titre, un séparateur, puis la description."""
    return [m.ids for m in decoupage.encode_batch([(a["objet"], a["description"]) for a in annonces])]


class PetitModele:
    """Un dossier contient le modèle (modele.onnx), son découpage en morceaux de mots et ses réglages."""

    def __init__(self, dossier: Path, fichier: str = "modele.onnx", coeurs: int = 0):
        import onnxruntime

        reglages = json.loads((dossier / "reglages.json").read_text(encoding="utf-8"))
        self.categories = reglages["categories"]
        self.decoupage = charger_decoupage(dossier / "tokenizer.json", reglages["longueur_max"])
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = coeurs  # 0 : tous les cœurs
        self.session = onnxruntime.InferenceSession(str(dossier / fichier), options, providers=["CPUExecutionProvider"])

    def probabilites(self, annonces: list[dict]) -> np.ndarray:
        """Une ligne par annonce, une colonne par catégorie. La plus grande valeur est le niveau de confiance."""
        lignes = []
        for texte in decouper(self.decoupage, annonces):
            morceaux = np.array([texte], dtype=np.int64)
            notes = self.session.run(["notes"], {"morceaux": morceaux, "masque": np.ones_like(morceaux)})[0][0]
            force = np.exp(notes - notes.max())
            lignes.append(force / force.sum())
        return np.array(lignes)
