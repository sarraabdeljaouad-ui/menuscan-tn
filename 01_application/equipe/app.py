# -*- coding: utf-8 -*-
"""Application équipe MenuScan TN (back-office) : accueil public, connexion, puis écran selon le rôle
(gérant ou serveur d'un établissement ; menuscan pour l'équipe Succès client de MenuScan, migration 010).

Lancement, depuis le dossier 01_application/equipe, environnement Python activé :
    streamlit run app.py --server.port 8502
    (le port n'est pas dans .streamlit/config.toml : Streamlit Community Cloud impose 8501)
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import db, theme  # noqa: E402
from commun.theme import e  # noqa: E402

st.set_page_config(page_title="MenuScan TN · Équipe", page_icon=":material/storefront:", layout="wide")
theme.appliquer()
db.verifier_connexion()  # message clair si la base ne répond pas (Docker arrêté) ou si une migration manque

COOKIE = "menuscan_equipe"
etat = st.session_state


def poser_cookie(valeur, age):
    """Écrit le cookie de connexion dans le navigateur (Streamlit sait lire les cookies, pas les écrire)."""
    st.html(f"<script>document.cookie = '{COOKIE}={valeur}; path=/; max-age={age}; SameSite=Strict';</script>",
            unsafe_allow_javascript=True, width=1)


# Connexion gardée 30 jours sans utilisation : le cookie porte un jeton aléatoire, la base n'en garde que l'empreinte.
if etat.get("utilisateur") is None and not etat.get("deconnecte"):
    jeton = st.context.cookies.get(COOKIE)
    compte = db.compte_par_jeton(jeton)
    if compte:
        etat.utilisateur, etat.jeton, etat.cookie_a_poser = compte, jeton, jeton
# Démonstration en ligne : Streamlit Community Cloud ne transmet pas les cookies de l'application au serveur
# (le cookie est bien écrit dans le navigateur, mais st.context.cookies reste vide). Le jeton passe alors par
# l'adresse de la page (?s=…), comme pour l'application client. Seulement en démo : comptes publics, base remise à zéro
# chaque nuit. Sur le poste de travail, le cookie suffit et l'adresse reste propre.
DEMO = db.demo_en_ligne()
if DEMO and etat.get("utilisateur") is None and not etat.get("deconnecte"):
    jeton = st.query_params.get("s")
    compte = db.compte_par_jeton(jeton)
    if compte:
        etat.utilisateur, etat.jeton = compte, jeton
if etat.get("cookie_a_poser"):  # connexion ou retour sur la page : la validité de 30 jours repart de maintenant
    poser_cookie(etat.pop("cookie_a_poser"), db.DUREE_CONNEXION_JOURS * 86400)
if etat.pop("cookie_a_effacer", False):
    poser_cookie("", 0)


def deconnecter(tous=False):
    u = etat.utilisateur
    if tous:
        db.deconnecter_etablissement(u["etablissement_id"])
    else:
        db.supprimer_jeton(etat.get("jeton"))
    etat.clear()
    etat.deconnecte, etat.cookie_a_effacer = True, True  # le cookie lu au chargement de la page ne doit plus servir


u = etat.get("utilisateur")
accueil = st.Page("vues/accueil.py", title="Accueil", icon=":material/home:", default=u is None)
if u is None:
    pages = [accueil, st.Page("vues/connexion.py", title="Se connecter", icon=":material/login:", url_path="connexion")]
elif u["role"] == "menuscan":  # équipe MenuScan : aucun établissement, seulement l'espace Succès client
    # Menu latéral en sections, comme les maquettes des nouvelles fonctions (D-56)
    pages = {"Suivi des établissements": [st.Page("vues/risques.py", title="Établissements à risque", icon=":material/monitor_heart:", url_path="risques",
                     default=True),
             st.Page("vues/vue360_etablissement.py", title="Vue 360 établissement", icon=":material/contact_page:",
                     url_path="vue-360"),  # nouvelles fonctions (écran E1)
             st.Page("vues/pilotage_ml.py", title="Pilotage ML", icon=":material/model_training:", url_path="pilotage-ml")]}
    with st.sidebar:
        st.markdown(f"""<div style="background:rgba(255,255,255,.1);border-radius:16px;padding:12px 14px;font-size:14px;margin-top:8px">
          <b>MenuScan TN</b><br><span style="color:#C7D7F5">Succès client · {e(u['identifiant'])}</span></div>""", unsafe_allow_html=True)
        st.button("Se déconnecter", icon=":material/logout:", width="stretch", on_click=deconnecter)
else:
    titre = "Tableau de bord" if u["role"] == "gerant" else "Service"
    pages = [st.Page("vues/tableau.py", title=titre, icon=":material/dashboard:" if u["role"] == "gerant" else ":material/room_service:",
                     url_path="tableau", default=True),
             st.Page("vues/menu.py", title="Menu", icon=":material/restaurant_menu:", url_path="menu")]
    if u["role"] == "gerant":
        pages.append(st.Page("vues/activite.py", title="Activité des tables", icon=":material/table_restaurant:", url_path="activite"))
        pages.append(st.Page("vues/cloture.py", title="Clôture de la journée", icon=":material/point_of_sale:", url_path="cloture"))
        pages.append(st.Page("vues/qr_codes.py", title="Tables et QR codes", icon=":material/qr_code_2:", url_path="qr"))
        # Menu latéral en deux sections, comme la maquette Gérant 3 des nouvelles fonctions (D-56)
        pages = {"Opérations": pages,
                 "Analyses (Pro)": [
                     st.Page("vues/ingenierie.py", title="Ingénierie de menu", icon=":material/scatter_plot:",
                             url_path="ingenierie-menu"),
                     st.Page("vues/recommandations.py", title="Plats recommandés", icon=":material/recommend:",
                             url_path="recommandations")]}
    with st.sidebar:
        role = "Gérant" if u["role"] == "gerant" else "Serveur"
        st.markdown(f"""<div style="background:rgba(255,255,255,.1);border-radius:16px;padding:12px 14px;font-size:14px;margin-top:8px">
          <b>{e(u['nom_etablissement'])}</b><br><span style="color:#C7D7F5">{e(u['nom_ville'])} · formule {e(u['nom_formule'] or '–')}</span><br>
          <span style="color:#C7D7F5">{role} · {e(u['identifiant'])}</span></div>""", unsafe_allow_html=True)
        st.button("Se déconnecter", icon=":material/logout:", width="stretch", on_click=deconnecter)
        if u["role"] == "gerant":
            with st.popover("Déconnecter partout", icon=":material/devices:", width="stretch"):
                st.caption("Tous les téléphones et tablettes connectés aux comptes de l'établissement (gérant et serveur) "
                           "devront se reconnecter. À utiliser si un appareil est perdu ou si un serveur part.")
                st.button("Confirmer", type="primary", on_click=deconnecter, kwargs=dict(tous=True), width="stretch")

navigation = st.navigation(pages)
if DEMO:   # ajout AJ-4 : bandeau sur toutes les pages de l'équipe, en français et en arabe
    theme.bandeau_demo(("fr", "ar"))
if DEMO:  # après st.navigation : le paramètre reste sur la page affichée, même après un changement de page
    if etat.get("utilisateur") and etat.get("jeton"):
        if st.query_params.get("s") != etat.jeton:
            st.query_params["s"] = etat.jeton
    elif "s" in st.query_params:
        del st.query_params["s"]
navigation.run()
