# -*- coding: utf-8 -*-
"""Pilotage ML (espace MenuScan, rôle menuscan ; T8.2) : registre des modèles, décision du jalon J8,
fraîcheur des résultats, historique des copies depuis l'entrepôt et, depuis la tâche 13 des nouvelles fonctions,
suivi de la dérive du modèle (AUC glissante sur 3 mois, PSI des variables ; migration 022)."""
import re

import altair as alt
import pandas as pd
import streamlit as st

from commun import db
from commun.theme import BLEU, GRIS, badge, e, kpis, tableau_html

u = st.session_state.get("utilisateur")
if not u or u["role"] != "menuscan":
    st.warning("Page réservée à l'équipe MenuScan.")
    st.stop()


def nombre(x, d=3):
    return "–" if x is None or pd.isna(x) else f"{float(x):,.{d}f}".replace(",", " ").replace(".", ",")


st.markdown('<div class="titre" style="font-size:32px">Pilotage ML</div>'
            f'<div style="color:{GRIS}">Performance des modèles, décision du jalon J8, suivi de la dérive et fraîcheur des copies.</div>',
            unsafe_allow_html=True)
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
      ("Modèle en service", auc.version, auc.algorithme, None),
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

STATUTS = {"Conforme": ("#DCFCE7", "#166534"), "À surveiller": ("#FEF3C7", "#92400E"),
           "Revue à avancer": ("#FEE2E2", "#B91C1C"), "Non calculable": ("#F1F5F9", "#475569")}
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
suivi = pd.DataFrame(db.suivi_derive())
gauche, droite = st.columns([1.6, 1], gap="medium")
# Indicateur K24 du référentiel des KPI (AJ-2).
with gauche, st.container(key="carte_auc"):
    if suivi.empty:
        st.markdown('<div class="titre" style="font-size:21px">AUC glissante sur 3 mois</div>', unsafe_allow_html=True)
        st.info("Suivi de la dérive pas encore copié : lancer le scoring de nuit puis `python 02_oltp/copier_resultats_ml.py`.")
    else:
        suivi["mois"] = pd.to_datetime(suivi.mois_observe)
        suivi["etiquette"] = [f"{m:%m/%y}" for m in suivi.mois]
        for c in ("auc_mois", "auc_glissante", "bas_95", "haut_95", "seuil"):
            suivi[c] = pd.to_numeric(suivi[c])
        dernier = suivi.dropna(subset=["auc_glissante"]).iloc[-1]
        fond, texte = STATUTS[dernier.statut]
        st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:center">'
                    f'<div class="titre" style="font-size:21px">AUC glissante sur 3 mois</div>{badge(dernier.statut, fond, texte)}</div>',
                    unsafe_allow_html=True)
        seuil = float(dernier.seuil)
        ordre = suivi.etiquette.tolist()
        x = alt.X("etiquette:N", sort=ordre, title=None, axis=alt.Axis(labelAngle=0))
        y = alt.Y("auc_glissante:Q", title=None, scale=alt.Scale(domain=[0.5, 1.0]), axis=alt.Axis(labelExpr="replace(format(datum.value, '.2f'), '.', ',')", labelPadding=6))
        aide = [alt.Tooltip("etiquette:N", title="Fin de fenêtre"), alt.Tooltip("auc_glissante:Q", title="AUC 3 mois", format=".3f"),
                alt.Tooltip("bas_95:Q", title="Bas 95 %", format=".3f"), alt.Tooltip("haut_95:Q", title="Haut 95 %", format=".3f"),
                alt.Tooltip("resiliations_fenetre:Q", title="Résiliations"), alt.Tooltip("statut:N", title="Statut")]
        base = alt.Chart(suivi.dropna(subset=["auc_glissante"]))
        bande = base.mark_area(opacity=0.18, color=BLEU).encode(x=x, y=alt.Y("bas_95:Q", scale=alt.Scale(domain=[0.5, 1.0])), y2="haut_95:Q")
        ligne = base.mark_line(color=BLEU, strokeWidth=3).encode(x=x, y=y)
        points = base.mark_circle(color=BLEU, size=70, opacity=1).encode(x=x, y=y, tooltip=aide)
        axe = alt.Chart(suivi).mark_point(opacity=0).encode(x=x)          # garde les mois sans AUC glissante sur l'axe
        regle = alt.Chart(pd.DataFrame({"y": [seuil]})).mark_rule(strokeDash=[6, 4], color="#B91C1C").encode(y="y:Q")
        legende = alt.Chart(pd.DataFrame({"y": [seuil], "t": [f"seuil {seuil:.2f}".replace(".", ",")]})).mark_text(
            align="left", dx=4, dy=12, color="#B91C1C", fontSize=12).encode(y="y:Q", text="t:N", x=alt.value(0))
        st.altair_chart((axe + bande + regle + legende + ligne + points).properties(height=260, padding={"left": 8, "top": 6}), width="stretch")
        st.markdown(f'<div style="color:{GRIS};font-size:13px">Chaque point met en commun 3 mois de test '
                    f'({int(suivi.resiliations_fenetre.min())} à {int(suivi.resiliations_fenetre.max())} résiliations), '
                    'avec son intervalle à 95 % en bleu clair. Alerte si l\'AUC passe sous le seuil deux mois de suite : '
                    'avancer la revue de juillet 2027.'
                    + (' Les mois sans résiliation le mois suivant n\'ont pas d\'AUC propre ('
                       + ", ".join(suivi.loc[suivi.resiliations == 0, "etiquette"]) + ').' if (suivi.resiliations == 0).any() else '')
                    + '</div>', unsafe_allow_html=True)

