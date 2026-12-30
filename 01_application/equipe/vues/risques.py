# -*- coding: utf-8 -*-
"""Espace MenuScan (rôle menuscan, migration 010) : établissements à risque de résiliation (K19, EF-10, EF-14)
et candidats à la formule Commande (EF-13). Depuis les nouvelles fonctions : une ligne ouvre la Vue 360 établissement,
la colonne « Dernier contact » vient du journal des contacts (migration 013), la liste se trie par perte attendue
et signale les bonds de score d'un mois à l'autre (migration 015, amélioration A2). Résultats de la phase 7, copiés depuis l'entrepôt par 02_oltp/copier_resultats_ml.py."""
import pandas as pd
import streamlit as st

from commun import db
from commun.theme import GRIS, e, kpis

u = st.session_state.get("utilisateur")
if not u or u["role"] != "menuscan":
    st.warning("Page réservée à l'équipe MenuScan.")
    st.stop()


def fr(d):
    return lambda x: "–" if x is None or pd.isna(x) else f"{float(x):,.{d}f}".replace(",", " ").replace(".", ",")


def pct(x):
    return "–" if x is None or pd.isna(x) else f"{100 * float(x):.1f} %".replace(".", ",")


copie = db.copie_ml()
st.markdown('<div class="titre" style="font-size:32px">Établissements à risque</div>'
            f'<div style="color:{GRIS}">Succès client · probabilité de résiliation le mois suivant et ses 3 facteurs principaux</div>',
            unsafe_allow_html=True)
if not copie or copie["publie_le"] is None:
    st.info("Aucun résultat copié. Lancer `python 02_oltp/copier_resultats_ml.py` après la publication du schéma ml.")
    st.stop()

scores = db.scores_resiliation()
mois = scores[0]["mois_observe"]
st.caption(f"Scores calculés sur les données jusqu'à fin {mois:%m/%Y} · modèle {e(scores[0]['version_modele'])} · "
           f"publiés le {copie['publie_le']:%d/%m/%Y}, copiés le {copie['copie_le']:%d/%m/%Y}. "
           "Les scores ne bougent pas d'ici la prochaine publication.")

