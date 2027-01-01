# Évaluation finale

Les 300 annonces de test ont servi une seule fois, le 1er janvier 2027, pour noter toutes les méthodes en même temps.

**La question :** un petit modèle spécialisé trie-t-il aussi bien qu'un grand modèle d'IA, pour moins cher et plus vite ?

**La réponse : non, pas aussi bien.** Il est plus rapide et au moins 9 fois moins cher, mais son F1 moyen est de 0,69 contre 0,81. Il ne fait pas mieux que TF-IDF, une méthode classique plus de 100 fois plus rapide que lui.

**La décision :** le grand modèle est le meilleur, mais il demande un compte payant. L'application gratuite utilise TF-IDF, et le grand modèle reste une [option](#la-méthode-retenue).

## Les notes

| Méthode | F1 moyen | Fourchette | « Data et IA » trouvées | Erreurs sur 300 | Temps par annonce | Prix de 1 000 annonces |
|---|---|---|---|---|---|---|
| Règle par mots-clés, première version | 0,66 | 0,59 à 0,72 | 10 sur 15 | 88 | 0,0002 s | moins de 0,0001 $ |
| Règle par mots-clés, corrigée | 0,67 | 0,59 à 0,73 | 10 sur 15 | 83 | 0,0002 s | moins de 0,0001 $ |
| TF-IDF | 0,71 | 0,64 à 0,76 | 10 sur 15 | 70 | 0,0013 s | moins de 0,0001 $ |
| Petit modèle spécialisé | 0,69 | 0,62 à 0,75 | 9 sur 15 | 74 | 0,1573 s | 0,006 $ |
| **Grand modèle** | **0,81** | 0,75 à 0,86 | **13 sur 15** | **43** | 1,8700 s, avec une carte graphique | 0,238 $ |

- Le **F1 moyen** va de 0 à 1. Il compte autant chaque catégorie, même rare.
- Le **temps** est le temps médian : la moitié des annonces va plus vite. Les quatre premières méthodes tournent sur un seul cœur rapide du PC. Sur un cœur lent, TF-IDF prend 0,0029 s et le petit modèle 0,5656 s.
- Le **prix** utilise le temps moyen sur le cœur rapide. Sur un cœur lent, le petit modèle coûte 0,024 $. Par API, un grand modèle coûterait environ 0,407 $.

Le détail est dans [09_evaluation.json](resultats/09_evaluation.json). Les réponses de chaque méthode, annonce par annonce, sont dans [09_reponses.csv](resultats/09_reponses.csv).

## Les comparaisons

L'écart est « A moins B », en points de F1 moyen. Les verdicts suivent les [règles écrites avant le test](03_cahier_des_charges.md).

| A | B | Écart | Fourchette | Verdict |
|---|---|---|---|---|
| Petit modèle | TF-IDF | −0,013 | −0,068 à 0,041 | À peu près aussi bon |
| Petit modèle | Grand modèle | −0,117 | −0,180 à −0,059 | **Moins bon** |
| TF-IDF | Grand modèle | −0,105 | −0,171 à −0,039 | **Moins bon** |
| Petit modèle | Règle corrigée | 0,026 | −0,048 à 0,101 | À peu près aussi bon |
| TF-IDF | Règle corrigée | 0,038 | −0,035 à 0,115 | À peu près aussi bon |

- **Entre le petit modèle et TF-IDF, la règle désigne TF-IDF.** À qualité égale, le plus simple gagne.
- **Avant le test, le petit modèle semblait meilleur que TF-IDF :** +0,036 sur les annonces d'entraînement et +0,062 sur le petit lot, où l'écart n'était [pas certain](08_fine_tuning.md). Cet avantage ne se retrouve pas sur des annonces plus récentes, étiquetées autrement.
- **L'avantage de l'apprentissage sur la règle corrigée n'est pas prouvé** pour le F1 moyen. Il se voit dans la liste du matin, plus bas.

## Les objectifs

