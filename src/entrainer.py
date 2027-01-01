"""Spécialise un petit modèle français sur nos annonces. À lancer sur Google Colab, avec une carte graphique.

essais : chaque candidat est essayé avec chaque vitesse, par validation croisée. Tout est noté dans MLflow.
final  : le candidat retenu apprend sur toutes les annonces, puis il est converti en ONNX et compressé.

Usage : python src/entrainer.py essais --sortie DOSSIER, puis python src/entrainer.py final --sortie DOSSIER
Après une coupure, relancer la même commande : les essais terminés sont conservés.
--repetition : très peu d'annonces et de texte, pour vérifier que tout marche.
"""
import argparse
import gc
import json
import shutil
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np

from petit_modele import PetitModele, charger_decoupage, decouper

RACINE = Path(__file__).resolve().parent.parent
DONNEES = RACINE / "colab"


def lire(nom: str) -> list[dict]:
    return [json.loads(l) for l in (DONNEES / nom).read_text(encoding="utf-8").split("\n") if l]


def choisir(notes: dict[tuple[str, float], float], du_plus_leger: list[str], perte: float) -> tuple[str, float]:
    """Garde le modèle le plus léger parmi ceux qui sont presque aussi bons que le meilleur, à sa meilleure vitesse."""
    meilleures = {nom: max((f1, v) for (n, v), f1 in notes.items() if n == nom) for nom in du_plus_leger}
    record = max(f1 for f1, _ in meilleures.values())
    nom = next(n for n in du_plus_leger if meilleures[n][0] >= record - perte)
    return nom, meilleures[nom][1]


def former_lots(longueurs: np.ndarray, taille: int, hasard: np.random.Generator) -> list[np.ndarray]:
    """Lots d'annonces au hasard, mais de longueurs voisines : la carte graphique calcule moins de vide."""
    ordre = hasard.permutation(len(longueurs))
    paquets = [ordre[i:i + 20 * taille] for i in range(0, len(ordre), 20 * taille)]
    ranges = np.concatenate([p[np.argsort(longueurs[p], kind="stable")] for p in paquets])
    lots = [ranges[i:i + taille] for i in range(0, len(ranges), taille)]
    return [lots[i] for i in hasard.permutation(len(lots))]


