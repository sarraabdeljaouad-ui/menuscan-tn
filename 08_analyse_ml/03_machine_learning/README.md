# 03_machine_learning

| Notebook | Contenu | Statut |
|---|---|---|
| `01_preparation_datasets_ml.ipynb` | jeu mensuel figé dans `05_data/features`, dictionnaire dans `05_data/metadata` | T7.2, fait |
| `02_prediction_resiliation.ipynb` | K19 (EF-10) : 7 candidats (logistique, forêt), choix sur validation 2025, mesure 2026, scores, 3 facteurs, MLflow | T7.2, fait |
| `03_evaluation_modeles.ipynb` | candidats à la formule Commande, registre des modèles, dossier du jalon J8 | T7.4, fait |
| `04_publication_resultats.ipynb` | publication dans le schéma `ml` (une transaction) et 11 contrôles ; à lancer en dernier | T7.4, fait |
| `scorer_resiliation.py` | script de la chaîne Airflow : scores K19 et candidats avec le modèle exporté en JSON, publication, contrôles | T8.2, fait |