| Objectif fixé avant le test | Règle corrigée | TF-IDF | Petit modèle | Grand modèle |
|---|---|---|---|---|
| F1 moyen de 0,70 ou plus | Non (0,67) | Oui (0,71) | Non (0,69) | Oui (0,81) |
| 20 % ou moins de marchés « Data et IA » manqués | Non (33 %) | Non (33 %) | Non (40 %) | Oui (13 %) |
| Précision de la liste de 80 % ou plus | Oui (94 %) | Oui (88 %) | Oui (86 %) | Oui (94 %) |
| Plus de marchés trouvés que le filtre officiel | Non | Oui | Oui | Oui |
| 1 seconde ou moins sur un processeur ordinaire | Oui | Oui | Oui en moyenne | Non mesuré : il demande une carte graphique |
| 5 fois moins cher que le grand modèle | Oui | Oui | Oui : 37 fois sur un cœur rapide, 9 fois sur un cœur lent | |
| 5 fois plus rapide que le grand modèle | Oui | Oui | Oui sur un cœur rapide (9 fois), non sur un cœur lent (2 fois) | |

Seul le grand modèle atteint les trois objectifs de qualité. TF-IDF en atteint deux : il manque encore un marché « Data et IA » sur trois.

## La liste du matin

Ces chiffres répondent à une question plus simple : l'annonce est-elle informatique ou non ? Le test contient 195 annonces informatiques.

| Liste | Marchés manqués | Annonces inutiles | Part utile de la liste, une vraie matinée | Marchés trouvés, une vraie matinée |
|---|---|---|---|---|
| Filtre officiel du BOAMP | 23 | 31 | 79 % | 89 % |
| Règle corrigée | 32 | 10 | 92 % | 81 % |
| TF-IDF | 6 | 21 | 87 % | 95 % |
| Petit modèle | 4 | 22 | 86 % | 96 % |
| Grand modèle | 0 | 11 | 94 % | 100 % |

Les deux dernières colonnes corrigent le tirage, qui contient exprès plus de data et de cybersécurité que la réalité.

- **TF-IDF fait mieux que le filtre officiel sur la précision :** +8 points, fourchette de 2 à 15. Il semble aussi trouver plus de marchés : +6 points, mais la fourchette va de −1 à 13, donc ce n'est pas certain.
- **La règle par mots-clés propose peu d'annonces inutiles, mais elle manque 32 marchés sur 195.** Elle ne connaît que les mots de sa liste.

## Par catégorie

F1 de chaque catégorie, avec le nombre d'annonces du test :

| Catégorie | Annonces | TF-IDF | Petit modèle | Grand modèle |
|---|---|---|---|---|
| Data et IA | 15 | 0,50 | 0,55 | 0,70 |
| Développement logiciel | 95 | 0,79 | 0,80 | 0,87 |
| Infrastructure et cloud | 42 | 0,79 | 0,74 | 0,82 |
| Cybersécurité | 21 | 0,70 | 0,67 | 0,83 |
| Conseil et assistance | 22 | 0,62 | 0,60 | 0,71 |
| Hors sujet | 105 | 0,84 | 0,81 | 0,93 |

« Data et IA » est la catégorie la moins bien reconnue par les trois modèles. C'est aussi la plus rare : ces notes sont les moins précises du tableau.

## Deux vérifications faites après le test

Elles ont été décidées après avoir vu les notes. Elles contrôlent la conclusion, sans la remplacer ([résultats](resultats/09_verifications.json), programme [src/analyser_erreurs.py](../src/analyser_erreurs.py)).

- **Avec les 280 annonces où le jury est unanime :** les cinq verdicts sont les mêmes. Les notes montent un peu : 0,73 pour TF-IDF, 0,73 pour le petit modèle et 0,85 pour le grand.
- **Avec le petit lot relu par le grand modèle :** il donne les mêmes 150 réponses que pendant l'étiquetage. Il a donc été noté dans les mêmes conditions.

## D'où viennent les erreurs

Au moins un des trois modèles se trompe sur 99 annonces. Tous les trois se trompent sur 27 d'entre elles. Un tirage au sort en a choisi 30 pour chercher la cause ([résultats](resultats/09_erreurs.json)).

| Cause | Annonces sur 30 |
|---|---|
| L'annonce mélange plusieurs sujets | 11 |
| Un mot trompe la méthode | 10 |
| Le texte est trop court ou trop vague | 7 |
| La réponse attendue semble fausse | 1 |
| Autre | 1 |

Ces causes sont un jugement, pas une mesure.

