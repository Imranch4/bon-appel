# Données d'entraînement

Pour apprendre à trier, le petit modèle a besoin de beaucoup d'exemples déjà étiquetés. Un grand modèle d'IA les étiquette à notre place, avec le même guide que le jury du test.

**Résultat :** 2 500 annonces étiquetées en 81 minutes de calcul, gratuitement. Sur le petit lot, le grand modèle donne la même réponse que les étiquettes connues pour 131 annonces sur 150, soit 87 %. Il en fallait 80 %.

## Le grand modèle choisi

**Mistral Small 3.2**, publié par l'entreprise française Mistral AI. Il a 24 milliards de paramètres, c'est-à-dire de nombres réglés pendant son apprentissage.

- **Licence Apache 2.0**, vérifiée sur la [page du modèle](https://huggingface.co/mistralai/Mistral-Small-3.2-24B-Instruct-2506) le 30 décembre 2026. Elle permet de l'utiliser librement, et ne contient aucune limite sur l'usage de ses réponses.
- **Autre famille que le jury du test**, qui utilise des modèles Claude. Sinon, le grand modèle serait noté par ses cousins.
- **Il tient sur la carte graphique gratuite de Colab**, une Tesla T4. On utilise une [version compressée](https://huggingface.co/unsloth/Mistral-Small-3.2-24B-Instruct-2506-GGUF) de 12,6 Gio : chaque nombre est arrondi, ce qui peut faire perdre un peu de qualité.
- **Version fixée** dans [config/regles.toml](../config/regles.toml), pour pouvoir refaire la même chose.

## Les annonces tirées

En 2024 et 2025, 189 463 avis de marché sont parus. Ils correspondent à 169 964 nouveaux marchés, dont 6 502 passent le [filtre d'entrée](03_cahier_des_charges.md). Le tirage suit les mêmes règles que pour les [autres lots](05_annotation.md).

| Origine | Marchés disponibles | Tirés | Poids de chacun |
|---|---|---|---|
| Les plus proches du thème data et IA | 6 502 | 350 | 1 |
| Les plus proches du thème cybersécurité | 6 152 | 300 | 1 |
| Au hasard, parmi le reste de l'entrée | 5 852 | 1450 | 4,0 |
| Au hasard, parmi les annonces que l'entrée écarte | 163 462 | 400 | 408,7 |

- **Aucun marché en commun** avec le petit lot ou le test.
- **335 textes en double retirés**, entre eux ou avec un autre lot. Deux acheteurs publient parfois exactement le même texte : le modèle l'aurait appris avant le test.

## Le travail du grand modèle

1. **Préparer.** [src/emballer_colab.py](../src/emballer_colab.py) réunit le guide, le petit lot et les annonces d'entraînement dans un seul fichier. Il refuse de continuer si une annonce de test s'y trouve.
2. **Essayer.** Sur Colab, le modèle étiquette d'abord les 150 annonces du petit lot. Il doit être d'accord avec au moins 80 % des étiquettes connues. Sinon, la suite ne se lance pas.
3. **Étiqueter.** Il lit ensuite les 2 500 annonces d'entraînement. Il est obligé de répondre par une des six catégories.

Programme : [src/etiqueter.py](../src/etiqueter.py). Notebook : [etiquetage_grand_modele.ipynb](../notebooks/etiquetage_grand_modele.ipynb).

## La qualité des étiquettes

**Accord avec le petit lot :** kappa de 0,84 (entre 0,76 et 0,90). La confusion la plus fréquente est entre « conseil » et « hors sujet » : 4 annonces.

**Une erreur répétée, corrigée en partie.** Le grand modèle range dans « Conseil et assistance » des missions sans rapport avec l'informatique, comme la construction d'une médiathèque. On l'a vu en lisant des titres d'entraînement. Deux corrections ont été essayées :

| Correction : un « conseil » devient « hors sujet » si... | Effet | Décision |
|---|---|---|
| le code choisi par l'acheteur n'est pas informatique | Accord sur le petit lot : de 131 à 128 | Rejetée |
| l'annonce n'a ni mot-clé ni code informatique | 20 étiquettes changées, aucune dans le petit lot | Gardée |

La seconde n'a donc pas pu être vérifiée par une mesure, seulement par la lecture des titres. Quelques-unes de ces 20 annonces parlent un peu de numérique. L'erreur existe sans doute encore pour des annonces de l'entrée.

**Étiquettes d'entraînement, après correction :**

| Catégorie | Proches de la data | Proches de la cybersécurité | Reste de l'entrée | Hors de l'entrée | Total |
|---|---|---|---|---|---|
| Data et IA | 83 | 2 | 42 | 1 | 128 |
| Développement logiciel | 133 | 22 | 598 | 4 | 757 |
| Infrastructure et cloud | 50 | 121 | 313 | 3 | 487 |
| Cybersécurité | 8 | 106 | 26 | 1 | 141 |
| Conseil et assistance | 69 | 36 | 164 | 0 | 269 |
| Hors sujet | 7 | 13 | 307 | 391 | 718 |

**Vitesse :** 1,51 seconde par annonce en général, sur la Tesla T4. Cette mesure servira à comparer le grand modèle au petit.

Programme : [src/ranger_etiquettes.py](../src/ranger_etiquettes.py). Résultats : [07_etiquettes.json](resultats/07_etiquettes.json). Les 2 500 numéros d'annonces, avec leur catégorie après correction, sont dans [07_etiquettes_entrainement.csv](resultats/07_etiquettes_entrainement.csv).

## Confidentialité

Les annonces sont publiques. Les e-mails et les téléphones sont masqués avant l'envoi, et les cases de contact ne sont jamais enregistrées. Le fichier est déposé dans un Google Drive privé. Le modèle tourne dans une séance Colab : aucune annonce n'est envoyée à un service d'IA en ligne.

## Limites

- Le grand modèle se trompera parfois, et le petit modèle apprendra ses erreurs. L'accord avec le petit lot en donne une idée.
- Le petit lot est lui-même étiqueté par un modèle d'IA et non relu. Un accord de 80 % veut dire « deux IA sont souvent d'accord », pas « 80 % de réponses justes ».
- Les annonces de data et de cybersécurité sont plus nombreuses ici que dans la réalité, pour que le petit modèle en voie assez.
