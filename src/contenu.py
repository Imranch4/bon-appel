"""Garde seulement le titre, la description et les codes CPV d'une annonce.

Le champ « donnees » contient aussi des noms, des e-mails et des téléphones.
Ce module ne lit que les cases qui décrivent le marché : les cases de contact
ne sont donc jamais enregistrées.

Code CPV : nomenclature européenne qui décrit l'achat (72 = services informatiques).
"""
import html
import json
import re
import unicodedata

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
TELEPHONE = re.compile(r"(?<!\d)(?:\+33|0033|0)\s?[1-9](?:[\s.\-]?\d{2}){4}(?!\d)")


def masquer(texte: str) -> str:
    """Remplace les e-mails et les téléphones écrits au milieu d'une description.

    Remet d'abord les caractères codés : « &amp;quot; » redevient un guillemet. Certaines
    annonces sont codées deux fois, et un e-mail codé échapperait au masque.
    """
    texte = html.unescape(html.unescape(texte))
    return TELEPHONE.sub("[téléphone]", EMAIL.sub("[e-mail]", texte))


def normaliser(texte: str | None) -> str:
    """Minuscules, sans accents ni ponctuation : « L’accès Internet ! » devient « l acces internet »."""
    texte = (texte or "").replace("œ", "oe").replace("Œ", "oe").replace("æ", "ae").replace("Æ", "ae")
    # On retire seulement les accents. Les autres signes, comme l'apostrophe courbe, deviennent des espaces.
    sans_accents = "".join(c for c in unicodedata.normalize("NFKD", texte) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", sans_accents.lower()).strip()


def liste(valeur) -> list:
    """Le BOAMP écrit une case seule ou une liste de cases : toujours renvoyer une liste."""
    if valeur is None:
        return []
    return valeur if isinstance(valeur, list) else [valeur]


def aller(bloc, *cles):
    """Descend dans le bloc, case après case. Renvoie None si une case manque."""
    for cle in cles:
        if not isinstance(bloc, dict):
            return None
        bloc = bloc.get(cle)
    return bloc


def textes(valeur) -> list[str]:
    """Textes d'une case, qu'elle soit écrite seule, en liste ou avec une langue."""
    resultat = []
    for v in liste(valeur):
        if isinstance(v, dict):
            v = v.get("#text")
        if isinstance(v, str) and v.strip():
            resultat.append(" ".join(v.split()))
    return resultat


def codes_cpv(bloc) -> list[str]:
    """Tous les codes CPV du bloc, dans l'ordre, sans doublon."""
    trouves = []

    def parcourir(b, dans_cpv=False):
        if isinstance(b, dict):
            for cle, v in b.items():
                parcourir(v, cle in ("cbc:ItemClassificationCode", "classPrincipale") or (dans_cpv and cle == "#text"))
        elif isinstance(b, list):
            for v in b:
                parcourir(v, dans_cpv)
        elif dans_cpv and isinstance(b, str) and re.match(r"\d{8}", b):
            trouves.append(b[:8])

    parcourir(bloc)
    return list(dict.fromkeys(trouves))


def extraire(donnees: str) -> dict:
    """Renvoie le format, la description, le CPV principal, tous les CPV et le nombre de lots."""
    racine = json.loads(donnees)
    forme = next(iter(racine))
    corps = racine[forme]
    morceaux, principal, lots, zone_cpv = [], [], [], corps

    if forme == "EFORMS":
        avis = next((v for v in corps.values() if isinstance(v, dict)), {})
        projet = avis.get("cac:ProcurementProject")
        lots = liste(avis.get("cac:ProcurementProjectLot"))
        projets = [projet] + [aller(lot, "cac:ProcurementProject") for lot in lots]
        for p in projets:
            morceaux += textes(aller(p, "cbc:Name")) + textes(aller(p, "cbc:Description"))
        principal = codes_cpv(aller(projet, "cac:MainCommodityClassification"))
        zone_cpv = projets
    elif forme == "FNSimple":
        nature = aller(corps, "initial", "natureMarche")
        lots = liste(aller(corps, "initial", "lots", "lot"))
        morceaux += textes(aller(nature, "intitule")) + textes(aller(nature, "description"))
        for lot in lots:
            morceaux += textes(aller(lot, "intitule")) + textes(aller(lot, "description"))
        principal = codes_cpv(aller(nature, "codeCPV", "objetPrincipal"))
    elif forme == "MAPA":
        initial = aller(corps, "initial")
        lots = liste(aller(initial, "lots", "lot"))
        morceaux += textes(aller(initial, "description", "objet"))
        morceaux += textes(aller(initial, "caracteristiques", "principales"))
        for lot in lots:
            morceaux += textes(aller(lot, "intitule")) + textes(aller(lot, "description"))
    elif forme == "DSP":
        marche = aller(corps, "initial", "descriptionMarche")
        lots = liste(aller(marche, "lot"))
        morceaux += textes(aller(marche, "titreMarche")) + textes(aller(marche, "description"))
        for lot in lots:
            morceaux += textes(aller(lot, "description"))
        principal = codes_cpv(aller(marche, "CPV", "objetPrincipal"))
    elif forme == "DIVERS":
        description = aller(corps, "initial", "description")
        morceaux += textes(aller(description, "objet", "txtLibre", "champsLibre"))
        principal = codes_cpv(aller(description, "descriptionMarche", "CPV", "objetPrincipal"))

    # Une phrase répétée dans chaque lot n'est gardée qu'une fois.
    return {
        "forme": forme,
        "description": masquer("\n".join(dict.fromkeys(morceaux))),
        "cpv_principal": principal[0] if principal else None,
        "cpv": codes_cpv(zone_cpv),
        "nb_lots": len(lots),
    }