**Un essai le confirme en partie :** enlever un seul mot de l'annonce suffit à corriger 22 des 41 erreurs de TF-IDF et du petit modèle dans ces 30 annonces. Jusqu'à 40 mots sont essayés par annonce, donc une partie de ces corrections peut venir du hasard. Trois exemples parlants :

| Sujet réel | Réponse fausse du petit modèle | Mot trompeur |
|---|---|---|
| Un réseau de chaleur | Infrastructure et cloud | « réseau » |
| La sécurité incendie d'un bâtiment | Cybersécurité | « sécurité » |
| La détection de canalisations enterrées | Cybersécurité | « détection » |

Sur ces trois annonces, le grand modèle répond juste. Il n'a pas été soumis à cet essai.

La page qui sert à lire les erreurs tourne seulement sur le PC, car les annonces ne sont pas publiées : `.venv\Scripts\streamlit run app\erreurs.py --server.address localhost`.

## La méthode retenue

**Le grand modèle est le meilleur pour trier. L'application gratuite utilise TF-IDF.**

- **Pour la qualité, le grand modèle :** il ne manque aucun des 195 marchés informatiques du test et propose 11 annonces inutiles. TF-IDF manque 6 marchés et propose 21 annonces inutiles. Pour un commercial, un marché manqué coûte plus cher qu'une annonce lue pour rien.
- **Pour la démonstration, TF-IDF :** il tourne sur un processeur ordinaire, sans compte et sans rien envoyer à une IA en ligne. Il manque déjà moins de marchés que le filtre officiel, 6 contre 23.
- **Le prix n'est pas l'obstacle.** Avec 16 annonces par jour de semaine, soit environ 340 par mois, le grand modèle coûterait de 0,08 € à 0,14 € par mois par API. Mais il faut un compte avec une carte bancaire.
- **Le petit modèle est écarté** par la règle écrite avant le test : il ne bat pas TF-IDF.

Le grand modèle reste une option : [src/grand_modele_en_ligne.py](../src/grand_modele_en_ligne.py) l'appelle chez un hébergeur, avec une clé. Avant de l'activer, il doit donner les mêmes réponses que sur Colab pour au moins 95 % des 150 annonces du petit lot. **Cette vérification n'est pas faite.** La documentation d'OVHcloud annonce [2 demandes par minute sans compte](https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-capabilities), mais le 1er janvier 2027, le service n'en acceptait qu'une par an.

## Ce que le test ne dit pas

- Ses étiquettes viennent d'un [jury de trois IA](05_annotation.md), sans relecture humaine. Une bonne note veut dire « d'accord avec ce jury ».
- **Le grand modèle a un avantage possible.** Il lit le même guide d'annotation que le jury, et c'est aussi une IA généraliste. TF-IDF et le petit modèle n'ont jamais vu ce guide. Ils ont appris avec les réponses du grand modèle, erreurs comprises.
- Il contient 15 annonces « Data et IA », le minimum fixé pour juger une catégorie. Une seule annonce manquée change le résultat de 7 points.
- Il ne voit pas une petite différence entre deux méthodes.
- **Il ne peut plus servir.** Une méthode améliorée après la lecture des erreurs devra être notée sur de nouvelles annonces.

## Pourquoi une seule fois

Si on note, on corrige, puis on note encore sur les mêmes annonces, la méthode finit par leur ressembler et la note devient trop belle. C'est arrivé à la [règle par mots-clés](06_methodes_simples.md) : 0,79 sur les annonces qui ont servi à la corriger, 0,61 sur des annonces jamais vues.

Le programme [src/evaluer.py](../src/evaluer.py) protège donc le test :

- **Rien ne peut changer avant.** Chaque méthode a une empreinte, un code qui change si la méthode change. Les empreintes sont dans [config/regles.toml](../config/regles.toml). Les annonces et leurs étiquettes en ont une aussi. À la moindre différence, le programme s'arrête.
- **Rien ne peut être refait après.** Si un résultat existe déjà, il refuse de recommencer.

## Les cinq méthodes

