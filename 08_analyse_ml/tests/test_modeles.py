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
    """Évolutions 2.2 (A2) : chaque mois a ses propres rangs et ses 10 % d'alertes ; un mois absent est ignoré."""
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
