"""modeles.py : variables du modèle de résiliation, facteurs par établissement, mesures, registre.

Utilisé par 03_machine_learning/02_prediction_resiliation (K19, EF-10).
"""
from __future__ import annotations

import json
from datetime import date

import numpy as np
import pandas as pd

from . import config

# Variables numériques et qualitatives du modèle de résiliation
NUM = [
    "sessions_table_jour_1m", "sessions_table_jour_3m", "log_tendance_usage",
    "taux_commande_3m", "sans_commande_table",
    "tickets_3m", "tickets_2_ou_plus", "satisfaction_6m", "sans_note",
    "part_factures_retard_6m", "a_facture_retard_6m",
    "anciennete_mois", "mrr_ht", "nb_tables", "echeance_annuelle", "facturation_mensuelle",
]
CAT = ["formule", "type_etablissement", "region", "type_canal"]

# Regroupement des variables en facteurs lisibles (les 3 principaux sont publiés par établissement)
# Libellés neutres : un facteur cité est un facteur qui augmente le risque de cet établissement ; son sens
# (usage bas, tendance, etc.) se lit dans les variables, pas dans le libellé.
FACTEURS = {
    "Usage du menu": ["sessions_table_jour_1m", "sessions_table_jour_3m", "log_tendance_usage"],
    "Commande à table": ["taux_commande_3m", "sans_commande_table"],
    "Tickets de support": ["tickets_3m", "tickets_2_ou_plus"],
    "Satisfaction support": ["satisfaction_6m", "sans_note"],
    "Retards de paiement": ["part_factures_retard_6m", "a_facture_retard_6m"],
    "Ancienneté": ["anciennete_mois"],
    "Échéance de l'engagement annuel": ["echeance_annuelle"],
    "Facturation mensuelle": ["facturation_mensuelle"],
    "Montant de l'abonnement": ["mrr_ht"],
    "Taille (tables)": ["nb_tables"],
    "Formule": ["formule"],
    "Type d'établissement": ["type_etablissement"],
    "Région": ["region"],
    "Canal d'acquisition": ["type_canal"],
}


def preparer(df: pd.DataFrame, note_par_defaut: float) -> pd.DataFrame:
    """Ajoute les variables dérivées. note_par_defaut : note moyenne de l'apprentissage, pour les mois sans note."""
    d = df.copy()
    d["log_tendance_usage"] = np.log(d["tendance_usage"])
    d["sans_commande_table"] = d["taux_commande_3m"].isna().astype(int)
    d["taux_commande_3m"] = d["taux_commande_3m"].fillna(0.0)
    d["tickets_2_ou_plus"] = (d["tickets_3m"] >= 2).astype(int)
    d["sans_note"] = d["satisfaction_6m"].isna().astype(int)
    d["satisfaction_6m"] = d["satisfaction_6m"].fillna(note_par_defaut)
    d["a_facture_retard_6m"] = (d["factures_retard_6m"] > 0).astype(int)
    annuel = d["periodicite_facturation"].eq("annuelle")
    d["echeance_annuelle"] = (annuel & (d["anciennete_mois"] % 12 == 11)).astype(int)
    d["facturation_mensuelle"] = (~annuel).astype(int)
    return d


def _matrice(pre, X):
    Z = pre.transform(X)
    return Z.toarray() if hasattr(Z, "toarray") else np.asarray(Z)


def contributions_logistique(pipeline, X: pd.DataFrame, X_reference: pd.DataFrame) -> pd.DataFrame:
    """Contribution de chaque facteur au logit, par ligne, par rapport à l'établissement moyen de X_reference.

    Régression logistique : logit = constante + somme(coefficient x variable transformée). En centrant chaque
    variable transformée sur sa moyenne d'apprentissage, la contribution d'un facteur dit de combien il éloigne
    l'établissement du risque moyen. Une contribution positive augmente le risque.
    """
    pre, lr = pipeline[0], pipeline[-1]
    centre = _matrice(pre, X_reference).mean(axis=0)
    contrib = (_matrice(pre, X) - centre) * lr.coef_[0]
    noms = pre.get_feature_names_out()
    par_colonne = pd.DataFrame(contrib, columns=noms, index=X.index)
    sortie = {}
    for facteur, variables in FACTEURS.items():
        cols = [n for n in noms if any(n == f"n__{v}" or n.startswith(f"c__{v}_") for v in variables)]
        sortie[facteur] = par_colonne[cols].sum(axis=1)
    return pd.DataFrame(sortie)


