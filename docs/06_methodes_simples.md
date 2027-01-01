# Méthodes simples

Avant d'entraîner un modèle d'IA, on mesure deux méthodes simples. Si elles suffisent, le projet n'a pas besoin d'un modèle plus lourd.

**À savoir avant de lire les chiffres :** ces notes viennent du petit lot, 150 annonces [étiquetées par un modèle d'IA](05_annotation.md) et non relues par une personne. Elles servent à choisir des réglages. Le résultat final viendra des 300 annonces de test, étiquetées par un jury de trois modèles.

## Les deux méthodes

**La règle par mots-clés.** Les catégories sont lues dans un ordre fixe. La première dont un mot est dans l'annonce gagne. On cherche d'abord dans le titre, puis dans la description. Sans aucun mot trouvé, l'annonce est hors sujet. Les mots sont dans [config/mots_cles.toml](../config/mots_cles.toml), le programme dans [src/mots_cles.py](../src/mots_cles.py). Elle est écrite à partir du guide d'annotation.

**TF-IDF et régression logistique.** TF-IDF transforme une annonce en nombres : un mot pèse lourd s'il est fréquent dans l'annonce et rare dans les autres. La régression logistique apprend ensuite quels mots annoncent quelle catégorie. Code : [src/tfidf.py](../src/tfidf.py).

## Comment elles sont notées

- **La règle est notée deux fois.** La première version (122 mots-clés) a été enregistrée dans le dépôt avant d'être notée. La version corrigée (167 mots-clés) a été écrite après lecture des erreurs, sur ces mêmes annonces : sa note est donc trop optimiste.
- **TF-IDF est noté par validation croisée.** On cache un cinquième des annonces, on apprend sur le reste, puis on note les réponses sur les annonces cachées. On recommence jusqu'à ce que chaque annonce ait été cachée une fois, et le tout est refait 3 fois. Les réglages sont choisis sans regarder les annonces cachées.

## Résultats

F1 de chaque catégorie, de 0 à 1 ([règle](resultats/06_regle.json), [TF-IDF](resultats/06_tfidf.json)).

| Catégorie | Annonces | Règle, première version | TF-IDF | Règle corrigée (trop optimiste) |
|---|---|---|---|---|
| Data et IA | 12 | 0,55 | 0,45 | 0,71 |
| Développement logiciel | 44 | 0,61 | 0,68 | 0,81 |
| Infrastructure et cloud | 23 | 0,65 | 0,58 | 0,74 |
| Cybersécurité | 9 | 0,76 | 0,61 | 0,86 |
| Conseil et assistance | 13 | 0,59 | 0,55 | 0,70 |
| Hors sujet | 49 | 0,69 | 0,69 | 0,88 |
| **Moyenne** | **150** | **0,64** (entre 0,55 et 0,72) | **0,59** (entre 0,51 et 0,66) | **0,79** (entre 0,70 et 0,86) |

Pour comparer, répondre toujours « hors sujet » donne 0,08.

| Question | Règle, première version | TF-IDF | Règle corrigée (trop optimiste) |
|---|---|---|---|
| Marchés « Data et IA » trouvés (objectif : 80 %) | 67 % | 47 % | 83 % |
| Part de la liste vraiment informatique (objectif : 80 %) | 87 % | 84 % | 98 % |
| Marchés informatiques gardés dans la liste | 79 % | 87 % | 89 % |
| Vraie matinée : part de la liste vraiment informatique | 88 % | 80 % | 98 % |
| Vraie matinée : marchés informatiques gardés | 71 % | 84 % | 90 % |

Sans aucun tri, 71 % des annonces de la vraie matinée sont informatiques.

## Ce que ces chiffres disent

- **La première règle et TF-IDF se valent.** L'écart est de +0,05 (entre −0,04 et +0,14). Avec 150 annonces, il peut venir du hasard. Les deux méthodes iront donc jusqu'au test.
- **TF-IDF peut encore progresser.** Avec 40, 80 puis 120 annonces pour apprendre, son F1 moyen passe de 0,44 à 0,56 puis 0,63. Les annonces de 2024 et 2025 devraient l'aider. La règle, elle, n'apprend rien toute seule.
- **La première règle avait deux points faibles.** Sur 53 erreurs, 19 venaient d'annonces informatiques sans aucun mot de la liste. D'autres venaient de mots trop larges : « accompagnement » en causait 10 à lui seul, et « cloud » trouvait la ville de Saint-Cloud.
- **Aucun réglage de TF-IDF ne gagne nettement.** Sur 15 recherches, 8 réglages différents ont été choisis. Le réglage sera choisi de nouveau quand la méthode apprendra sur plus d'annonces.

## Un défaut trouvé et corrigé

En lisant les erreurs, on a vu que le nettoyage du texte supprimait l'apostrophe courbe sans mettre d'espace : « d’intelligence » devenait « dintelligence ». Avant la correction, la première règle avait 0,61 et TF-IDF 0,58.

Ce nettoyage sert aussi à regrouper les annonces d'un même marché. Les 385 137 fiches forment maintenant 260 444 groupes, au lieu de 261 030, soit 0,2 % de moins. Les nombres de marchés publiés dans les pages précédentes datent d'avant la correction. **Les deux lots restent valables :** aucune annonce tirée ne sort de sa période, et aucun marché n'y est en double.

## Limites

- **Même la première note de la règle est un peu trop belle.** Elle a été écrite en connaissant déjà ces 150 annonces et leurs étiquettes, qui servent aussi à la noter.
- Une méthode bien notée ici ressemble à l'IA qui a étiqueté le lot. Cela ne prouve pas qu'elle a raison.
- Le petit lot contient exprès plus d'annonces de data et de cybersécurité que la réalité. Les chiffres de la « vraie matinée » corrigent ce choix avec des poids, mais ils reposent sur peu d'annonces.
- La mesure avec 40, 80 et 120 annonces utilise un réglage choisi sur tout le petit lot : elle est un peu optimiste.
