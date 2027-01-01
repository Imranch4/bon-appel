# Application

Une page montre chaque matin les nouveaux marchés publics informatiques, rangés par catégorie. Un service fait le tri derrière elle.

**État :** la page est [en ligne](https://bon-appel.streamlit.app). Le service qui fait le tri fonctionne sur le PC et dans l'image Docker ; en ligne, la page trie elle-même ([pourquoi](11_deploiement.md)).

## Ce que montre la page

| Partie | Contenu |
|---|---|
| Marchés proposés | Les annonces rangées dans une des cinq catégories informatiques, avec un filtre par catégorie |
| À vérifier | Les annonces rangées hors sujet, mais avec un doute |
| Annonces écartées | Les autres annonces hors sujet, repliées mais visibles |

Chaque annonce a un titre, qui mène à l'annonce officielle, l'acheteur, la date limite à l'heure de Paris, la catégorie et un niveau de confiance. Les dates les plus proches viennent d'abord. Une date limite déjà passée est signalée et placée à la fin : cela arrive quand une annonce en corrige une ancienne.

On peut revoir un matin des 30 derniers jours.

## La confiance dit-elle vrai ?

La confiance est la probabilité que TF-IDF donne à sa réponse. La page affiche un mot plutôt qu'un nombre, car un « 83 % » paraîtrait trop précis. Les limites ont été fixées avant la mesure ([résultats](resultats/10_confiance.json), programme [src/confiance.py](../src/confiance.py)).

| Confiance | Part des annonces | Réponses justes, entraînement | Réponses justes, test |
|---|---|---|---|
| Haute, 0,80 ou plus | 47 % | 97 % | 90 % |
| Moyenne, de 0,50 à 0,80 | 35 % | 76 % | 69 % |
| Basse, moins de 0,50 | 18 % | 43 % | 38 % |

- **Entraînement :** 2 100 annonces, chacune rangée par un modèle qui ne l'a jamais vue.
- **Test :** les 240 annonces du test qui passent l'entrée. La part des annonces vient aussi du test.
- Les pourcentages corrigent le tirage, pour décrire une vraie matinée.

**Oui, elle est utile :** plus la confiance est haute, plus la réponse est juste. Mais même haute, elle se trompe environ une fois sur dix. La page l'écrit.

## Le seuil « à vérifier »

Une annonce rangée hors sujet avec une confiance sous **0,72** est montrée « à vérifier ». La règle a été écrite avant la mesure : prendre le plus petit seuil qui montre au moins 90 % des marchés informatiques cachés à tort. Il est calculé sur les annonces d'entraînement, jamais sur le test.

| | Marchés cachés à tort | Montrés « à vérifier » |
|---|---|---|
| Entraînement, pour choisir le seuil | 119 | 108 |
| Petit lot, contrôle | 3 | 2 |
| Test, contrôle | 6 | 5 |

**Le prix à payer :** environ une annonce sur dix arrive dans « à vérifier ». Dans le test, 31 % d'entre elles étaient vraiment informatiques. Un coup d'œil au titre suffit souvent.

## Comment ça marche

1. Le service télécharge les avis de marché depuis le jour de semaine précédent ([src/journee.py](../src/journee.py)).
2. Il garde ceux qui passent l'entrée et retire les doublons. Une correction remplace l'annonce qu'elle corrige ([src/liste.py](../src/liste.py)).
3. Il les range ([src/trieur.py](../src/trieur.py)).
4. Il garde la liste 30 minutes en mémoire : la visite suivante n'attend pas.

| Mesure sur le PC, le 1er janvier 2027 | Résultat |
|---|---|
| Préparer une matinée de 5 annonces, puis de 25 | 1,1 s, puis 1,9 s |
| Mémoire du service et de la page | Environ 150 Mo et 85 Mo |

Ce temps dépend surtout du BOAMP : il a déjà dépassé 5 secondes.

**Si le BOAMP ne répond pas,** la page montre la dernière liste reçue et le dit. S'il n'y en a pas, elle affiche un message clair et un bouton pour réessayer.

## Le modèle publié

Le fichier [app/modele_tfidf.npz](../app/modele_tfidf.npz) pèse 1,2 Mo. C'est le modèle noté au [test final](09_evaluation.md) : [src/publier_modele.py](../src/publier_modele.py) vérifie son empreinte, puis que le fichier donne les mêmes probabilités sur 2 650 annonces.

Il contient seulement des nombres et des morceaux de mots. Le format habituel, joblib, peut cacher un programme qui se lance à l'ouverture.

## Ce qui protège la page

- **Contacts :** les e-mails et les téléphones sont masqués. La description n'est pas envoyée à la page, car elle peut citer une personne.
- **Liens :** seuls ceux du site officiel du BOAMP sont gardés.
- **Titres :** un titre ne peut pas ajouter de lien ni de mise en forme.
- **Erreurs :** une erreur imprévue affiche un message simple, sans le code.

## Lancer l'application

Le plus simple, avec la page seule :

```powershell
.venv\Scripts\streamlit run app\page.py --server.address localhost
```

Comme en ligne, avec le service dans un premier terminal et la page dans un second :

```powershell
.venv\Scripts\python -m uvicorn service:app --app-dir src
```

```powershell
$env:ADRESSE_SERVICE = "http://127.0.0.1:8000"
.venv\Scripts\streamlit run app\page.py --server.address localhost
```

FastAPI crée aussi une page qui décrit le service : http://127.0.0.1:8000/docs.

## Limites

- Le tri se trompe : voir le tableau plus haut. L'annonce officielle fait foi.
- Un marché informatique sans mot-clé ni code informatique ne passe pas l'entrée : la page ne le montre pas.
- Un nom de personne écrit dans un titre n'est pas détecté.
- Les jours fériés ne sont pas connus : après un pont, il faut ouvrir aussi la page des matins précédents.
