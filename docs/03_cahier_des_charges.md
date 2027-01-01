# Cahier des charges

Toutes les règles sont fixées ici **avant** de créer les modèles. Les valeurs sont dans [config/regles.toml](../config/regles.toml), que les programmes lisent. Ce sont des choix du projet, pas des normes.

## Ce que fait la version 1

| Fonction | Résultat attendu |
|---|---|
| Récupérer les derniers avis de marché | Un téléchargement automatique depuis le jour de semaine précédent, sans doublon ni correction comptée deux fois |
| Garder les annonces informatiques | Un filtre d'entrée plus large que le filtre officiel |
| Ranger chaque annonce dans une catégorie | Une catégorie et un niveau de confiance |
| Afficher la liste du matin | Une page avec la catégorie, la date limite et le lien officiel |

**Le filtre d'entrée :** une annonce est gardée si elle a un des sept mots-clés informatiques officiels, **ou** un code CPV qui commence par 72 (services informatiques) ou 48 (logiciels).

## Les six catégories

| Catégorie | Nom dans les programmes |
|---|---|
| Data et IA | `data_ia` |
| Développement logiciel | `logiciel` |
| Infrastructure et cloud | `infrastructure` |
| Cybersécurité | `cybersecurite` |
| Conseil et assistance | `conseil` |
| Hors sujet | `hors_sujet` |