| Méthode | Où elle tourne | Détails |
|---|---|---|
| Règle par mots-clés, première version | Processeur ordinaire | [122 mots-clés](../config/mots_cles_premiere.toml) |
| Règle par mots-clés, corrigée | Processeur ordinaire | [167 mots-clés](../config/mots_cles.toml) |
| TF-IDF | Processeur ordinaire | [Appris sur 2 500 annonces](08_fine_tuning.md) |
| Petit modèle spécialisé | Processeur ordinaire | [DistilCamemBERT, appris sur les mêmes annonces](08_fine_tuning.md) |
| Grand modèle | Carte graphique | [Mistral Small 3.2](07_donnees_entrainement.md), avec le guide d'annotation |

Toutes reçoivent le même texte : le titre et la description. Le grand modèle est noté sur ses réponses telles quelles, sans correction.

Le **filtre officiel** du BOAMP sert aussi de repère. Il garde les annonces qui ont un mot-clé informatique, sans donner de catégorie.

## Les comparaisons prévues avant le test

| Comparaison | Question |
|---|---|
| Petit modèle et TF-IDF | Laquelle garder ? |
| Petit modèle et grand modèle | Un petit modèle spécialisé trie-t-il aussi bien ? |
| TF-IDF et grand modèle | Une méthode classique suffit-elle ? |
| Petit modèle et règle corrigée | L'apprentissage apporte-t-il quelque chose ? |
| TF-IDF et règle corrigée | Même question |

Les verdicts suivent les [règles du cahier des charges](03_cahier_des_charges.md). Le petit modèle est retenu seulement s'il est meilleur que TF-IDF. Sinon, TF-IDF gagne, car il est plus simple.

## Le coût

Le coût de 1 000 annonces est le temps de calcul multiplié par le prix d'une machine louée à la seconde.

| Élément | Prix | Source, le 31 décembre 2026 |
|---|---|---|
| Un processeur | 0,000024 $ par seconde | [Azure Container Apps, France Centre](https://prices.azure.com/api/retail/prices) |
| Un Go de mémoire | 0,000003 $ par seconde | Même source |
| Une carte graphique Tesla T4 | 0,000091 $ par seconde, [en plus du processeur et de la mémoire](https://azure.microsoft.com/en-us/pricing/details/container-apps/) | Même source |
| Un grand modèle par API | 0,15 $ par million de morceaux de mots lus | [Mistral AI](https://docs.mistral.ai/inference/pricing) |

- **Même machine pour tous :** 1 processeur et 2 Go de mémoire, plus la carte graphique pour le grand modèle. En réalité, il lui faudrait une machine plus grosse : ce calcul l'avantage.
- **Machine toujours occupée :** les temps d'attente et de démarrage ne sont pas comptés.
- **Le prix par API est un ordre de grandeur.** Mistral AI [ne vend plus](https://docs.mistral.ai/getting-started/models/models_overview/) Mistral Small 3.2 par API depuis le 31 juillet 2026. Le prix est celui de son remplaçant, Mistral Small 4. La réponse, très courte, n'est pas comptée.
- **D'autres hébergeurs proposent encore la même version**, relevé du 1er janvier 2027 : [OVHcloud](https://www.ovhcloud.com/en-ie/public-cloud/ai-endpoints/catalog/mistral-small-3-2-24b-instruct-2506/) à 0,09 € par million de morceaux lus, et [Scaleway](https://github.com/scaleway/docs-content/blob/main/pages/generative-apis/faq.mdx) à 0,15 €.

## La répétition

Le même calcul a tourné sur les 150 annonces du petit lot. Il redonne exactement les notes déjà publiées pour les quatre méthodes qui tournent sur le PC, et le même écart entre le petit et le grand modèle. Une erreur du programme se serait vue là, et pas le jour du test.

## Pour refaire ce travail

```powershell
.venv\Scripts\python src\evaluer.py verifier
.venv\Scripts\python src\evaluer.py repetition
.venv\Scripts\python src\emballer_colab.py evaluation
.venv\Scripts\python src\evaluer.py test <chemin de resultats_evaluation.zip>
```

Le notebook [evaluation_grand_modele.ipynb](../notebooks/evaluation_grand_modele.ipynb) se lance entre les deux dernières commandes. Le programme refuse maintenant de refaire le test, car les résultats existent. Pour recalculer les deux vérifications : `python src/analyser_erreurs.py verifications`.
