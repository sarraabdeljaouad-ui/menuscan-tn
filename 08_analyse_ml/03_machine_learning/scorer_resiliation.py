"""Scoring mensuel du risque de résiliation (K19) pour la chaîne Airflow (phase 8, T8.2).

Ne réentraîne rien : applique le modèle validé au jalon J8 (06_exports/modeles/resiliation_v1.json, exporté par
02_prediction_resiliation) au dernier mois de données, recalcule les candidats à la formule Commande avec la même
règle que 03_evaluation_modeles, puis publie ces deux tables dans le schéma ml (une transaction, contrôles).
Depuis les évolutions 2.2 (amélioration A2) : publie aussi les scores des 3 derniers mois (table score_historique),
avec le même modèle, pour repérer les établissements dont le risque bondit d'un mois à l'autre.
Depuis la tâche 13 (amélioration A5) : publie le suivi de la dérive du modèle, c'est-à-dire l'AUC mois par mois et
l'AUC glissante sur 3 mois de la période de test (table suivi_derive), et le PSI de chaque variable du modèle contre
l'apprentissage, jusqu'au mois d'arrêté (table derive_variables). Page Pilotage ML de l'application.
Les règles d'association et les élasticités ne changent qu'avec une nouvelle analyse : elles ne sont pas touchées.

Usage, depuis la racine du dépôt :
    python 08_analyse_ml/03_machine_learning/scorer_resiliation.py
Dépendances : pandas, numpy, sqlalchemy, psycopg2 (présentes dans l'environnement Python d'Airflow).
Autrice : Sarra Abdeljaouad.
"""
import sys
from pathlib import Path

import pandas as pd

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
    mois_hist = [temporal_split.MOIS_A_SCORER - pd.DateOffset(months=k) for k in (2, 1, 0)]
    hist = modeles.historique(params, panel, mois_hist)
    # Le mois d'arrêté de l'historique doit être identique aux scores publiés (même modèle, même préparation)
    dernier = hist[hist["mois"] == temporal_split.MOIS_A_SCORER].set_index("etablissement_id")["probabilite"]
    if not dernier.round(10).equals(scores.set_index("etablissement_id")["probabilite"].reindex(dernier.index).round(10)):
        sys.exit("Historique incohérent avec les scores du mois d'arrêté.")

    suivi = modeles.suivi_derive(params, panel[panel["mois"] <= temporal_split.DERNIER_MOIS_PANEL])
    derive = modeles.derive_variables(params, panel)

    tables = {
        "score_resiliation": scores.assign(mois_observe=scores["mois"].dt.date, version_modele=params["version"])
        [["etablissement_id", "mois_observe", "probabilite", "rang", "alerte", "facteur_1", "facteur_2", "facteur_3",
          "version_modele"]].round({"probabilite": 5}),
        "candidat_commande": candidats[["etablissement_id", "sessions_table_jour_3m", "seuil_usage",
                                        "probabilite_resiliation"]].round(5),
        "score_historique": hist.assign(mois_observe=hist["mois"].dt.date)
        [["etablissement_id", "mois_observe", "probabilite", "rang", "alerte"]].round({"probabilite": 5}),
        "suivi_derive": suivi.assign(mois_observe=suivi["mois_observe"].dt.date, version_modele=params["version"])
        .round({"auc_mois": 3, "auc_glissante": 3, "bas_95": 3, "haut_95": 3}),
        "derive_variables": derive.assign(mois_observe=derive["mois_observe"].dt.date).round({"psi": 4}),
    }
    publication.publier(tables)
    controles = publication.controler()
    print(f"{len(scores)} établissements scorés ({temporal_split.MOIS_A_SCORER:%m/%Y}), {int(scores.alerte.sum())} en alerte ; "
          f"{len(candidats)} candidats Commande (seuil {seuil:.3f}, {exclus} exclu(s) pour alerte) ; "
          f"historique : {len(hist)} scores sur {hist['mois'].nunique()} mois")
    dernier_suivi = suivi.dropna(subset=["auc_glissante"]).iloc[-1]
    fortes = derive[(derive["mois_observe"] == derive["mois_observe"].max()) & (derive["niveau"] == "forte")]["variable"]
    print(f"dérive : AUC glissante {dernier_suivi.auc_glissante:.3f} sur 3 mois à fin {dernier_suivi.mois_observe:%m/%Y} "
          f"({dernier_suivi.statut}) ; variables en dérive forte : {', '.join(fortes) or 'aucune'}")
    print(controles.to_string(index=False))
    if (controles["statut"] != "OK").any():
        sys.exit("Contrôle en écart après publication.")


if __name__ == "__main__":
    main()
