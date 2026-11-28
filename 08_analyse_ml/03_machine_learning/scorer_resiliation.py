"""Scoring mensuel du risque de résiliation (K19) pour la chaîne Airflow (phase 8, T8.2).

Ne réentraîne rien : applique le modèle validé au jalon J8 (06_exports/modeles/resiliation_v1.json, exporté par
02_prediction_resiliation) au dernier mois de données, recalcule les candidats à la formule Commande avec la même
règle que 03_evaluation_modeles, puis publie ces deux tables dans le schéma ml (une transaction, contrôles).
Les règles d'association et les élasticités ne changent qu'avec une nouvelle analyse : elles ne sont pas touchées.

Usage, depuis la racine du dépôt :
    python 08_analyse_ml/03_machine_learning/scorer_resiliation.py
Dépendances : pandas, numpy, sqlalchemy, psycopg2 (présentes dans l'environnement Python d'Airflow).
Autrice : Sarra Abdeljaouad.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "00_commun"))

from menuscan_analytics import config, features, modeles, publication, temporal_split  # noqa: E402

MODELE = config.DOSSIER_MODELES / "resiliation_v1.json"


def main():
    if not MODELE.exists():
        sys.exit(f"{MODELE.name} introuvable : exécuter d'abord 03_machine_learning/02_prediction_resiliation.")
    params = modeles.lire_json(MODELE)
    panel = features.panel(avec_mois_a_scorer=True)
    mois = panel[panel["mois"] == temporal_split.MOIS_A_SCORER]
    if mois.empty:
        sys.exit(f"Aucun établissement actif en {temporal_split.MOIS_A_SCORER:%m/%Y}.")
    a_scorer = modeles.preparer(mois, note_par_defaut=params["note_par_defaut"])
    scores = modeles.scorer(params, a_scorer)
    candidats, seuil, exclus = modeles.candidats_commande(a_scorer, scores)

    tables = {
        "score_resiliation": scores.assign(mois_observe=scores["mois"].dt.date, version_modele=params["version"])
        [["etablissement_id", "mois_observe", "probabilite", "rang", "alerte", "facteur_1", "facteur_2", "facteur_3",
          "version_modele"]].round({"probabilite": 5}),
        "candidat_commande": candidats[["etablissement_id", "sessions_table_jour_3m", "seuil_usage",
                                        "probabilite_resiliation"]].round(5),
    }
    publication.publier(tables)
    controles = publication.controler()
    print(f"{len(scores)} établissements scorés ({temporal_split.MOIS_A_SCORER:%m/%Y}), {int(scores.alerte.sum())} en alerte ; "
          f"{len(candidats)} candidats Commande (seuil {seuil:.3f}, {exclus} exclu(s) pour alerte)")
    print(controles.to_string(index=False))
    if (controles["statut"] != "OK").any():
        sys.exit("Contrôle en écart après publication.")


if __name__ == "__main__":
    main()