def trois_facteurs(contrib: pd.DataFrame) -> pd.DataFrame:
    """Les 3 facteurs qui augmentent le plus le risque (contribution positive), par ligne."""
    lignes = []
    for idx, ligne in contrib.iterrows():
        top = ligne[ligne > 0].sort_values(ascending=False).head(3)
        noms = list(top.index) + [None] * (3 - len(top))
        lignes.append({"facteur_1": noms[0], "facteur_2": noms[1], "facteur_3": noms[2]})
    return pd.DataFrame(lignes, index=contrib.index)


def auc_bootstrap(y, score, groupes, n: int = 1000, graine: int = 42):
    """AUC et intervalle à 95 % par bootstrap par établissement (les mois d'un même établissement restent ensemble)."""
    from sklearn.metrics import roc_auc_score
    y, score, groupes = np.asarray(y), np.asarray(score), np.asarray(groupes)
    uniques = np.unique(groupes)
    index = {g: np.flatnonzero(groupes == g) for g in uniques}
    rng = np.random.default_rng(graine)
    valeurs = []
    for _ in range(n):
        tirage = np.concatenate([index[g] for g in rng.choice(uniques, size=len(uniques), replace=True)])
        if y[tirage].min() == y[tirage].max():
            continue
        valeurs.append(roc_auc_score(y[tirage], score[tirage]))
    return roc_auc_score(y, score), float(np.percentile(valeurs, 2.5)), float(np.percentile(valeurs, 97.5))


