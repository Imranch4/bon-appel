# Fine-tuning : spécialiser un petit modèle

Le **fine-tuning** consiste à prendre un modèle qui connaît déjà le français, puis à lui apprendre une tâche précise avec des exemples. Ici, la tâche est de ranger une annonce dans une des six catégories, et les exemples sont les [2 500 annonces étiquetées](07_donnees_entrainement.md).

**Résultat :** le modèle retenu est DistilCamemBERT, le plus léger des trois. Sur les annonces d'entraînement, il fait un peu mieux que TF-IDF : 0,81 contre 0,78 de F1 moyen. Sur le petit lot, l'écart va dans le même sens, mais il peut être dû au hasard. Le test décidera.

## Les règles, fixées avant les essais

Elles sont dans [config/regles.toml](../config/regles.toml).

- **Le choix se fait sur les annonces d'entraînement**, par validation croisée en 3 parties : chaque annonce est notée par un modèle qui ne l'a jamais vue. TF-IDF et les petits modèles utilisent les mêmes parties.
- **Le modèle le plus léger gagne** s'il est à moins de 0,02 du meilleur F1 moyen. Il devra tourner sur un processeur ordinaire.
- **Le petit lot sert de contrôle.** Ses étiquettes ne partent pas sur Colab : le programme ne peut pas s'en servir pour choisir.
- **Le test reste fermé.** Le paquet envoyé sur Colab n'est pas créé si une annonce de test s'y trouve.

## L'adversaire : TF-IDF avec 2 500 annonces

À l'étape des [méthodes simples](06_methodes_simples.md), TF-IDF apprenait sur 120 annonces. Il apprend maintenant sur 2 500, avec 24 réglages essayés. Le meilleur : morceaux de 3 à 5 lettres, titre compté 1 fois, alpha = 0,1.

| F1 | TF-IDF, validation croisée sur 2 500 annonces | Règle par mots-clés, mêmes annonces | TF-IDF, contrôle sur le petit lot |
|---|---|---|---|
| Data et IA | 0,66 | 0,45 | 0,76 |
| Développement logiciel | 0,86 | 0,71 | 0,82 |
| Infrastructure et cloud | 0,79 | 0,61 | 0,80 |
| Cybersécurité | 0,79 | 0,71 | 0,74 |
| Conseil et assistance | 0,69 | 0,49 | 0,65 |
| Hors sujet | 0,85 | 0,72 | 0,81 |
| **Moyenne** | **0,78** | **0,61** | **0,76** (entre 0,67 et 0,83) |

- **Plus d'exemples aident beaucoup.** Sur le petit lot, TF-IDF passe de 0,59 à 0,76, et trouve 92 % des marchés « Data et IA » au lieu de 47 %.
- **La règle par mots-clés fait moins bien** : 0,61 sur des annonces qu'elle n'a jamais vues, contre 0,79 sur le petit lot, où elle avait été corrigée. Cette première note était bien trop optimiste, comme annoncé.
- **Attention :** les notes sur 2 500 annonces mesurent l'accord avec le grand modèle, qui les a étiquetées. Celles du petit lot mesurent l'accord avec une autre IA.

Programme : [src/entrainer_tfidf.py](../src/entrainer_tfidf.py). Résultats : [08_tfidf.json](resultats/08_tfidf.json).

## Les trois candidats

Tous sont français, publiés sur Hugging Face sous licence MIT, qui permet de les modifier et de les republier. Leur version est fixée.

