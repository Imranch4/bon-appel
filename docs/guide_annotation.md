# Guide d'annotation

**Version finale, figée le 30 décembre 2026**, avant d'étiqueter les 300 annonces de test. Les règles 16 à 20 ont été ajoutées après un essai sur 150 annonces.

## Ce qu'on fait

On lit le titre et la description d'une annonce, puis on choisit **une seule** catégorie parmi six. On n'ouvre pas le dossier de consultation et on ne cherche rien sur Internet.

## La question à se poser

**À quelle équipe Camille transmettrait-elle cette annonce en fonction du travail réellement demandé au prestataire ?**

Il faut regarder la prestation demandée et pas seulement les mots utilisés dans le titre.

## Les catégories

### 1. Data et IA (`data_ia`)

- **Définition en une phrase :** Prestations qui consistent à collecter, traiter, analyser ou exploiter des données, ou à développer des solutions d'intelligence artificielle.
- **On met ici :** Analyse de données, Big Data, construction de tableaux de bord et d'indicateurs (Business Intelligence), machine learning, traitement d'images et de données géographiques, analyse d'informations extraites de documents.
- **On ne met pas ici :** Développement d'un logiciel classique, hébergement de données, achat d'une solution ou de licences sans travail spécifique d'analyse des données, création d'un outil de traitement de données, conseil sur un projet de data ou d'IA, achat de données déjà prêtes, simple numérisation de documents.

### 2. Développement logiciel (`logiciel`)

