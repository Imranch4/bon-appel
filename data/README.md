# Les données : le BOAMP

Le BOAMP est le Bulletin officiel des annonces des marchés publics.

| | |
|---|---|
| Producteur | DILA (Direction de l'information légale et administrative) |
| Fiche officielle | [API BOAMP sur data.gouv.fr](https://www.data.gouv.fr/datasets/api-boamp) |
| Accès | [API ouverte](https://boamp-datadila.opendatasoft.com/explore/dataset/boamp/api/), sans clé |
| Licence | [Licence Ouverte](https://github.com/etalab/licence-ouverte/blob/master/LO.md) : réutilisation libre si on cite la source et la date |
| Mise à jour | 2 fois par jour, selon la fiche officielle |
| Taille | 1 741 055 annonces, du 2 mars 2015 au 30 décembre 2026 (relevé le 30 décembre 2026) |

Les textes des annonces ne sont pas sur GitHub. Le dépôt contient seulement leurs numéros, avec leur catégorie :

| Lot | Annonces | Fichier |
|---|---|---|
| Entraînement | 2 500 | [07_etiquettes_entrainement.csv](../docs/resultats/07_etiquettes_entrainement.csv) |
| Mise au point (petit lot) | 150 | [petit_lot.csv](../config/petit_lot.csv) |
| Test, avec la réponse de chaque méthode | 300 | [09_reponses.csv](../docs/resultats/09_reponses.csv) |

Aucune personne n'a relu ces catégories : elles viennent de [modèles d'IA](../docs/05_annotation.md). Avec un numéro, on retrouve l'annonce officielle dans l'API ouverte.

`python src/telecharger_echantillon.py` recrée l'échantillon de la [faisabilité](../docs/02_faisabilite.md) dans `data/raw/` (15 Mo) :

- `fiches_AAAA-MM.jsonl.gz` : 12 mois de fiches courtes ;
- `textes_AAAA-MM.jsonl.gz` : 2 mois avec la description et les codes CPV, sans les cases de contact.

## Champs utiles

| Champ | Contenu |
|---|---|
| `idweb` | Numéro de l'annonce |
| `objet` | Titre du marché |
| `descripteur_libelle` | Mots-clés officiels |
| `nomacheteur` | Organisme qui achète |
| `dateparution` | Date de publication |
| `datelimitereponse` | Date limite pour répondre |
| `nature_libelle` | Avis de marché, rectificatif, résultat de marché ou modification |
| `annonce_lie` | Numéros des annonces liées |
| `donnees` | Contenu complet de l'annonce |
| `url_avis` | Lien officiel |

## Données personnelles

Sur 100 annonces du 29 décembre 2026, 74 contiennent au moins une adresse e-mail dans `donnees`, et aucune dans `objet`. Les règles du projet :

- les textes des annonces restent sur le PC, dans ce dossier ignoré par Git ;
- les noms et les e-mails ne sont jamais affichés ;
- ils ne sont jamais envoyés à une IA en ligne ;
- un test bloque l'envoi si une adresse e-mail se trouve dans un fichier publié.
