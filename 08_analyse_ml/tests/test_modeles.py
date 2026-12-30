import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from menuscan_analytics import modeles


def _jeu(n=300, graine=0):
    rng = np.random.default_rng(graine)
    df = pd.DataFrame({c: rng.normal(size=n) for c in modeles.NUM})
    for c in modeles.CAT:
        df[c] = rng.choice(["a", "b", "c"], size=n)
    y = (df["tickets_3m"] + rng.normal(size=n) > 1).astype(int)
    return df, y


def _pipeline(df, y):
    pre = ColumnTransformer([("n", StandardScaler(), modeles.NUM),
                             ("c", OneHotEncoder(sparse_output=False), modeles.CAT)])
    return Pipeline([("pre", pre), ("modele", LogisticRegression(max_iter=2000))]).fit(df, y)


def test_contributions_somment_a_l_ecart_de_logit():
    """Somme des facteurs = logit de la ligne - logit de l'établissement moyen de la référence."""
    df, y = _jeu()
    m = _pipeline(df, y)
    contrib = modeles.contributions_logistique(m, df.head(20), df)
    Z = m[0].transform(df)
    logit = m.decision_function(df.head(20))
    logit_moyen = float(Z.mean(axis=0) @ m[-1].coef_[0] + m[-1].intercept_[0])
    assert np.allclose(contrib.sum(axis=1).values, logit - logit_moyen)


def test_chaque_variable_dans_un_seul_facteur():
    toutes = [v for vs in modeles.FACTEURS.values() for v in vs]
    assert sorted(toutes) == sorted(modeles.NUM + modeles.CAT)


def test_trois_facteurs_positifs_seulement():
    contrib = pd.DataFrame({"A": [0.5, -1.0], "B": [0.2, -0.1], "C": [-0.3, 0.4], "D": [0.9, -0.2]})
    r = modeles.trois_facteurs(contrib)
    assert list(r.iloc[0]) == ["D", "A", "B"]
    assert r.iloc[1, 0] == "C" and r.iloc[1, 1:].isna().all()


def test_preparer_echeance_annuelle():
    df = pd.DataFrame({"tendance_usage": [1.0] * 3, "taux_commande_3m": [np.nan, 0.5, 0.2],
                       "tickets_3m": [0, 2, 1], "satisfaction_6m": [np.nan, 4.0, 3.0],
                       "factures_retard_6m": [0, 1, 0], "periodicite_facturation": ["annuelle", "annuelle", "mensuelle"],
                       "anciennete_mois": [11, 10, 11]})
    d = modeles.preparer(df, note_par_defaut=3.9)
    assert list(d["echeance_annuelle"]) == [1, 0, 0]
    assert list(d["sans_commande_table"]) == [1, 0, 0] and d["taux_commande_3m"].iloc[0] == 0
    assert d["satisfaction_6m"].iloc[0] == 3.9 and list(d["tickets_2_ou_plus"]) == [0, 1, 0]


def test_export_json_identique_a_scikit_learn(tmp_path):
    """Le modèle relu depuis le JSON donne les mêmes probabilités et les mêmes contributions que scikit-learn."""
    df, y = _jeu()
    m = _pipeline(df, y)
    params = modeles.exporter_json(m, df, 0.5, 3.9, "test", tmp_path / "m.json")
    relu = modeles.lire_json(tmp_path / "m.json")
    p = m.predict_proba(df)[:, 1]
    attendu = p / (1 - p) * 0.5 / (1 + p / (1 - p) * 0.5)
    assert np.allclose(modeles.probabilites_json(relu, df), attendu)
    assert np.allclose(modeles.contributions_json(relu, df).values,
                       modeles.contributions_logistique(m, df, df).values)
    assert params["version"] == "test"


def test_historique_score_chaque_mois_separement(monkeypatch):
    """Nouvelles fonctions (A2) : chaque mois a ses propres rangs et ses 10 % d'alertes ; un mois absent est ignoré."""
    def faux_scorer(params, a_scorer, part_alerte=0.10):
        s = a_scorer[["etablissement_id", "mois"]].copy()
        s["probabilite"] = a_scorer["p"].values
        s["rang"] = s["probabilite"].rank(ascending=False, method="first").astype(int)
        s["alerte"] = s["rang"] <= int(np.ceil(part_alerte * len(s)))
        return s
    monkeypatch.setattr(modeles, "scorer", faux_scorer)
    monkeypatch.setattr(modeles, "preparer", lambda df, note_par_defaut: df)
    mois = pd.to_datetime(["2026-10-01", "2026-11-01"])
    panel = pd.DataFrame({"etablissement_id": [f"E{i}" for i in range(20)] * 2,
                          "mois": [mois[0]] * 20 + [mois[1]] * 20,
                          "p": list(np.linspace(0.01, 0.20, 20)) + list(np.linspace(0.20, 0.01, 20))})
    h = modeles.historique({"note_par_defaut": 3.5}, panel, list(mois) + [pd.Timestamp("2026-12-01")])
    assert len(h) == 40
    assert h.groupby("mois")["alerte"].sum().tolist() == [2, 2]
    oct_, nov = (h[h.mois == m].set_index("etablissement_id") for m in mois)
    assert oct_.loc["E19", "rang"] == 1 and nov.loc["E0", "rang"] == 1


# --- Suivi de la dérive (nouvelles fonctions, tâche 13) ---
def test_auc_rangs_egale_scikit_learn_avec_ex_aequo():
    from sklearn.metrics import roc_auc_score
    rng = np.random.default_rng(3)
    y = rng.integers(0, 2, 400)
    score = np.round(rng.normal(size=400) + y, 1)          # arrondi : beaucoup d'ex aequo
    assert np.isclose(modeles.auc_rangs(y, score), roc_auc_score(y, score))