with droite, st.container(key="carte_copies"):
    st.markdown('<div class="titre" style="font-size:21px;margin-bottom:6px">Historique des copies</div>', unsafe_allow_html=True)
    lignes = [[f"{c.copie_le:%d/%m %H:%M}", f"{c.publie_le:%d/%m %H:%M}", f"{int(c.tables or 0)}",
               badge("OK", "#DCFCE7", "#166534") if (c.scores or 0) > 0 else badge("Vide", "#FEE2E2", "#B91C1C")]
              for c in copies.head(6).itertuples()]
    st.markdown(tableau_html(["Copiée le", "Publiée le", "Tables", "État"], lignes, droite=(2,),
                             note="La chaîne Airflow rescore chaque nuit avec le modèle validé, recalcule la dérive, puis copie "
                                  "les résultats dans l'application."), unsafe_allow_html=True)

# Indicateur K25 du référentiel des KPI (AJ-2).
# Dérive des variables (PSI) : pas dans la maquette, ajoutée pour expliquer une baisse de l'AUC le jour où elle arrive
LIBELLES = {"sessions_table_jour_1m": "Sessions par table et par jour (1 mois)", "sessions_table_jour_3m": "Sessions par table et par jour (3 mois)",
            "log_tendance_usage": "Tendance de l'usage (3 mois contre les 3 précédents)", "taux_commande_3m": "Taux de commande (3 mois)",
            "sans_commande_table": "Sans commande à table", "tickets_3m": "Tickets de support (3 mois)",
            "tickets_2_ou_plus": "2 tickets ou plus", "satisfaction_6m": "Satisfaction du support (6 mois)", "sans_note": "Sans note de support",
            "part_factures_retard_6m": "Part des factures en retard (6 mois)", "a_facture_retard_6m": "Au moins une facture en retard",
            "anciennete_mois": "Ancienneté (mois)", "mrr_ht": "Abonnement mensuel HT", "nb_tables": "Nombre de tables",
            "echeance_annuelle": "Échéance annuelle ce mois", "facturation_mensuelle": "Facturation mensuelle", "formule": "Formule",
            "type_etablissement": "Type d'établissement", "region": "Région", "type_canal": "Canal d'acquisition"}
