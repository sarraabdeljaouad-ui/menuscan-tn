# -*- coding: utf-8 -*-
"""Pilotage ML (espace MenuScan, rôle menuscan ; T8.2) : registre des modèles, décision du jalon J8,
fraîcheur des résultats et historique des copies depuis l'entrepôt."""
import pandas as pd
import streamlit as st

from commun import db
from commun.theme import GRIS, e, kpis

u = st.session_state.get("utilisateur")
if not u or u["role"] != "menuscan":
    st.warning("Page réservée à l'équipe MenuScan.")
    st.stop()


def nombre(x, d=3):
    return "–" if x is None or pd.isna(x) else f"{float(x):,.{d}f}".replace(",", " ").replace(".", ",")


st.markdown('<div class="titre" style="font-size:32px">Pilotage ML</div>'
            f'<div style="color:{GRIS}">Modèles de la phase 7 : performance, décision du jalon J8 et fraîcheur des résultats</div>',
            unsafe_allow_html=True)
registre = pd.DataFrame(db.registre_modeles())
copies = pd.DataFrame(db.historique_copies())
if registre.empty or copies.empty:
    st.info("Aucun résultat copié. Lancer `python 02_oltp/copier_resultats_ml.py` après la publication du schéma ml.")
    st.stop()

auc = registre[(registre.modele == "resiliation") & (registre.mesure == "AUC test 2026")].iloc[0]
derniere = copies.iloc[0]
kpis([("AUC du modèle K19 sur 2026", nombre(auc.valeur), f"intervalle {nombre(auc.bas_95)} à {nombre(auc.haut_95)} · seuil 0,75", None),
      ("Version en service", auc.version, auc.algorithme, None),
      ("Dernière publication", f"{derniere.publie_le:%d/%m/%Y %H:%M}", f"copiée dans l'application le {derniere.copie_le:%d/%m/%Y %H:%M}", None)])
st.markdown(f"""<div style="background:#FEF3C7;border-radius:14px;padding:12px 16px;margin:8px 0 4px;color:#78350F">
  <b>Jalon J8 :</b> {e(auc.decision or '–')}</div>""", unsafe_allow_html=True)

st.markdown("### Registre des modèles")
MODELES = {"resiliation": "Risque de résiliation (K19)", "associations": "Plats recommandés", "elasticite": "Sensibilité au prix"}
t = pd.DataFrame({"Modèle": registre.modele.map(MODELES).fillna(registre.modele), "Mesure": registre.mesure,
                  "Valeur": registre.valeur.astype(float), "Bas 95 %": registre.bas_95.astype(float),
                  "Haut 95 %": registre.haut_95.astype(float), "Méthode": registre.algorithme})
st.dataframe(t.style.format({"Valeur": nombre, "Bas 95 %": nombre, "Haut 95 %": nombre}, na_rep="–"),
             hide_index=True, width="stretch", placeholder="–")
st.caption("Les intervalles à 95 % viennent d'un bootstrap par établissement. Le détail des essais est dans MLflow, "
           "sur le poste d'analyse (08_analyse_ml/README.md, « Consulter MLflow »).")

st.markdown("### Historique des copies")
st.caption("La chaîne Airflow rescore chaque nuit les établissements avec le modèle validé, puis copie les résultats dans "
           "l'application. Les plats recommandés et les élasticités ne changent qu'avec une nouvelle analyse.")
h = pd.DataFrame({"Copiée le": copies.copie_le, "Publiée le": copies.publie_le, "Scores": copies.scores,
                  "Candidats": copies.candidats, "Recommandations": copies.recommandations})
st.dataframe(h.style.format({"Copiée le": lambda d: f"{d:%d/%m/%Y %H:%M}", "Publiée le": lambda d: f"{d:%d/%m/%Y %H:%M}"}),
             hide_index=True, width="stretch")