class Atelier:
    """Charge un candidat, lui apprend nos catégories et le fait répondre."""

    def __init__(self, candidat: dict, reglages: dict):
        import torch
        from huggingface_hub import hf_hub_download
        from transformers import AutoModelForSequenceClassification
        from transformers.utils import logging

        logging.set_verbosity_error()  # sinon, un long message normal s'affiche à chaque essai
        logging.disable_progress_bar()
        torch.manual_seed(0)
        self.torch, self.r = torch, reglages
        self.machine = "cuda" if torch.cuda.is_available() else "cpu"
        # Le fichier de découpage est lu directement. En passant par Transformers, celui de CamemBERTv2 coupait
        # les mots lettre par lettre, sans message d'erreur.
        self.fichier_decoupage = hf_hub_download(candidat.get("decoupage", candidat["depot"]), "tokenizer.json",
                                                 revision=candidat.get("version_decoupage", candidat["version"]))
        self.decoupage = charger_decoupage(self.fichier_decoupage, reglages["longueur_max"])
        # float32 : la carte graphique arrondit elle-même pendant le calcul, sans abîmer le modèle.
        self.modele = AutoModelForSequenceClassification.from_pretrained(
            candidat["depot"], revision=candidat["version"], num_labels=len(reglages["categories"]),
            dtype=torch.float32).to(self.machine)

    def notes(self, textes: list[list[int]]):
        """Six notes par annonce. Les textes courts sont complétés par du vide, que le masque fait ignorer."""
        torch, plus_long = self.torch, max(map(len, textes))
        vide = self.modele.config.pad_token_id
        morceaux = torch.tensor([t + [vide] * (plus_long - len(t)) for t in textes], device=self.machine)
        masque = torch.tensor([[1] * len(t) + [0] * (plus_long - len(t)) for t in textes], device=self.machine)
        with torch.autocast(self.machine, dtype=torch.float16, enabled=self.machine == "cuda"):
            return self.modele(input_ids=morceaux, attention_mask=masque).logits.float()

    def apprendre(self, annonces: list[dict], vrai: np.ndarray, vitesse: float, apres_un_passage=lambda: None) -> None:
        torch, textes = self.torch, decouper(self.decoupage, annonces)
        longueurs, hasard = np.array([len(t) for t in textes]), np.random.default_rng(0)
        # Une catégorie rare compte autant qu'une catégorie fréquente, comme avec TF-IDF.
        effectifs = np.bincount(vrai, minlength=len(self.r["categories"]))
        poids = len(vrai) / (len(effectifs) * np.maximum(effectifs, 1))
        poids = torch.tensor(poids, dtype=torch.float32, device=self.machine)
        perte = torch.nn.CrossEntropyLoss(weight=poids)
        etapes = self.r["passages"] * -(-len(textes) // self.r["lot"])
        correcteur = torch.optim.AdamW(self.modele.parameters(), lr=vitesse, weight_decay=0.01)
        # La vitesse monte pendant le premier dixième, puis descend jusqu'à zéro.
        rythme = torch.optim.lr_scheduler.LambdaLR(
            correcteur, lambda e: min((e + 1) / max(1, etapes // 10), (etapes - e) / max(1, etapes - etapes // 10)))
        echelle = torch.amp.GradScaler(self.machine, enabled=self.machine == "cuda")
        for _ in range(self.r["passages"]):
            self.modele.train()
            for lot in former_lots(longueurs, self.r["lot"], hasard):
                erreur = perte(self.notes([textes[i] for i in lot]), torch.tensor(vrai[lot], device=self.machine))
                correcteur.zero_grad()
                echelle.scale(erreur).backward()
                echelle.unscale_(correcteur)
                torch.nn.utils.clip_grad_norm_(self.modele.parameters(), 1.0)
                echelle.step(correcteur)
                echelle.update()
                rythme.step()
            apres_un_passage()

    def probabilites(self, annonces: list[dict]) -> np.ndarray:
        self.modele.eval()
        textes = decouper(self.decoupage, annonces)
        ordre = np.argsort([len(t) for t in textes])
        sortie = np.empty((len(textes), len(self.r["categories"])))
        with self.torch.no_grad():
            for i in range(0, len(ordre), 32):
                lot = ordre[i:i + 32]
                sortie[lot] = self.notes([textes[k] for k in lot]).softmax(-1).cpu().numpy()
        return sortie

    def convertir(self, dossier: Path) -> None:
        """Écrit le modèle en ONNX, puis une version compressée où chaque nombre tient sur 8 bits au lieu de 32."""
        from onnxruntime.quantization import QuantType, quantize_dynamic
        torch, modele = self.torch, self.modele.eval().cpu()

        class Notes(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.modele = modele

            def forward(self, morceaux, masque):
                return self.modele(input_ids=morceaux, attention_mask=masque).logits

        dossier.mkdir(parents=True, exist_ok=True)
        exemple = torch.randint(10, 1000, (2, 24))
        taille = {0: torch.export.Dim("annonces", max=64), 1: torch.export.Dim("longueur", max=self.r["longueur_max"])}
        torch.onnx.export(Notes().eval(), (exemple, torch.ones_like(exemple)), str(dossier / "entier.onnx"), dynamo=True,
                          input_names=["morceaux", "masque"], output_names=["notes"],
                          dynamic_shapes={"morceaux": taille, "masque": taille}, external_data=False, verbose=False)
        # 7 bits utiles (reduce_range) : mêmes réponses sur les processeurs anciens et récents.
        quantize_dynamic(str(dossier / "entier.onnx"), str(dossier / "compresse.onnx"),
                         weight_type=QuantType.QInt8, per_channel=True, reduce_range=True)
        shutil.copy(self.fichier_decoupage, dossier / "tokenizer.json")
        (dossier / "reglages.json").write_text(json.dumps(
            {"categories": self.r["categories"], "longueur_max": self.r["longueur_max"]}), encoding="utf-8")


def f1_moyen(vrai: np.ndarray, probabilites: np.ndarray) -> float:
    from sklearn.metrics import f1_score
    toutes = range(probabilites.shape[1])
    return float(f1_score(vrai, probabilites.argmax(1), average="macro", labels=toutes, zero_division=0))


def copier_base(source: Path, cible: Path) -> None:
    """Copie la base MLflow en une fois, même si des écritures sont encore en attente."""
    provisoire = source.with_suffix(".copie")
    with sqlite3.connect(source) as a, sqlite3.connect(provisoire) as b:
        a.backup(b)
    a.close(), b.close()
    shutil.copy(provisoire, cible)
    provisoire.unlink()


def essais(r: dict, annonces: list[dict], vrai: np.ndarray, sortie: Path) -> dict[tuple[str, float], float]:
    """Lance les essais qui manquent. Rend le F1 moyen de chaque couple (candidat, vitesse)."""
    from suivi import noter_essais
    base, partie = RACINE / "mlflow.db", np.array([a["partie"] for a in annonces])
    if (sortie / "mlflow.db").exists():
        shutil.copy(sortie / "mlflow.db", base)
    dossier, notes = sortie / "essais", {}
    dossier.mkdir(parents=True, exist_ok=True)
    total = len(r["candidats"]) * len(r["vitesses"])
    for candidat in r["candidats"]:
        for vitesse in r["vitesses"]:
            fichier = dossier / f"{candidat['nom']}_{vitesse}.npz"
            if not fichier.exists():
                proba, secondes = np.empty((len(annonces), len(r["categories"]))), 0.0
                courbe = np.zeros((r["parties"], r["passages"]))
                for n in range(r["parties"]):
                    debut, cachees = time.perf_counter(), partie == n
                    visibles, a_noter = ([a for a, c in zip(annonces, cachees) if c == v] for v in (False, True))
                    atelier, f1 = Atelier(candidat, r), []

                    def noter_passage():
                        proba[cachees] = atelier.probabilites(a_noter)
                        f1.append(f1_moyen(vrai[cachees], proba[cachees]))

                    atelier.apprendre(visibles, vrai[~cachees], vitesse, noter_passage)
                    courbe[n], secondes = f1, secondes + time.perf_counter() - debut
                    print(f"  {candidat['nom']}, vitesse {vitesse}, partie {n + 1} : F1 {f1[-1]:.3f}", flush=True)
                    machine = atelier.torch.cuda.get_device_name() if atelier.machine == "cuda" else "processeur"
                    del atelier, noter_passage
                    gc.collect()
                    if machine != "processeur":
                        import torch
                        torch.cuda.empty_cache()
                np.savez(dossier / "provisoire.npz", idweb=[a["idweb"] for a in annonces], probabilites=proba,
                         f1_par_passage=courbe, secondes=secondes, machine=machine)
                (dossier / "provisoire.npz").replace(fichier)
            essai = np.load(fichier)
            f1 = notes[candidat["nom"], vitesse] = f1_moyen(vrai, essai["probabilites"])
            noter_essais(base, [{
                "nom": f"{candidat['nom']}, vitesse {vitesse}", "etiquettes": {"methode": "petit modele"},
                "reglages": {"methode": candidat["nom"], "depot": candidat["depot"], "version": candidat["version"],
                             "vitesse": vitesse, "machine": str(essai["machine"]),
                             **{c: r[c] for c in ("parties", "passages", "lot", "longueur_max")}},
                "notes": {"f1_moyen": f1, "secondes": float(essai["secondes"])},
                "par_passage": essai["f1_par_passage"].mean(0).tolist()}])
            copier_base(base, sortie / "mlflow.db")
            print(f"Essai {len(notes)} sur {total} : {candidat['nom']}, vitesse {vitesse}, F1 moyen {f1:.3f}, "
                  f"{float(essai['secondes']) / 60:.0f} min", flush=True)
    return notes


def final(r: dict, annonces: list[dict], vrai: np.ndarray, sortie: Path) -> None:
    nom, vitesse = choisir(essais(r, annonces, vrai, sortie), [c["nom"] for c in r["candidats"]], r["perte_acceptee"])
    print(f"Modèle retenu : {nom}, vitesse {vitesse}. Il apprend sur les {len(annonces)} annonces.", flush=True)
    debut, travail = time.perf_counter(), RACINE / "modele_final"
    atelier = Atelier(next(c for c in r["candidats"] if c["nom"] == nom), r)
    atelier.apprendre(annonces, vrai, vitesse)
    secondes, controle = time.perf_counter() - debut, lire("petit_lot.jsonl")
    if r.get("repetition"):
        controle = controle[:20]
    d_origine = atelier.probabilites(controle)
    print("Conversion en ONNX...", flush=True)
    atelier.convertir(travail)

    versions = {"origine": d_origine}
    for version in ("entier", "compresse"):
        versions[version] = PetitModele(travail, f"{version}.onnx").probabilites(controle)
    identiques = {v: float((versions[v].argmax(1) == d_origine.argmax(1)).mean()) for v in ("entier", "compresse")}
    if identiques["entier"] < r["accord_minimum_compresse"]:
        raise RuntimeError(f"La conversion en ONNX change trop de réponses : {identiques}")
    garde = "compresse" if identiques["compresse"] >= r["accord_minimum_compresse"] else "entier"
    modele = sortie / "modele"
    modele.mkdir(parents=True, exist_ok=True)
    shutil.copy(travail / f"{garde}.onnx", modele / "modele.onnx")
    for fichier in ("tokenizer.json", "reglages.json"):
        shutil.copy(travail / fichier, modele / fichier)
    np.savez(sortie / "petit_lot.npz", idweb=[a["idweb"] for a in controle], **versions)
    (sortie / "final.json").write_text(json.dumps({
        "modele": nom, "vitesse": vitesse, "annonces": len(annonces), "secondes_d_apprentissage": round(secondes),
        "version_gardee": garde, "reponses_identiques": {k: round(x, 4) for k, x in identiques.items()},
        "megaoctets": {v: round((travail / f"{v}.onnx").stat().st_size / 1e6) for v in ("entier", "compresse")},
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print((sortie / "final.json").read_text(encoding="utf-8"))


def main() -> None:
    analyse = argparse.ArgumentParser()
    analyse.add_argument("action", choices=["essais", "final"])
    analyse.add_argument("--sortie", type=Path, required=True)
    analyse.add_argument("--repetition", action="store_true")
    options = analyse.parse_args()
    r, annonces = json.loads((DONNEES / "reglages.json").read_text(encoding="utf-8")), lire("entrainement.jsonl")
    if options.repetition:
        annonces = annonces[:60]
        r |= {"passages": 1, "longueur_max": 64, "vitesses": r["vitesses"][:1], "repetition": True}
    vrai = np.array([r["categories"].index(a["categorie"]) for a in annonces])
    options.sortie.mkdir(parents=True, exist_ok=True)
    (essais if options.action == "essais" else final)(r, annonces, vrai, options.sortie)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
