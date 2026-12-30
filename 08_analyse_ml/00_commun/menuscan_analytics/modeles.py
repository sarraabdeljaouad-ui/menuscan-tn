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
    """Scores de plusieurs mois avec le même modèle, pour suivre les bonds de score (nouvelles fonctions, amélioration A2).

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


# ---------------------------------------------------------------------------------------------------------------
# Suivi de la dérive du modèle (nouvelles fonctions, tâche 13, amélioration A5)
# ---------------------------------------------------------------------------------------------------------------
SEUIL_AUC = 0.75        # seuil du sponsor au jalon J8 (registre des modèles)
FENETRE_AUC = 3         # AUC glissante : 3 mois de test mis en commun (4 à 12 résiliations par mois seulement)
SEUILS_PSI = (0.10, 0.25)


def auc_rangs(y, score) -> float:
    """AUC par les rangs (statistique de Mann-Whitney), égale à roc_auc_score de scikit-learn, ex aequo compris.

    Numpy et pandas seulement : l'environnement Python d'Airflow n'a pas scikit-learn (06_orchestration/README.md)."""
    y, rangs = np.asarray(y).astype(int), pd.Series(np.asarray(score, dtype=float)).rank(method="average").to_numpy()
    n1 = int(y.sum()); n0 = len(y) - n1
    return float((rangs[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def auc_bootstrap_rangs(y, score, groupes, n: int = 1000, graine: int = 42):
    """Comme auc_bootstrap (tirage par établissement, même graine), avec auc_rangs : utilisable sans scikit-learn."""
    y, score, groupes = np.asarray(y).astype(int), np.asarray(score, dtype=float), np.asarray(groupes)
    uniques = np.unique(groupes)
    index = {g: np.flatnonzero(groupes == g) for g in uniques}
    rng = np.random.default_rng(graine)
    valeurs = []
    for _ in range(n):
        tirage = np.concatenate([index[g] for g in rng.choice(uniques, size=len(uniques), replace=True)])
        if y[tirage].min() == y[tirage].max():
            continue
        valeurs.append(auc_rangs(y[tirage], score[tirage]))
    return auc_rangs(y, score), float(np.percentile(valeurs, 2.5)), float(np.percentile(valeurs, 97.5))


# Indicateur K24 du référentiel des KPI (AJ-2).
def suivi_derive(params: dict, panel: pd.DataFrame, n_bootstrap: int = 1000) -> pd.DataFrame:
    """AUC du modèle mois par mois sur la période de test, et AUC glissante sur FENETRE_AUC mois avec son intervalle.

    Chaque mois est scoré comme le score de nuit (scorer). La fenêtre ne prend que des mois de test : les premiers mois
    n'ont pas d'AUC glissante. Statut : « Conforme » si l'AUC glissante atteint le seuil, « À surveiller » sous le seuil,
    « Revue à avancer » sous le seuil deux mois de suite, « Non calculable » sans AUC glissante.
    panel : features.panel() ; seules les lignes dont la cible est connue servent.
    """
    from . import temporal_split
    test = panel[(panel["mois"] >= temporal_split.DEBUT_TEST) & (panel["mois"] <= temporal_split.DERNIER_MOIS_PANEL)]
    morceaux = []
    for _, g in test.groupby("mois"):
        s = scorer(params, preparer(g, note_par_defaut=params["note_par_defaut"]))
        morceaux.append(s[["etablissement_id", "mois", "probabilite"]].merge(
            g[["etablissement_id", "resilie_mois_suivant"]], on="etablissement_id"))
    d = pd.concat(morceaux, ignore_index=True)
    mois = sorted(d["mois"].unique())
    lignes = []
    for i, m in enumerate(mois):
        g = d[d["mois"] == m]
        y = g["resilie_mois_suivant"].astype(int)
        ligne = {"mois_observe": pd.Timestamp(m), "etablissements": len(g), "resiliations": int(y.sum()),
                 "auc_mois": auc_rangs(y, g["probabilite"]) if 0 < y.sum() < len(y) else None,
                 "resiliations_fenetre": None, "auc_glissante": None, "bas_95": None, "haut_95": None}
        if i + 1 >= FENETRE_AUC:
            w = d[d["mois"].isin(mois[i + 1 - FENETRE_AUC:i + 1])]
            yw = w["resilie_mois_suivant"].astype(int)
            auc, bas, haut = auc_bootstrap_rangs(yw, w["probabilite"], w["etablissement_id"], n=n_bootstrap)
            ligne.update(resiliations_fenetre=int(yw.sum()), auc_glissante=auc, bas_95=bas, haut_95=haut)
        lignes.append(ligne)
    out = pd.DataFrame(lignes)
    out["statut"] = statuts_auc(out["auc_glissante"].tolist())
    out["seuil"] = SEUIL_AUC
    return out


def statuts_auc(aucs, seuil: float = SEUIL_AUC) -> list[str]:
    """Statut de chaque AUC glissante, dans l'ordre des mois (maquette Succès client 2 : alerte sous le seuil deux mois
    de suite). Une valeur manquante donne « Non calculable » et ne casse pas la série des mois sous le seuil."""
    sortie, sous_seuil = [], 0
    for a in aucs:
        if a is None or pd.isna(a):
            sortie.append("Non calculable")
        elif a >= seuil:
            sous_seuil = 0
            sortie.append("Conforme")
        else:
            sous_seuil += 1
            sortie.append("Revue à avancer" if sous_seuil >= 2 else "À surveiller")
    return sortie


def psi(reference, actuel, classes: int = 10) -> float:
    """Indice de stabilité de population (PSI) d'une variable entre une période de référence et une période observée.

    Variable continue : déciles de la référence. Variable à peu de valeurs (binaire, catégorielle) : une classe par
    valeur. Une classe vide reçoit une part de 0,0001 pour éviter le logarithme de zéro.
    Lecture usuelle : moins de 0,10 stable, de 0,10 à 0,25 dérive modérée, plus de 0,25 dérive forte.
    """
    ref, act = pd.Series(reference).dropna(), pd.Series(actuel).dropna()
    if ref.dtype == object or ref.nunique() <= classes:
        valeurs = sorted(set(ref) | set(act), key=str)
        p_ref = ref.value_counts(normalize=True).reindex(valeurs, fill_value=0).to_numpy()
        p_act = act.value_counts(normalize=True).reindex(valeurs, fill_value=0).to_numpy()
    else:
        bornes = np.unique(np.quantile(ref, np.linspace(0, 1, classes + 1)))
        bornes[0], bornes[-1] = -np.inf, np.inf
        p_ref = np.histogram(ref, bornes)[0] / len(ref)
        p_act = np.histogram(act, bornes)[0] / len(act)
    p_ref, p_act = np.clip(p_ref, 1e-4, None), np.clip(p_act, 1e-4, None)
    return float(np.sum((p_act - p_ref) * np.log(p_act / p_ref)))


def niveau_psi(valeur: float) -> str:
    return "stable" if valeur < SEUILS_PSI[0] else ("modérée" if valeur <= SEUILS_PSI[1] else "forte")


# Indicateur K25 du référentiel des KPI (AJ-2).
def derive_variables(params: dict, panel: pd.DataFrame) -> pd.DataFrame:
    """PSI de chaque variable du modèle, mois par mois de la période de test au mois d'arrêté, contre l'apprentissage.

    Référence : les lignes d'apprentissage (cible en 2024 ou 2025). La cible n'est pas utilisée : le mois d'arrêté,
    dont la cible est inconnue, a aussi son PSI. panel : features.panel(avec_mois_a_scorer=True).
    """
    from . import temporal_split
    prep = preparer(panel, note_par_defaut=params["note_par_defaut"])
    ref = prep[prep["mois"] < temporal_split.DEBUT_TEST]
    lignes = []
    for m, g in prep[prep["mois"] >= temporal_split.DEBUT_TEST].groupby("mois"):
        for v in params["num"] + params["cat"]:
            p = psi(ref[v], g[v])
            lignes.append({"mois_observe": pd.Timestamp(m), "variable": v, "psi": p, "niveau": niveau_psi(p)})
    return pd.DataFrame(lignes)


# ---------------------------------------------------------------------------------------------------------------
# Groupe témoin (nouvelles fonctions, amélioration A4, PO-13 tranché : 20 % des alertes, tirage mensuel)
# ---------------------------------------------------------------------------------------------------------------
PART_TEMOIN = 0.20


def _tirage(etablissement_id: str, mois: pd.Timestamp) -> float:
    """Nombre pseudo-aléatoire entre 0 et 1, reproductible : le même établissement et le même mois donnent toujours
    le même tirage, sur tous les postes (empreinte SHA-256, pas de graine globale)."""
    import hashlib
    h = hashlib.sha256(f"menuscan-a4|{etablissement_id}|{pd.Timestamp(mois):%Y-%m}".encode()).hexdigest()
    return int(h[:15], 16) / 16 ** 15


def tirer_temoin(alertes: pd.DataFrame, part: float = PART_TEMOIN) -> pd.Series:
    """Groupe de chaque alerte (« temoin » ou « contact ») : chaque mois, les part × alertes (arrondi au plus proche)
    dont le tirage est le plus petit vont au groupe témoin, à ne pas appeler ce mois-là.
    alertes : colonnes etablissement_id et mois, une ligne par établissement en alerte."""
    u = pd.Series([_tirage(e, m) for e, m in zip(alertes["etablissement_id"], alertes["mois"])], index=alertes.index)
    rang = u.groupby(alertes["mois"]).rank(method="first")
    n_temoin = alertes.groupby("mois")["etablissement_id"].transform(lambda s: int(np.floor(part * len(s) + 0.5)))
    return pd.Series(np.where(rang <= n_temoin, "temoin", "contact"), index=alertes.index)


def groupes_temoin(params: dict, panel: pd.DataFrame) -> pd.DataFrame:
    """Alertes de chaque mois, de la période de test au mois d'arrêté, avec leur groupe (témoin ou contact).
    panel : features.panel(avec_mois_a_scorer=True). Les alertes sont celles du score de nuit (scorer)."""
    from . import temporal_split
    mois = [m for m in sorted(panel["mois"].unique()) if pd.Timestamp(m) >= temporal_split.DEBUT_TEST]
    h = historique(params, panel, mois)
    a = h[h["alerte"]][["etablissement_id", "mois", "probabilite"]].reset_index(drop=True)
    a["groupe"] = tirer_temoin(a)
    return a


# Indicateur K26 du référentiel des KPI (AJ-2).
def mesure_temoin(groupes: pd.DataFrame, panel: pd.DataFrame, n_bootstrap: int = 1000, graine: int = 42) -> pd.DataFrame:
    """Taux de résiliation le mois suivant, alertes contactées contre groupe témoin, mois par mois et sur l'ensemble.

    Campagne simulée : le jeu de données n'a pas de contacts passés ; on fait comme si toutes les alertes hors témoin
    avaient été appelées. Le générateur n'a injecté aucun effet des appels : l'écart attendu est nul.
    Écart = taux témoin − taux contact (en points), intervalle à 95 % par bootstrap par établissement sur l'ensemble.
    Seuls les mois dont la cible est connue comptent."""
    d = groupes.merge(panel[["etablissement_id", "mois", "resilie_mois_suivant"]], on=["etablissement_id", "mois"])
    d = d.dropna(subset=["resilie_mois_suivant"])
    d["y"] = d["resilie_mois_suivant"].astype(int)

    def ligne(g, periode, mois=None):
        c, t = g[g.groupe == "contact"], g[g.groupe == "temoin"]
        tc = c.y.mean() if len(c) else None
        tt = t.y.mean() if len(t) else None
        return {"periode": periode, "mois_observe": mois, "alertes_contact": len(c), "resiliations_contact": int(c.y.sum()),
                "alertes_temoin": len(t), "resiliations_temoin": int(t.y.sum()), "taux_contact": tc, "taux_temoin": tt,
                "ecart_points": None if tc is None or tt is None else 100 * (tt - tc), "bas_95": None, "haut_95": None}

    lignes = [ligne(g, f"{pd.Timestamp(m):%m/%Y}", pd.Timestamp(m)) for m, g in d.groupby("mois")]
    total = ligne(d, f"Ensemble ({pd.Timestamp(d.mois.min()):%m/%Y} à {pd.Timestamp(d.mois.max()):%m/%Y})")
    etabs = d["etablissement_id"].unique()
    index = {e: np.flatnonzero(d["etablissement_id"].to_numpy() == e) for e in etabs}
    y, temoin = d["y"].to_numpy(), (d["groupe"] == "temoin").to_numpy()
    rng, ecarts = np.random.default_rng(graine), []
    for _ in range(n_bootstrap):
        i = np.concatenate([index[e] for e in rng.choice(etabs, size=len(etabs), replace=True)])
        if temoin[i].any() and (~temoin[i]).any():
            ecarts.append(100 * (y[i][temoin[i]].mean() - y[i][~temoin[i]].mean()))
    total["bas_95"], total["haut_95"] = float(np.percentile(ecarts, 2.5)), float(np.percentile(ecarts, 97.5))
    out = pd.DataFrame(lignes + [total])
    out["campagne"] = "simulée"
    return out


# ---------------------------------------------------------------------------------------------------------------
# Test A/B de « Souvent pris avec » côté client (nouvelles fonctions, amélioration B5)
# ---------------------------------------------------------------------------------------------------------------
def groupe_ab(table_id: str) -> str:
    """Groupe d'une table pour le test A/B : « B » voit « Souvent pris avec » sur la fiche plat, « A » ne le voit pas.
    Tirage reproductible par empreinte SHA-256 du code de la table, identique à commun/db.py (groupe_ab) dans
    l'application : une table reste dans son groupe toute la durée du test."""
    import hashlib
    h = hashlib.sha256(f"menuscan-b5|{table_id}".encode()).hexdigest()
    return "B" if int(h[:15], 16) / 16 ** 15 < 0.5 else "A"


# Indicateur K27 du référentiel des KPI (AJ-2).
def mesure_ab(lignes: pd.DataFrame, recommandations: pd.DataFrame, n_bootstrap: int = 1000, graine: int = 42) -> pd.DataFrame:
    """Taux de prise de la suggestion par groupe : parmi les commandes qui contiennent un plat ayant des suggestions,
    part de celles qui contiennent aussi au moins un plat suggéré pour lui.

    lignes : commandes servies (commande_id, etablissement_id, table_id, nom_article), une ligne par article commandé.
    recommandations : etablissement_id, plat, plat_recommande.
    Campagne simulée sur l'historique : aucune table n'a vu de suggestion, l'écart attendu est nul.
    Écart = taux B − taux A (en points) ; intervalle à 95 % par bootstrap par table (les commandes d'une table restent ensemble)."""
    rec = recommandations[["etablissement_id", "plat", "plat_recommande"]].drop_duplicates()
    cmd = lignes[["commande_id", "etablissement_id", "table_id", "nom_article"]].drop_duplicates()
    declencheurs = cmd.merge(rec[["etablissement_id", "plat"]].drop_duplicates(), left_on=["etablissement_id", "nom_article"],
                             right_on=["etablissement_id", "plat"])
    paires = declencheurs.merge(rec, on=["etablissement_id", "plat"]).merge(
        cmd[["commande_id", "nom_article"]].rename(columns={"nom_article": "plat_recommande"}), on=["commande_id", "plat_recommande"])
    c = declencheurs[["commande_id", "table_id"]].drop_duplicates("commande_id")
    c["prise"] = c["commande_id"].isin(paires["commande_id"]).astype(int)
    c["groupe"] = c["table_id"].map(groupe_ab)
    lignes_out = []
    for g in ("A", "B"):
        s = c[c.groupe == g]
        lignes_out.append({"groupe": g, "tables": s.table_id.nunique(), "commandes": len(s), "prises": int(s.prise.sum()),
                           "taux": s.prise.mean() if len(s) else None})
    out = pd.DataFrame(lignes_out)
    tables = c["table_id"].unique()
    index = {t: np.flatnonzero(c["table_id"].to_numpy() == t) for t in tables}
    y, b = c["prise"].to_numpy(), (c["groupe"] == "B").to_numpy()
    rng, ecarts = np.random.default_rng(graine), []
    for _ in range(n_bootstrap):
        i = np.concatenate([index[t] for t in rng.choice(tables, size=len(tables), replace=True)])
        if b[i].any() and (~b[i]).any():
            ecarts.append(100 * (y[i][b[i]].mean() - y[i][~b[i]].mean()))
    ta, tb = out.taux.iloc[0], out.taux.iloc[1]
    out["ecart_points"] = 100 * (tb - ta)
    out["bas_95"], out["haut_95"] = float(np.percentile(ecarts, 2.5)), float(np.percentile(ecarts, 97.5))
    out["campagne"] = "simulée"
    return out
