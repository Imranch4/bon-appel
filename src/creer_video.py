"""Fabrique la vidéo de présentation : images, voix de synthèse et sous-titres. Tout tourne sur le PC, gratuitement.

Usage : python -m pip install -r requirements-video.txt
        python src/creer_video.py            (la vidéo complète, docs/video/bon-appel.mp4)
        python src/creer_video.py --images   (une image par phrase, pour relire)
Voix : Piper, fr_FR-siwis-medium (données SIWIS, CC-BY 4.0), à placer dans modeles/voix. Polices de Windows.
Les chiffres dits dans la vidéo sont comparés aux fichiers de résultats : s'ils ont changé, le programme s'arrête.
"""
import json
import subprocess
import sys
import tempfile
import wave
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parent.parent
RESULTATS, IMAGES = RACINE / "docs" / "resultats", RACINE / "docs" / "images"
VOIX = RACINE / "modeles" / "voix" / "fr_FR-siwis-medium.onnx"
SORTIE = RACINE / "docs" / "video" / "bon-appel.mp4"
L, H, IPS, PAUSE = 1920, 1080, 25, 0.35
FOND, BLANC, NUIT, ENCRE, GRIS, TRAIT, BLEU, PALE = "#F4F6FA", "#FFFFFF", "#10243E", "#1E293B", "#5B6778", "#D5DCE6", "#2A78D6", "#A9B4C2"

# (scène, texte affiché, texte lu s'il est différent)
PHRASES = [
    ("avis0", "Chaque jour de semaine, environ 260 avis de marchés publics paraissent au BOAMP.",
     "Chaque jour de semaine, environ 260 avis de marchés publics paraissent au Boampe."),
    ("avis1", "Huit seulement portent un mot-clé informatique. Et ce filtre officiel en manque d'autres.", None),
    ("page", "Bon Appel lit les avis et montre chaque matin les marchés informatiques. Ici, 662 avis lus, 19 marchés proposés.", None),
    ("carte", "Chaque annonce a sa date limite, sa catégorie et un niveau de confiance.", None),
    ("verifier", "Quand le tri hésite, il ne cache rien : il demande de vérifier. Ce vrai marché de logiciel aurait été caché.", None),
    ("question", "Un petit modèle spécialisé trie-t-il aussi bien qu'un grand modèle d'IA ?", "Un petit modèle spécialisé trie-t-il aussi bien qu'un grand modèle d'i a ?"),
    ("methodes", "Quatre méthodes ont répondu aux mêmes 300 annonces. Jamais vues, et utilisées une seule fois.", None),
    ("notes", "Réponse : non. Le grand modèle obtient 0,81, et le petit 0,69. Une méthode classique, TF-IDF, fait aussi bien que le petit.",
     "Réponse : non. Le grand modèle obtient zéro virgule quatre-vingt-un, et le petit zéro virgule soixante-neuf. Une méthode classique, té èffe i dé èffe, fait aussi bien que le petit."),
    ("choix", "Le grand modèle est le meilleur, mais payant. La page gratuite utilise TF-IDF : 6 marchés manqués sur 195, contre 23 pour le filtre officiel.",
     "Le grand modèle est le meilleur, mais payant. La page gratuite utilise té èffe i dé èffe : 6 marchés manqués sur 195, contre 23 pour le filtre officiel."),
    ("qualite", "À chaque modification, un contrôle refuse un tri moins bon. Chaque lundi, un suivi regarde si les annonces ont changé.", None),
    ("limites", "Deux limites : aucune personne n'a relu les réponses attendues, et un marché data sur trois est encore mal rangé.", None),
    ("fin", "La page est en ligne, et gratuite.", None),
]


def verifier_les_chiffres() -> None:
    lire = lambda nom: json.loads((RESULTATS / nom).read_text(encoding="utf-8"))
    test, besoin, suivi = lire("09_evaluation.json")["methodes"], json.dumps(lire("01_besoin.json")), lire("12_suivi.json")
    assert [round(test[m]["f1_moyen"], 2) for m in ("regle_corrigee", "tfidf", "petit_modele", "grand_modele")] == [0.67, 0.71, 0.69, 0.81]
    assert sum(ligne[-1] for ligne in test["tfidf"]["confusions"][:-1]) == 6 and test["tfidf"]["rappel_data_ia"] == 0.667
    assert "264" in besoin and suivi["semaines_de_reference"] == 130


