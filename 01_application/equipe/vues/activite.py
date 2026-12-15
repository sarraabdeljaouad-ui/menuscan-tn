# -*- coding: utf-8 -*-
"""Activité des tables (gérant, lot 2) : recherche d'une table, comparaison des tables sur une période,
puis historique détaillé de la table choisie (commandes, encaissements, appels)."""
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from commun import db
from commun.theme import GRIS, badge, e, kpis, pl, prix, tableau_html

ZONES = {"terrasse": "Terrasse", "salle": "Salle", "etage": "Étage"}
STATUTS = {"nouvelle": "Nouvelle", "en_prepa": "En préparation", "prete": "Prête", "servie": "Servie", "annulee": "Annulée"}
MODES = {"especes": "Espèces", "carte_bancaire": "Carte bancaire", "ticket_restaurant": "Ticket restaurant"}
MOTIFS = {"serveur": "Serveur", "addition": "Addition", "eau": "Eau"}
ANNULATIONS = {"article_indisponible": "Annulée : article indisponible"}


def fr(d):
    """Formateur à la française pour les tableaux : virgule décimale, tiret pour une case vide (au lieu de « None »).
    Le tri des colonnes reste numérique : seul l'affichage change."""
    def f(x):
        return "–" if x is None or pd.isna(x) else f"{float(x):,.{d}f}".replace(",", " ").replace(".", ",")
    return f


def date_fr(fmt):
    return lambda x: "–" if x is None or pd.isna(x) else pd.Timestamp(x).strftime(fmt)

u = st.session_state.get("utilisateur")
if not u or u["role"] != "gerant":
    st.warning("Page réservée au gérant.")
    st.stop()
etab = u["etablissement_id"]


def nombre(x, unite=""):
    return "–" if x is None else f"{float(x):.1f}{unite}".replace(".", ",")


# Maquette Gérant 4 (tâche 12 bis) : périodes avec Ramadan, 4 indicateurs, tableau des tables dans une carte,
# historique de la table choisie avec onglets Commandes, Appels, Avis et export.
st.markdown(f'<div class="titre" style="font-size:32px">Activité des tables</div>'
            f'<div style="color:{GRIS}">{e(u["nom_etablissement"])} · chiffre, visites et service table par table ; '
            'un clic sur une ligne ouvre l\'historique de la table</div>', unsafe_allow_html=True)

# ---------- Période et recherche ----------
n = db.maintenant()
jour = datetime.combine(n.date(), datetime.min.time())
PERIODES = {"Aujourd'hui": jour, "7 jours": jour - timedelta(days=6), "30 jours": jour - timedelta(days=29)}
# Ramadan : les dates calculées par l'entrepôt pour le tableau de bord (tb_indicateurs) ; filtre absent sans données (D-61)
ram = next((r for r in db.tb_indicateurs(etab) if r["periode"] == "ramadan"), None)
if ram:
    PERIODES["Ramadan"] = datetime.combine(ram["date_debut"], datetime.min.time())
PERIODES["Période…"] = None
c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
choix = c1.pills("Période", list(PERIODES), default="30 jours", key="periode", label_visibility="collapsed") or "30 jours"
if choix == "Ramadan":
    debut, fin = PERIODES["Ramadan"], datetime.combine(ram["date_fin"], datetime.max.time())
elif choix == "Période…":
    dates = c2.date_input("Du … au …", value=(n.date() - timedelta(days=13), n.date()), max_value=n.date(), format="DD/MM/YYYY")
    if not isinstance(dates, tuple) or len(dates) != 2:
        st.info("Choisissez la date de fin.")
        st.stop()
    debut, fin = datetime.combine(dates[0], datetime.min.time()), datetime.combine(dates[1], datetime.max.time())
if choix not in ("Ramadan", "Période…"):
    debut, fin = PERIODES[choix], n
recherche = c2.text_input("Rechercher", placeholder="Numéro de table ou zone (ex. 5, terrasse)", icon=":material/search:",
                          label_visibility="collapsed") if choix != "Période…" else st.text_input(
    "Rechercher", placeholder="Numéro de table ou zone (ex. 5, terrasse)", icon=":material/search:", label_visibility="collapsed")
