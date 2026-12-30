# MenuScan TN · Phase 7 : ordre d'exécution (version 0.5)

Autrice : Sarra Abdeljaouad · Suis les numéros dans l'ordre. Chaque étape a besoin de la précédente.

## A. Préparation (une seule fois)

| N° | Où | Action | Résultat attendu |
|---|---|---|---|
| 1 | Terminal, racine du dépôt, venv activé | `pip install -r requirements.txt` | bibliothèques installées |
| 2 | Docker Desktop | `docker compose up -d postgres` | PostgreSQL sur le port 5440 |
| 3 | Terminal, `05_dbt` | `python lancer_dbt.py build` | entrepôt à jour (schéma `marts`) |

## B. Analyse (notebooks, « Exécuter tout »)

| N° | Dossier | Notebook | Produit |
|---|---|---|---|
| 4 | `01_eda` | `01_eda_global` | jeu mensuel, signaux de résiliation, paniers, prix ; figures et tableaux `EDA01_*` |
| 4 bis | `01_eda` | `02_eda_panne_12_09_2025` | facultatif, indépendant des suivants : la panne du 12/09/2025 (heure par heure, tickets, DQ-27, résiliations) ; `EDA02_*` |
| 5 | `03_machine_learning` | `01_preparation_datasets_ml` | `05_data/features/etablissement_mois.parquet` (4 431 lignes) et son dictionnaire |
| 6 | `03_machine_learning` | `02_prediction_resiliation` | modèle K19, mesures 2026, scores au 31/12/2026, fiche, runs MLflow |
| 7 | `02_data_mining` | `01_regles_association` | règles catégories et plats, recommandations Pro (`DM01_*`) |
| 8 | `02_data_mining` | `02_sensibilite_prix` | élasticités par catégorie, placebo (`DM02_*`), environ 15 minutes (bootstrap) |
| 8 bis | `02_data_mining` | `03_comparaison_verite_terrain` | facultatif, après 7 et 8 : résultats contre la vérité du générateur (`menuscan_dataset/solutions`), tableaux `DM03_*` |
| 9 | `03_machine_learning` | `03_evaluation_modeles` | candidats Commande, registre des modèles, dossier J8 (`ML03_*`) |
| 10 | `03_machine_learning` | `04_publication_resultats` | **en dernier** : schéma `ml` créé si besoin, 6 tables publiées, 12 contrôles OK |

## C. Contrôles

| N° | Où | Action | Résultat attendu |
|---|---|---|---|
| 11 | Terminal, `08_analyse_ml` | `python -m pytest -q tests` | tous les tests passent (26) |
| 12 | Power BI Desktop | ouvrir `07_powerbi/MenuScan_Startup.pbip`, **Actualiser** | page Recette : 55 contrôles conformes (49 à la clôture, 6 de comparaison A-1 ajoutés le 30/12/2026) ; TB-4 alimentée |
| 13 | Power BI Desktop | ouvrir `07_powerbi/MenuScan_Etablissement.pbip`, **Actualiser** | TB-8 : tuile élasticité et plats recommandés |

**Chaîne automatique (phase 8)** : une fois ces étapes faites, le DAG Airflow `menuscan_chaine_complete` lance chaque nuit `03_machine_learning/scorer_resiliation.py` (scores K19 et candidats avec le modèle exporté `06_exports/modeles/resiliation_modele.json`), puis `02_oltp/copier_resultats_ml.py`. Rejouer les notebooks n'est utile que pour une nouvelle analyse ou un nouveau modèle.

**Attention** : les fichiers de `05_data/features` et `06_exports/predictions` ne sont pas dans Git. Après un nouveau clonage ou une suppression du dossier, il faut repartir de l'étape 4.
