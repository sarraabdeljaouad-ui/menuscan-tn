# -*- coding: utf-8 -*-
"""Vue 360 établissement (rôle menuscan, évolutions 2.2 de la version 2, écran E1, migrations 013 et 014).

Tout ce que le succès client doit savoir avant d'appeler un gérant, sur une page : score de résiliation et ses facteurs,
usage du menu, factures, support, historique de la relation, puis le journal des contacts.
Les indicateurs sont des copies de l'entrepôt (modèles dbt app_vue360_*, règle R1) : même calcul que Power BI.
Le journal des contacts remplace le suivi dans le fichier exporté (procédure MS-DATA-PRC-001, section 6).
"""
from datetime import timedelta

import pandas as pd
import streamlit as st

from commun import db
from commun.theme import BLEU, GRIS, MARINE, e, kpis, pl

u = st.session_state.get("utilisateur")
if not u or u["role"] != "menuscan":
    st.warning("Page réservée à l'équipe MenuScan.")
    st.stop()

ROUGE, VERT = "#B91C1C", "#15803D"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
MOIS_COURT = ["Janv.", "Févr.", "Mars", "Avr.", "Mai", "Juin", "Juil.", "Août", "Sept.", "Oct.", "Nov.", "Déc."]
PROCEDURE = ("https://github.com/sarraabdeljaouad-ui/menuscan-tn/blob/main/docs/3-Exploitation/"
             "Procedure%20de%20contact%20des%20etablissements%20a%20risque.pdf")
# Procédure MS-DATA-PRC-001, section 5 : message selon le premier facteur sur lequel un appel peut agir.
# Les facteurs structurels (ancienneté, montant, taille, facturation mensuelle...) ne se corrigent pas par un appel.
MESSAGES = {
    "Retards de paiement": ("Vérifier le moyen de paiement, proposer un échéancier avec la finance et rappeler la date "
                            "de la prochaine facture. Transmettre le jour même à la finance.", "finance"),
    "Échéance de l'engagement annuel": ("Appeler avant l'échéance, faire le bilan de l'année (sessions, commandes) "
                                        "et présenter le renouvellement.", None),
    "Tickets de support": ("Reprendre chaque ticket, vérifier que le problème est résolu et escalader à la technique "
                           "si besoin.", "technique"),
    "Satisfaction support": ("Reprendre chaque ticket, vérifier que le problème est résolu et escalader à la technique "
                             "si besoin.", "technique"),
    "Usage du menu": ("Proposer une séance de prise en main, vérifier l'état et l'emplacement des QR codes, rappeler "
                      "les fonctions utiles au service.", None),
    "Commande à table": ("Proposer une séance de prise en main, vérifier l'état et l'emplacement des QR codes, rappeler "
                         "les fonctions utiles au service.", None),
}
TYPES = {"ticket": ("Ticket", ROUGE), "facture": ("Facture", ROUGE), "formule": ("Formule", BLEU),
         "signature": ("Signature", VERT), "resiliation": ("Résiliation", ROUGE), "contact": ("Contact", MARINE)}


def nombre(x, d):
    return "–" if x is None or pd.isna(x) else f"{float(x):,.{d}f}".replace(",", " ").replace(".", ",")


def pct(x, d=1):
    return "–" if x is None or pd.isna(x) else f"{100 * float(x):.{d}f} %".replace(".", ",")


def date_fr(d):
    return f"{d:%d/%m/%Y}" if d else "–"


def couleur(mauvais):
    """Sous-titre en rouge quand l'établissement fait moins bien que le parc, sinon gris."""
    return ROUGE if mauvais else None


# ---------- Choix de l'établissement ----------
liste = db.vue360_liste()
st.page_link("vues/risques.py", label="Établissements à risque", icon=":material/arrow_back:")
if not liste:
    st.markdown('<div class="titre" style="font-size:32px">Vue 360 établissement</div>', unsafe_allow_html=True)
    st.info("Aucun indicateur copié. Lancer `python 05_dbt/lancer_dbt.py build`, puis `python 02_oltp/copier_resultats_ml.py`.")
    st.stop()
