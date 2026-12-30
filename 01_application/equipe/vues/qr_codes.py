# -*- coding: utf-8 -*-
"""Tables et QR codes (gérant) : un QR code par table, à télécharger un par un ou en planche PDF à imprimer.

Gestion des tables (lot 2, migration 006) : ajouter une table (QR code disponible tout de suite), changer son numéro,
sa zone ou ses places, la retirer du service ou l'y remettre. Le QR code encode l'identifiant de la table, pas son numéro :
renuméroter une table ne demande pas de réimprimer son QR code.
"""
import base64
from urllib.parse import urlparse

import streamlit as st

from commun import db, qr
from commun.theme import GRIS, e, kpis, pl

ZONES = {"terrasse": "Terrasse", "salle": "Salle", "etage": "Étage"}

u = st.session_state.get("utilisateur")
if not u or u["role"] != "gerant":
    st.warning("Page réservée au gérant.")
    st.stop()
etab = u["etablissement_id"]

if "message_tables" in st.session_state:
    st.toast(st.session_state.pop("message_tables"), icon=":material/check_circle:")

base = db.url_client()
toutes = db.tables_gestion(etab)
tables = [t for t in toutes if not t["retiree"]]
retirees = [t for t in toutes if t["retiree"]]


def retirer(t, oui):
    try:
        db.retirer_table(etab, t["table_id"], oui)
        st.session_state.message_tables = f"Table {t['numero_table']} {'retirée du service' if oui else 'remise en service'}"
    except ValueError as err:
        st.session_state.message_tables = f"Table {t['numero_table']} : {err}"


# Maquette Gérant 6 (tâche 12 bis) : actions en haut à droite, indicateurs par zone, filtre par zone, cartes « T1 ».
def ajouter():
    try:
        st.session_state.nouvelle_table = db.ajouter_table(etab, st.session_state.aj_num, st.session_state.aj_zone, st.session_state.aj_places)
        st.session_state.message_tables = f"Table {st.session_state.aj_num} créée : son QR code est prêt"
    except ValueError as err:
        st.session_state.message_tables = str(err)


h1, h2, h3 = st.columns([2.6, 1.1, 1.6], vertical_alignment="center")
h1.markdown(f'<div class="titre" style="font-size:32px">Tables et QR codes</div>'
            f'<div style="color:{GRIS}">{e(u["nom_etablissement"])} · un QR code par table ; il ne change jamais, même si la table '
            'change de numéro ou de zone</div>', unsafe_allow_html=True)
with h2.popover("Ajouter une table", icon=":material/add:", width="stretch"):
    st.number_input("Numéro", min_value=1, max_value=999, step=1, key="aj_num",
                    value=max([t["numero_table"] for t in toutes] or [0]) + 1)
    st.selectbox("Zone", list(ZONES), format_func=ZONES.get, key="aj_zone")
    st.number_input("Places", min_value=1, max_value=20, step=1, value=4, key="aj_places")
    st.button("Créer la table et son QR code", type="primary", width="stretch", on_click=ajouter, key="b_ajout")
h3.download_button("Planche à imprimer (PDF, 6 par page A4)", data=qr.planche_pdf(u["nom_etablissement"], tables, base),
                   file_name=f"QR_{etab}.pdf", mime="application/pdf", type="primary", width="stretch")
if urlparse(base).hostname in ("localhost", "127.0.0.1"):
    st.caption(f"Adresse encodée : {base}/?table=… Les QR codes pointent vers localhost : ils ne s'ouvrent que sur ce PC. "
               "Pour un téléphone, mettre l'adresse réseau du PC dans CLIENT_URL (fichier .env), puis relancer l'application équipe.")


def plage(ts):
    nums = sorted(t["numero_table"] for t in ts)
    return f"T{nums[0]} à T{nums[-1]}" if len(nums) > 1 else f"T{nums[0]}"


zones_presentes = [z for z in ZONES if any(t["zone"] == z for t in tables)]
cartes_kpi = [("Tables en service", str(len(tables)), pl(sum(int(t["capacite"] or 0) for t in tables), "place"), None)]
cartes_kpi += [(ZONES[z], str(sum(t["zone"] == z for t in tables)), plage([t for t in tables if t["zone"] == z]), None)
               for z in zones_presentes]
if retirees:
    der = max(retirees, key=lambda t: t["date_retrait"])
    cartes_kpi.append(("Retirées du service", str(len(retirees)), f"T{der['numero_table']}, retirée le {der['date_retrait']:%d/%m/%Y}", None))
kpis(cartes_kpi, 170)

options = ["toutes"] + zones_presentes
filtre = st.pills("Zone", options, default="toutes", key="filtre_zone", label_visibility="collapsed",
                  format_func=lambda z: f"Toutes ({len(tables)})" if z == "toutes" else f"{ZONES[z]} ({sum(t['zone'] == z for t in tables)})") or "toutes"
