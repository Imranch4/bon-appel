# Préparation

| Élément | Choix | Pourquoi |
|---|---|---|
| Données | Jamais sur GitHub, mode d'emploi dans [data/README.md](../data/README.md) | Elles sont lourdes et contiennent des noms et des e-mails |
| Python | 3.13, versions fixées dans `requirements.txt` | Même résultat sur un autre ordinateur |
| Bibliothèques | Ajoutées au moment où elles servent | Installation légère au début |
| Entraînement | Google Colab ou Kaggle | Le PC n'a pas de carte graphique adaptée |
| Secrets | Dans `.env`, ignoré par Git | Une clé publiée doit être considérée comme volée |
| Terraform | Fichiers d'état ignorés par Git | Ils peuvent contenir des secrets en clair |
| Tests | `pytest`, lancés par GitHub Actions à chaque envoi | Une erreur se voit tout de suite |

## Dossiers

| Dossier | Contenu |
|---|---|
| `src` | Programmes : téléchargement, tri, évaluation |
| `app` | API et page web |
| `infra` | Infrastructure Azure écrite avec Terraform |
| `notebooks` | Entraînement sur Colab ou Kaggle |
| `data` | Annonces, sur le PC seulement |
| `docs` | Un document par partie du projet |
| `tests` | Contrôles automatiques |

## Vérifié le 30 décembre 2026

- L'API du BOAMP répond sans clé.
- DuckDB, scikit-learn, PyTorch, Transformers, ONNX, ONNX Runtime, MLflow, FastAPI et Streamlit peuvent s'installer ensemble avec Python 3.13 sous Windows. Seule la compatibilité des versions a été contrôlée, rien n'est encore installé.
- Le script `src/verifier_poste.py` contrôle le PC, les dossiers et l'accès à l'API.

## Azure for Students

L'offre donne 100 dollars de crédit pour 12 mois, sans carte bancaire. Les [conditions officielles](https://learn.microsoft.com/en-us/azure/education-hub/about-azure-for-students) :

- avoir 18 ans ou plus ;
- être étudiant à temps plein dans un établissement reconnu qui délivre des diplômes ;
- vérifier son statut avec l'adresse e-mail de l'établissement ;
- une seule offre par personne, renouvelable chaque année.

Quand le crédit est épuisé, les services sont désactivés, sauf si on accepte de payer.

Azure Container Apps offre chaque mois [180 000 secondes de processeur, 360 000 Gio-secondes de mémoire et 2 millions de requêtes](https://azure.microsoft.com/en-us/pricing/details/container-apps/), et ne facture pas l'utilisation d'une application arrêtée faute de visiteurs. Le coût complet sera calculé avant toute création.

**À vérifier avant le déploiement :** des étudiants signalent que [seules certaines régions Azure leur sont ouvertes](https://learn.microsoft.com/en-us/answers/questions/5638283/azure-policy-blocking-resource-deployment-in-multi), et que la liste change d'un compte à l'autre. Si Azure n'est pas possible, l'application ira sur Streamlit Community Cloud.