ids = [r["etablissement_id"] for r in liste]
noms = {r["etablissement_id"]: r for r in liste}


def libelle(i):
    r = noms[i]
    suite = " · alerte" if r["alerte"] else (" · résilié" if r["statut_etablissement"] == "resilie" else "")
    return f"{r['nom_etablissement']} · {r['ville']} ({i}){suite}"


demande = st.session_state.pop("vue360_ouvrir", None)  # établissement choisi dans la page Établissements à risque
if demande in ids:
    st.session_state.vue360_etab = demande
if st.session_state.get("vue360_etab") not in ids:
    st.session_state.vue360_etab = ids[0]
choix = st.selectbox("Établissement", ids, format_func=libelle, key="vue360_etab",
                     help="Les établissements en alerte d'abord, puis du plus au moins risqué.")
v = db.vue360(choix)

# ---------- En-tête : identité et score ----------
signe = v["date_signature"]
sous_titre = [f"Formule {e(v['formule_actuelle'] or '–')} ({nombre(v['prix_mensuel_ht'], 0)} DT HT par mois, "
              f"facturation {e(v['periodicite_facturation'] or '–')})",
              f"client depuis {MOIS[signe.month - 1]} {signe.year}" if signe else None,
              f"gérant : {e(v['gerant_prenom'] or '–')}",
              pl(v["nb_tables"] or 0, "table")]
if v["statut_etablissement"] == "resilie":
    sous_titre.append(f'<b style="color:{ROUGE}">résilié le {date_fr(v["date_resiliation"])}</b>')
# Évolution depuis le mois précédent (évolutions 2.2, amélioration A2, migration 015)
evol, bond = ("", False)
if v["probabilite"] is not None:
    evol, bond = db.evolution_score(v["probabilite"], v["probabilite_precedente"], v["alerte"], v["alerte_precedente"])
    if v["probabilite_precedente"] is not None:
        evol = f'{evol} (mois précédent : {pct(v["probabilite_precedente"])})'
ligne_evol = (f'<div style="font-size:13px;margin-top:2px;color:{ROUGE if bond else GRIS};font-weight:{600 if bond else 400}">'
              f'{e(evol)}</div>') if evol else ""
if v["probabilite"] is not None and v["alerte"]:
    carte = (f'<div style="background:#FEF3C7;border:1px solid #FCD34D;border-radius:18px;padding:14px 18px">'
             f'<div style="font-size:12px;font-weight:700;color:#92400E;letter-spacing:.03em">ALERTE · 10 % LES PLUS À RISQUE</div>'
             f'<div class="titre" style="font-size:30px;color:#422006">{pct(v["probabilite"])} de risque</div>'
             f'<div style="font-size:13px;color:#92400E">de résiliation le mois prochain (K19)</div>{ligne_evol}'
             + (f'<div style="margin-top:6px;font-size:13px;font-weight:700;color:#6D28D9">Groupe témoin ce mois-ci : ne pas appeler</div>'
                if v["groupe"] == "temoin" else '') + '</div>')
elif v["probabilite"] is not None:
    carte = (f'<div style="background:#FFFFFF;border:1px solid #E2E8F5;border-radius:18px;padding:14px 18px">'
             f'<div style="font-size:12px;font-weight:700;color:{GRIS};letter-spacing:.03em">RISQUE DE RÉSILIATION (K19)</div>'
             f'<div class="titre" style="font-size:30px;color:{MARINE}">{pct(v["probabilite"])}</div>'
             f'<div style="font-size:13px;color:{GRIS}">rang {v["rang"]} dans le parc · pas en alerte</div>{ligne_evol}</div>')
else:
    carte = (f'<div style="background:#F1F5F9;border-radius:18px;padding:14px 18px;color:{GRIS};font-size:14px">'
             f'Pas de score : seuls les établissements en service au dernier mois sont scorés.</div>')
