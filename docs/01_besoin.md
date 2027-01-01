# Besoin

## Pour qui ?

**Camille** (personnage fictif) est responsable commerciale dans une entreprise de services numériques. Chaque matin, elle cherche les marchés publics auxquels son entreprise peut répondre. Elle connaît son métier, mais elle n'est pas développeuse.

## Sa matinée

| | Tous les avis de marché | Avec un mot-clé informatique officiel |
|---|---|---|
| Annonces en 12 mois | 82 216 | 2 921 |
| Un jour de semaine habituel | 264 | 8 |
| Le jour le plus chargé | 502 | 22 |
| Jours pour répondre, en général | 32 | 32 |

Mesuré sur les avis publiés du 1er décembre 2025 au 30 novembre 2026. « Habituel » et « en général » désignent la médiane : la moitié des valeurs est en dessous, l'autre moitié au-dessus. Le mot-clé, appelé descripteur, est rempli dans l'annonce. La liste des descripteurs informatiques est provisoire. Détails dans [01_besoin.json](resultats/01_besoin.json).

> **Précision ajoutée pendant la faisabilité :** une partie de ces avis sont des corrections ou des republications. En comptant chaque marché une seule fois, un jour de semaine habituel apporte 236 nouveaux marchés, dont 7 avec un mot-clé informatique.

**Lire 264 annonces par jour est irréaliste, mais en lire 8 est possible.** Le filtre officiel fait donc déjà une grande partie du travail. Il laisse trois problèmes :

1. **Il peut manquer des marchés.** Une annonce informatique rangée sous « Prestations de services » n'apparaît pas dans la liste.
2. **Il mélange les métiers.** Des ordinateurs, un logiciel de paie et un projet d'IA arrivent ensemble.
3. **Il n'aide pas à choisir.** Rien ne dit quelle annonce ouvrir en premier.

Bon Appel n'est utile que s'il fait mieux que ce filtre gratuit. Ce que le filtre manque est estimé dans la [faisabilité](02_faisabilite.md), puis sera mesuré sur les [annonces de test](05_annotation.md).

## Ce que coûte une erreur

| Erreur | Conséquence | Gravité |
|---|---|---|
| Un marché intéressant est classé hors sujet | Camille ne le voit jamais et ne peut pas y répondre | Forte |
| Un marché intéressant est vu en retard | Moins de jours pour préparer la réponse | Moyenne |
| Une annonce sans intérêt est proposée | Quelques instants de lecture perdus | Faible |

Pour les fournitures et les services, la publication au BOAMP ou dans un journal d'annonces légales est obligatoire [à partir de 90 000 € hors taxes](https://entreprendre.service-public.gouv.fr/vosdroits/F23371?lang=fr). Un marché manqué peut donc représenter une vente importante. Son coût moyen se calcule ainsi :

> montant du marché × part de bénéfice × chance de gagner

Ces trois valeurs dépendent de chaque entreprise. Aucune n'est inventée ici.

Le délai compte aussi. Pour un appel d'offres ouvert, l'acheteur doit laisser [35 jours](https://www.code-commande-publique.com/article-r2161-2/), réduits à [30 jours](https://www.code-commande-publique.com/?p=22314) si la réponse se fait en ligne et à 15 jours en cas d'urgence.

**Conséquence pour le projet : mieux vaut montrer une annonce de trop que cacher un bon marché.**

## Ce que l'outil doit faire

| Question de Camille | Réponse de Bon Appel |
|---|---|
| Quelles annonces du jour me concernent ? | Une liste triée par catégorie |
| Puis-je me fier au classement ? | Un niveau de confiance, et les cas douteux signalés |
| Laquelle ouvrir en premier ? | La date limite, visible tout de suite |
| Où est le texte officiel ? | Un lien vers l'annonce du BOAMP |

Les objectifs chiffrés seront fixés dans le cahier des charges, avant de créer les modèles.

## Ce que l'outil ne fait pas

- **Il ne décide pas** s'il faut répondre, et n'estime pas la chance de gagner.
- **Il ne voit pas tous les marchés publics.** Sous les seuils européens, l'acheteur peut choisir un journal d'annonces légales au lieu du BOAMP.
- **Il ne remplace pas la lecture** de l'annonce et du dossier avant de répondre.

## À vérifier avec un vrai commercial

Camille est une hypothèse : aucun commercial n'a encore été interrogé. Cinq questions à poser :

1. Comment trouvez-vous les marchés publics aujourd'hui, et avec quel outil ?
2. Combien de temps y passez-vous chaque matin ?
3. Quel est le dernier marché que vous avez vu trop tard ou manqué ?
4. Combien d'annonces inutiles acceptez-vous de lire pour ne pas en manquer une ?
5. Les six catégories prévues correspondent-elles à vos équipes ?
