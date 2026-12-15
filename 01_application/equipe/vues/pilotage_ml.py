# -*- coding: utf-8 -*-
"""Pilotage ML (espace MenuScan, rôle menuscan ; T8.2) : registre des modèles, décision du jalon J8,
fraîcheur des résultats et historique des copies depuis l'entrepôt."""
import re

import pandas as pd
import streamlit as st

from commun import db
from commun.theme import GRIS, badge, e, kpis, tableau_html

u = st.session_state.get("utilisateur")
if not u or u["role"] != "menuscan":
    st.warning("Page réservée à l'équipe MenuScan.")
    st.stop()


def nombre(x, d=3):
    return "–" if x is None or pd.isna(x) else f"{float(x):,.{d}f}".replace(",", " ").replace(".", ",")


st.markdown('<div class="titre" style="font-size:32px">Pilotage ML</div>'
            f'<div style="color:{GRIS}">Performance des modèles, décision du jalon J8, fraîcheur des copies. '
            'Le suivi de la dérive arrive avec la tâche 13.</div>', unsafe_allow_html=True)
registre = pd.DataFrame(db.registre_modeles())
copies = pd.DataFrame(db.historique_copies())
if registre.empty or copies.empty:
    st.info("Aucun résultat copié. Lancer `python 02_oltp/copier_resultats_ml.py` après la publication du schéma ml.")
    st.stop()

auc = registre[(registre.modele == "resiliation") & (registre.mesure == "AUC test 2026")].iloc[0]
derniere = copies.iloc[0]
# Maquette Succès client 2 (tâche 12 bis) : la chaîne de nuit est « OK » si la dernière copie date de moins de 36 heures
fraiche = (db.maintenant() - derniere.copie_le).total_seconds() < 36 * 3600
etat = ("chaîne de nuit OK", "#166534") if fraiche else ("aucune copie depuis plus de 36 h : vérifier la chaîne", "#B45309")
kpis([("AUC du modèle K19 sur 2026", nombre(auc.valeur), f"intervalle {nombre(auc.bas_95)} à {nombre(auc.haut_95)} · seuil 0,75", None),
      ("Version en service", auc.version, auc.algorithme, None),
      ("Dernière copie", f"{derniere.copie_le:%d/%m/%Y %H:%M}", f"publication du {derniere.publie_le:%d/%m/%Y %H:%M} · {etat[0]}", etat[1])])
# Statut du modèle en clair pour l'équipe : les codes du projet (jalon, décision, action) passent en note de bas de bandeau
decision = auc.decision or "–"
codes = re.findall(r"\b(?:J\d+|[DA]-\d+)\b", decision)
clair = re.sub(r"\bJ\d+\s+", "", decision)
clair = re.sub(r"\b[DA]-\d+\b,?\s*", "", clair)
clair = re.sub(r"\(\s*\)", "", re.sub(r"\(\s*", "(", clair)).replace(" (", " (").strip()
clair = re.sub(r"\s+([:,.])", r" \1", re.sub(r"\s{2,}", " ", clair)).strip()
clair = clair[:1].upper() + clair[1:]
st.markdown(f"""<div style="background:#FEF3C7;border:1px solid #FDE68A;border-radius:14px;padding:12px 16px;margin:8px 0 12px;color:#78350F">
  <b>Statut du modèle :</b> {e(clair)}
  {f'<div style="font-size:12px;color:#92400E;margin-top:2px">Références du projet : {", ".join(codes)}.</div>' if codes else ''}</div>""",
            unsafe_allow_html=True)

MODELES = {"resiliation": "Résiliation", "associations": "Associations", "elasticite": "Élasticité"}
with st.container(key="carte_registre"):
    st.markdown('<div class="titre" style="font-size:21px;margin-bottom:6px">Registre des modèles</div>', unsafe_allow_html=True)
    def valeur(r):  # un compte s'affiche entier (« 10 paires »), une mesure garde 3 décimales (AUC, part, élasticité)
        v = r.valeur
        if v is not None and not pd.isna(v) and float(v).is_integer() and not any(m in r.mesure for m in ("AUC", "Part", "Précision", "Rappel")):
            return str(int(float(v)))
        return nombre(v)
    ordre = {"resiliation": 0, "associations": 1, "elasticite": 2}
    reg = registre.assign(_o=registre.modele.map(ordre).fillna(9)).sort_values(["_o", "mesure"], kind="stable")
    lignes = [[MODELES.get(r.modele, e(r.modele)), e(r.mesure), valeur(r), nombre(r.bas_95), nombre(r.haut_95)]
              for r in reg.itertuples()]
    st.markdown(tableau_html(["Modèle", "Mesure", "Valeur", "Bas 95 %", "Haut 95 %"], lignes, droite=(2, 3, 4),
                             note="Intervalles à 95 % : bootstrap par établissement. Le détail des essais est dans MLflow, sur le poste "
                                  "d'analyse (08_analyse_ml/README.md, « Consulter MLflow »)."), unsafe_allow_html=True)

with st.container(key="carte_copies"):
    st.markdown('<div class="titre" style="font-size:21px;margin-bottom:6px">Historique des copies</div>', unsafe_allow_html=True)
    lignes = [[f"{c.copie_le:%d/%m %H:%M}", f"{c.publie_le:%d/%m %H:%M}", f"{int(c.scores or 0)}", f"{int(c.candidats or 0)}",
               f"{int(c.recommandations or 0)}", badge("OK", "#DCFCE7", "#166534") if (c.scores or 0) > 0 else badge("Vide", "#FEE2E2", "#B91C1C")]
              for c in copies.head(10).itertuples()]
    st.markdown(tableau_html(["Copiée le", "Publiée le", "Scores", "Candidats", "Recommandations", "État"], lignes, droite=(2, 3, 4),
                             note="La chaîne Airflow rescore chaque nuit les établissements avec le modèle validé, puis copie les résultats "
                                  "dans l'application. Plats recommandés et élasticités ne changent qu'avec une nouvelle analyse."),
                unsafe_allow_html=True)