c1, c2 = st.columns([2.3, 1], vertical_alignment="center")
c1.markdown(f'<div class="titre" style="font-size:clamp(26px, 5vw, 36px)">{e(v["nom_etablissement"])} · {e(v["ville"])}</div>'
            f'<div style="color:{GRIS}">{" · ".join(x for x in sous_titre if x)}</div>', unsafe_allow_html=True)
c2.markdown(carte, unsafe_allow_html=True)

facteurs = [f for f in (v["facteur_1"], v["facteur_2"], v["facteur_3"]) if f]
if facteurs:
    puces = "".join(f'<span style="background:#FFEDD5;color:#9A3412;border-radius:999px;padding:6px 14px;font-weight:600;'
                    f'font-size:14px;margin:4px 8px 4px 0;display:inline-block">{i}. {e(f)}</span>' for i, f in enumerate(facteurs, 1))
    st.markdown(f'<div class="kpi" style="margin:14px 0"><div class="titre" style="font-size:18px;margin-bottom:6px">'
                f'Ce qui augmente le risque (modèle)</div>{puces}</div>', unsafe_allow_html=True)

# ---------- Indicateurs de la période (copiés de l'entrepôt) ----------
k13 = v["k13_taux_commande"]
items = [
    ("Sessions par table et par jour (K12)", nombre(v["k12_sessions_table_jour"], 3),
     f"parc : {nombre(v['k12_parc'], 3)}", couleur(v["k12_sessions_table_jour"] < v["k12_parc"])),
    ("Taux de commande (K13)", pct(k13) if k13 is not None else "–",
     f"formule {v['formule_actuelle']} : {pct(v['k13_parc_formule'])}" if k13 is not None
     else ("formule sans commande à table" if not v["formule_inclut_commande"] else "aucune session sous une formule avec commande"),
     couleur(k13 is not None and v["k13_parc_formule"] is not None and k13 < v["k13_parc_formule"])),
    ("Factures payées en retard (K17)",
     f"{v['factures_payees_retard']} sur {v['factures_emises']}" if v["factures_emises"] else "–",
     (pl(v["factures_impayees"], "impayée") if v["factures_impayees"] else f"parc : {pct(v['k17_taux_retard_parc'])} en retard")
     if v["factures_emises"] else ("facturation annuelle : aucune facture sur la période"
                                    if v["periodicite_facturation"] == "annuelle" else "aucune facture sur la période"),
     couleur(v["factures_impayees"] > 0 or (v["k17_taux_retard"] is not None and v["k17_taux_retard_parc"] is not None
                                             and v["k17_taux_retard"] > v["k17_taux_retard_parc"]))),
    ("Support (K18)", f"{nombre(v['k18_satisfaction'], 1)} / 5" if v["k18_satisfaction"] is not None else "–",
     (f"{pl(v['tickets'], 'ticket')} · résolution {nombre(v['k18_delai_median_h'], 0)} h" if v["k18_delai_median_h"] is not None
      else pl(v["tickets"], "ticket")) if v["tickets"] else "aucun ticket sur la période",
     couleur(v["k18_satisfaction"] is not None and v["k18_satisfaction_parc"] is not None
             and v["k18_satisfaction"] < v["k18_satisfaction_parc"])),
]
kpis(items, min_px=210)
st.markdown('<div style="height:4px"></div>', unsafe_allow_html=True)
st.caption(f"Indicateurs du {date_fr(v['date_debut'])} au {date_fr(v['date_fin'])} ({v['nb_mois']} mois), calculés par l'entrepôt "
           "comme dans Power BI. En rouge : moins bien que le parc. Satisfaction et délai : tickets résolus.")