st.caption(f"Du {debut:%d/%m/%Y} au {min(fin, n):%d/%m/%Y à %H:%M}. Seules les commandes jusqu'à maintenant sont comptées.")

lignes = db.activite_tables(etab, debut, fin)
q = (recherche or "").strip().lower().removeprefix("table").strip()
if q:
    lignes = [l for l in lignes if q == str(l["numero_table"]) or q in l["zone"].lower() or q in ZONES.get(l["zone"], "").lower()]
if not lignes:
    st.info("Aucune table ne correspond à la recherche.")
    st.stop()

# ---------- Synthèse et tableau comparatif ----------
servies = sum(l["servies"] for l in lignes)
chiffre = sum(float(l["chiffre"]) for l in lignes)
meilleure = max(lignes, key=lambda l: l["chiffre"])
kpis([("Chiffre servi", prix(chiffre), f"{len(lignes)} table{'s' if len(lignes) > 1 else ''}", None),
      ("Commandes servies", str(servies), pl(sum(l["annulees"] for l in lignes), "annulée"), None),
      ("Panier moyen", prix(chiffre / servies) if servies else "–", "par commande servie", None),
      ("Table la plus active", f"T{meilleure['numero_table']}" if meilleure["chiffre"] else "–",
       f"{prix(meilleure['chiffre'])} · {ZONES.get(meilleure['zone'], meilleure['zone']).lower()}" if meilleure["chiffre"] else "aucune vente", None)], 190)

df = pd.DataFrame([{
    "Table": l["numero_table"], "Zone": ZONES.get(l["zone"], l["zone"]) + (" (retirée)" if l["date_retrait"] and l["date_retrait"] <= n.date() else ""), "Visites": l["visites"],
    "Servies": l["servies"], "Annulées": l["annulees"], "Chiffre (DT)": float(l["chiffre"]),
    "Panier (DT)": float(l["panier"]) if l["panier"] is not None else None,
    "Délai (min)": round(float(l["delai"]), 1) if l["delai"] is not None else None, "Appels": l["appels"],
    "Note": round(float(l["note_moyenne"]), 1) if l["note_moyenne"] is not None else None,
    "Dernière commande": l["derniere"]} for l in lignes])
carte_tables = st.container(key="carte_tables_activite")
carte_tables.markdown('<div class="titre" style="font-size:21px">Tables</div>', unsafe_allow_html=True)
petite = st.column_config.Column(width=64)
sel = carte_tables.dataframe(df.style.format({"Chiffre (DT)": fr(3), "Panier (DT)": fr(3), "Délai (min)": fr(1), "Note": fr(1),
                                    "Dernière commande": date_fr("%d/%m %H:%M")}, na_rep="–"),
                   hide_index=True, width="stretch", placeholder="–", on_select="rerun", selection_mode="single-row", key="tableau_tables",
                   column_config={**{c: petite for c in ("Visites", "Servies", "Annulées", "Appels", "Note")},
                                  "Table": st.column_config.NumberColumn(width=64, format="T%d"),
                                  "Dernière commande": st.column_config.Column(width=120)})
carte_tables.caption("Cliquez sur une ligne pour ouvrir l'historique ; un clic sur un titre trie la colonne. Panier : par commande servie. "
                     "Délai : de l'envoi au service. Note : moyenne des avis, sur 5.")
rangs = sel.selection.rows
if not rangs and len(lignes) == 1:
    rangs = [0]
if not rangs:
    st.stop()

# ---------- Historique de la table choisie ----------
t = lignes[rangs[0]]
hist = db.historique_table(etab, t["table_id"], debut, fin)
avis = db.avis_table(etab, t["table_id"], debut, fin)
ap = db.appels_table(etab, t["table_id"], debut, fin)
BADGES = {"servie": ("#DCFCE7", "#166534"), "annulee": ("#FEE2E2", "#B91C1C"), "nouvelle": ("#FFEDD5", "#9A3412"),
          "en_prepa": ("#FEF3C7", "#92400E"), "prete": ("#DBEAFE", "#1E3A8A")}
