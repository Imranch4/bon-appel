# Bon Appel : le tri des appels d'offres informatiques

[![Tests](https://github.com/Imranch4/bon-appel/actions/workflows/tests.yml/badge.svg)](https://github.com/Imranch4/bon-appel/actions/workflows/tests.yml)

**Un petit modèle spécialisé trie-t-il aussi bien qu'un grand modèle d'IA, pour moins cher et plus vite ?**

**[Ouvrir la page du matin](https://bon-appel.streamlit.app)** : les vrais marchés du jour, triés. Après 12 heures sans visite, il faut la réveiller et attendre un peu.

Chaque jour, l'État, les mairies et les hôpitaux publient leurs marchés publics au BOAMP, le Bulletin officiel des annonces des marchés publics. Le but est d'aider un commercial d'une entreprise de services numériques à voir chaque matin les marchés qui le concernent, sans tout lire. Un jour de semaine habituel, 264 avis de marché paraissent, dont 8 avec un mot-clé informatique officiel ([mesure et besoin](docs/01_besoin.md)).

Le projet compare quatre méthodes sur les mêmes annonces : une règle par mots-clés, une méthode statistique classique (TF-IDF et régression logistique), un petit modèle de langue spécialisé et un grand modèle d'IA. Le filtre gratuit du BOAMP, par mots-clés officiels, sert de point de départ : il faut faire mieux que lui.

## Résultat

**Non, le petit modèle ne trie pas aussi bien que le grand.** Il ne fait pas mieux non plus que TF-IDF, bien plus simple. Notes sur 300 annonces jamais vues, utilisées une seule fois :

| Méthode | F1 moyen | « Data et IA » trouvées | Prix de 1 000 annonces |
|---|---|---|---|
| Règle par mots-clés, corrigée | 0,67 | 10 sur 15 | moins de 0,0001 $ |
| TF-IDF | 0,71 | 10 sur 15 | moins de 0,0001 $ |
| Petit modèle spécialisé | 0,69 | 9 sur 15 | 0,006 $ |
| Grand modèle | 0,81 | 13 sur 15 | 0,238 $ |

**Méthode retenue :** le grand modèle est le meilleur, mais il demande un compte payant. L'application gratuite utilise TF-IDF, qui manque 6 marchés informatiques sur 195, contre 23 pour le filtre officiel.

Le F1 va de 0 à 1. Les fourchettes, les temps et les limites sont dans l'[évaluation finale](docs/09_evaluation.md).

## Les catégories

Data et IA, développement logiciel, infrastructure et cloud, cybersécurité, conseil et assistance, hors sujet.

## Les données

Les annonces viennent de l'[API ouverte du BOAMP](https://www.data.gouv.fr/datasets/api-boamp), publiée par la DILA sous Licence Ouverte. Elles contiennent des noms et des e-mails : elles ne sont pas dans ce dépôt. Détails dans [data/README.md](data/README.md).

## Règles d'évaluation

- 300 annonces servent au test final, utilisé une seule fois. Elles sont étiquetées par un [jury de trois IA](docs/05_annotation.md), sans relecture humaine : les notes mesurent l'accord avec ce jury.
- L'entraînement utilise les annonces anciennes, le test les plus récentes.
- Une annonce et son rectificatif restent du même côté.
- Le grand modèle étiquette l'entraînement, jamais le test. Il vient d'une autre famille que le jury.
- Si la méthode classique fait aussi bien que le petit modèle, c'est elle qui est choisie.

## Avancement

- [x] 0. Préparation ([détails](docs/00_preparation.md))
- [x] 1. Besoin ([détails](docs/01_besoin.md))
- [x] 2. Faisabilité ([détails](docs/02_faisabilite.md))
- [x] 3. Cahier des charges ([règles fixées](docs/03_cahier_des_charges.md), [guide d'annotation](docs/guide_annotation.md))
- [x] 4. Architecture ([détails](docs/04_architecture.md))
- [x] 5. Annotation ([détails](docs/05_annotation.md))
- [x] 6. Méthodes simples ([détails](docs/06_methodes_simples.md))
- [x] 7. Données d'entraînement ([détails](docs/07_donnees_entrainement.md))
- [x] 8. Fine-tuning ([détails](docs/08_fine_tuning.md))
- [x] 9. Évaluation ([détails](docs/09_evaluation.md))
- [x] 10. Application ([détails](docs/10_application.md))
- [x] 11. Déploiement ([détails](docs/11_deploiement.md))
- [x] 12. Qualité dans le temps ([détails](docs/12_qualite.md))
- [ ] 13. Documentation

## Installation (Windows)

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python src\verifier_poste.py
.venv\Scripts\python -m pytest -q
```

Pour ouvrir la page du matin sur le PC :

```powershell
.venv\Scripts\streamlit run app\page.py --server.address localhost
```

Projet personnel, sans lien officiel avec la DILA. Code sous [licence MIT](LICENSE).