# ---------- Usage du menu et historique ----------
g, d = st.columns([1.15, 1], gap="medium")
usage = db.vue360_usage(choix)
with g:
    haut = max([r["sessions"] for r in usage] + [1])
    barres = "".join(
        f'<div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:6px;min-width:0">'
        f'<div style="font-size:13px;color:{GRIS}">{nombre(r["sessions"], 0)}</div>'
        f'<div style="width:78%;height:{max(2, round(150 * r["sessions"] / haut))}px;background:{BLEU};border-radius:6px 6px 0 0"></div>'
        f'<div style="font-size:13px;color:{GRIS}">{MOIS_COURT[r["mois"].month - 1]}</div></div>' for r in usage)
    tendance = ""
    if len(usage) >= 2 and usage[0]["sessions"] and v["statut_etablissement"] != "resilie":
        evolution = usage[-1]["sessions"] / usage[0]["sessions"] - 1
        if abs(evolution) >= 0.10:
            tendance = (f" {'Baisse' if evolution < 0 else 'Hausse'} de {pct(abs(evolution), 0)} entre "
                        f"{MOIS[usage[0]['mois'].month - 1]} et {MOIS[usage[-1]['mois'].month - 1]}.")
    st.markdown(f'<div class="kpi"><div class="titre" style="font-size:20px">Usage du menu, {v["nb_mois"]} derniers mois</div>'
                f'<div style="display:flex;align-items:flex-end;gap:8px;height:210px;margin-top:10px;border-bottom:1px solid #E2E8F5">'
                f'{barres}</div><div style="font-size:13px;color:{GRIS};margin-top:10px">Sessions par mois (scans du QR).{tendance}</div></div>',
                unsafe_allow_html=True)

historique = db.vue360_historique(choix)
with d:
    def ligne(r):
        nom, coul = TYPES[r["type_evenement"]]
        if r["type_evenement"] in ("ticket", "formule") and not r["alerte"]:
            coul = BLEU if r["type_evenement"] == "formule" else GRIS  # rouge seulement si mal noté, non résolu ou descente
        return (f'<div style="display:grid;grid-template-columns:88px 92px 1fr;gap:8px;padding:9px 0;border-bottom:1px solid #EEF2F8;'
                f'font-size:14px"><span style="color:{GRIS}">{date_fr(r["date_evenement"])}</span>'
                f'<b style="color:{coul}">{nom}</b><span>{e(r["libelle"])}</span></div>')
    recents = historique[:6]
    st.markdown(f'<div class="kpi"><div class="titre" style="font-size:20px;margin-bottom:4px">Historique</div>'
                f'{"".join(ligne(r) for r in recents) or "<div style=color:#475569>Aucun événement.</div>"}</div>',
                unsafe_allow_html=True)
    if len(historique) > len(recents):
        with st.expander(f"Tout l'historique ({len(historique)} événements)"):
            st.markdown("".join(ligne(r) for r in historique), unsafe_allow_html=True)

# ---------- Que faire ? et journal des contacts ----------
actionnable = next((f for f in facteurs if f in MESSAGES), None)
message, service = MESSAGES.get(actionnable, (None, None))
journal = db.contacts(choix)