with st.container(key="carte_historique"):
    h1, h2 = st.columns([3, 1.2], vertical_alignment="center")
    taux = t["servies"] / t["visites"] if t["visites"] else None
    h1.markdown(f'<div class="titre" style="font-size:21px">Table {t["numero_table"]} · {ZONES.get(t["zone"], e(t["zone"]))} · {t["capacite"]} places</div>'
                f'<div style="color:#475569;font-size:14px">{prix(t["chiffre"])} servis · panier {prix(t["panier"]) if t["panier"] else "–"} · '
                f'délai {nombre(t["delai"], " min")} · {t["visites"]} visites'
                + (f' ({nombre(100 * taux, " %")} avec commande)' if taux is not None else "") + '</div>', unsafe_allow_html=True)
    h = pd.DataFrame([{
        "Heure": c["date_heure_commande"], "Commande": c["commande_id"], "Articles": c["detail"],
        "Montant (DT)": float(c["montant_total_ttc"]), "Statut": STATUTS.get(c["statut_commande"], c["statut_commande"]),
        "Avis": c["avis_note"] or "", "Délai (min)": float(c["delai"]) if c["delai"] is not None else None,
        "Règlement": MODES.get(c["mode_reglement"], "À encaisser" if c["statut_commande"] == "servie" else ""),
        "Note": c["note"] or ANNULATIONS.get(c["motif_annulation"], c["motif_annulation"] or "")} for c in hist])
    if hist:
        h2.download_button("Exporter en CSV", h.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                           file_name=f"table_{t['numero_table']}_{debut:%Y%m%d}_{min(fin, n):%Y%m%d}.csv", mime="text/csv", width="stretch")
    onglets = st.tabs(["Commandes", f"Appels ({len(ap)})", f"Avis ({len(avis)})"])
    with onglets[0]:
        if not hist:
            st.caption("Aucune commande sur la période.")
        else:
            lignes_h = [[f"{c['date_heure_commande']:%d/%m %H:%M}",
                         badge(STATUTS.get(c["statut_commande"], c["statut_commande"]), *BADGES.get(c["statut_commande"], ("#F1F5F9", "#334155"))),
                         e(c["detail"]), f"{float(c['montant_total_ttc']):,.3f}".replace(",", " ").replace(".", ",")] for c in hist[:100]]
            st.markdown(tableau_html(["Heure", "Statut", "Articles", "Montant (DT)"], lignes_h, droite=(3,),
                                     note=("Les 100 commandes les plus récentes. " if len(hist) > 100 else "")
                                          + "L'export CSV ajoute le règlement, le délai, l'avis et la note de chaque commande."),
                        unsafe_allow_html=True)
    with onglets[1]:
        if not ap:
            st.caption("Aucun appel détaillé sur la période. Les appels des données historiques sont comptés dans le tableau, sans ce détail.")
        else:
            st.markdown(tableau_html(["Heure", "Motif", "Pris en charge", "Attente (min)"],
                                     [[f"{a['date_heure_appel']:%d/%m %H:%M}", MOTIFS.get(a["motif"], a["motif"]),
                                       f"{a['date_heure_prise']:%H:%M}" if a["date_heure_prise"] else "–",
                                       nombre(a["attente"]) if a["attente"] is not None else "–"] for a in ap], droite=(3,)),
                        unsafe_allow_html=True)
    with onglets[2]:
        if not avis:
            st.caption("Aucun avis sur la période. Les clients notent leur commande une fois servie.")
        else:
            moy = sum(a["note"] for a in avis) / len(avis)
            st.markdown(f'<div class="titre" style="font-size:20px">{nombre(moy)} / 5 <span style="font-size:14px;color:{GRIS};font-weight:600">'
                        f'· {len(avis)} avis</span></div>', unsafe_allow_html=True)
            for a in avis:
                st.markdown(f"""<div style="border-bottom:1px solid #EEF2F8;padding:8px 0"><div style="display:flex;justify-content:space-between;gap:8px"><span style="color:#F59E0B;font-size:18px">{"★" * a["note"]}<span style="color:#CBD5E1">{"★" * (5 - a["note"])}</span></span>
                  <span style="font-size:13px;color:{GRIS}">{a['date_heure']:%d/%m/%Y %H:%M} · {a['commande_id']}</span></div>
                  <div style="margin-top:4px">{e(a['commentaire']) if a['commentaire'] else f'<span style="color:{GRIS}">Sans commentaire</span>'}</div></div>""",
                            unsafe_allow_html=True)
