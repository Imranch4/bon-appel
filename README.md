# Bon Appel : le tri des appels d'offres informatiques

[![Tests](https://github.com/Imranch4/bon-appel/actions/workflows/tests.yml/badge.svg)](https://github.com/Imranch4/bon-appel/actions/workflows/tests.yml) · [**Ouvrir la page**](https://bon-appel.streamlit.app) · [**Vidéo (1 min 22)**](docs/video/bon-appel.mp4) · [English version](README.en.md)

**Un petit modèle spécialisé trie-t-il aussi bien qu'un grand modèle d'IA, pour moins cher et plus vite ?**

Chaque jour de semaine, environ 260 avis de marchés publics paraissent au BOAMP, le Bulletin officiel des annonces des marchés publics. Bon Appel les lit et montre chaque matin à un commercial ceux qui concernent l'informatique, rangés par catégorie. Le projet compare quatre façons de faire ce tri, puis met la meilleure méthode gratuite en ligne.

[![La page du 17 décembre 2026](docs/images/page_du_matin.png)](https://bon-appel.streamlit.app)

*Le matin du 17 décembre 2026 : 662 avis lus, 19 marchés proposés. Après 12 heures sans visite, la page en ligne s'endort : il faut la réveiller et attendre un peu.*

## La réponse

**Non. Le grand modèle trie nettement mieux, et le petit ne bat même pas TF-IDF, une méthode classique bien plus simple.** Le petit est pourtant 9 à 37 fois moins cher que le grand, et 2 à 9 fois plus rapide, selon la machine.

| Méthode | F1 moyen | « Data et IA » trouvées | Marchés manqués sur 195 | Prix de 1 000 annonces |
|---|---|---|---|---|
| Règle par mots-clés | 0,67 | 10 sur 15 | 32 | moins de 0,0001 $ |
| **TF-IDF, utilisé par la page** | 0,71 | 10 sur 15 | 6 | moins de 0,0001 $ |
| Petit modèle spécialisé (DistilCamemBERT) | 0,69 | 9 sur 15 | 4 | 0,006 $ |
| **Grand modèle (Mistral Small 3.2)** | **0,81** | **13 sur 15** | **0** | 0,238 $ |

Le F1 moyen va de 0 à 1 et compte autant chaque catégorie. Notes sur 300 annonces jamais vues, utilisées une seule fois.

- **Le meilleur choix est le grand modèle :** pour un commercial, un marché manqué coûte plus cher qu'une annonce lue pour rien. Mais il demande un compte payant.
- **La page gratuite utilise TF-IDF :** dans ce test, il manque 6 marchés, contre 23 pour le filtre officiel du BOAMP. Ramené à une vraie matinée, cet avantage n'est pas encore certain.
- **Le petit modèle est écarté** par une règle écrite avant le test : à qualité égale, le plus simple gagne.

Les fourchettes, les temps et l'analyse de 30 erreurs sont dans l'[évaluation finale](docs/09_evaluation.md).

## Les objectifs

Ils ont été [fixés avant de créer les modèles](docs/03_cahier_des_charges.md). Résultats de TF-IDF, la méthode de la page :

| Objectif | Limite | Résultat | |
|---|---|---|---|
| F1 moyen des six catégories | 0,70 ou plus | 0,71 | ✅ Atteint |
| Marchés « Data et IA » manqués | 20 % ou moins | 33 % | ❌ **Manqué** |
| Part utile de la liste proposée | 80 % ou plus | 88 % | ✅ Atteint |
| Temps par annonce, sans carte graphique | 1 seconde ou moins | 0,0013 seconde | ✅ Atteint |

## Comment ça marche

```mermaid
flowchart LR
  A["BOAMP<br/>API ouverte"] --> B["Nettoyage<br/>contacts retirés"] --> C["Entrée<br/>mots-clés et codes officiels"] --> D["TF-IDF<br/>catégorie et confiance"] --> E["Page du matin<br/>Streamlit"]
```

- **Dans le doute, l'annonce n'est pas cachée.** Si le tri la range hors sujet sans être sûr, elle va dans « À vérifier ». Dans le test, 5 des 6 marchés manqués y étaient.
- **Les noms et les e-mails** des acheteurs ne sont ni enregistrés ni affichés.
- **Le tri existe aussi en service** ([FastAPI](docs/10_application.md)), pour être utilisé par un autre outil. Une image Docker contient la page et le service.
- **L'hébergement Azure est décrit avec Terraform** et son coût est calculé, mais il n'a [jamais été créé](docs/11_deploiement.md). La page tourne sur Streamlit Community Cloud.

## Ce qui rend les résultats solides

- L'entraînement utilise des annonces de 2024 et 2025, le test des annonces de juillet à novembre 2026.
- Une annonce et sa correction restent toujours du même côté.
- Les règles de jugement sont écrites avant les mesures, et le test n'a servi qu'une fois.
- Le grand modèle étiquette l'entraînement, jamais le test.
- **À chaque modification,** un [contrôle](docs/12_qualite.md) trie 150 annonces fixes et refuse un tri moins bon.
- **Chaque lundi,** un [suivi](docs/12_qualite.md) vérifie que les annonces ressemblent encore à celles de la période de référence.

## Limites

- **Aucune personne n'a relu les réponses attendues.** Elles viennent d'un [jury de trois modèles d'IA](docs/05_annotation.md) : les notes mesurent l'accord avec ce jury.
- **« Data et IA » reste difficile :** la catégorie est rare, avec 15 annonces sur 300, et sa note est peu précise.
- **Un marché sans mot-clé ni code informatique n'apparaît pas** dans la page.
- L'annonce officielle fait toujours foi.

## Lancer le projet (Windows)

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\streamlit run app\page.py --server.address localhost
```

La dernière commande ouvre la page du matin. Elle n'a besoin ni de compte ni de clé.

## Documentation

| | |
|---|---|
| Comprendre | [Besoin](docs/01_besoin.md) · [Faisabilité](docs/02_faisabilite.md) · [Cahier des charges](docs/03_cahier_des_charges.md) · [Architecture](docs/04_architecture.md) |
| Étiqueter | [Guide d'annotation](docs/guide_annotation.md) · [Petit lot et test](docs/05_annotation.md) · [Annonces d'entraînement](docs/07_donnees_entrainement.md) |
| Comparer | [Méthodes simples](docs/06_methodes_simples.md) · [Petit modèle](docs/08_fine_tuning.md) · [Évaluation finale](docs/09_evaluation.md) |
| Utiliser | [Application](docs/10_application.md) · [Déploiement](docs/11_deploiement.md) · [Qualité dans le temps](docs/12_qualite.md) |
| Refaire | [Préparation du PC](docs/00_preparation.md) · [Données](data/README.md) |

## Données et licence

Annonces de l'[API ouverte du BOAMP](https://www.data.gouv.fr/datasets/api-boamp), publiées par la DILA sous Licence Ouverte. Le dépôt contient les numéros et les catégories de [2 500 annonces d'entraînement](docs/resultats/07_etiquettes_entrainement.csv), de [150 annonces de mise au point](config/petit_lot.csv) et des [300 annonces de test](docs/resultats/09_reponses.csv), pas leurs textes.

Projet personnel, sans lien officiel avec la DILA. Code sous [licence MIT](LICENSE).
