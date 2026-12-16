# -*- coding: utf-8 -*-
"""Clôture de la journée (gérant, lot 3) : encaissements par mode de règlement, commandes servies et annulées,
tables encore à encaisser, appels, avis, ruptures et ventes par article avec la marge quand le coût de revient est saisi.
Le bilan est borné à maintenant : le jeu simulé contient des commandes datées après aujourd'hui."""
from datetime import timedelta

import pandas as pd
import streamlit as st

from commun import db
from commun.theme import GRIS, e, kpis, pl, prix, tableau_html

MODES = {"especes": "Espèces", "carte_bancaire": "Carte bancaire", "ticket_restaurant": "Ticket restaurant"}
MOTIFS = {"article_indisponible": "Article indisponible", "client_parti": "Client parti", "erreur_commande": "Erreur de commande"}

u = st.session_state.get("utilisateur")
if not u or u["role"] != "gerant":
    st.warning("Page réservée au gérant.")
    st.stop()
etab = u["etablissement_id"]
n = db.maintenant()


def dt(x, d=3):
    """Nombre à la française (virgule, espace des milliers), tiret si vide."""
    return "–" if x is None or pd.isna(x) else f"{float(x):,.{d}f}".replace(",", " ").replace(".", ",")


# Maquette Gérant 5 (tâche 12 bis) : journée et export en haut à droite, 4 indicateurs, bandeau des tables à encaisser,
# encaissements par mode et service côte à côte, ventes par article avec prix, coût unitaire et marge.
c1, c2, c3 = st.columns([3, 1.1, 1.3], vertical_alignment="bottom")
c1.markdown(f'<div class="titre" style="font-size:32px">Clôture de la journée</div>'
            f'<div style="color:{GRIS}">{e(u["nom_etablissement"])} · bilan d\'une journée : encaissements, service et ventes par article</div>',
            unsafe_allow_html=True)
jour = c2.date_input("Journée", value=n.date(), max_value=n.date(), min_value=n.date() - timedelta(days=730), format="DD/MM/YYYY")
if jour == n.date():
    st.caption(f"Journée en cours : bilan arrêté à {n:%H:%M}. Il se complète au fil du service.")

r = db.cloture(etab, jour)
k = r["commandes"]
encaisse = sum(float(x["montant"]) for x in r["reglements"])
motifs = ", ".join(MOTIFS.get(x["motif"], x["motif"]).lower() for x in r["annulations"])
kpis([("Encaissé", prix(encaisse), pl(sum(x["n"] for x in r["reglements"]), "commande réglée", "commandes réglées"), None),
      ("Chiffre servi", prix(k["chiffre"]), pl(k["servies"], "commande servie", "commandes servies"), None),
      ("Panier moyen", prix(float(k["chiffre"]) / k["servies"]) if k["servies"] else "–", "par commande servie", None),
      ("Annulées", str(k["annulees"]), (f"{motifs} · {prix(k['montant_annule'])}" if k["annulees"] else "aucune"), "#B91C1C" if k["annulees"] else None)], 190)


def ouvrir(table_id):
    st.session_state.table_ouverte = table_id  # la fenêtre de la table s'ouvre sur le tableau de bord
    st.switch_page("vues/tableau.py")


if r["a_encaisser"]:
    total = sum(float(x["montant"]) for x in r["a_encaisser"])
    nb = len(r["a_encaisser"])
    with st.container(key="bandeau_encaisser"):
        b1, b2 = st.columns([4, 1.3], vertical_alignment="center")
        b1.markdown(f'<span style="font-weight:800;color:#5B21B6">{pl(nb, "table à encaisser", "tables à encaisser")} :</span> '
                    + " · ".join(f"T{x['numero_table']} · {prix(x['montant'])} servis à {x['servie_a']:%H h %M}" for x in r["a_encaisser"][:3])
                    + (f" et {nb - 3} autres" if nb > 3 else "") + ", non réglés.", unsafe_allow_html=True)
        if jour == n.date():
            b2.button(f"Ouvrir T{r['a_encaisser'][0]['numero_table']} →", key="ouvrir_enc", type="tertiary", width="stretch",
                      on_click=ouvrir, args=(r["a_encaisser"][0]["table_id"],))

g, d = st.columns([1.35, 1], gap="medium")
with g.container(key="carte_modes"):
    st.markdown('<div class="titre" style="font-size:21px;margin-bottom:6px">Encaissements par mode de règlement</div>', unsafe_allow_html=True)
    if r["reglements"]:
        lignes = [[MODES.get(x["mode_reglement"], x["mode_reglement"] or "–"), x["n"], dt(x["montant"]),
                   f"{100 * float(x['montant']) / encaisse:.1f} %".replace(".", ",")] for x in r["reglements"]]
        st.markdown(tableau_html(["Mode", "Commandes", "Montant (DT)", "Part"], lignes, droite=(1, 2, 3),
                                 total=["Total", sum(x["n"] for x in r["reglements"]), dt(encaisse), "100,0 %"],
                                 note="« Encaissé » compte les règlements du jour (une addition partagée compte dans chaque mode) ; "
                                      "« Chiffre servi » compte les commandes servies du jour, réglées ou non."), unsafe_allow_html=True)
    else:
        st.caption("Aucun règlement ce jour-là.")
