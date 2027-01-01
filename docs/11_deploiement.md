# Déploiement

Mettre la page en ligne, savoir ce qu'elle coûte et pouvoir tout supprimer.

**État :** la page est en ligne sur Streamlit Community Cloud : https://bon-appel.streamlit.app. L'hébergement Azure est décrit et vérifié, mais il n'a jamais été créé.

## Le choix de l'hébergeur

| | Streamlit Community Cloud | Azure Container Apps |
|---|---|---|
| Prix | Gratuit | Gratuit sous 100 heures de marche par mois, puis payant |
| Carte bancaire | Non | Non avec l'offre étudiante, qui n'a pas pu être activée |
| Ce qui tourne | La page seule, qui fait elle-même le tri | La page et le service FastAPI, dans une image Docker |
| **Choix** | **Retenu** | Décrit seulement |

Un compte Azure ordinaire pourrait donner une facture : il n'a pas été choisi. Le tri est le même dans les deux cas : la page utilise directement les fonctions du service.

## La page sur Streamlit Community Cloud

[Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud) lit le dépôt GitHub, installe les outils et lance la page. Chaque modification acceptée sur la branche principale part en ligne toute seule.

1. Sur https://share.streamlit.io, cliquer sur **Create app**, puis choisir l'application déjà écrite sur GitHub.
2. Donner le dépôt `Imranch4/bon-appel`, la branche `main` et le fichier `app/page.py`.
3. Dans **Advanced settings**, choisir Python 3.13. Aucun secret n'est à donner.

Pour tout supprimer : menu de l'application, puis **Delete app**.

Vérifié le 1er janvier 2027 avec un navigateur sans compte : la page s'ouvre et montre les mêmes marchés que sur le PC et que dans l'image Docker.

Cet hébergeur a ses règles ([liste officielle](https://docs.streamlit.io/deploy/streamlit-community-cloud/status)) :

- **Mise en veille :** après 12 heures sans visite, la page s'endort. Le visiteur suivant doit la réveiller et attendre.
- **Erreurs :** il impose d'afficher des morceaux de code en cas d'erreur. La page attrape donc ses erreurs et montre un message simple.
- **Statistiques :** il impose d'envoyer des statistiques d'usage à Streamlit. Sur le PC, elles sont coupées.
- **Lieu :** ses machines sont aux États-Unis. La page ne demande rien au visiteur et ne montre que des annonces publiques.

## L'image Docker

La même image est lancée deux fois : une fois pour la page, une fois pour le service.

- **Seulement le nécessaire :** [.dockerignore](../.dockerignore) refuse tout, sauf une liste de fichiers. Un test vérifie que cette liste contient exactement ce que l'application utilise.
- **Peu de droits :** les programmes tournent avec un compte qui ne peut pas modifier l'application.
- **Version fixe :** l'empreinte de l'image Python de départ est écrite. Elle ne peut pas changer sans qu'on le voie.

À chaque modification, [infra/essayer_image.sh](../infra/essayer_image.sh) lance les deux programmes avec les limites de l'hébergeur : 0,25 processeur et 512 Mo de mémoire chacun. Il ouvre ensuite la page, qui demande une vraie liste au service.

| Mesure sur les machines de GitHub, le 1er janvier 2027 | Résultat |
|---|---|
| Page prête, puis service prêt | 8 et 11 secondes au premier essai, 13 et 15 au second |
| Préparer la liste d'un matin | Environ 1 seconde |
| Mémoire du service et de la page | 115 Mo et 58 Mo, sur 537 Mo permis à chacun |
| Taille de l'image | 252 Mo à télécharger, 844 Mo une fois ouverte |

La mémoire de la page est mesurée sans visiteur. Chez un hébergeur, l'attente serait plus longue, car il doit d'abord télécharger l'image.

## L'hébergement Azure, décrit mais jamais créé

Le dossier [infra](../infra) contient la description de l'hébergement pour **Terraform**, un outil qui lit cette description, puis crée ou supprime tout. GitHub vérifie à chaque modification qu'elle est valide. Cela ne prouve pas que la création réussirait : elle n'a pas été essayée.

| Élément | Rôle | Prix |
|---|---|---|
| Groupe « bon-appel » | Range tout au même endroit | Gratuit |
| Environnement Container Apps | Le terrain où tourne l'application | Gratuit dans cette formule |
| Application « bon-appel » | La page et le service | À la seconde de marche, voir plus bas |
| Identité « bon-appel-github » | Autoriserait GitHub à changer la version en ligne | Gratuit |

- Seule la page serait ouverte sur Internet.
- **Aucun mot de passe entre GitHub et Azure :** GitHub prouverait à chaque passage qu'il agit pour la branche principale de ce dépôt. Ce droit ne concernerait que cette application.
- Les journaux ne seraient pas stockés, car ce stockage peut devenir payant.

### Le coût prévu

Prix officiels pour la France, lus le 1er janvier 2027 dans l'[API des prix d'Azure](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices) :

- processeur : 0,000024 $ par seconde pour un processeur entier ;
- mémoire : 0,000003 $ par seconde pour 1 Go.

Avec un demi-processeur et 1 Go en tout, une heure de marche vaut environ 0,054 $. La [part gratuite](https://learn.microsoft.com/en-us/azure/container-apps/billing) couvre les 100 premières heures de chaque mois.

| Situation | Heures par mois | Coût par mois |
|---|---|---|
| Quelques visites par jour | Moins de 100 | 0 $ |
| Ouverte 8 heures par jour, 22 jours | 176 | 4 $ |
| Ne s'arrête jamais, le pire cas | 720 | 33 $ |

Le pire cas a une limite, car il n'y a jamais plus d'un exemplaire, même avec beaucoup de visiteurs. Dans les régions les plus chères d'Europe, il monterait à 47 $.

Azure ne [propose pas](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/understand-cost-mgt-data) d'alerte de budget pour un abonnement étudiant : il faudrait compter les heures de marche autrement.

### Créer et supprimer

1. Donner la valeur `oui` à la variable `RANGER_L_IMAGE` du dépôt GitHub. L'image est alors rangée dans le registre de GitHub, où il faut la rendre publique.
2. Lancer ces commandes avec Terraform et Azure CLI installés :

```powershell
az login
$env:ARM_SUBSCRIPTION_ID = az account show --query id --output tsv
cd infra
terraform init
terraform apply
```

3. Copier les trois numéros affichés dans les variables du dépôt. Ce ne sont pas des mots de passe. Ensuite, chaque modification acceptée partirait en ligne.

Pour tout supprimer : `terraform destroy`, ou `az group delete --name bon-appel`, car tout est dans le même groupe.
