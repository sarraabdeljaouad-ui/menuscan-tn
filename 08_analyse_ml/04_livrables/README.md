# 04_livrables

Les documents de la phase 7, à lire sans ouvrir les notebooks. Ils reprennent les résultats validés (note de validation de la phase 7) sans en changer aucun.

| Dossier | Document | Référence | Contenu |
|---|---|---|---|
| `eda/` | Rapport EDA et synthèse des insights (PDF) | MS-DATA-ML-EDA-001 | Résiliations par année et par groupe, signaux avant un départ, paniers, changements de prix ; tableau des constats et de leurs conséquences pour les modèles |
| `eda/` | Rapport de qualité des données analytiques (Excel) | MS-DATA-ML-QUA-001 | Volumes lus, valeurs manquantes et leur traitement, cohérence du jeu mensuel avec les marts, explication des 46 commandes servies sans ligne |
| `data_mining/` | Rapport de data mining (PDF) | MS-DATA-ML-DM-001 | Plats souvent commandés ensemble (lift ajusté, 3 paires de catégories, 10 paires de plats) ; sensibilité des ventes au prix (élasticité globale -0,70, 6 catégories exploitables) |
| `machine_learning/` | Rapport de modélisation (PDF) | MS-DATA-ML-MOD-001 | Cible, découpage temporel, 7 candidats, modèle retenu, AUC 2026 de 0,794, calibrage, décision J8, mise en service |
| `machine_learning/` | Comparaison des modèles (Excel) | MS-DATA-ML-CMP-001 | Candidats comparés en validation, modèle retenu mesuré sur 2026, reproductibilité des exécutions |
| `machine_learning/` | P01_MLflow_comparaison_runs.png | | Capture de l'interface MLflow |
| `exploitation/` | Fiche modèle : risque de résiliation (Word) | MS-DATA-ML-FIC-001 | Usage prévu et non prévu, données, performance, limites, surveillance |
| `exploitation/` | Fiche modèle : sensibilité au prix (Word) | MS-DATA-ML-FIC-002 | Usage, données, contrôles (placebo, données à élasticité connue), limites, revue |
| `exploitation/` | Fiche modèle : plats recommandés (Word) | MS-DATA-ML-FIC-003 | Usage, seuils de sélection, résultats, limites (A-22), revue |
| `exploitation/` | Note sur les données personnelles et l'équité (Word) | MS-DATA-ML-EQU-001 | Où sont les données personnelles et comment elles sont protégées ; performance du modèle par région, type, formule et canal |
| `exploitation/` | Guide d'exploitation de la phase Analyse (Word) | MS-DATA-ML-EXP-001 | Mises à jour, contrôles, relance de l'analyse et revue du modèle |

Les figures et tables citées sont dans `06_exports/`. Le dictionnaire des variables est dans `05_data/metadata/`.

La note de validation de la phase 7 et ses contrôles sont dans `09_recette/08-Analyse et ML`, à la racine du dépôt.