def enregistrer_fiche(nom: str, fiche: dict) -> None:
    """Écrit la fiche d'identité du modèle (JSON) dans 06_exports/modeles/fiches."""
    dossier = config.DOSSIER_MODELES / "fiches"
    dossier.mkdir(parents=True, exist_ok=True)
    fiche = {"modele": nom, "date": date.today().isoformat(), "autrice": "Sarra Abdeljaouad", **fiche}
    (dossier / f"{nom}.json").write_text(json.dumps(fiche, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


# ---------------------------------------------------------------------------------------------------------------
# Modèle exporté en JSON : la chaîne Airflow score sans scikit-learn ni fichier pickle
# ---------------------------------------------------------------------------------------------------------------
def exporter_json(pipeline, X_reference: pd.DataFrame, rapport_ponderation: float, note_par_defaut: float,
                  version: str, chemin) -> dict:
    """Écrit les paramètres d'une régression logistique (StandardScaler + OneHotEncoder + LogisticRegression) en JSON.

    Tout ce qu'il faut pour scorer avec numpy seul : moyennes et écarts-types, modalités, coefficients, constante,
    correction de la pondération, note par défaut, et le centre (établissement moyen) pour les facteurs.
    """
    pre, lr = pipeline[0], pipeline[-1]
    sc, oh = pre.named_transformers_["n"], pre.named_transformers_["c"]
    Z = pre.transform(X_reference)
    Z = Z.toarray() if hasattr(Z, "toarray") else np.asarray(Z)
    params = {
        "version": version, "num": NUM, "cat": CAT,
        "moyennes": sc.mean_.tolist(), "ecarts": sc.scale_.tolist(),
        "modalites": [list(map(str, c)) for c in oh.categories_],
        "coefficients": lr.coef_[0].tolist(), "constante": float(lr.intercept_[0]),
        "rapport_ponderation": float(rapport_ponderation), "note_par_defaut": float(note_par_defaut),
        "centre": Z.mean(axis=0).tolist(), "noms": pre.get_feature_names_out().tolist(),
    }
    from pathlib import Path
    Path(chemin).write_text(json.dumps(params, ensure_ascii=False, indent=1), encoding="utf-8")
    return params


def lire_json(chemin) -> dict:
    from pathlib import Path
    return json.loads(Path(chemin).read_text(encoding="utf-8"))


def _matrice_json(params: dict, X: pd.DataFrame) -> np.ndarray:
    num = (X[params["num"]].to_numpy(float) - np.array(params["moyennes"])) / np.array(params["ecarts"])
    blocs = [num]
    for col, modalites in zip(params["cat"], params["modalites"]):
        v = X[col].astype(str).to_numpy()
        blocs.append(np.column_stack([(v == m).astype(float) for m in modalites]))  # modalité inconnue : que des 0
    return np.hstack(blocs)


def probabilites_json(params: dict, X: pd.DataFrame) -> np.ndarray:
    """Probabilité de résiliation, corrigée de la pondération des classes (identique au notebook 02)."""
    logit = _matrice_json(params, X) @ np.array(params["coefficients"]) + params["constante"]
    cote = np.exp(logit) * params["rapport_ponderation"]
    return cote / (1 + cote)


def contributions_json(params: dict, X: pd.DataFrame) -> pd.DataFrame:
    """Contributions des facteurs (même calcul que contributions_logistique, sans scikit-learn)."""
    contrib = (_matrice_json(params, X) - np.array(params["centre"])) * np.array(params["coefficients"])
    par_colonne = pd.DataFrame(contrib, columns=params["noms"], index=X.index)
    sortie = {}
    for facteur, variables in FACTEURS.items():
        cols = [n for n in params["noms"] if any(n == f"n__{v}" or n.startswith(f"c__{v}_") for v in variables)]
        sortie[facteur] = par_colonne[cols].sum(axis=1)
    return pd.DataFrame(sortie)


def scorer(params: dict, a_scorer: pd.DataFrame, part_alerte: float = 0.10) -> pd.DataFrame:
    """Scores d'un mois : probabilité, rang, alerte (les part_alerte les plus à risque) et 3 facteurs.

    a_scorer : lignes du jeu mensuel (features.panel) déjà passées par preparer().
    """
    X = a_scorer[params["num"] + params["cat"]]
    s = a_scorer[["etablissement_id", "mois", "formule", "anciennete_mois"]].copy()
    s["probabilite"] = probabilites_json(params, X)
    s["rang"] = s["probabilite"].rank(ascending=False, method="first").astype(int)
    s["alerte"] = s["rang"] <= int(np.ceil(part_alerte * len(s)))
    s = s.join(trois_facteurs(contributions_json(params, X)))
    return s.sort_values("rang")


def historique(params: dict, panel: pd.DataFrame, mois_liste, part_alerte: float = 0.10) -> pd.DataFrame:
    """Scores de plusieurs mois avec le même modèle, pour suivre les bonds de score (évolutions 2.2, amélioration A2).

    Chaque mois est scoré comme le fait scorer() pour le mois d'arrêté : même préparation, même rang, même seuil d'alerte
    (les part_alerte les plus à risque du mois). panel : features.panel(avec_mois_a_scorer=True).
    """
    sortie = []
    for m in mois_liste:
        lignes = panel[panel["mois"] == m]
        if lignes.empty:
            continue
        s = scorer(params, preparer(lignes, note_par_defaut=params["note_par_defaut"]), part_alerte)
        sortie.append(s[["etablissement_id", "mois", "probabilite", "rang", "alerte"]])
    return pd.concat(sortie, ignore_index=True) if sortie else pd.DataFrame(
        columns=["etablissement_id", "mois", "probabilite", "rang", "alerte"])


def candidats_commande(mois_a_scorer: pd.DataFrame, scores: pd.DataFrame) -> tuple[pd.DataFrame, float, int]:
    """Candidats Essentiel -> Commande (EF-13) : formule Essentiel, usage sur 3 mois au moins égal à la médiane des
    établissements en formule Commande, hors alerte K19. Renvoie (candidats, seuil, nombre exclus pour alerte)."""
    seuil = float(mois_a_scorer.loc[mois_a_scorer.formule == "Commande", "sessions_table_jour_3m"].median())
    c = (mois_a_scorer[(mois_a_scorer.formule == "Essentiel") & (mois_a_scorer.sessions_table_jour_3m >= seuil)]
         [["etablissement_id", "sessions_table_jour_3m"]]
         .merge(scores[["etablissement_id", "probabilite", "alerte"]], on="etablissement_id", how="left"))
    exclus = int(c["alerte"].sum())
    c = c[~c["alerte"]].drop(columns="alerte").rename(columns={"probabilite": "probabilite_resiliation"})
    c["seuil_usage"] = seuil
    return c.sort_values("sessions_table_jour_3m", ascending=False).reset_index(drop=True), seuil, exclus