- **Définition en une phrase :** Prestations liées à la création, l'évolution, l'acquisition ou la maintenance d'applications et de logiciels.
- **On met ici :** Développement de sites web, applications métiers, ERP, CRM, licences logicielles (même pour un outil d'analyse comme SAP BO), outils de traitement de données, maintenance applicative et évolution de logiciels.
- **On ne met pas ici :** Hébergement technique seul, analyse de données ou conseil pour piloter un projet informatique.

### 3. Infrastructure et cloud (`infrastructure`)

- **Définition en une phrase :** Prestations qui concernent les équipements, les serveurs, les réseaux et les environnements d'hébergement informatique.
- **On met ici :** Hébergement, cloud, virtualisation, serveurs, stockage et équipements réseau (même en achat seul), accès à Internet, téléphonie fixe et mobile, administration technique du parc informatique.
- **On ne met pas ici :** Création d'applications, analyse de données, achat ou entretien matériel d'ordinateurs et de périphériques, prestations de cybersécurité dont l'objectif principal est de protéger les systèmes.

### 4. Cybersécurité (`cybersecurite`)

- **Définition en une phrase :** Prestations dont l'objectif principal est de protéger les systèmes informatiques, les réseaux et les informations contre les menaces.
- **On met ici :** Audits de sécurité, pare-feux, détection d'intrusions, gestion des vulnérabilités, tests d'intrusion et protections techniques des données.
- **On ne met pas ici :** Achat de matériel informatique classique, hébergement standard, conseil informatique général sans objectif de sécurité, mission de DPO ou conformité au RGPD.

### 5. Conseil et assistance (`conseil`)

- **Définition en une phrase :** Prestations d'accompagnement, d'expertise, de conseil ou d'assistance auprès des équipes et des organisations, sur un sujet informatique ou numérique.
- **On met ici :** Assistance à maîtrise d'ouvrage, accompagnement de projets informatiques, de data ou d'IA, assistance aux utilisateurs seule, conseil technique, gouvernance informatique, missions de DPO et conformité au RGPD.
- **On ne met pas ici :** Développement concret d'un logiciel, hébergement d'une plateforme, réalisation d'une analyse de données, conseil sans rapport avec l'informatique.

### 6. Hors sujet (`hors_sujet`)

- **Définition en une phrase :** Annonces qui ne concernent pas directement les activités informatiques, numériques, data ou IA recherchées par Camille.
- **On met ici :** Achat ou entretien matériel d'ordinateurs et de périphériques, vidéoprotection physique, simple numérisation de documents, achat de données déjà prêtes, équipements non liés à une prestation informatique et services sans rapport avec les cinq autres catégories.
- **On ne met pas ici :** Achat de solutions logicielles, cybersécurité, infrastructure informatique ou assistance informatique.

## Quand on hésite

1. Si une annonce contient plusieurs prestations, on choisit la catégorie correspondant au travail principal demandé au prestataire, et non à une prestation secondaire.

2. Si une annonce comporte plusieurs lots, on regarde les prestations de chaque lot. Si les lots appartiennent à des catégories différentes et que ni le titre ni la description générale ne permettent d'en choisir une, on choisit `conseil` plutôt que de deviner.

3. Si le prestataire doit fournir un logiciel, l'installer, l'héberger et le maintenir, on choisit `logiciel` si la fourniture et la gestion de l'application constituent le cœur de la prestation. Si seul l'hébergement est demandé, on choisit `infrastructure`.

4. Pour l'achat ou l'entretien de matériel, on regarde le type de matériel :
   - serveurs, stockage ou équipements réseau : `infrastructure`, même si le marché porte uniquement sur l'achat ;
   - ordinateurs et périphériques des utilisateurs : `hors_sujet`, si le marché porte uniquement sur l'achat ou l'entretien matériel.

5. Si le matériel acheté sert directement à protéger les systèmes informatiques, comme un pare-feu, on choisit `cybersecurite`. Cette règle passe avant la règle 4.

6. Si une annonce parle de données ou de numérique dans son titre, cela ne suffit pas pour choisir `data_ia`. Il faut que le prestataire réalise réellement un travail d'analyse, de traitement ou d'exploitation des données.

7. Si une annonce concerne du conseil sur un sujet technique, on choisit la catégorie du sujet technique lorsque le prestataire doit réaliser directement une prestation technique. On choisit `conseil` lorsque sa mission principale est d'accompagner, conseiller ou piloter, même sur un projet de data ou d'IA.

8. Si une annonce concerne la surveillance vidéo ou des équipements de sécurité physique, sans prestation de cybersécurité informatique, on choisit `hors_sujet`.

9. Pour le parc informatique, on choisit `infrastructure` si le prestataire administre les équipements et les systèmes. On choisit `conseil` si la mission consiste uniquement à assister les utilisateurs.

10. Les accès à Internet et la téléphonie, fixe ou mobile, vont dans `infrastructure`.

11. Convertir des documents papier en fichiers numériques est `hors_sujet`. Traiter ou analyser les informations extraites relève de `data_ia`.

12. Pour un outil d'analyse comme SAP BO, les licences seules vont dans `logiciel`. S'il faut construire des tableaux de bord, des indicateurs ou analyser des données, on choisit `data_ia`.

13. Les audits de sécurité et les protections techniques vont dans `cybersecurite`. Les missions de DPO et la conformité au RGPD vont dans `conseil`.

14. Créer ou maintenir un outil dont le but est de traiter des données va dans `logiciel`. Deux cas restent dans `data_ia` : construire des tableaux de bord ou des indicateurs (règle 12), et développer une solution d'intelligence artificielle.

15. Acheter des données déjà prêtes, sans analyse, est `hors_sujet`.

16. Un audit sans but de sécurité, par exemple sur l'accessibilité d'un site, va dans `conseil`.

17. Un entrepôt ou une plateforme de données à fournir ou à développer va dans `logiciel`. Si le prestataire doit aussi croiser ou analyser les données, on choisit `data_ia`.

18. L'infogérance, c'est-à-dire l'exploitation de l'informatique confiée à un prestataire, va dans `infrastructure`. La maintenance d'un logiciel va dans `logiciel`.

19. Le matériel des utilisateurs reste `hors_sujet`, même avec un peu d'installation ou de support.

20. Un service en ligne, comme un vote ou un test électronique, va dans `logiciel`.

## Quand le texte est trop vague

- **Ni le domaine technique ni la prestation demandée ne sont identifiables :** on choisit `conseil`.
- **Le domaine est identifiable, mais pas le travail exact :** on choisit la catégorie de ce domaine.

Les mots « assistance technique » ne suffisent donc pas pour choisir `conseil`.

## Douze vrais cas pour tester le guide

| N° | Avis | Annonce, titre raccourci | Catégorie | Règle utilisée |
|---|---|---|---|---|
| 1 | [26-14407](https://www.boamp.fr/pages/avis/?q=idweb:26-14407) | Achat et livraison de postes informatiques | `hors_sujet` | Règle 4 : ordinateurs, achat seul |
| 2 | [26-16881](https://www.boamp.fr/pages/avis/?q=idweb:26-16881) | Maintenance et acquisition de licences BO SAP | `logiciel` | Règle 12 : licences sans analyse de données |
| 3 | [26-10898](https://www.boamp.fr/pages/avis/?q=idweb:26-10898) | Refonte, maintenance et hébergement du site internet | `logiciel` | Règle 3 : prestation principalement applicative |
| 4 | [26-58892](https://www.boamp.fr/pages/avis/?q=idweb:26-58892) | Assistance à maîtrise d'ouvrage pour le développement d'un site | `conseil` | Règle 7 : accompagnement du projet |
| 5 | [26-16252](https://www.boamp.fr/pages/avis/?q=idweb:26-16252) | Fourniture de deux pare-feux | `cybersecurite` | Règle 5 : matériel de protection informatique |
| 6 | [26-61799](https://www.boamp.fr/pages/avis/?q=idweb:26-61799) | Maintenance du dispositif de vidéoprotection | `hors_sujet` | Règle 8 : sécurité physique |
| 7 | [26-17969](https://www.boamp.fr/pages/avis/?q=idweb:26-17969) | Acquisition d'une solution de gestion des temps | `logiciel` | Règle 1 : acquisition d'une solution logicielle |
| 8 | [26-59483](https://www.boamp.fr/pages/avis/?q=idweb:26-59483) | Plateforme d'hébergement de données de santé | `infrastructure` | Règle 3 : hébergement de plateforme |
| 9 | [26-62295](https://www.boamp.fr/pages/avis/?q=idweb:26-62295) | Prestation externalisée de DPO | `conseil` | Règle 13 : mission de DPO |
| 10 | [26-59860](https://www.boamp.fr/pages/avis/?q=idweb:26-59860) | Traitement de données Lidar topographiques et bathymétriques | `data_ia` | Définition de Data et IA : traitement de données |
| 11 | [26-18407](https://www.boamp.fr/pages/avis/?q=idweb:26-18407) | Assistance informatique aux utilisateurs | `conseil` | Règle 9 : assistance aux utilisateurs seule |
| 12 | [26-59814](https://www.boamp.fr/pages/avis/?q=idweb:26-59814) | Assistance technique pour la protection du système d'information de l'Assurance Maladie | `cybersecurite` | Texte vague : domaine identifiable |

Source : BOAMP, DILA, Licence Ouverte. Annonces parues en février et juin 2026, donc hors de la période de test.