with d.container(key="carte_service"):
    st.markdown('<div class="titre" style="font-size:21px;margin-bottom:6px">Service</div>', unsafe_allow_html=True)
    ap, av = r["appels"], r["avis"]
    lignes = [("Délai moyen de service", f"{dt(k['delai'], 1)} min" if k["delai"] is not None else "–"),
              ("Appels", f"{ap['n']}" + (f" · prise en charge en {dt(ap['attente'], 1)} min" if ap["attente"] is not None else "")),
              ("Avis", f"{av['n']}" + (f" · moyenne {dt(av['moyenne'], 1)} / 5" if av["moyenne"] is not None else "")),
              ("Ruptures du jour", ", ".join(x["nom_article"] for x in r["ruptures"]) or "aucune"),
              ("Annulations", ", ".join(f"{MOTIFS.get(x['motif'], x['motif'])} ({x['n']})" for x in r["annulations"]) or "aucune"),
              ("Commandes en cours" + (" à la clôture" if jour < n.date() else ""), str(k["en_cours"]))]
    st.markdown("".join(f'<div style="display:flex;justify-content:space-between;gap:12px;padding:9px 0;border-bottom:1px solid #EEF2F8">'
                        f'<span style="color:#334155">{a}</span><span style="text-align:right;font-weight:700">{e(b)}</span></div>'
                        for a, b in lignes), unsafe_allow_html=True)
    if jour < n.date():
        st.caption("Le détail des appels et des avis n'existe que pour l'activité passée par l'application.")

v = None
with st.container(key="carte_ventes_art"):
    st.markdown('<div class="titre" style="font-size:21px;margin-bottom:6px">Ventes par article</div>', unsafe_allow_html=True)
    if not r["ventes"]:
        st.caption("Aucune commande servie ce jour-là.")
    else:
        v = pd.DataFrame([{"Article": x["nom_article"], "Catégorie": x["nom_categorie"], "Quantité": int(x["quantite"]),
                           "Chiffre (DT)": float(x["montant"]),
                           "Coût (DT)": float(x["cout"]) if x["cout"] is not None else None,
                           "Marge (DT)": float(x["montant"]) - float(x["cout"]) if x["cout"] is not None else None} for x in r["ventes"]])
        lignes = [[e(x["nom_article"]), int(x["quantite"]), dt(float(x["montant"]) / int(x["quantite"])), dt(x["montant"]),
                   dt(x["cout_revient"]) if x["cout_revient"] is not None else '<span style="color:#475569">non saisi</span>',
                   dt(float(x["montant"]) - float(x["cout"])) if x["cout"] is not None else "–"] for x in r["ventes"]]
        connus = v["Coût (DT)"].notna()
        marge, ca = v.loc[connus, "Marge (DT)"].sum(), v["Chiffre (DT)"].sum()
        ca_connu = v.loc[connus, "Chiffre (DT)"].sum()
        if connus.all():
            note = "Marge calculée sur tous les articles : coûts de revient saisis dans la page Menu."
        elif connus.any():
            note = (f"Marge sur {int(connus.sum())} articles sur {len(v)} ({100 * ca_connu / ca:.0f} % du chiffre) : "
                    "le coût de revient des autres n'est pas saisi (page Menu, bouton « Saisir le coût »).")
        else:
            note = "Aucun coût de revient saisi : la marge s'affichera dès qu'un coût est renseigné dans la page Menu."
        st.markdown(tableau_html(["Article", "Quantité", "Prix (DT)", "Chiffre (DT)", "Coût unitaire (DT)", "Marge (DT)"], lignes,
                                 droite=(1, 2, 3, 4, 5), total=["Total", int(v["Quantité"].sum()), "", dt(ca), "", dt(marge) if connus.any() else "–"],
                                 note=note), unsafe_allow_html=True)

resume = pd.DataFrame([{"Indicateur": a, "Valeur": b} for a, b in [
    ("Journée", f"{jour:%d/%m/%Y}"), ("Encaissé (DT)", dt(encaisse)), ("Chiffre servi (DT)", dt(k["chiffre"])),
    ("Commandes servies", k["servies"]), ("Commandes annulées", k["annulees"]),
    ("Reste à encaisser (DT)", dt(sum(float(x["montant"]) for x in r["a_encaisser"]))),
    *[(f"Encaissé {MODES.get(x['mode_reglement'], x['mode_reglement'])} (DT)", dt(x["montant"])) for x in r["reglements"]]]])
contenu = resume.to_csv(index=False, sep=";") + ("\n" + v.to_csv(index=False, sep=";", decimal=",") if v is not None else "")
c3.download_button("Exporter la clôture (CSV)", contenu.encode("utf-8-sig"), file_name=f"cloture_{etab}_{jour:%Y%m%d}.csv",
                   mime="text/csv", type="primary", width="stretch")
