"""Accès à l'API ouverte du BOAMP (aucune clé nécessaire)."""
import gzip
import json
import time
import urllib.error
import urllib.parse
import urllib.request

API_BOAMP = "https://boamp-datadila.opendatasoft.com/api/explore/v2.1/catalog/datasets/boamp"
ESSAIS = 3


def decompresser(corps: bytes) -> str:
    """Texte de la réponse. L'API compresse parfois sans qu'on le demande : on regarde le contenu.

    Un fichier gzip commence toujours par les deux mêmes octets, 1f 8b.
    """
    return (gzip.decompress(corps) if corps[:2] == b"\x1f\x8b" else corps).decode("utf-8")


def demander(service: str, parametres: dict, lire, attente: int = 120):
    """Appelle l'API et renvoie `lire(texte)`. Réessaie si le réseau ou le serveur a un problème passager."""
    adresse = f"{API_BOAMP}/{service}?" + urllib.parse.urlencode(parametres)
    for essai in range(1, ESSAIS + 1):
        try:
            # Réponse compressée : environ six fois moins à télécharger.
            demande = urllib.request.Request(adresse, headers={"Accept-Encoding": "gzip"})
            with urllib.request.urlopen(demande, timeout=attente) as reponse:
                return lire(decompresser(reponse.read()))
        except (OSError, EOFError, ValueError) as erreur:
            # Une demande mal écrite (erreur 4xx) échouera toujours : inutile d'insister.
            mal_ecrite = isinstance(erreur, urllib.error.HTTPError) and erreur.code < 500 and erreur.code != 429
            if mal_ecrite or essai == ESSAIS:
                raise
            time.sleep(2 * essai)


def exporter(champs: list[str], filtre: str, attente: int = 120) -> list[dict]:
    """Renvoie toutes les annonces qui passent le filtre, avec les champs demandés.

    Les annonces contiennent des noms et des e-mails dans le champ « donnees » :
    ne demander ce champ que si on en a besoin, et ne jamais l'afficher.
    """
    return demander("exports/jsonl", {"select": ",".join(champs), "where": filtre},
                    # Couper seulement sur \n : splitlines() couperait aussi au milieu d'une description.
                    lambda texte: [json.loads(ligne) for ligne in texte.split("\n") if ligne.strip()], attente)


def compter(filtre: str = "") -> int:
    """Nombre d'annonces qui passent le filtre, sans les télécharger. Sans filtre : toutes les annonces."""
    parametres = {"limit": 0} | ({"where": filtre} if filtre else {})
    return demander("records", parametres, lambda texte: json.loads(texte)["total_count"], attente=60)
