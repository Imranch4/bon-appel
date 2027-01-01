# Architecture

Cette page décrit l'architecture. La page et le service de tri [fonctionnent sur le PC](10_application.md). En ligne, la page marche seule, sans le service ([détails](11_deploiement.md)).

## Ce que l'application doit faire chaque matin

Mesures faites le 30 décembre 2026 avec [src/mesurer_journee.py](../src/mesurer_journee.py) ([résultats complets](resultats/04_journee.json)).

| Question | Mesure |
|---|---|
| Combien d'annonces passent l'entrée un matin ? | 16 en général, 25 au maximum sur 7 matins essayés |
| Combien de temps pour les télécharger et les filtrer ? | 3,6 secondes en général, 6,4 au maximum |
| À 8 h, combien d'annonces du jour sont en ligne ? | **48 %** (68 % à 12 h, 98 % à 18 h) |

La dernière ligne vient de 4 469 avis parus sur 20 jours de semaine, en décembre 2026. L'heure utilisée est celle du dernier enregistrement dans la base.

**Conséquence :** une liste « du jour » ouverte à 8 h raterait la moitié des annonces. La liste commence donc au jour de semaine précédent. Le lundi, elle commence au vendredi.

## Le chemin d'une annonce, le matin

```mermaid
flowchart LR
  B["API du BOAMP<br/>annonces publiques"]
  C["Camille<br/>dans son navigateur"]
  subgraph H["Hébergeur : une seule image Docker, lancée deux fois"]
    direction LR
    P["Page web<br/>Streamlit"]
    subgraph S["Service de tri : FastAPI"]
      direction LR
      N["1. Nettoyage<br/>contacts retirés"] --> E["2. Entrée<br/>mot-clé ou CPV"] --> M["3. Modèle<br/>catégorie, confiance"]
    end
  end
  C -->|"ouvre la page"| P
  P -->|"demande la liste"| S
  B -->|"annonces"| N
  M -->|"liste triée"| P
```

1. Camille ouvre la page. **Streamlit** est l'outil Python qui fabrique cette page.
2. La page demande la liste au **service de tri**, écrit avec **FastAPI**. Un service est un programme qui attend des demandes et y répond.
3. Le service télécharge les annonces, retire les contacts et garde celles qui passent l'entrée.
4. Le modèle choisit une catégorie et donne son niveau de confiance.
5. La page affiche la liste, avec la date limite à l'heure de Paris et le lien officiel.

Le résultat reste en mémoire un moment : la visite suivante n'attend pas.

Sur l'[hébergement gratuit retenu](11_deploiement.md), la page fait elle-même les étapes 3 et 4, avec les mêmes fonctions.

## La préparation du modèle, une seule fois

```mermaid
flowchart LR
  A["Annonces<br/>2024 et 2025"] --> G["Grand modèle<br/>propose les étiquettes"] --> T["Entraînement<br/>Colab ou Kaggle"]
  T --> V{"Test final"}
  T -.->|"chaque essai"| L["MLflow<br/>journal des essais"]
  H["300 annonces de 2026<br/>étiquetées par un jury d'IA"] --> V
  V -->|"méthode choisie"| D["Image Docker"]
```

Les 300 annonces de test n'ont aucun lien avec l'entraînement : elles servent seulement à la note finale.

## Les choix importants

### Pas de base de données en ligne

Quelques secondes suffisent pour refaire la liste, et le BOAMP garde déjà toutes les annonces. Une base ajouterait un coût, un mot de passe et une copie à tenir à jour. En échange, si le BOAMP est en panne, la page ne peut montrer que la dernière liste gardée en mémoire, ou un message clair.

### Le même code partout

[src/journee.py](../src/journee.py) prépare les annonces pour l'application. Il utilise les mêmes fonctions que l'étude, et les règles de [config/regles.toml](../config/regles.toml). Un modèle doit recevoir en ligne le même genre de texte que pendant son entraînement, sinon ses notes ne veulent plus rien dire.

### Une seule porte ouverte sur Internet

Seule la page est publique. Le service de tri n'est joignable que par elle.

### Un modèle léger dans l'image

Après le [test final](09_evaluation.md), l'application utilise **TF-IDF** : il tourne sur un processeur ordinaire, en quelques millièmes de seconde par annonce. La version exacte du modèle est fixée : la page ne peut pas changer de modèle toute seule.

Le grand modèle, meilleur, reste une option. Il ne tient pas dans l'image : le service l'appellerait chez un hébergeur, avec une clé payante. Les titres et les descriptions nettoyés partiraient alors en ligne.

## Où passent les noms et les e-mails