onglets = st.tabs(["À risque de résiliation", "Candidats à la formule Commande"])
with onglets[0]:
    df = pd.DataFrame(scores)
    # Évolution du score d'un mois à l'autre (nouvelles fonctions, amélioration A2, migration 015)
    evol = [db.evolution_score(r.probabilite, r.probabilite_precedente, r.alerte, r.alerte_precedente) for r in df.itertuples()]
    df["evolution"], df["bond"] = [e[0] for e in evol], [e[1] for e in evol]
    c1, c2, c3, c4 = st.columns([1.1, 1.1, 1.1, 0.9], vertical_alignment="bottom")
    villes = c1.multiselect("Ville", sorted(df.nom_ville.unique()), placeholder="Toutes")
    formules = c2.multiselect("Formule", sorted(df.nom_formule.dropna().unique()), placeholder="Toutes")
    tri = c3.selectbox("Trier par", ["Perte attendue", "Risque", "Bonds d'abord"],
                       help="Perte attendue = probabilité × MRR : l'ordre d'appel de la procédure de contact (MS-DATA-PRC-001).")
    seulement = c4.toggle("Alertes seulement", value=True)
    if villes:
        df = df[df.nom_ville.isin(villes)]
    if formules:
        df = df[df.nom_formule.isin(formules)]
    alertes = df[df.alerte]
    mrr = float(alertes.mrr_ht.fillna(0).sum())
    n_bonds = int(df.bond.sum())
    kpis([("Établissements en alerte", f"{len(alertes)} / {len(df)}", "10 % les plus à risque de tout le parc", None),
          ("MRR menacé", f"{mrr:,.0f} DT HT".replace(",", " "), "revenu mensuel des établissements en alerte", None),
          ("Résiliations attendues", fr(1)(df.probabilite.astype(float).sum()), "somme des probabilités, le mois suivant", None),
          ("Nouvelles alertes ou bonds", str(n_bonds), "par rapport au mois précédent (tout le parc filtré)", "#B91C1C" if n_bonds else None)])
    vue = alertes if seulement else df
    cle = {"Perte attendue": ["perte_attendue"], "Risque": ["probabilite"], "Bonds d'abord": ["bond", "perte_attendue"]}[tri]
    vue = vue.assign(perte_attendue=vue.perte_attendue.astype(float)).sort_values(cle, ascending=False).reset_index(drop=True)
    facteurs = vue[["facteur_1", "facteur_2", "facteur_3"]].apply(lambda r: " · ".join(x for x in r if isinstance(x, str)), axis=1)
    contacts = db.derniers_contacts()  # journal des contacts (nouvelles fonctions, migration 013)

    def contact(eid):
        c = contacts.get(eid)
        return "–" if not c else f"{c[0]:%d/%m/%Y} · {'joint' if c[1] else 'non joint'}"

    tableau = pd.DataFrame({
        "Établissement": vue.nom_etablissement + " · " + vue.nom_ville, "Code": vue.etablissement_id,
        "Formule": vue.nom_formule, "Risque": vue.probabilite.astype(float), "Évolution": vue.evolution,
        # Groupe témoin (amélioration A4, PO-13) : 20 % des alertes du mois, tirées au hasard, à ne pas appeler
        "Groupe témoin": vue.groupe.map(lambda g: "ne pas appeler" if g == "temoin" else ""),
        "MRR (DT HT)": vue.mrr_ht.astype(float), "Perte attendue (DT HT)": vue.perte_attendue,
        "Dernier contact": vue.etablissement_id.map(contact),
        "Ce qui augmente le risque": facteurs, "Gérant": vue.gerant_prenom})
    petite = st.column_config.Column(width=80)
    st.caption("Cliquez sur une ligne pour ouvrir la Vue 360 de l'établissement et noter un contact. "
               "Évolution : écart avec le score du mois précédent ; « nouvelle alerte » ou « bond » (risque au moins doublé "
               "et au moins 5 points de plus) signale un établissement à appeler en priorité. Groupe témoin : 20 % des alertes "
               "du mois, tirées au hasard, à ne pas appeler ce mois-ci pour mesurer l'effet des appels (Pilotage ML).")
    sel = st.dataframe(tableau.style.format({"Risque": pct, "MRR (DT HT)": fr(0), "Perte attendue (DT HT)": fr(1)}, na_rep="–")
                       .apply(lambda col: ["color:#B91C1C;font-weight:600" if b else "" for b in vue.bond], subset=["Évolution"])
                       .apply(lambda col: ["color:#6D28D9;font-weight:600" if g == "temoin" else "" for g in vue.groupe],
                              subset=["Groupe témoin"]),
                       hide_index=True, width="stretch",
                       placeholder="–", height=min(38 + 35 * max(len(tableau), 1), 560), on_select="rerun",
                       selection_mode="single-row", key="tableau_risques",
                       column_config={"Code": petite, "Formule": petite, "Risque": petite, "MRR (DT HT)": petite, "Gérant": petite,
                                      "Perte attendue (DT HT)": st.column_config.Column(width=150),
                                      "Évolution": st.column_config.Column(width=170),
                                      "Dernier contact": st.column_config.Column(width=150),
                                      "Groupe témoin": st.column_config.Column(width=120),
                                      "Ce qui augmente le risque": st.column_config.Column(width=280)})
    if sel.selection.rows:
        st.session_state.vue360_ouvrir = vue.etablissement_id.iloc[sel.selection.rows[0]]
        st.session_state.pop("tableau_risques", None)  # au retour, aucune ligne n'est déjà cochée
        st.switch_page("vues/vue360_etablissement.py")
    st.download_button("Exporter en CSV", tableau.to_csv(index=False, sep=";").encode("utf-8-sig"),
                       file_name=f"etablissements_a_risque_{mois:%Y%m}.csv", mime="text/csv", icon=":material/download:")
    with st.expander("Comment lire ce score"):
        st.markdown(
            "- **Risque** : probabilité que l'établissement résilie le mois suivant. En moyenne, environ 3 établissements sur 100 "
            "résilient chaque mois.\n"
            "- **Alerte** : les 10 % les plus à risque. Sur 2026, une alerte sur sept a été suivie d'une résiliation, "
            "et les alertes ont repéré près de la moitié des résiliations.\n"
            "- **Perte attendue** : probabilité × MRR, l'ordre d'appel de la procédure de contact.\n"
            "- **Évolution** : écart avec le score du mois précédent (même modèle). Une nouvelle alerte ou un bond "
            "(risque au moins doublé et au moins 5 points de plus) passe en tête avec « Bonds d'abord ».\n"
            "- **Facteurs** : ce qui éloigne le plus l'établissement du risque moyen (usage du menu, retards de paiement, "
            "échéance de l'engagement annuel…). C'est une piste pour l'appel, pas un diagnostic.\n"
            "- Données simulées : le modèle retrouve les règles du générateur de données.")

with onglets[1]:
    cand = pd.DataFrame(db.candidats_commande())
    if cand.empty:
        st.info("Aucun candidat dans la dernière publication.")
    else:
        st.caption(f"Formule Essentiel, usage du menu au moins égal à la médiane des établissements en formule Commande "
                   f"({fr(3)(cand.seuil_usage.iloc[0])} session par table et par jour), hors alerte de résiliation.")
        t = pd.DataFrame({"Établissement": cand.nom_etablissement + " · " + cand.nom_ville, "Code": cand.etablissement_id,
                          "Sessions / table / jour (3 mois)": cand.sessions_table_jour_3m.astype(float), "Tables": cand.nb_tables,
                          "Risque de résiliation": cand.probabilite_resiliation.astype(float)})
        st.dataframe(t.style.format({"Sessions / table / jour (3 mois)": fr(3), "Risque de résiliation": pct}, na_rep="–"),
                     hide_index=True, width="stretch", placeholder="–")