Une annonce reçoit **une seule** catégorie. Les définitions et les règles pour les cas difficiles sont dans le [guide d'annotation](guide_annotation.md). Il a été figé avant d'étiqueter les annonces de test.

## Qui sert à quoi

| Lot | Période | Annonces | Qui étiquette | Rôle |
|---|---|---|---|---|
| Entraînement | 2024 et 2025 | 2 500 | Un grand modèle d'IA, Mistral Small 3.2 | Apprendre |
| Petit lot | Janvier à juin 2026 | 150 | Un modèle d'IA, sans relecture | Tester le guide, choisir la méthode simple |
| Test | Juillet à novembre 2026 | 300 | Un jury de trois IA, à la majorité | Noter les méthodes, une seule fois |

- Un marché, ses corrections et ses republications forment un groupe. Le groupe entier appartient à la période où il est apparu pour la première fois : il n'est donc jamais des deux côtés.
- 963 marchés avec un mot-clé informatique sont apparus pendant la période de test. Ce compte utilise les annonces depuis décembre 2025. Le compte complet, avec les codes CPV et les annonces depuis 2024, donne [1 090 marchés dans l'entrée](05_annotation.md).
- Le grand modèle n'étiquette jamais une annonce de test.
- L'ordre est important : le petit lot d'abord, puis le guide est figé, puis le test.

## Le tirage

« Data et IA » et cybersécurité sont trop rares pour un tirage au hasard. Un petit modèle, qui tourne sur le PC, classe donc les annonces selon leur ressemblance avec ces deux thèmes. Il dit seulement où chercher : la catégorie est choisie ensuite, sans voir ce classement.

| Origine de l'annonce | Test | Petit lot |
|---|---|---|
| Les plus proches du thème data et IA | 55 | 25 |
| Les plus proches du thème cybersécurité | 50 | 20 |
| Au hasard, parmi les autres annonces de l'entrée | 135 | 85 |
| Au hasard, parmi les annonces que l'entrée écarte | 60 | 20 |
| **Total** | **300** | **150** |

**Essai sur février et juin 2026 :** parmi les 20 annonces les plus proches de chaque thème, 11 parlent clairement de data ou d'IA, et 10 de cybersécurité. C'est une lecture rapide de titres par un modèle d'IA, donc une estimation ([détail](resultats/03_essai_tirage.csv)). Ce classement se trompe quand un titre cite seulement un nom de produit : la part tirée au hasard reste nécessaire.

## Les indicateurs

| Indicateur | Ce qu'il dit | Objectif |
|---|---|---|
| F1 moyen des six catégories | Qualité générale du tri, de 0 à 1 | 0,70 ou plus |
| Marchés « Data et IA » manqués | Part que l'outil range ailleurs | 20 % ou moins |
| Précision de la liste | Part des annonces proposées qui sont vraiment informatiques | 80 % ou plus |
| Marchés informatiques trouvés | Comparaison avec le filtre officiel gratuit | Plus que le filtre officiel |
| Temps de réponse | Sur un processeur ordinaire, sans carte graphique | 1 seconde ou moins par annonce |
| Coût pour 1 000 annonces | Petit modèle comparé au grand | 5 fois moins cher, et 5 fois plus rapide |

Le **F1** combine deux questions : quand l'outil annonce une catégorie, a-t-il raison ? Et trouve-t-il toutes les annonces de cette catégorie ?

Les méthodes sont comparées sur les mêmes 300 annonces, telles quelles. Pour décrire la vraie matinée de Camille, les annonces reçoivent un poids qui corrige le tirage renforcé. Les deux résultats seront publiés.

## Comment juger les résultats

Chaque note est donnée avec un intervalle de confiance à 95 %, c'est-à-dire une fourchette qui tient compte du hasard du tirage.

| Fourchette de l'écart « A moins B » | Verdict |
|---|---|
| Entièrement au-dessus de 0 | A est meilleure |
| Entièrement au-dessous de 0 | A est moins bonne |
| Contient 0, sans descendre plus bas que −0,10 | A est à peu près aussi bonne |
| Autre cas | Pas de conclusion |

**Pourquoi 0,10 ?** Dans une simulation, deux modèles inventés, justes 7 à 9 fois sur 10 et aussi bons l'un que l'autre, s'écartent de 0,04 à 0,06 par pur hasard avec 300 annonces. Une marge plus petite donnerait souvent « pas de conclusion ». Ce test ne pourra donc pas voir de petites différences.

La même simulation, avec 27 annonces « Data et IA » supposées, donne une marge de 10 à 18 points sur la part de marchés manqués. Ce résultat restera imprécis. Une catégorie avec moins de 15 annonces dans le test sera déclarée trop rare pour être jugée.

**Règle de choix :** le petit modèle est retenu seulement s'il est meilleur que TF-IDF. S'il est aussi bon, ou s'il n'y a pas de conclusion, TF-IDF gagne, car il est plus simple.

## La qualité des étiquettes

- **Jury du test :** trois IA étiquettent chaque annonce, sans voir les réponses des autres. Le **kappa de Cohen** mesure leur accord en retirant celui dû à la chance : 0 pour la chance seule, 1 pour un accord parfait. Il faut une moyenne de 0,60 ou plus, sinon le test n'est pas utilisable.
- **Comparaison avec des personnes :** les réponses du jury sont comparées aux codes CPV choisis par les acheteurs publics.
- **Limite :** aucune personne ne relit les étiquettes. Les notes finales mesurent donc l'accord avec un jury d'IA.
- **Étiquettes du grand modèle :** elles servent à l'entraînement seulement si elles sont d'accord avec celles du petit lot sur au moins 80 % des annonces.

## Exigences générales

- **Confidentialité :** les noms de contact ne sont jamais enregistrés, et aucun e-mail ne part vers une IA en ligne.
- **Prudence :** une annonce classée hors sujet avec un faible niveau de confiance est montrée « à vérifier », pas cachée.
- **Gratuité :** aucun service payant sans accord, et coût prévu affiché avant toute création sur Azure.
- **Reproductible :** tout se relance avec les programmes du dépôt.

## Ce que la version 1 ne fait pas

- Elle ne trie pas les annonces que l'entrée écarte. Elle mesure seulement combien de marchés informatiques s'y cachent.
- Elle ne lit pas le dossier de consultation, seulement l'annonce.
- Elle ne donne pas deux catégories à une annonce.
- Elle ne conseille pas de répondre ou non.

## Changements après la première version

| Date | Règle modifiée | Raison |
|---|---|---|
| 30 décembre 2026 | La liste couvre aussi la veille, et plus seulement le jour même | À 8 h, environ la moitié des annonces du jour ne sont pas encore en ligne ([mesure](04_architecture.md)) |
| 30 décembre 2026 | Le petit lot est étiqueté par un modèle d'IA, sans relecture humaine | Les notes obtenues sur ce lot mesurent donc surtout l'accord avec ce modèle : elles servent à choisir des réglages, jamais de résultat final. Le test, lui, reste étiqueté par des personnes |
| 30 décembre 2026 | Le test contient 55 annonces proches de la data (au lieu de 50), 50 proches de la cybersécurité (au lieu de 40) et 135 au hasard dans l'entrée (au lieu de 150) | Dans le petit lot, 10 des 25 proches de la data et 7 des 20 proches de la cybersécurité étaient dans la bonne catégorie. Il en faut au moins 15 de chaque dans le test. Décidé avant de tirer le test |
| 30 décembre 2026 | Le test est étiqueté par un jury de trois IA (Claude Opus, Sonnet et Haiku), et plus par deux personnes | Chaque juré suit le guide figé, sans voir les méthodes du projet ni les réponses des autres. La majorité décide ; si les trois réponses sont différentes, celle d'Opus est gardée. Il faut un kappa moyen de 0,60 entre jurés. Les réponses sont aussi comparées aux codes CPV, choisis par les acheteurs publics. Le grand modèle comparé viendra d'une autre famille que Claude. Règles écrites avant la première réponse. Le petit lot remplace aussi l'échantillon prévu pour vérifier le grand modèle |
| 30 décembre 2026 | L'entraînement compte 2 500 annonces : 350 proches de la data, 300 proches de la cybersécurité, 1 450 au hasard dans l'entrée et 400 hors de l'entrée. Les textes identiques à ceux du petit lot ou du test sont retirés | Nombre fixé avant le tirage. C'est un compromis entre la quantité d'exemples et la durée d'une séance gratuite sur Google Colab |
| 31 décembre 2026 | Le petit modèle est choisi parmi trois, par validation croisée sur les annonces d'entraînement. Le plus léger gagne s'il est à moins de 0,02 du meilleur F1 moyen | Le choix se fait sur 2 500 annonces au lieu des 150 du petit lot, trop peu nombreuses. Règle écrite avant le premier essai ([détails](08_fine_tuning.md)) |
| 31 décembre 2026 | Avant d'ouvrir le test : les cinq méthodes sont figées, les cinq comparaisons et les prix sont fixés | Rien ne peut plus être ajusté en voyant les résultats ([détails](09_evaluation.md)) |
| 1er janvier 2027 | Après le test : deux vérifications en plus, et 30 erreurs tirées au sort à lire | Les notes, les verdicts et la règle de choix ne changent pas. Le nombre d'erreurs et le tirage sont fixés avant d'en lire une ([détails](09_evaluation.md)) |
| 1er janvier 2027 | L'application utilise TF-IDF. Le grand modèle devient une option | La règle de départ choisissait entre le petit modèle et TF-IDF : TF-IDF gagne. Le grand modèle est meilleur que les deux, mais il demande un compte payant ([détails](09_evaluation.md)) |