@lru_cache(None)
def police(taille: int, gras: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(f"C:/Windows/Fonts/{'seguisb' if gras else 'segoeui'}.ttf", taille)


@lru_cache(None)
def photo(nom: str, largeur: int, zone: tuple | None = None) -> Image.Image:
    im = Image.open(IMAGES / f"{nom}.png").convert("RGB")
    im = im.crop(zone) if zone else im
    return im.resize((largeur, round(largeur * im.height / im.width)), Image.LANCZOS)


def doux(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def texte(d, xy, t, taille, couleur=ENCRE, gras=False, ancre="la"):
    d.text(xy, t, font=police(taille, gras), fill=couleur, anchor=ancre)


def lignes(t: str, taille: int, largeur: int, gras: bool = False) -> list[str]:
    sortie = [""]
    for mot in t.split(" "):
        essai = f"{sortie[-1]} {mot}".strip()
        if police(taille, gras).getlength(essai) > largeur and sortie[-1] and mot not in (":", "?", "!"):
            sortie.append(mot)
        else:
            sortie[-1] = essai
    return sortie


def paragraphe(d, xy, t, taille, largeur, couleur=ENCRE, gras=False, ancre="ma"):
    for i, ligne in enumerate(lignes(t, taille, largeur, gras)):
        texte(d, (xy[0], xy[1] + i * int(taille * 1.35)), ligne, taille, couleur, gras, ancre)


def carte(d, boite, fond=BLANC, bord=TRAIT, epais=2):
    d.rounded_rectangle(boite, 18, fill=fond, outline=bord, width=epais)


def poser(im, d, capture, x, y):
    im.paste(capture, (x, y))
    d.rectangle((x - 2, y - 2, x + capture.width + 1, y + capture.height + 1), outline=TRAIT, width=2)


def scene(nom: str, r: float) -> Image.Image:
    """r : avancement de la phrase, de 0 à 1."""
    sombre = nom in ("question", "fin")
    im = Image.new("RGB", (L, H), NUIT if sombre else FOND)
    d = ImageDraw.Draw(im)
    vient = lambda debut: doux((r - debut) / 0.12)
    if nom.startswith("avis"):
        texte(d, (110, 60), "Une journée de marchés publics au BOAMP", 54, gras=True)
        visibles = 264 if nom == "avis1" else round(264 * doux(r / 0.7))
        informatiques = {5, 47, 84, 121, 139, 193, 222, 250}  # huit places au hasard : le dessin montre une proportion
        for i in range(visibles):
            x, y = 110 + i % 33 * 52, 190 + i // 33 * 84
            choisi = nom == "avis1" and i in informatiques and r > 0.1
            d.rounded_rectangle((x, y, x + 38, y + 66), 6, fill=BLEU if choisi else BLANC, outline=BLEU if choisi else TRAIT, width=2)
        legende = "264 avis, un jour de semaine habituel" + (". En bleu : 8 avec un mot-clé informatique" if nom == "avis1" and r > 0.1 else "")
        texte(d, (110, 880), legende, 36, GRIS)
    elif nom == "page":
        poser(im, d, photo("page_du_matin", 820), 110, 60)
        for debut, y, nombre, detail in ((0.45, 150, "662", "avis de marché lus"), (0.7, 490, "19", "marchés informatiques proposés")):
            if vient(debut):
                texte(d, (1420, y + 100), nombre, 150, ENCRE, True, "mm")
                texte(d, (1420, y + 220), detail, 42, GRIS, ancre="mm")
    elif nom == "carte":
        capture = photo("page_du_matin", 1560, (40, 760, 1490, 1165))
        poser(im, d, capture, 180, 130)
        for debut, x, titre, detail in ((0.25, 180, "Date limite", "à l'heure de Paris"), (0.5, 715, "Catégorie", "cinq métiers de l'informatique"),
                                        (0.72, 1250, "Confiance", "haute, moyenne ou basse")):
            if vient(debut):
                carte(d, (x, 640, x + 490, 830))
                texte(d, (x + 245, 705), titre, 46, ENCRE, True, "mm")
                texte(d, (x + 245, 770), detail, 32, GRIS, ancre="mm")
    elif nom == "verifier":
        capture = photo("a_verifier", 1420)
        poser(im, d, capture, 250, 80)
        if r > 0.5:
            k = capture.width / 1530
            d.rounded_rectangle((250 + 46 * k, 80 + 205 * k, 250 + 1484 * k, 80 + 482 * k), 12, outline=BLEU, width=7)
    elif nom == "question":
        texte(d, (960, 200), "La question", 46, "#B8CCE0", ancre="mm")
        paragraphe(d, (960, 330), "Un petit modèle spécialisé trie-t-il aussi bien qu'un grand modèle d'IA ?", 82, 1500, BLANC, True)
        texte(d, (960, 720), "pour moins cher, et plus vite", 48, "#B8CCE0", ancre="mm")
    elif nom == "methodes":
        texte(d, (110, 60), "Quatre méthodes, les mêmes annonces", 54, gras=True)
        for i, (titre, detail) in enumerate([("Règle", "des mots-clés choisis d'avance"), ("TF-IDF", "une méthode statistique classique"),
                                             ("Petit modèle", "DistilCamemBERT, spécialisé sur 2 500 annonces"), ("Grand modèle", "Mistral Small 3.2, 24 milliards de paramètres")]):
            if vient(0.08 + i * 0.1):
                x = 110 + i * 432
                carte(d, (x, 220, x + 404, 560))
                texte(d, (x + 202, 310), titre, 48, ENCRE, True, "mm")
                paragraphe(d, (x + 202, 380), detail, 33, 340, GRIS)
        if vient(0.6):
            texte(d, (960, 720), "300 annonces de test, utilisées une seule fois", 54, ENCRE, True, "mm")
    elif nom == "notes":
        texte(d, (110, 60), "La qualité du tri sur 300 annonces jamais vues", 54, gras=True)
        texte(d, (110, 140), "F1 moyen, de 0 à 1 : plus la barre est longue, mieux c'est", 34, GRIS)
        for i, (titre, note) in enumerate([("Grand modèle", 0.81), ("TF-IDF", 0.71), ("Petit modèle spécialisé", 0.69), ("Règle par mots-clés", 0.67)]):
            y, longueur = 270 + i * 150, 1150 * note * doux((r - 0.05) / 0.25)
            texte(d, (540, y + 32), titre, 40, ENCRE, titre.startswith("Petit"), "rm")
            d.rounded_rectangle((570, y, 570 + max(longueur, 8), y + 64), 4, fill=BLEU if titre.startswith("Petit") else PALE)
            texte(d, (590 + longueur, y + 32), f"{note:.2f}".replace(".", ","), 44, ENCRE, True, "lm") if r > 0.3 else None
        d.line((570, 250, 570, 805), fill=GRIS, width=2)
    elif nom == "choix":
        texte(d, (110, 60), "Marchés informatiques manqués, sur 195", 54, gras=True)
        for debut, x, nombre, titre in ((0.5, 180, "6", "avec la page gratuite, TF-IDF"), (0.72, 1000, "23", "avec le filtre officiel")):
            if vient(debut):
                carte(d, (x, 230, x + 740, 700))
                texte(d, (x + 370, 410), nombre, 210, ENCRE, True, "mm")
                texte(d, (x + 370, 600), titre, 40, GRIS, ancre="mm")
        texte(d, (960, 790), "Le grand modèle n'en manque aucun, mais il demande un compte payant.", 38, GRIS, ancre="mm")
    elif nom == "qualite":
        texte(d, (110, 60), "La qualité dans le temps", 54, gras=True)
        for debut, x, titre, detail in ((0.05, 180, "À chaque modification", "150 annonces sont triées de nouveau. Si le résultat est moins bon, GitHub refuse."),
                                        (0.5, 1000, "Chaque lundi", "Les 4 dernières semaines sont comparées à 130 semaines de référence.")):
            if vient(debut):
                carte(d, (x, 230, x + 740, 700))
                texte(d, (x + 370, 330), titre, 52, ENCRE, True, "mm")
                paragraphe(d, (x + 370, 430), detail, 42, 620, GRIS)
    elif nom == "limites":
        texte(d, (110, 60), "Ce que ce projet ne prouve pas", 54, gras=True)
        for debut, x, titre, detail in ((0.05, 180, "Les réponses attendues", "Elles viennent d'un jury de trois modèles d'IA, sans relecture humaine."),
                                        (0.5, 1000, "« Data et IA »", "10 marchés sur 15 sont bien rangés. C'est la catégorie la plus rare.")):
            if vient(debut):
                carte(d, (x, 230, x + 740, 700))
                texte(d, (x + 370, 330), titre, 52, ENCRE, True, "mm")
                paragraphe(d, (x + 370, 430), detail, 42, 620, GRIS)
    else:
        texte(d, (960, 240), "Bon Appel", 130, BLANC, True, "mm")
        texte(d, (960, 390), "bon-appel.streamlit.app", 64, "#8DBBF0", True, "mm")
        texte(d, (960, 520), "Python  ·  scikit-learn  ·  Transformers  ·  FastAPI  ·  Streamlit  ·  Docker  ·  Terraform", 38, BLANC, ancre="mm")
        for i, ligne in enumerate(["Projet personnel, sans lien officiel avec la DILA. Source : BOAMP, DILA, Licence Ouverte.", "Voix de synthèse : Piper, voix SIWIS (CC-BY 4.0)."]):
            texte(d, (960, 680 + i * 52), ligne, 32, "#B8CCE0", ancre="mm")
    return im


def sous_titre(im: Image.Image, nom: str, t: str) -> None:
    if nom == "question":  # la phrase est déjà écrite en grand
        return
    d = ImageDraw.Draw(im)
    ls = lignes(t, 38, 1600, True)
    haut, moitie = 1056 - len(ls) * 52 - 20, max(police(38, True).getlength(x) for x in ls) / 2 + 34
    d.rounded_rectangle((960 - moitie, haut, 960 + moitie, 1056), 14, fill="#0B1B2B")
    for i, ligne in enumerate(ls):
        texte(d, (960, haut + 36 + i * 52), ligne, 38, BLANC, True, "mm")


def parler(fichier: Path) -> list[float]:
    """Écrit la voix dans un fichier et renvoie la durée de chaque phrase."""
    import numpy as np
    from piper_tts import PiperVoice, SynthesisConfig
    voix, morceaux, durees = PiperVoice.load(str(VOIX)), [], []
    for _, affiche, lu in PHRASES:
        parties = list(voix.synthesize(lu or affiche, SynthesisConfig(length_scale=1.0)))
        taux = parties[0].sample_rate
        son = np.concatenate([x for p in parties for x in (p.audio_int16_array, np.zeros(int(0.18 * taux), np.int16))])
        n = int(np.ceil((len(son) / taux + PAUSE) * IPS))  # un nombre entier d'images : le son reste calé
        morceaux.append(np.pad(son, (0, n * taux // IPS - len(son))))
        durees.append(n / IPS)
    with wave.open(str(fichier), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(taux)
        w.writeframes(np.concatenate(morceaux).tobytes())
    return durees


def main() -> None:
    verifier_les_chiffres()
    with tempfile.TemporaryDirectory() as dossier:
        if "--images" in sys.argv:
            planche = Image.new("RGB", (3 * 640, 4 * 360))
            for i, (nom, t, _) in enumerate(PHRASES):
                im = scene(nom, 1)
                sous_titre(im, nom, t)
                planche.paste(im.resize((640, 360), Image.LANCZOS), (i % 3 * 640, i // 3 * 360))
            planche.save(RACINE / "data" / "planche_video.png")
            return
        import imageio_ffmpeg
        durees = parler(Path(dossier) / "voix.wav")
        print("durée :", round(sum(durees), 1), "s", durees)
        ff = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(IPS),
                               "-i", "-", "-i", str(Path(dossier) / "voix.wav"), "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "44100", "-c:v", "libx264", "-threads", "4",
                               "-preset", "veryfast", "-tune", "stillimage", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                               "-movflags", "+faststart", str(SORTIE)], stdin=subprocess.PIPE)
        for (nom, t, _), duree in zip(PHRASES, durees):
            octets = b""
            for k in range(round(duree * IPS)):
                if k % 2 == 0:  # une image dessinée sur deux : deux fois plus vite, et c'est invisible
                    im = scene(nom, min(k / IPS / (duree - PAUSE), 1))
                    sous_titre(im, nom, t)
                    octets = im.tobytes()
                ff.stdin.write(octets)
        ff.stdin.close()
        if ff.wait():
            raise SystemExit("ffmpeg a échoué")
    print(SORTIE.name, round(SORTIE.stat().st_size / 1e6, 1), "Mo")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