visibles = tables if filtre == "toutes" else [t for t in tables if t["zone"] == filtre]

nouvelle = st.session_state.get("nouvelle_table")
t_new = next((t for t in tables if t["table_id"] == nouvelle), None)
if t_new:
    lien = qr.url_table(base, t_new["table_id"])
    with st.container(key="carte_nouvelle"):
        c1, c2 = st.columns([1, 2], vertical_alignment="center")
        c1.image(qr.png(lien, 360), width="stretch")
        c2.markdown(f'<div class="titre" style="font-size:22px">T{t_new["numero_table"]} créée</div>'
                    f'<div style="color:{GRIS}">{ZONES.get(t_new["zone"], e(t_new["zone"]))} · {t_new["capacite"]} places. '
                    f'Imprimez ce QR code et posez-le sur la table : il s\'ouvre dès maintenant.</div>', unsafe_allow_html=True)
        c2.download_button("Télécharger le QR code (PNG)", data=qr.png(lien, 1000), file_name=f"QR_{t_new['table_id']}.png",
                           mime="image/png", type="primary", icon=":material/download:")
        if c2.button("Fermer", type="tertiary"):
            st.session_state.pop("nouvelle_table", None)
            st.rerun()

# ---------- Tables en service ----------
for debut in range(0, len(visibles), 4):
    for col, t in zip(st.columns(4), visibles[debut:debut + 4]):
        tid = t["table_id"]
        with col.container(key=f"carte_qr_{tid}"):
            lien = qr.url_table(base, tid)
            st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:baseline"><span class="titre" style="font-size:22px">T{t["numero_table"]}</span>'
                        f'<span style="font-size:14px;color:#475569">{ZONES.get(t["zone"], e(t["zone"]))} · {t["capacite"]} places</span></div>',
                        unsafe_allow_html=True)
            # <img> avec texte de remplacement (accessibilité, contrôles finaux) : st.image n'en propose pas
            image = base64.b64encode(qr.png(lien, 360)).decode()
            texte_alt = f"QR code de la table T{t['numero_table']}, ouvre le menu de cette table"
            st.markdown(f'<img src="data:image/png;base64,{image}" alt="{e(texte_alt)}" style="width:100%;height:auto">',
                        unsafe_allow_html=True)
            installe = f" · installé le {t['date_installation']:%d/%m/%Y}" if t["date_installation"] else ""
            st.markdown(f'<div style="font-size:12px;color:#475569;text-align:center">{e(tid)}{installe} · '
                        f'<a href="{e(lien)}" target="_blank">tester</a></div>', unsafe_allow_html=True)
            b1, b2 = st.columns(2)
            with b1.popover("Modifier", width="stretch"):
                with st.form(f"modif_{tid}", border=False):
                    n2 = st.number_input("Numéro", min_value=1, max_value=999, step=1, value=t["numero_table"])
                    z2 = st.selectbox("Zone", list(ZONES), index=list(ZONES).index(t["zone"]) if t["zone"] in ZONES else 0, format_func=ZONES.get)
                    p2 = st.number_input("Places", min_value=1, max_value=20, step=1, value=int(t["capacite"] or 4))
                    st.caption("Le QR code ne change pas : inutile de le réimprimer.")
                    if st.form_submit_button("Enregistrer", type="primary", width="stretch"):
                        try:
                            db.modifier_table(etab, tid, n2, z2, p2)
                            st.session_state.message_tables = f"Table {n2} enregistrée"
                            st.rerun()
                        except ValueError as err:
                            st.error(str(err))
                st.button("Retirer du service", key=f"ret_{tid}", on_click=retirer, args=(t, True), width="stretch",
                          disabled=t["en_cours"], help="Impossible : une commande est en cours ou à encaisser." if t["en_cours"] else
                          "Son QR code ne s'ouvrira plus. L'historique de la table est conservé.")
            b2.download_button("PNG", data=qr.png(lien, 1000), file_name=f"QR_{tid}.png", mime="image/png",
                               key=f"png_{tid}", width="stretch")

if retirees:
    with st.expander(f"Tables retirées du service ({len(retirees)})"):
        for t in retirees:
            c1, c2 = st.columns([4, 1.5], vertical_alignment="center")
            c1.markdown(f"**T{t['numero_table']}** · {ZONES.get(t['zone'], e(t['zone']))} · {t['capacite']} places · "
                        f"retirée le {t['date_retrait']:%d/%m/%Y}")
            c2.button("Remettre en service", key=f"rem_{t['table_id']}", on_click=retirer, args=(t, False), width="stretch")
