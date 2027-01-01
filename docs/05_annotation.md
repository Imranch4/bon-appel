# Annotation

Annoter, c'est donner à chaque annonce sa bonne catégorie. Les réponses du test servent de référence : elles permettent de noter les méthodes. **Dans ce projet, toutes les étiquettes viennent d'IA. Aucune personne ne les a relues.**

## L'ordre de travail

1. **Petit lot :** 150 annonces de janvier à juin 2026. Il sert à trouver les règles qui manquent dans le [guide](guide_annotation.md), puis à choisir la méthode simple. Il est étiqueté par un modèle d'IA, sans relecture humaine.
2. **Guide figé :** son empreinte, un code qui change si un seul mot change, est notée dans [config/regles.toml](../config/regles.toml).
3. **Test :** 300 annonces de juillet à novembre 2026. Elles sont étiquetées par un jury de trois IA.
4. **Accord :** le kappa de Cohen mesure l'accord entre les jurés, et avec les codes choisis par les acheteurs publics.

Le lot de test reste fermé tant que les points 1 et 2 ne sont pas faits.

## Le tirage du petit lot

De janvier à juin 2026, 41 701 avis de marché sont parus. Ils correspondent à 36 617 nouveaux marchés, dont 1 431 passent le [filtre d'entrée](03_cahier_des_charges.md).

| Origine | Marchés disponibles | Tirés | Poids de chacun |
|---|---|---|---|
| Les plus proches du thème data et IA | 1 431 | 25 | 1 |
| Les plus proches du thème cybersécurité | 1 406 | 20 | 1 |
| Au hasard, parmi le reste de l'entrée | 1 386 | 85 | 16,3 |
| Au hasard, parmi les annonces que l'entrée écarte | 35 186 | 20 | 1 759,3 |

- **Une annonce par marché :** la première parue. Un marché déjà vu en 2024 ou 2025 est écarté, même s'il est republié en 2026.
- **Les 12 exemples du guide sont exclus**, car leur réponse y est écrite.
- **Le poids** dit combien d'annonces chaque annonce tirée représente. Il servira à décrire la vraie matinée de Camille, où la data et la cybersécurité sont plus rares que dans ce lot.
- **Le tirage ne peut pas être refait** jusqu'à obtenir un lot qui plaît : le programme refuse de remplacer un lot existant. Son empreinte est [publiée](resultats/05_tirage.json).

Le petit lot contient peu d'annonces de data et de cybersécurité. Le test en cherche donc un peu plus : 55 proches de la data et 50 proches de la cybersécurité. Ce choix a été [noté](03_cahier_des_charges.md) avant de tirer le test. La définition des catégories, elle, n'a pas changé pour cette raison.

## Le tirage du test

De juillet à novembre 2026, 33 888 avis de marché sont parus. Ils correspondent à 29 142 nouveaux marchés, dont 1 090 passent le filtre d'entrée. Le tirage suit les mêmes règles.

| Origine | Marchés disponibles | Tirés | Poids de chacun |
|---|---|---|---|
| Les plus proches du thème data et IA | 1 090 | 55 | 1 |
| Les plus proches du thème cybersécurité | 1 035 | 50 | 1 |
| Au hasard, parmi le reste de l'entrée | 985 | 135 | 7,3 |
| Au hasard, parmi les annonces que l'entrée écarte | 28 052 | 60 | 467,5 |

- **Aucune annonce en commun** avec le petit lot ni avec les exemples du guide.
- **Vérifié par programme, sans afficher les annonces :** nombre, doublons, e-mails, textes vides.

## Le jury du test

Pour ne pas dépendre d'une seule réponse, trois modèles étiquettent le test, chacun de leur côté : Claude Opus 5.6, Sonnet 5.6 et Haiku 5.5. Programme : [src/jury.py](../src/jury.py), [résultats](resultats/05_jury.json).

- **Chaque juré part d'une mémoire vide.** Il n'a reçu que le guide figé et les annonces, sans leur numéro BOAMP, dans un ordre différent. Son journal montre qu'il n'a ouvert aucun autre fichier.
- **La majorité décide.** Cette règle, et le kappa minimum de 0,60, ont été enregistrés avant la première réponse.
- **Les méthodes ont été écrites sans lire une seule annonce du test.** Seuls les totaux étaient connus.

**Accord entre jurés :** 280 réponses unanimes sur 300, et 20 à la majorité. Kappa moyen : 0,94.

| Jurés | Kappa | Fourchette |
|---|---|---|
| Opus et Sonnet | 0,97 | 0,94 à 0,99 |
| Opus et Haiku | 0,92 | 0,88 à 0,95 |
| Sonnet et Haiku | 0,93 | 0,90 à 0,96 |

**Comparaison avec des personnes :** chaque acheteur public choisit un [code CPV](https://www.marche-public.fr/Marches-publics/Nomenclature/CPV/Services-informatiques-connexes.htm) qui décrit son achat. Les jurés ne l'ont pas vu.

| Question | Annonces comparées | Même réponse | Kappa |
|---|---|---|---|
| Informatique ou non ? | 240 | 210 | 0,70 |
| Même catégorie ? | 212 | 150 | 0,59 |

L'accord est correct, mais pas parfait. Une partie des écarts vient des codes eux-mêmes : ils sont parfois mal choisis, et ne suivent pas les définitions du guide.

**Contenu du test :**

| Catégorie | Proches de la data | Proches de la cybersécurité | Reste de l'entrée | Hors de l'entrée | Total |
|---|---|---|---|---|---|
| Data et IA | 10 | 0 | 5 | 0 | 15 |
| Développement logiciel | 20 | 9 | 66 | 0 | 95 |
| Infrastructure et cloud | 8 | 17 | 17 | 0 | 42 |
| Cybersécurité | 2 | 17 | 2 | 0 | 21 |
| Conseil et assistance | 8 | 5 | 9 | 0 | 22 |
| Hors sujet | 7 | 2 | 36 | 60 | 105 |

Chaque catégorie atteint le minimum de 15 annonces. « Data et IA » est juste à la limite : sa note sera peu précise.

## Ce que contient le petit lot

Réponses d'un modèle d'IA, non relues par une personne.

| Catégorie | Proches de la data | Proches de la cybersécurité | Reste de l'entrée | Hors de l'entrée | Total |
|---|---|---|---|---|---|
| Data et IA | 10 | 0 | 2 | 0 | 12 |
| Développement logiciel | 4 | 2 | 38 | 0 | 44 |
| Infrastructure et cloud | 2 | 7 | 14 | 0 | 23 |
| Cybersécurité | 0 | 7 | 2 | 0 | 9 |
| Conseil et assistance | 7 | 2 | 4 | 0 | 13 |
| Hors sujet | 2 | 2 | 25 | 20 | 49 |

28 annonces ont été marquées comme hésitantes. Quand le guide ne tranchait pas, ces cinq conventions ont été appliquées :

1. Un audit sans objectif de sécurité, par exemple sur l'accessibilité d'un site, va dans `conseil`.
2. Un entrepôt ou une plateforme de données à fournir ou à développer va dans `logiciel`. Si le prestataire doit aussi croiser ou analyser les données, c'est `data_ia`.
3. L'infogérance, c'est-à-dire l'exploitation confiée à un prestataire, va dans `infrastructure`. La maintenance d'un logiciel va dans `logiciel`.
4. Le matériel des utilisateurs reste `hors_sujet`, même avec un peu d'installation ou de support.
5. Un service en ligne, comme un vote ou un test électronique, va dans `logiciel`.

Ces cinq points sont devenus les règles 16 à 20 du guide.

Ces règles et ces étiquettes ont servi à noter les [méthodes simples](06_methodes_simples.md).

## La page d'annotation

Cette page permet à une personne d'étiqueter le test. Elle n'a pas servi, mais elle reste prête pour vérifier les réponses du jury.

```powershell
.venv\Scripts\streamlit run app\annoter.py --server.address localhost
```

Elle montre le titre et la description, avec le guide à côté. Elle cache volontairement :

- l'origine de l'annonce, par exemple « proche du thème data » ;
- toute réponse d'un modèle ;
- les réponses de l'autre personne ;
- le nombre d'annonces déjà mises dans chaque catégorie.

Chaque réponse est enregistrée tout de suite, sur le PC. Une case « J'hésite » et une note servent à repérer les règles manquantes.

## Limites

- **Le petit lot a été étiqueté par un modèle d'IA, sans relecture.** Une méthode qui a une bonne note sur ce lot ressemble à ce modèle, ce qui ne prouve pas qu'elle a raison. Aucun résultat final ne viendra de ce lot.
- **Le test mesure l'accord avec un jury d'IA, pas la vérité.** Si les trois jurés font la même erreur, personne ne la verra.
- **Les trois jurés sont de la même famille.** Leur accord très élevé vient en partie de là : il ne prouve pas qu'ils ont raison.
- **La règle par mots-clés et les règles 16 à 20 du guide ne sont pas indépendantes du jury.** Elles s'appuient sur le petit lot, étiqueté par un modèle de la même famille. Elles peuvent être un peu avantagées. Le grand modèle comparé viendra d'une autre famille.
- Chaque annonce tirée hors de l'entrée en représente environ 1 759 dans le petit lot et 468 dans le test : une seule réponse différente change beaucoup le résultat. Cette partie donnera un ordre de grandeur, pas un chiffre précis.