| Modèle | Paramètres | Pourquoi l'essayer |
|---|---|---|
| [DistilCamemBERT](https://huggingface.co/cmarkea/distilcamembert-base) | 68 millions | Version allégée du modèle français CamemBERT, donc plus rapide |
| [CamemBERTv2](https://huggingface.co/almanach/camembertv2-base) | 112 millions | Appris sur des textes français plus récents |
| [CamemBERTav2](https://huggingface.co/almanach/camembertav2-base) | 111 millions | Meilleur que CamemBERTv2 en classement de textes, selon ses auteurs, mais calcul plus lourd |

Pour comparer, le grand modèle a 24 milliards de paramètres.

## Le travail sur Colab

Notebook : [fine_tuning.ipynb](../notebooks/fine_tuning.ipynb). Programme : [src/entrainer.py](../src/entrainer.py).

1. **Répéter.** Tout le programme tourne sur 60 annonces très courtes, pour voir une erreur avant la partie longue.
2. **Essayer.** Les trois modèles sont essayés avec deux vitesses d'apprentissage. Chaque essai est noté dans **MLflow**, un carnet qui garde les réglages, les notes et la durée. Les essais de TF-IDF y sont déjà.
3. **Entraîner.** Le modèle retenu apprend sur les 2 500 annonces, en les relisant 5 fois.
4. **Convertir.** Le modèle passe au format **ONNX**, qui tourne sans PyTorch. Une version compressée est gardée si elle donne la même réponse pour au moins 98 % des annonces du petit lot.

Un modèle lit au plus 512 morceaux de mots. Une annonce plus longue est coupée à la fin.

**Un piège évité.** Le programme a d'abord été essayé sur le PC, avec les mêmes versions des outils que Colab. Le découpage de CamemBERTv2 y était faux : les mots étaient coupés lettre par lettre, sans aucun message d'erreur. La moitié des annonces dépassait alors la limite, et ce modèle aurait été mal noté sans raison. Le fichier de découpage est maintenant lu directement.

## Le choix du modèle

F1 moyen en validation croisée sur les 2 500 annonces. La durée est celle de l'essai complet, en 3 parties, sur une carte graphique Tesla T4.

| Modèle | Vitesse d'apprentissage | F1 moyen | Durée |
|---|---|---|---|
| DistilCamemBERT | 0,00002 | 0,802 | 2,9 min |
| **DistilCamemBERT** | **0,00005** | **0,811** | **2,9 min** |
| CamemBERTv2 | 0,00002 | 0,823 | 5,4 min |
| CamemBERTv2 | 0,00005 | 0,819 | 5,5 min |
| CamemBERTav2 | 0,00002 | 0,798 | 9,4 min |
| CamemBERTav2 | 0,00005 | 0,808 | 9,4 min |

CamemBERTv2 a la meilleure note. DistilCamemBERT est à 0,012 derrière, donc à moins de 0,02 : la règle le désigne, car il est plus léger. Il a ensuite appris sur les 2 500 annonces en 83 secondes.

## Petit modèle contre TF-IDF

| F1 | Petit modèle, validation croisée | TF-IDF, mêmes annonces | Petit modèle, contrôle sur le petit lot |
|---|---|---|---|
| Data et IA | 0,69 | 0,66 | 0,82 |
| Développement logiciel | 0,89 | 0,86 | 0,89 |
| Infrastructure et cloud | 0,84 | 0,79 | 0,87 |
| Cybersécurité | 0,84 | 0,79 | 0,84 |
| Conseil et assistance | 0,73 | 0,69 | 0,67 |
| Hors sujet | 0,88 | 0,85 | 0,85 |
| **Moyenne** | **0,81** | **0,78** | **0,82** (entre 0,75 et 0,89) |

| Écart de F1 moyen | Valeur | Fourchette | Ce qu'on peut dire |
|---|---|---|---|
| Contre TF-IDF, sur 2 500 annonces | +0,036 | de +0,016 à +0,056 | Le petit modèle est meilleur, de peu |
| Contre TF-IDF, sur le petit lot | +0,062 | de −0,005 à +0,132 | À peu près aussi bon : l'écart peut venir du hasard |
| Contre le grand modèle, sur le petit lot | −0,041 | de −0,107 à +0,021 | Pas de conclusion |

- **Sur le petit lot**, le petit modèle trouve 92 % des marchés « Data et IA », comme TF-IDF. Selon les étiquettes, 91 % des annonces de sa liste sont vraiment informatiques.
- **Le choix final n'est pas fait.** La [règle fixée au départ](03_cahier_des_charges.md) garde TF-IDF si le test ne montre pas une vraie différence. Avec 300 annonces, une différence de cette taille sera difficile à voir.

## Sur un processeur ordinaire

| | Petit modèle | TF-IDF |
|---|---|---|
| Temps habituel pour une annonce, sur un cœur rapide | 0,16 s | 0,001 s |
| Temps habituel pour une annonce, sur un cœur lent | 0,47 s | 0,003 s |
| Temps dépassé par 5 annonces sur 100, sur un cœur rapide | 0,63 s | 0,003 s |
| Temps dépassé par 5 annonces sur 100, sur un cœur lent | 1,29 s | 0,005 s |
| Taille du fichier | 273 Mo | 2 Mo |

- **Deux sortes de cœurs.** Le processeur du PC a des cœurs rapides et des cœurs lents, qui économisent l'énergie. Le modèle utilise un seul cœur à la fois, et les deux sortes sont mesurées. Une première mesure les mélangeait : elle changeait beaucoup d'une fois à l'autre.
- **Mêmes réponses que sur Colab** pour 100 % des annonces du petit lot.
- **La version compressée est refusée.** Elle pèse 69 Mo, mais elle garde la même réponse pour 94 % des annonces seulement, alors que la règle demande 98 %.
- **Mémoire :** environ 500 Mo pendant le calcul, mesurés sur le PC. L'hébergement prévu a 1 Go en tout : ce sera à vérifier avec l'application complète.

L'objectif est de 1 seconde ou moins par annonce. Il est tenu pour une annonce habituelle, mais les plus longues le dépassent sur un cœur lent. Le temps sera mesuré à nouveau sur le vrai hébergement.

Programme : [src/ranger_petit_modele.py](../src/ranger_petit_modele.py). Résultats : [08_petit_modele.json](resultats/08_petit_modele.json).

## Limites

- Les notes sur les 2 500 annonces mesurent l'accord avec le grand modèle, qui les a étiquetées. Le petit modèle apprend aussi ses erreurs.
- Chaque essai n'a été fait qu'une fois. Avec un autre tirage au hasard au départ, les notes changeraient un peu : les fourchettes n'en tiennent pas compte.
- « Data et IA » et « Conseil et assistance » restent les catégories les plus difficiles.

## Pour refaire ce travail

```powershell
.venv\Scripts\python -m pip install -r requirements-entrainement.txt
.venv\Scripts\python src\entrainer_tfidf.py
.venv\Scripts\python src\emballer_colab.py fine_tuning
.venv\Scripts\python src\ranger_petit_modele.py <chemin de resultats_fine_tuning.zip>
.venv\Scripts\mlflow ui --backend-store-uri sqlite:///mlflow.db
```

Le notebook se lance entre la troisième et la quatrième commande. La dernière commande ouvre la liste des essais à l'adresse http://127.0.0.1:5000.