NIVEAUX = {"stable": ("#DCFCE7", "#166534"), "modérée": ("#FEF3C7", "#92400E"), "forte": ("#FEE2E2", "#B91C1C")}
derive = pd.DataFrame(db.derive_variables())
if not derive.empty:
    derive["mois"] = pd.to_datetime(derive.mois_observe)
    derive["psi"] = pd.to_numeric(derive.psi)
    fin = derive.mois.max()
    avant = fin - pd.DateOffset(months=6)
    d = derive[derive.mois == fin].set_index("variable")
    p6 = derive[derive.mois == avant].set_index("variable")["psi"]
    d = d.assign(psi_avant=p6.reindex(d.index)).sort_values("psi", ascending=False)
    with st.container(key="carte_derive"):
        n_fortes = int((d.niveau == "forte").sum())
        st.markdown('<div class="titre" style="font-size:21px;margin-bottom:6px">Dérive des variables du modèle</div>'
                    f'<div style="color:{GRIS};margin-bottom:6px">{MOIS[fin.month - 1]} {fin:%Y} comparé à l\'apprentissage (2024-2025) : '
                    f'{n_fortes} variable{"s" if n_fortes > 1 else ""} en dérive forte.</div>', unsafe_allow_html=True)
        def psi_txt(v):
            return "–" if pd.isna(v) else f"{v:.3f}".replace(".", ",")
        lignes = [[e(LIBELLES.get(v, v)), psi_txt(r.psi_avant), psi_txt(r.psi), badge(r.niveau.capitalize(), *NIVEAUX[r.niveau])]
                  for v, r in d.head(8).iterrows()]
        st.markdown(tableau_html(["Variable", f"PSI {MOIS[avant.month - 1]} {avant:%Y}", f"PSI {MOIS[fin.month - 1]} {fin:%Y}", "Niveau"],
                                 lignes, droite=(1, 2),
                                 note="PSI (indice de stabilité) : moins de 0,10 stable, 0,10 à 0,25 dérive modérée, plus de 0,25 forte. "
                                      "Les 8 variables les plus décalées. Une dérive forte n'est pas une panne : l'ancienneté augmente "
                                      "mécaniquement avec l'âge du parc. Elle dit où regarder si l'AUC baisse."), unsafe_allow_html=True)

# Indicateur K26 du référentiel des KPI (AJ-2).
# Groupe témoin (amélioration A4, PO-13) : 20 % des alertes tirées chaque mois, à ne pas appeler (migration 023)
mesure = pd.DataFrame(db.mesure_temoin())
if not mesure.empty:
    ens = mesure[mesure.mois_observe.isna()].iloc[0]
    def pc(x):
        return "–" if x is None or pd.isna(x) else f"{100 * float(x):.1f} %".replace(".", ",")
    def pts(x):
        return "–" if x is None or pd.isna(x) else f"{float(x):+.1f}".replace(".", ",")
    contient_zero = float(ens.bas_95) <= 0 <= float(ens.haut_95)
    with st.container(key="carte_temoin"):
        st.markdown('<div style="display:flex;justify-content:space-between;align-items:center">'
                    '<div class="titre" style="font-size:21px">Groupe témoin des alertes</div>'
                    f'{badge("Campagne simulée", "#EDE9FE", "#6D28D9")}</div>'
                    f'<div style="color:{GRIS};margin-bottom:6px">Chaque mois, 20 % des alertes sont tirées au hasard et ne sont pas '
                    f'appelées. {e(ens.periode)} : résiliation le mois suivant, alertes contactées contre témoins.</div>',
                    unsafe_allow_html=True)
        lignes = [["Alertes contactées (simulé)", str(int(ens.alertes_contact)), str(int(ens.resiliations_contact)), pc(ens.taux_contact)],
                  ["Groupe témoin (non appelé)", str(int(ens.alertes_temoin)), str(int(ens.resiliations_temoin)), pc(ens.taux_temoin)]]
        st.markdown(tableau_html(["Groupe", "Alertes", "Résiliations le mois suivant", "Taux"], lignes, droite=(1, 2, 3),
                                 note=f"Écart témoin − contactées : {pts(ens.ecart_points)} point{'s' if abs(float(ens.ecart_points)) >= 2 else ''}, intervalle à 95 % de "
                                      f"{pts(ens.bas_95)} à {pts(ens.haut_95)} (bootstrap par établissement). "
                                      + ("L'intervalle contient zéro : aucun effet mesurable des appels. "
                                         if contient_zero else "L'intervalle exclut zéro. ")
                                      + "Campagne simulée : le jeu de données n'a pas de contacts passés, on fait comme si toutes les "
                                        "alertes hors témoin avaient été appelées, et le générateur n'a injecté aucun effet des appels. "
                                        "La méthode est prête pour de vrais contacts ; avec environ 5 témoins par mois, il faudra "
                                        "plusieurs mois pour conclure."), unsafe_allow_html=True)