| Endroit | Contacts présents ? |
|---|---|
| Réponse de l'API | Oui |
| Mémoire du service, avant le nettoyage | Oui, pendant quelques secondes |
| Fichiers enregistrés, modèle, page web | Cases de contact jamais recopiées ; e-mails et téléphones écrits dans le texte masqués |
| Colab ou Kaggle, pour l'entraînement | Comme ci-dessus : seulement les titres et les descriptions nettoyés |

**Limite :** un nom de personne écrit au milieu d'une description n'est pas détecté.

## Le rôle de chaque outil

| Outil | Rôle | Pourquoi lui |
|---|---|---|
| **DuckDB et SQL** | Compter et préparer les annonces sur le PC | Lit directement les fichiers, sans serveur à installer |
| **scikit-learn** | TF-IDF et régression logistique | Référence simple à battre |
| **Transformers et PyTorch** | Spécialiser le petit modèle | Outils habituels pour ce travail |
| **MLflow** | Noter les réglages et la note de chaque essai | On retrouve comment un modèle a été obtenu |
| **Docker** | Mettre l'application et ses outils dans une seule boîte | Marche de la même façon sur le PC et en ligne |
| **GitHub Actions** | Tester chaque modification | Déjà relié au dépôt |
| **Terraform** | Décrire l'hébergement dans des fichiers | On peut tout créer, et surtout tout supprimer, avec une commande |
| **Azure Container Apps** | Faire tourner l'image en ligne | S'arrête quand personne ne l'utilise ; décrit, mais pas créé |
| **Streamlit Community Cloud** | Montrer la page en ligne | Gratuit, sans carte bancaire |

## L'hébergement et son coût

Azure était le premier choix. Ce sont les règles lues dans les documentations officielles le 30 décembre 2026. Le coût prévu est dans la page [Déploiement](11_deploiement.md).

| Élément | Règle | Choix |
|---|---|---|
| [Azure Container Apps](https://learn.microsoft.com/en-us/azure/container-apps/billing) | 180 000 secondes de processeur et 360 000 secondes de Go de mémoire gratuites par mois | Un seul exemplaire au maximum, zéro quand personne ne vient |
| [Registre d'images de GitHub](https://docs.github.com/en/billing/concepts/product-billing/github-packages) | Gratuit actuellement | Utilisé, car celui d'Azure est facturé chaque jour |
| [Hugging Face](https://huggingface.co/docs/hub/storage-limits) | Gratuit pour un modèle public | Pas utilisé : TF-IDF pèse 1,2 Mo et tient dans le dépôt |

**Ce que cela donne :** avec un demi-processeur et 1 Go de mémoire en tout, la part gratuite couvre 100 heures de marche par mois. Une page qui ne s'arrêterait jamais la dépasserait en un peu plus de quatre jours. Il faudrait donc surveiller les heures de marche, et vérifier qu'un onglet oublié n'empêche pas l'arrêt.

**L'inconvénient :** après une pause, la première visite attend le démarrage.

**Ce qui a été retenu :** l'offre étudiante d'Azure n'a pas pu être activée. La page va donc sur Streamlit Community Cloud, gratuit, qui lance un seul programme. Elle appelle directement les fonctions de tri, sans passer par FastAPI ([détails](11_deploiement.md)).

## Ce qui a été vérifié

| Point | Résultat |
|---|---|
| Télécharger, filtrer et nettoyer la liste du matin | Fonctionne |
| Réponse compressée de l'API | Elle arrive parfois sans être demandée et faisait planter le comptage : corrigé et testé |
| Date limite | Le BOAMP l'écrit en temps universel : convertie à l'heure de Paris |
| Vitesse du petit modèle | 0,2 à 0,5 seconde par annonce habituelle sur le PC, selon le cœur utilisé ([mesure](08_fine_tuning.md)) |
| Mémoire du petit modèle | Environ 500 Mo : il n'est pas dans l'application, TF-IDF a été retenu |
| Mémoire de l'application | Environ 235 Mo sur le PC, service et page ensemble. L'image tourne avec les limites de l'hébergeur ([mesure](11_deploiement.md)) |
| Taille de l'image | 252 Mo à télécharger, 844 Mo une fois ouverte |
| Azure | Description valide, hébergement jamais créé |

## Ce que cette architecture n'est pas

- **FastAPI n'est pas indispensable pour une seule page.** Il permet à un autre outil, par exemple le logiciel commercial de l'entreprise, d'utiliser le même tri.
- **Terraform et Azure non plus.** Un hébergement gratuit plus simple suffit. Ils montrent comment la même application irait chez un hébergeur d'entreprise.
- **La liste n'est pas en direct.** Une annonce publiée l'après-midi est vue le lendemain matin, ou en ouvrant la page plus tard.
- **Les jours fériés ne sont pas reconnus.** Après un jour férié ou des vacances, il faut choisir une date de départ plus ancienne.
