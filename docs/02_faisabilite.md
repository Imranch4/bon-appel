# Faisabilité

**Le projet est faisable, à une condition : ne pas tirer les 300 annonces de test au hasard.** Les marchés « Data et IA » sont trop rares, le test n'en contiendrait que quelques-uns.

## Les données utilisées

- 12 mois de fiches courtes, de décembre 2025 à novembre 2026 : 121 902 annonces de tous types.
- 2 mois complets, février et juin 2026, avec la description et les codes CPV. Le code CPV est la nomenclature européenne qui décrit un achat : 72 pour les services informatiques, 48 pour les logiciels.

Les mois les plus récents ne sont pas lus en détail, car ils serviront au test final. Seuls le titre, la description et les codes sont enregistrés, jamais les cases de contact. Les e-mails et les téléphones écrits dans une description sont masqués.

## Les annonces informatiques par mois

« Informatique » veut dire ici : avec au moins un des sept mots-clés officiels de la liste provisoire.

| Mois | Avis publiés | Dont corrections | Marchés distincts |
|---|---|---|---|
| Décembre 2025 | 251 | 21 | 239 |
| Janvier 2026 | 228 | 20 | 222 |
| Février | 245 | 26 | 235 |
| Mars | 254 | 34 | 244 |
| Avril | 263 | 36 | 251 |
| Mai | 252 | 37 | 239 |
| Juin | 254 | 29 | 240 |
| Juillet | 302 | 42 | 286 |
| Août | 174 | 33 | 166 |
| Septembre | 214 | 36 | 209 |
| Octobre | 274 | 34 | 260 |
| Novembre | 210 | 28 | 196 |
| **Sur 12 mois** | **2 921** | **376** | **2 486** |

Le total des marchés distincts est plus petit que la somme des mois, car un marché peut revenir plusieurs fois dans l'année.

## Les pièges trouvés

1. **Des corrections cachées.** Au format européen, la version corrigée d'une annonce est publiée comme un « Avis de marché » ordinaire. C'est le cas de 7 196 avis sur 82 216. Il faut suivre le lien vers l'annonce précédente pour les reconnaître. S'y ajoutent 5 026 rectificatifs publiés à part.
2. **Des republications.** Le même acheteur publie parfois le même titre plusieurs fois. Le programme réunit dans un groupe une annonce, ses corrections, ses résultats et ses republications. Un groupe ira entier dans l'entraînement ou dans le test.
3. **Des textes trop courts.** Sur 499 avis informatiques des deux mois complets, 44 font moins de 100 caractères, titre compris. La longueur habituelle est de 417 caractères.
4. **Des codes CPV absents ou faux.** 44 de ces 499 avis n'ont pas de code. D'autres ont un code trompeur : un suivi d'oiseaux est classé en services informatiques.

## Ce que le filtre officiel manque

Des titres ont été tirés au hasard dans les deux mois complets, puis lus sans nom d'acheteur ni contact.

| Annonces distinctes | Nombre | Titres lus | Vraiment informatiques | Douteux | Dont « Data et IA » |
|---|---|---|---|---|---|
| Avec un mot-clé informatique | 474 | 120 | 97 | 18 | 2 |
| Sans mot-clé, mais CPV 72 ou 48 | 69 | 69 | 23 | 11 | 4 |
| Ni l'un ni l'autre | 12 855 | 200 | 0 | 3 | 0 |

- **Le filtre manque au moins 23 marchés informatiques en deux mois**, soit environ un tous les deux jours de semaine. C'est peu à côté des 474 qu'il trouve, mais 4 d'entre eux parlent de data ou d'IA.
- **Le reste n'est pas vide pour autant.** Zéro cas sur 200 titres ne prouve pas qu'il n'y en a aucun : jusqu'à 191 marchés pourraient encore se cacher parmi les 12 855 (limite haute, avec 95 % de confiance).
- **« Data et IA » est rare :** 2 titres sur 120 parmi les annonces du filtre. Sur 300 annonces tirées de la même façon, on en attendrait environ 5.

Cette lecture est grossière : des titres seulement, lus une fois par un modèle d'IA. Elle sert à préparer le projet, pas à mesurer un résultat. Les avis sont dans [02_lecture.csv](resultats/02_lecture.csv), sans les titres.

## Est-ce suffisant ?

| Besoin | Constat | Réponse |
|---|---|---|
| Accéder aux données | API ouverte, sans clé, deux mois complets en quelques minutes | Oui |
| Entraîner un modèle | 3 365 avis informatiques en 2024 et 3 153 en 2025 | Oui |
| Lire le contenu | Description présente dans tous les avis, courte dans 9 % des cas | Oui |
| Mesurer les marchés « Data et IA » manqués | Trop peu de cas dans un tirage au hasard | Non, sauf tirage renforcé |
| Prouver que le filtre officiel suffit ou non | Limite haute encore trop large | Pas encore |

## Ce que cela change

À décider dans le cahier des charges :

1. **Élargir l'entrée :** garder une annonce si elle a un mot-clé informatique **ou** un code CPV 72 ou 48.
2. **Renforcer le tirage du test :** prendre exprès plus d'annonces proches de la data, puis corriger les calculs pour retrouver les vraies proportions.
3. **Garder une part d'annonces tirées au hasard** dans le reste, pour mesurer ce que l'entrée laisse passer.
4. **Dire où vont les achats de matériel** (ordinateurs, imprimantes, téléphonie), fréquents dans les annonces du filtre.

## Refaire les mesures

```powershell
.venv\Scripts\python src\telecharger_echantillon.py
.venv\Scripts\python src\faisabilite.py
```

Tous les chiffres sont dans [02_faisabilite.json](resultats/02_faisabilite.json) et [02_par_mois.csv](resultats/02_par_mois.csv).
