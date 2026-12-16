# -*- coding: utf-8 -*-
"""Connexion de l'équipe : identifiant et mot de passe, vérifiés par PostgreSQL (bcrypt)."""
import time

import streamlit as st

from commun import db
from commun.theme import BORD, GRIS

_, centre, _ = st.columns([1, 1.3, 1])
with centre:
    st.markdown('<div class="titre" style="font-size:30px">Espace équipe</div>'
                f'<div style="color:{GRIS};margin-bottom:12px">Serveurs et gérants des établissements clients de MenuScan TN.</div>',
                unsafe_allow_html=True)
    with st.form("connexion", border=True):
        identifiant = st.text_input("Identifiant", placeholder="gerant.etb0005")
        mot_de_passe = st.text_input("Mot de passe", type="password")
        envoyer = st.form_submit_button("Se connecter", type="primary", width="stretch")
    def connecter(ident, mdp):
        """Même vérification que le formulaire (mot de passe haché, contrôlé par PostgreSQL), y compris en démonstration."""
        u = db.authentifier(ident, mdp)
        if u:
            jeton = db.creer_jeton(u["utilisateur_id"])
            st.session_state.update(utilisateur=u, jeton=jeton, cookie_a_poser=jeton, deconnecte=False)
            st.rerun()
        time.sleep(1)  # ralentit les essais en série
        st.error("Identifiant ou mot de passe incorrect.")

    if envoyer:
        connecter(identifiant, mot_de_passe)
    if db.demo_en_ligne():
        # Démonstration publique : un clic par rôle, sans rien taper. Les comptes et leur mot de passe sont publics,
        # la base est remise à zéro chaque nuit ; la connexion passe quand même par la vérification normale.
        st.markdown(f'<div style="font-weight:700;margin:16px 0 6px">Démonstration : entrez en un clic</div>', unsafe_allow_html=True)
        for ident, libelle, aide in (
                ("gerant.etb0005", "Gérant · Café Les Arcades", "formule Commande : commandes, encaissement, clôture, menu, QR codes"),
                ("gerant.etb0019", "Gérant · formule Pro", "en plus : ingénierie de menu et plats recommandés"),
                ("serveur.etb0005", "Serveur · Café Les Arcades", "appels, commandes et tables, sans chiffre d'affaires"),
                ("succes.client", "Succès client · MenuScan", "établissements à risque de résiliation, pilotage ML")):
            if st.button(libelle, key=f"demo_{ident}", help=aide, width="stretch", icon=":material/login:"):
                connecter(ident, "Demo2026!")
        st.markdown(f"""<div style="font-size:13px;color:{GRIS};margin-top:8px">Mot de passe de tous les comptes : <code>Demo2026!</code>.
          Côté client : <a href="{db.url_client()}" target="_blank">ouvrir le menu d'un café</a>. Données fictives, remises à zéro chaque nuit.</div>""",
                    unsafe_allow_html=True)
        st.stop()
    st.markdown(f"""<div style="background:#fff;border:1px dashed {BORD};border-radius:16px;padding:14px 16px;font-size:14px;color:#334155;margin-top:12px">
      <b>Comptes de démonstration</b><br>
      Gérant : <code>gerant.etb0005</code> · Serveur : <code>serveur.etb0005</code> (Café Les Arcades)<br>
      Mot de passe : <code>Demo2026!</code><br>
      <span style="color:{GRIS}">Même principe pour chaque établissement : <code>gerant.etbXXXX</code>, <code>serveur.etbXXXX</code>.</span></div>""",
                unsafe_allow_html=True)
