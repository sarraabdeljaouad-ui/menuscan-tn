{% docs __overview__ %}
# MenuScan TN · documentation de l'entrepôt

Projet de portfolio de **Sarra Abdeljaouad**. MenuScan TN est une startup tunisienne fictive qui vend un menu numérique à QR code aux cafés et restaurants. Toutes les données sont simulées.

## Les couches

- **Sources `raw`** : les 124 fichiers bruts chargés tels quels par l'ingestion Python (`04_ingestion`).
- **`staging`** : une vue par source (typage, renommage), et le sous-dossier `preparation` en tables.
- **`intermediate`** : correspondance des établissements, horodatages corrigés, reconstitution des sessions, commandes, revenu récurrent mensuel.
- **`marts`** : le modèle en étoile lu par Power BI (dimensions `dim_*`, faits `fait_*`), dont la table des comptes de gérants pour la sécurité par ligne.
- **`qualite`** : corrections appliquées, lignes en quarantaine et bilan de qualité.
- **`application`** (nouvelles fonctions) : indicateurs calculés pour l'application et copiés dans sa base, qui ne recalcule rien (D-57) : Vue 360 établissement, ingénierie de menu et son historique, tableau de bord du gérant (périodes, affluence, appels, alertes, comparaison des Ramadans), suggestion de carte, prévision d'affluence et son évaluation. Les tables `stg_app_*` du staging lisent les tables de l'application copiées dans `raw` (D-63).
- **`referentiels`** (seeds) et **snapshot** `snp_etablissements` : correspondance des libellés, taux de coût par catégorie, historique des établissements.

## Naviguer

- Onglet **Project** : l'arborescence du projet dbt.
- Onglet **Database** : les tables et vues par schéma.
- Bouton en bas à droite : le graphe de dépendances (lineage) d'un modèle.

## Qualité

La construction complète exécute les modèles, le snapshot et les tests : 410 étapes, toutes au vert (nouvelles fonctions, décembre 2026). Les contrôles DQ-01 à DQ-27 donnent 0 violation.

Les indicateurs (K01 à K28) sont définis dans le référentiel du projet ; leur emplacement dans dbt, l'application et Power BI est dans `docs/2-Guides techniques/Dictionnaire des KPI.md`.

Code source : [github.com/sarraabdeljaouad-ui/menuscan-tn](https://github.com/sarraabdeljaouad-ui/menuscan-tn)
{% enddocs %}