# Indicateur K27 du référentiel des KPI (AJ-2).
# Test A/B de « Souvent pris avec » côté client (amélioration B5, migration 024)
ab = pd.DataFrame(db.mesure_ab())
if not ab.empty:
    a_, b_ = ab[ab.groupe == "A"].iloc[0], ab[ab.groupe == "B"].iloc[0]
    zero = float(a_.bas_95) <= 0 <= float(a_.haut_95)
    with st.container(key="carte_ab"):
        st.markdown('<div style="display:flex;justify-content:space-between;align-items:center">'
                    '<div class="titre" style="font-size:21px">Test A/B des suggestions côté client</div>'
                    f'{badge("Campagne simulée", "#EDE9FE", "#6D28D9")}</div>'
                    f'<div style="color:{GRIS};margin-bottom:6px">Tables des établissements Pro tirées en deux groupes : B voit « Souvent '
                    'pris avec » sur la fiche du plat, A ne le voit pas. Parmi les commandes qui contiennent un plat ayant des '
                    'suggestions, part de celles qui contiennent aussi un plat suggéré (commandes de 2026).</div>', unsafe_allow_html=True)
        def pc1(x):
            return f"{100 * float(x):.1f} %".replace(".", ",")
        lignes = [["A · sans suggestion (témoin)", str(int(a_.tables)), f"{int(a_.commandes):,}".replace(",", " "), f"{int(a_.prises):,}".replace(",", " "), pc1(a_.taux)],
                  ["B · avec « Souvent pris avec »", str(int(b_.tables)), f"{int(b_.commandes):,}".replace(",", " "), f"{int(b_.prises):,}".replace(",", " "), pc1(b_.taux)]]
        ec = lambda x: f"{float(x):+.1f}".replace(".", ",")
        st.markdown(tableau_html(["Groupe", "Tables", "Commandes", "Avec un plat suggéré", "Taux de prise"], lignes, droite=(1, 2, 3, 4),
                                 note=f"Écart B − A : {ec(a_.ecart_points)} point{'s' if abs(float(a_.ecart_points)) >= 2 else ''}, "
                                      f"intervalle à 95 % de {ec(a_.bas_95)} à {ec(a_.haut_95)} (bootstrap par table). "
                                      + ("L'intervalle contient zéro : pas d'effet mesurable. " if zero else "L'intervalle exclut zéro. ")
                                      + "Campagne simulée : aucune table n'a vu de suggestion dans l'historique, l'écart reflète le seul "
                                        "hasard du tirage. La même mesure s'appliquera aux commandes passées après la mise en service du test."),
                    unsafe_allow_html=True)

# Ajout AJ-1 (PO-A1) : échecs de la chaîne de nuit signalés par Airflow (outils/signaler_echec.py, migration 025)
echecs = db.journal_chaine(10)
with st.container(key="carte_chaine"):
    st.markdown('<div style="display:flex;justify-content:space-between;align-items:center">'
                '<div class="titre" style="font-size:21px">Chaîne de nuit : échecs signalés</div>'
                + (badge("Aucun échec", "#DCFCE7", "#166534") if not echecs else badge(f"{len(echecs)} échec(s)", "#FEE2E2", "#B91C1C"))
                + '</div>', unsafe_allow_html=True)
    if echecs:
        lignes = [[f"{x['date_heure']:%d/%m/%Y %H:%M}", e(x["tache"]), e(x["execution"] or "–"), e(x["message"][:160])] for x in echecs]
        st.markdown(tableau_html(["Date", "Tâche", "Exécution", "Message"], lignes,
                                 note="Écrit par Airflow à l'échec définitif d'une tâche, après ses reprises ; aussi dans "
                                      "06_orchestration/logs/echecs_chaine.log. La remise à zéro de la démo en ligne a son propre "
                                      "contrôle (badge du README)."), unsafe_allow_html=True)
    else:
        st.caption("Aucun échec signalé par la chaîne Airflow. Combiné à la date de la dernière copie (en haut de page), "
                   "cela dit si la chaîne de nuit a bien tourné.")