@st.dialog("Noter un contact", width="medium")
def fenetre_contact():
    st.caption(f"{v['nom_etablissement']} · {v['ville']} · gérant : {v['gerant_prenom'] or '–'}"
               + (f" · {v['telephone']}" if v.get("telephone") else ""))
    canal = st.pills("Canal", list(db.CANAUX_CONTACT), format_func=db.CANAUX_CONTACT.get, default="telephone",
                     key="contact_canal")
    joint = st.toggle("Gérant joint", value=True, key="contact_joint")
    suite = st.text_area("Suite donnée", key="contact_suite", max_chars=1000,
                         placeholder="Ce qui a été dit ou proposé, ce qui est convenu.")
    options = [None, *db.TRANSMIS]
    transmis = st.selectbox("Transmis à", options, index=options.index(service),
                            format_func=lambda x: "Personne" if x is None else db.TRANSMIS[x], key="contact_transmis",
                            help="Proposé d'après le premier facteur sur lequel l'appel peut agir.")
    rappel = st.checkbox("Prévoir une prochaine action", value=not joint, key="contact_rappel",
                         help="Par exemple la deuxième tentative du jour ouvré 10 si le gérant n'est pas joint.")
    date_action = st.date_input("Date", value=db.maintenant().date() + timedelta(days=7), min_value=db.maintenant().date(),
                                format="DD/MM/YYYY", key="contact_date", disabled=not rappel)
    if st.button("Enregistrer", type="primary", width="stretch"):
        try:
            db.noter_contact(choix, u["utilisateur_id"], canal or "telephone", joint, suite, transmis,
                             date_action if rappel else None)
        except ValueError as err:
            st.error(str(err))
        else:
            for k in ("contact_suite", "contact_canal", "contact_joint", "contact_transmis", "contact_rappel", "contact_date"):
                st.session_state.pop(k, None)
            st.session_state.contact_note = True
            st.rerun()


st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)
with st.container(key="carte_quefaire"):
    t1, t2, t3 = st.columns([2.4, 1, 1.25], vertical_alignment="center")
    if v["groupe"] == "temoin":
        texte = ("Établissement tiré dans le groupe témoin ce mois-ci (amélioration A4) : ne pas l'appeler, pour mesurer "
                 "l'effet des appels. Si le gérant appelle lui-même, noter le contact normalement.")
    elif v["statut_etablissement"] == "resilie":
        texte = "Établissement résilié : le journal reste consultable, un contact peut servir à préparer une reconquête."
    elif message:
        texte = f"Premier facteur sur lequel l'appel peut agir : <b>{e(actionnable)}</b>. {e(message)}"
    elif facteurs:
        texte = ("Les facteurs cités sont structurels (ils ne se corrigent pas par un appel) : faire le point sur l'usage "
                 "et la satisfaction, sans évoquer le risque.")
    else:
        texte = "Pas d'alerte : un contact peut quand même être noté (suivi courant, demande du gérant)."
    t1.markdown(f'<div class="titre" style="font-size:20px">Que faire ?</div><div style="color:{GRIS};font-size:14px">{texte} '
                "Ne jamais dire au gérant qu'il « va résilier » : c'est une probabilité.</div>", unsafe_allow_html=True)
    if t2.button("Noter un contact", icon=":material/edit_note:", width="stretch"):
        fenetre_contact()
    t3.link_button("Procédure de contact", PROCEDURE, icon=":material/description:", type="primary", width="stretch")
if st.session_state.pop("contact_note", False):
    st.toast("Contact enregistré.", icon=":material/check_circle:")

st.markdown(f'<div class="titre" style="font-size:20px;margin-top:18px">Journal des contacts</div>', unsafe_allow_html=True)
if not journal:
    st.caption("Aucun contact noté pour cet établissement.")
else:
    st.dataframe(pd.DataFrame([{
        "Date": c["date_heure"], "Canal": db.CANAUX_CONTACT.get(c["canal"], c["canal"]), "Joint": "oui" if c["joint"] else "non",
        "Suite donnée": c["suite_donnee"], "Transmis à": db.TRANSMIS.get(c["transmis_a"], "–"),
        "Prochaine action": c["prochaine_action"], "Score au contact": c["probabilite_alerte"], "Par": c["auteur"]}
        for c in journal]).style.format({"Date": lambda x: f"{x:%d/%m/%Y %H:%M}",
                                         "Prochaine action": lambda x: "–" if x is None or pd.isna(x) else f"{x:%d/%m/%Y}",
                                         "Score au contact": lambda x: pct(x)}, na_rep="–"),
        hide_index=True, width="stretch", placeholder="–",
        column_config={"Suite donnée": st.column_config.Column(width=320)})
    st.caption("Le score au contact est gardé pour la revue mensuelle : alertes contactées sous 5 jours ouvrés, gérants joints.")
