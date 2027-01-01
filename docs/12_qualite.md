# Qualité dans le temps

Deux protections différentes :

| | Le contrôle avant la mise en ligne | Le suivi de chaque semaine |
|---|---|---|
| Question | Cette modification rend-elle le tri moins bon ? | Les annonces ressemblent-elles encore à d'habitude ? |
| Quand | À chaque modification du projet | Chaque lundi |
| Données | 150 annonces fixes, avec la réponse attendue | Les 4 dernières semaines complètes, sans réponse attendue |
| En cas de problème | La modification est refusée | GitHub envoie un e-mail |

Il faut les deux. Le premier ne voit pas que le monde change. Le second ne sait pas si une réponse est juste.

## Le contrôle avant la mise en ligne

À chaque modification, GitHub lance [src/controle_qualite.py](../src/controle_qualite.py). Il télécharge les 150 annonces du petit lot, les nettoie et les range avec le même code que l'application. Il refuse la modification si une des trois limites est dépassée :

| Mesure | Aujourd'hui | Limite |
|---|---|---|
| F1 moyen, la note générale du tri | 0,760 | 0,746 au minimum |
| Marchés informatiques qui disparaissent, sans même être « à vérifier » | 1 | 1 au maximum |
| Annonces qui passent l'entrée | 130 | 130 exactement |

Les 300 annonces du test final ne servent pas ici : elles ont donné la note finale une fois, et un contrôle répété finirait par choisir les modèles d'après elles.

### D'où viennent les limites ?

Deux modèles aussi bons n'ont jamais exactement la même note. Le programme [src/eprouver_controle.py](../src/eprouver_controle.py) a donc entraîné 20 modèles aussi bons, chacun sur neuf annonces sur dix tirées au sort. Chaque limite est la plus sévère qui en laisse passer 95 %. Cette règle a été écrite avant la mesure.

### Voit-il une vraie dégradation ?

Des modèles et des programmes ont été abîmés exprès ([résultats](resultats/12_controle.json)).

| Essai | F1 moyen | Bloqués |
|---|---|---|
| Modèles aussi bons | 0,745 à 0,797 | 1 sur 20 |
| Appris sur la moitié des annonces | 0,756 à 0,779 | 0 sur 5 |
| Appris sur un quart des annonces | 0,714 à 0,747 | 4 sur 5 |
| Appris sur une annonce sur dix | 0,630 à 0,703 | 5 sur 5 |
| Une étiquette d'entraînement sur cinq tirée au hasard | 0,585 à 0,689 | 5 sur 5 |
| Deux étiquettes sur cinq tirées au hasard | 0,532 à 0,572 | 5 sur 5 |
| Programme qui oublie les descriptions | 0,746 | oui, 2 marchés perdus |
| Programme qui oublie les titres | 0,748 | **non** |
| Programme qui laisse les accents et les majuscules | 0,715 | oui |
| Programme qui décale les catégories | 0,041 | oui |

- **L'oubli des titres passe de justesse.** Un autre test le voit : il range des annonces inventées qui n'ont qu'un titre.
- **La moitié des annonces suffit presque :** ces modèles ont une note proche du modèle actuel, il n'y avait donc rien à bloquer.

**Essayé sur GitHub :** un modèle appris sur une annonce sur dix a été proposé le 1er janvier 2027. Les tests habituels l'ont accepté, car ils ne vérifient que des cas évidents. Le contrôle l'a refusé : F1 moyen de 0,647.

### Peut-on passer outre ?

Le dépôt est privé, et GitHub réserve le verrou des fusions aux dépôts publics ou payants. Pour l'instant, un contrôle raté s'affiche en rouge, mais rien n'empêche techniquement de fusionner. Le verrou sera activé quand le dépôt sera public.

Si une baisse est voulue, il faut changer la limite dans [config/regles.toml](../config/regles.toml) et écrire la raison. Elle reste alors visible dans l'historique.

## Le suivi de chaque semaine

[src/suivi_semaine.py](../src/suivi_semaine.py) télécharge les 4 dernières semaines complètes, range les annonces et compare dix parts à leur valeur habituelle : les avis qui passent l'entrée, les six catégories, les réponses peu sûres, les annonces sans description et celles sans code CPV.

**La référence :** 130 semaines, de janvier 2024 à juin 2026, soit 9 212 annonces passées par l'entrée. Sur cette période, les parts bougent très peu : « Data et IA » reste vers 4 %, « Développement logiciel » vers 41 %.

**La règle :** une part donne une alerte si elle s'éloigne de la référence de plus de 3 écarts-types. Un écart-type est la taille normale des variations dues au hasard. Une seule semaine compte trop peu d'annonces, 74 en général : le suivi en regroupe donc 4.

### Donne-t-il de bonnes alertes ?

Le suivi a été rejoué sur 22 semaines, de juillet à novembre 2026, puis avec trois pannes inventées ([résultats](resultats/12_suivi.json), programme [src/regler_suivi.py](../src/regler_suivi.py)).

| Situation | Lundis avec une alerte |
|---|---|
| Vraies annonces, sans panne connue | 2 sur 19 |
| Les descriptions disparaissent | 19 sur 19 |
| Les mots-clés officiels changent de nom | 19 sur 19 |
| Les codes CPV deviennent illisibles | 19 sur 19 |

**Une mesure ajoutée après coup :** au premier essai, la disparition des descriptions ne donnait une alerte que 1 lundi sur 19, et celle des codes CPV 5 sur 19. Les parts « sans description » et « sans code CPV » ont été ajoutées pour cela. La règle, elle, n'a pas changé depuis sa première version, écrite avant ces essais.

### En cas d'alerte

1. Ouvrir le passage dans l'onglet **Actions** de GitHub : le tableau dit quelle part a changé.
2. Regarder les annonces concernées sur la page du matin.
3. Si les annonces ont vraiment changé, il n'y a rien à réparer. L'alerte s'arrête après quelques semaines, ou la référence doit être refaite.
4. Si le BOAMP a changé la forme de ses annonces, corriger le programme qui les lit.
5. Si le modèle se trompe plus qu'avant, étiqueter des annonces récentes et l'entraîner de nouveau. Le contrôle dira si le nouveau modèle est assez bon.

## Limites

- **Le suivi ne mesure pas la qualité du tri.** Si le modèle se trompait plus souvent sans changer les parts, il ne verrait rien.
- **Il ne voit que les grands changements.** La part de « Data et IA », 3,8 % en temps normal, doit dépasser environ 7 % pour donner une alerte.
- **Le contrôle utilise des étiquettes données par un modèle d'IA,** sans relecture humaine, sur des annonces de janvier à juin 2026.
- **Les deux ont besoin du BOAMP.** S'il est en panne, le passage échoue et il faut le relancer.
