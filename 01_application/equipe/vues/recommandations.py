# -*- coding: utf-8 -*-
"""Plats recommandés (gérant, formule Pro ; EF-12, EF-14) : les plats « souvent pris avec » chaque plat de la carte,
issus des règles d'association de la phase 7. Copiés depuis l'entrepôt par 02_oltp/copier_resultats_ml.py."""
import pandas as pd
import streamlit as st

from commun import db
from commun.theme import GRIS, badge, e, kpis, pl, tableau_html

u = st.session_state.get("utilisateur")
if not u or u["role"] != "gerant":
    st.warning("Page réservée au gérant.")
    st.stop()

# Maquette Gérant 7 (tâche 12 bis) : titre avec la pastille de la formule
st.markdown('<div class="titre" style="font-size:32px">Plats recommandés '
            '<span style="vertical-align:middle;display:inline-block;background:#EDE9FE;color:#5B21B6;border-radius:999px;'
            'padding:3px 10px;font-size:13px;font-weight:700;font-family:Inter,sans-serif">Formule Pro</span></div>'
            f'<div style="color:{GRIS}">{e(u["nom_etablissement"])} · test A/B en cours (amélioration B5) : la moitié des tables, '
            'tirées au hasard, voit « Souvent pris avec » sur la fiche du plat ; l\'autre moitié sert de témoin</div>',
            unsafe_allow_html=True)
if u["nom_formule"] != "Pro":
    # Pas d'exemple tiré d'un autre établissement : ses données ne doivent pas être montrées à un autre client.
    st.markdown(f"""<div style="background:#fff;border-radius:20px;padding:20px 22px;margin-top:14px;max-width:760px">
      <div style="display:inline-block;background:#EDE9FE;color:#5B21B6;border-radius:999px;padding:3px 10px;font-size:12px;font-weight:700">Formule Pro</div>
      <div class="titre" style="font-size:22px;margin:8px 0 6px">Vendez plus avec ce que vos clients prennent déjà ensemble</div>
      <div style="color:#334155;line-height:1.6">
        • Pour chaque plat de votre carte, les 3 plats que vos clients commandent le plus souvent avec lui.<br>
        • Les accompagnements à mettre en avant sur la carte ou à proposer par le serveur.<br>
        • Une liste recalculée à chaque publication du modèle, à partir de vos propres commandes.</div>
      <div style="color:{GRIS};font-size:14px;margin-top:10px">Votre formule actuelle : <b>{e(u['nom_formule'] or '–')}</b>.
        Pour passer en formule Pro, contactez votre conseiller MenuScan.</div></div>""", unsafe_allow_html=True)
    if db.demo_en_ligne():
        st.caption("Démonstration : pour voir cette page remplie, déconnectez-vous puis entrez avec « Gérant · formule Pro ».")
    st.stop()

copie = db.copie_ml()
reco = pd.DataFrame(db.recommandations(u["etablissement_id"]))
if not copie or copie["publie_le"] is None or reco.empty:
    st.info("Pas encore de recommandation pour votre carte : il faut assez de commandes contenant plusieurs plats. "
            "La liste est recalculée à chaque publication des modèles.")
    st.stop()

reco["rang"] = reco.groupby("plat").cumcount() + 1  # rangs continus après retrait des plats qui ne sont plus à la carte
# Plats à mettre en avant : nombre de plats différents pour lesquels chacun est suggéré
mis_en_avant = reco.groupby("plat_recommande").plat.nunique().sort_values(ascending=False, kind="stable").head(5)
kpis([("Plats avec une suggestion", str(reco.plat.nunique()), "plats de votre carte", None),
      ("Suggestions", str(len(reco)), "jusqu'à 3 par plat", None),
      ("Dernière publication", f"{copie['publie_le']:%d/%m/%Y}", "analyse 2024-2025, vérifiée sur 2026", None)])

with st.container(key="carte_avant"):
    st.markdown('<div class="titre" style="font-size:21px">Plats à mettre en avant</div>'
                '<div style="color:#475569;margin:4px 0 10px">Ceux qui reviennent le plus souvent comme accompagnement : '
                'à placer en évidence ou à proposer au moment de la commande.</div>'
                + " ".join(f'<span style="display:inline-block;background:#DBE7FF;color:#1E3A8A;border-radius:999px;padding:6px 14px;'
                           f'margin:0 6px 6px 0;font-weight:700">{e(p)} · {pl(int(n), "plat")}</span>' for p, n in mis_en_avant.items()),
                unsafe_allow_html=True)

ORIGINE = {"règle plat": badge("Paire de plats confirmée", "#DCFCE7", "#166534"),
           "règle catégorie": badge("Paire de catégories", "#F1F5F9", "#334155")}
with st.container(key="carte_souvent"):
    t1, t2 = st.columns([3, 1.2], vertical_alignment="center")
    t1.markdown('<div class="titre" style="font-size:21px">Souvent pris avec</div>', unsafe_allow_html=True)
    choix = t2.selectbox("Plat", ["Tous les plats"] + sorted(reco.plat.unique()), label_visibility="collapsed")
    vue = reco if choix == "Tous les plats" else reco[reco.plat == choix]
    lignes, prec = [], None
    for r in vue.itertuples():
        lignes.append([f"<b>{e(r.plat)}</b>" if r.plat != prec else "", r.rang, e(r.plat_recommande),
                       ORIGINE.get(r.motif, badge(e(r.motif)))])
        prec = r.plat
    st.markdown(tableau_html(["Plat", "Rang", "Souvent pris avec", "Origine"], lignes, droite=(1,),
                             note="Paire de plats : association retrouvée en 2024-2025 et confirmée en 2026. Paire de catégories : "
                                  "suggestion tirée de la catégorie quand le plat seul a trop peu de commandes. Plats retirés de la "
                                  f"carte exclus. Publiée le {copie['publie_le']:%d/%m/%Y}. Données simulées."),
                unsafe_allow_html=True)
