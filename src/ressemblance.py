"""Classe des annonces selon leur ressemblance avec un thème, sans choisir leur catégorie.

Sert seulement à savoir où chercher les annonces rares pour le tirage du test.
Le calcul se fait sur le PC, avec Ollama : aucun texte ne part en ligne.
"""
import json
import math
import urllib.request

OLLAMA = "http://127.0.0.1:11434/api/embed"
MODELE = "embeddinggemma"  # le plus rapide des modèles essayés sur ce PC
COEURS = 6  # la moitié du processeur, pour que le PC reste utilisable
LONGUEUR_MAX = 220  # titre et début de description, pour rester rapide

# Une phrase par façon de parler du thème : on garde la meilleure ressemblance.
THEMES = {
    "data_ia": ["intelligence artificielle et science des données",
                "entrepôt de données, statistiques et tableaux de bord décisionnels",
                "stratégie, gouvernance et valorisation des données"],
    "cybersecurite": ["cybersécurité et protection contre les cyberattaques",
                      "audit et surveillance de la sécurité des systèmes d'information"],
}


def vecteurs(textes: list[str]) -> list[list[float]]:
    """Transforme chaque texte en une liste de nombres, de longueur 1."""
    resultat = []
    for debut in range(0, len(textes), 32):
        corps = json.dumps({"model": MODELE, "input": textes[debut:debut + 32], "options": {"num_thread": COEURS}}).encode()
        demande = urllib.request.Request(OLLAMA, corps, {"Content-Type": "application/json"})
        with urllib.request.urlopen(demande, timeout=120) as reponse:
            for v in json.load(reponse)["embeddings"]:
                norme = math.sqrt(sum(x * x for x in v))
                resultat.append([x / norme for x in v])
    return resultat


def ressemblances(annonces: list[dict]) -> dict[str, list[float]]:
    """Pour chaque thème, une note par annonce : plus elle est haute, plus le sujet est proche."""
    # Ces débuts de phrase sont ceux que le modèle attend pour une recherche.
    questions = {t: vecteurs([f"task: search result | query: {p}" for p in phrases]) for t, phrases in THEMES.items()}
    corps = vecteurs([f"title: {a['objet'][:120]} | text: {(a['description'] or a['objet'])[:LONGUEUR_MAX - 60]}"
                      for a in annonces])
    return {t: [max(sum(x * y for x, y in zip(q, v)) for q in qs) for v in corps] for t, qs in questions.items()}