def test_auc_bootstrap_rangs_identique_a_auc_bootstrap():
    rng = np.random.default_rng(4)
    groupes = np.repeat(np.arange(60), 3)
    y = rng.integers(0, 2, 180)
    score = rng.normal(size=180) + y
    a = modeles.auc_bootstrap(y, score, groupes, n=200)
    b = modeles.auc_bootstrap_rangs(y, score, groupes, n=200)
    assert np.allclose(a, b)


def test_statuts_auc_alerte_au_deuxieme_mois_sous_le_seuil():
    s = modeles.statuts_auc([None, 0.80, 0.74, 0.76, 0.74, 0.73, None, 0.72])
    assert s == ["Non calculable", "Conforme", "À surveiller", "Conforme", "À surveiller", "Revue à avancer",
                 "Non calculable", "Revue à avancer"]


def test_psi_nul_sur_la_meme_distribution_et_fort_si_decalage():
    rng = np.random.default_rng(5)
    ref = rng.normal(size=5000)
    assert modeles.psi(ref, ref) < 1e-9
    assert modeles.psi(ref, rng.normal(size=5000)) < 0.10
    assert modeles.psi(ref, rng.normal(loc=1.0, size=5000)) > 0.25
    assert modeles.niveau_psi(0.05) == "stable" and modeles.niveau_psi(0.2) == "modérée" and modeles.niveau_psi(0.3) == "forte"


def test_psi_variable_categorielle():
    ref = pd.Series(["Essentiel"] * 70 + ["Commande"] * 20 + ["Pro"] * 10)
    assert modeles.psi(ref, ref) < 1e-9
    assert modeles.psi(ref, pd.Series(["Essentiel"] * 30 + ["Commande"] * 40 + ["Pro"] * 30)) > 0.25


# --- Groupe témoin (nouvelles fonctions, amélioration A4) ---
def _alertes():
    mois = [pd.Timestamp("2026-01-01")] * 27 + [pd.Timestamp("2026-02-01")] * 13
    return pd.DataFrame({"etablissement_id": [f"ETB{i:04d}" for i in range(40)], "mois": mois})


def test_tirage_temoin_20_pour_cent_par_mois_arrondi_au_plus_proche():
    a = _alertes()
    g = modeles.tirer_temoin(a)
    par_mois = (g == "temoin").groupby(a["mois"]).sum()
    assert par_mois.tolist() == [5, 3]          # 27 × 0,2 = 5,4 -> 5 ; 13 × 0,2 = 2,6 -> 3


def test_tirage_temoin_reproductible_et_independant_de_l_ordre():
    a = _alertes()
    g1 = modeles.tirer_temoin(a)
    melange = a.sample(frac=1, random_state=1)
    g2 = modeles.tirer_temoin(melange).reindex(a.index)
    assert g1.equals(g2)


def test_mesure_temoin_taux_et_ecart():
    groupes = pd.DataFrame({"etablissement_id": [f"E{i}" for i in range(10)], "mois": pd.Timestamp("2026-01-01"),
                            "probabilite": 0.5, "groupe": ["temoin"] * 2 + ["contact"] * 8})
    panel = groupes[["etablissement_id", "mois"]].assign(resilie_mois_suivant=[1, 0] + [1, 0, 0, 0, 0, 0, 0, 0])
    m = modeles.mesure_temoin(groupes, panel, n_bootstrap=200)
    ens = m.iloc[-1]
    assert (ens.alertes_temoin, ens.resiliations_temoin, ens.alertes_contact, ens.resiliations_contact) == (2, 1, 8, 1)
    assert np.isclose(ens.ecart_points, 100 * (0.5 - 0.125))
    assert ens.bas_95 <= ens.ecart_points <= ens.haut_95


# --- Test A/B de « Souvent pris avec » (nouvelles fonctions, amélioration B5) ---
def test_groupe_ab_reproductible_et_equilibre():
    tables = [f"TBL{i:05d}" for i in range(2000)]
    g = [modeles.groupe_ab(t) for t in tables]
    assert g == [modeles.groupe_ab(t) for t in tables]
    assert 0.45 < g.count("B") / len(g) < 0.55


def test_mesure_ab_prise_de_la_suggestion():
    a_table = next(t for t in (f"T{i}" for i in range(100)) if modeles.groupe_ab(t) == "A")
    b_table = next(t for t in (f"T{i}" for i in range(100)) if modeles.groupe_ab(t) == "B")
    rec = pd.DataFrame({"etablissement_id": ["E"], "plat": ["Café"], "plat_recommande": ["Croissant"]})
    lignes = pd.DataFrame({
        "commande_id": ["c1", "c1", "c2", "c3", "c3", "c4", "c5"],
        "etablissement_id": "E",
        "table_id": [a_table, a_table, a_table, b_table, b_table, b_table, b_table],
        "nom_article": ["Café", "Croissant", "Café", "Café", "Croissant", "Café", "Thé"]})
    m = modeles.mesure_ab(lignes, rec, n_bootstrap=50).set_index("groupe")
    assert (m.loc["A", "commandes"], m.loc["A", "prises"]) == (2, 1)      # c5 sans plat déclencheur : hors mesure
    assert (m.loc["B", "commandes"], m.loc["B", "prises"]) == (2, 1)
    assert np.isclose(m.loc["A", "ecart_points"], 0.0)
