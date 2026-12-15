# -*- coding: utf-8 -*-
"""Écran de l'équipe, selon le rôle du compte connecté.

Gérant : ouverture des commandes, indicateurs, appels, commandes en direct, meilleures ventes, plan de salle.
Serveur (tâche 11, maquette Serveur 1) : plan de salle à gauche, file « À faire maintenant » à droite, commandes en direct
en dessous ; sans chiffre d'affaires ni réglages.
Plan de salle cliquable (lot 1) : une table ouvre une fenêtre avec ses appels, ses commandes et l'encaissement.
Les droits sont vérifiés ici à chaque exécution, et chaque écriture est limitée à l'établissement du compte.
"""
import streamlit as st

from commun import db
from commun.theme import BLEU, CASES, CLAIR, GRIS, MARINE, VIOLET, e, kpis, pl, prix

MODES = {"Espèces": "especes", "Carte bancaire": "carte_bancaire", "Ticket restaurant": "ticket_restaurant"}
MODES_LIB = {v: k.lower() for k, v in MODES.items()}  # mode annoncé par le client : « espèces », « carte bancaire »…
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
ZONES = {"terrasse": "Terrasse", "salle": "Salle", "etage": "Étage"}
MOTIFS = {"serveur": "appelle le serveur", "addition": "demande l'addition", "eau": "demande de l'eau"}
STATUTS = {"nouvelle": ("Nouvelle", CLAIR, MARINE), "en_prepa": ("En préparation", "#FEF3C7", "#92400E"),
           "prete": ("Prête", "#DCFCE7", "#166534"), "servie": ("Servie, à encaisser", "#EDE9FE", "#5B21B6")}
ACTIONS = {"nouvelle": "Accepter", "en_prepa": "Marquer prête", "prete": "Servie"}
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]

u = st.session_state.get("utilisateur")
if not u:
    st.warning("Connexion requise.")
    st.stop()
choix = u["etablissement_id"]
gerant = u["role"] == "gerant"
commande_possible = db.peut_commander(choix)

n = db.maintenant()
h1, h2 = st.columns([3, 1], vertical_alignment="center")
if gerant:
    titre_page, sous_titre = "Tableau de bord", ""
else:  # maquette Serveur 1 : le titre nomme les espaces de l'établissement (« Salle et terrasse »)
    zones = [ZONES.get(z, z) for z in dict.fromkeys(t["zone"] for t in db.etat_tables(choix))]
    noms = zones[:1] + [z.lower() for z in zones[1:]]
    titre_page = (", ".join(noms[:-1]) + " et " + noms[-1]) if len(noms) > 1 else (noms[0] if noms else "Service")
    sous_titre = " · mis à jour toutes les 10 secondes"
h1.markdown(f'<div class="titre" style="font-size:clamp(24px, 6vw, 32px)">{e(titre_page)}</div>'
            f'<div style="color:{GRIS}">{e(u["nom_etablissement"])} · {JOURS[n.weekday()]} {n.day} {MOIS[n.month - 1]} · {n:%H:%M}{sous_titre}</div>',
            unsafe_allow_html=True)
ouvert_bd = db.commandes_ouvertes(choix)
if gerant:
    ouvert = h2.toggle("Commandes ouvertes", value=ouvert_bd, key="ouvert")
    if ouvert != ouvert_bd:
        db.ouvrir_commandes(choix, ouvert)
        st.rerun()
else:
    # V1 : pastille sur une seule ligne, largeur selon le texte
    h2.markdown(f'<div style="text-align:right"><span style="display:inline-block;white-space:nowrap;background:{"#DCFCE7" if ouvert_bd else "#F1F5F9"};color:{"#166534" if ouvert_bd else GRIS};border-radius:999px;padding:8px 14px;font-weight:600">'
                f'{"Commandes ouvertes" if ouvert_bd else "Commandes fermées"}</span></div>', unsafe_allow_html=True)


def ouvrir_table(table_id):
    """Appelée depuis le tableau rafraîchi toutes les 10 s : relance toute la page pour afficher la fenêtre."""
    st.session_state.table_ouverte = table_id
    st.rerun(scope="app")


def fermer_table():
    st.session_state.pop("table_ouverte", None)


def prendre(appel_id):
    db.prendre_appel(choix, appel_id, u["utilisateur_id"])


def encaisser(table_id):
    """Appelée dans la fenêtre. La fermer depuis l'intérieur casse l'affichage (page blanche) :
    on relance donc toute la page, sans la fenêtre, et le message s'affiche ensuite sur le tableau."""
    mode = st.session_state.get(f"mode_{table_id}")
    if not mode:
        st.error("Choisissez le mode de règlement.")
        return
    montant = db.encaisser(choix, table_id, MODES[mode])
    st.session_state.pop(f"mode_{table_id}", None)  # la visite suivante repart sans mode coché
    st.session_state.message = f"Table encaissée : {prix(montant)} ({mode.lower()})"
    fermer_table()
    st.rerun(scope="app")


def motif(a):
    """« demande l'addition · carte bancaire » quand le client a annoncé son mode de paiement."""
    return MOTIFS[a["motif"]] + (f" · {MODES_LIB[a['mode_souhaite']]}" if a.get("mode_souhaite") else "")


def minutes_depuis(h):
    """Minutes écoulées, jamais négatives : en ligne, l'heure de commande vient du serveur de l'application client,
    dont l'horloge peut avancer de quelques secondes sur celle de l'application équipe."""
    return max(0, int((db.maintenant() - h).total_seconds() // 60))


def chrono(minutes):
    """Pastille d'attente : verte sous 5 min, orange de 5 à 9 min, rouge à partir de 10 min."""
    fond, texte = (("#DCFCE7", "#166534") if minutes < 5 else ("#FEF3C7", "#92400E") if minutes < 10 else ("#FEE2E2", "#B91C1C"))
    return (f'<span style="background:{fond};color:{texte};border-radius:999px;padding:2px 9px;font-size:12px;font-weight:700;'
            f'white-space:nowrap">⏱ {minutes} min</span>')


def envoyer_commande_equipe(table_id, articles):
    panier = {a["article_id"]: st.session_state.get(f"q_{table_id}_{a['article_id']}", 0) for a in articles}
    try:
        cid = db.commande_equipe(choix, table_id, panier, st.session_state.get(f"note_eq_{table_id}"))
    except ValueError as err:
        st.session_state[f"err_eq_{table_id}"] = str(err)
        return
    for a in articles:
        st.session_state.pop(f"q_{table_id}_{a['article_id']}", None)
    st.session_state.pop(f"note_eq_{table_id}", None)
    st.session_state[f"saisie_{table_id}"] = False
    st.session_state[f"ok_eq_{table_id}"] = f"Commande {cid} envoyée en préparation"


def saisie_commande(t):
    """Commande prise par le serveur dans la fenêtre de la table (client sans téléphone)."""
    tid = t["table_id"]
    articles = db.menu(choix)
    st.markdown('<div class="titre" style="font-size:17px">Nouvelle commande</div>', unsafe_allow_html=True)
    cats = list(dict.fromkeys(a["nom_categorie"] for a in articles))
    c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
    cat = c1.selectbox("Catégorie", ["Toutes"] + cats, key=f"cat_eq_{tid}", label_visibility="collapsed")
    q = c2.text_input("Chercher", placeholder="Chercher un article", key=f"cherche_eq_{tid}", label_visibility="collapsed").strip().lower()
    for a in articles:
        visible = (cat == "Toutes" or a["nom_categorie"] == cat) and (not q or q in a["nom_article"].lower())
        cle = f"q_{tid}_{a['article_id']}"
        if not visible and not st.session_state.get(cle):
            continue
        l1, l2 = st.columns([3, 1.3], vertical_alignment="center")
        l1.markdown(f"**{e(a['nom_article'])}** <span style='color:#64748B'>· {prix(a['prix_ttc'])}</span>", unsafe_allow_html=True)
        l2.number_input("Quantité", min_value=0, max_value=20, step=1, key=cle, label_visibility="collapsed")
    total = sum(st.session_state.get(f"q_{tid}_{a['article_id']}", 0) * a["prix_ttc"] for a in articles)
    nb = sum(st.session_state.get(f"q_{tid}_{a['article_id']}", 0) for a in articles)
    st.text_input("Note", placeholder="Note pour la préparation (facultative)", key=f"note_eq_{tid}", max_chars=120, label_visibility="collapsed")
    if err := st.session_state.pop(f"err_eq_{tid}", None):
        st.error(err)
    b1, b2 = st.columns([3, 1.3])
    b1.button(f"Envoyer · {nb} article{'s' if nb > 1 else ''} · {prix(total)}", type="primary", width="stretch", disabled=nb == 0,
              on_click=envoyer_commande_equipe, args=(tid, articles), icon=":material/send:")
    b2.button("Annuler", width="stretch", key=f"ann_eq_{tid}", on_click=lambda: st.session_state.update({f"saisie_{tid}": False}))


def fenetre_table(t):
    """Fenêtre d'une table : appels, commandes en cours, encaissement. Elle reste ouverte après chaque action."""
    @st.dialog(f"Table {t['numero_table']} · {ZONES.get(t['zone'], t['zone'])}", width="medium", on_dismiss=fermer_table)
    def contenu():
        d = db.detail_table(choix, t["table_id"])
        if ok := st.session_state.pop(f"ok_eq_{t['table_id']}", None):
            st.success(ok)
        if st.session_state.get(f"saisie_{t['table_id']}"):
            saisie_commande(t)
            return
        if commande_possible:
            st.button("Prendre une commande", icon=":material/edit_note:", key=f"prendre_{t['table_id']}", width="stretch",
                      on_click=lambda: st.session_state.update({f"saisie_{t['table_id']}": True}),
                      help="Pour un client sans téléphone : la commande part directement en préparation.")
        for a in d["appels"]:
            with st.container(key=f"appel_f_{a['appel_id']}"):
                c1, c2 = st.columns([3, 2], vertical_alignment="center")
                c1.markdown(f"**Le client {motif(a)}** · {minutes_depuis(a['date_heure_appel'])} min")
                c2.button("Je m'en occupe", key=f"pf_{a['appel_id']}", on_click=prendre, args=(a["appel_id"],), type="primary", width="stretch")
        en_cours = [c for c in d["commandes"] if not c["a_encaisser"]]
        a_regler = [c for c in d["commandes"] if c["a_encaisser"]]
        if not d["commandes"] and not d["appels"]:
            st.caption("Rien en cours à cette table.")
        for c in en_cours + a_regler:
            lib, fond, txt = STATUTS[c["statut_commande"]]
            note = f'<div style="font-size:13px;color:#92400E;margin-top:4px">« {e(c["note"])} »</div>' if c["note"] else ""
            with st.container(key=f"carte_f_{c['commande_id']}"):
                st.markdown(f"""<div style="display:flex;justify-content:space-between;align-items:center;gap:8px"><b>{c['commande_id']}
                  <span style="font-weight:500;color:#64748B;font-size:13px">· {c['date_heure_commande']:%H:%M}</span>
                  {chrono(minutes_depuis(c['date_heure_commande'])) if not c['a_encaisser'] else ''}</b>
                  <span style="background:{fond};color:{txt};border-radius:999px;padding:2px 10px;font-size:12px;font-weight:700">{lib}</span></div>
                  <div style="font-size:14px;color:#334155;margin-top:4px">{e(c['detail'])}</div>{note}
                  <div style="font-weight:700;color:{BLEU};margin-top:4px">{prix(c['montant_total_ttc'])}</div>""", unsafe_allow_html=True)
                if c["statut_commande"] in ACTIONS:
                    b1, b2 = st.columns([3, 2])
                    b1.button(ACTIONS[c["statut_commande"]], key=f"fa_{c['commande_id']}", type="primary", on_click=db.avancer,
                              args=(choix, c["commande_id"]), width="stretch")
                    if c["statut_commande"] == "nouvelle":
                        b2.button("Annuler", key=f"fn_{c['commande_id']}", on_click=db.annuler, args=(choix, c["commande_id"]), width="stretch")
        if a_regler:
            total = sum(c["montant_total_ttc"] for c in a_regler)
            st.markdown(f"""<div style="display:flex;justify-content:space-between;align-items:baseline;margin-top:6px">
              <b>À encaisser ({len(a_regler)} commande{"s" if len(a_regler) > 1 else ""})</b>
              <span class="titre" style="font-size:24px;color:{MARINE}">{prix(total)}</span></div>""", unsafe_allow_html=True)
            cle_mode = f"mode_{t['table_id']}"
            if d["mode_souhaite"] and cle_mode not in st.session_state:  # coché d'avance, le serveur peut le changer
                st.session_state[cle_mode] = MODES_LIB[d["mode_souhaite"]].capitalize()
            if d["mode_souhaite"]:
                st.caption(f"Le client a annoncé : {MODES_LIB[d['mode_souhaite']]}. Cochez le mode réellement reçu.")
            st.pills("Règlement", list(MODES), key=cle_mode, label_visibility="collapsed")
            if st.button(f"Encaisser {prix(total)}", key=f"enc_{t['table_id']}", type="primary", icon=":material/payments:", width="stretch"):
                encaisser(t["table_id"])
        elif en_cours:
            st.caption("Les commandes seront à encaisser une fois servies.")
    contenu()


def alerter(actives, appels):
    """Nouvelle commande ou nouvel appel : un bip court et le nombre en attente dans le titre de l'onglet, visible même
    quand l'équipe regarde un autre onglet. Le navigateur n'autorise le son qu'après un clic sur la page (la connexion
    en est un) ; après une actualisation, seul le titre de l'onglet prévient, jusqu'au prochain clic."""
    en_attente = {c["commande_id"] for c in actives if c["statut_commande"] == "nouvelle"} | {f"appel_{a['appel_id']}" for a in appels}
    vus = st.session_state.get("alertes_vues")
    nouveaux = bool(en_attente - vus) if vus is not None else False  # au premier affichage, rien n'est « nouveau »
    st.session_state.alertes_vues = en_attente
    titre = f"({len(en_attente)}) MenuScan · Équipe" if en_attente else "MenuScan · Équipe"
    bip = ("try { const a = new (window.AudioContext || window.webkitAudioContext)(); [0, 0.25].forEach(t => {"
           " const o = a.createOscillator(), g = a.createGain(); o.frequency.value = 880; g.gain.value = 0.15;"
           " o.connect(g); g.connect(a.destination); o.start(a.currentTime + t); o.stop(a.currentTime + t + 0.15); }); } catch (e) {}"
           if nouveaux else "")
    st.html(f"<script>/* {db.maintenant():%H%M%S} */ document.title = {titre!r}; {bip}</script>", unsafe_allow_javascript=True, width=1)


def il_y_a(minutes):
    return "à l'instant" if minutes < 1 else f"il y a {minutes} min"


def texte_case(t):
    """État écrit dans la case (maquette Serveur 1) : le plus urgent d'abord, avec le détail utile au serveur."""
    if t["appel"]:
        if t["appel_motif"] == "addition":
            return "Addition" + (f" ({MODES_LIB[t['appel_mode']]})" if t["appel_mode"] else "")
        return "Demande d'eau" if t["appel_motif"] == "eau" else "Appel serveur"
    if t["commande"]:
        if t["nb_nouvelles"]:
            return "Nouvelle · à accepter"
        if t["nb_pretes"]:
            return "Prête · à servir"
        return f"Commande · {minutes_depuis(t['debut_commande'])} min"
    if t["a_encaisser"]:
        return f"À encaisser · {prix(t['montant_a_encaisser'])}"
    return "Menu ouvert" if t["ouvert"] else "Libre"


def etat_case(t):
    return ("appel" if t["appel"] else "commande" if t["commande"] else "encaisser" if t["a_encaisser"]
            else "menu" if t["ouvert"] else "libre")


def plan_salle(tables, par_ligne=4):
    """Plan cliquable, légende au-dessus (V3). Une case ouvre la fenêtre de la table."""
    st.markdown('<div class="legende-plan">' + "".join(
        f'<span><span class="c" style="background:{f};{"outline:2px dashed #CBD5E1;outline-offset:-2px;" if cle == "libre" else ""}"></span>{l}</span>'
        for cle, (l, f, _) in CASES.items()) + "</div>", unsafe_allow_html=True)
    plusieurs = len(set(t["zone"] for t in tables)) > 1
    with st.container(key="plan"):
        for zone in dict.fromkeys(t["zone"] for t in tables):
            if plusieurs:
                st.markdown(f'<div style="font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#475569;margin:6px 0 2px">{ZONES.get(zone, e(zone))}</div>',
                            unsafe_allow_html=True)
            de_zone = [t for t in tables if t["zone"] == zone]
            for i in range(0, len(de_zone), par_ligne):
                for col, t in zip(st.columns(par_ligne), de_zone[i:i + par_ligne]):
                    with col.container(key=f"case_{etat_case(t)}_{t['table_id']}"):
                        if st.button(f"**T{t['numero_table']}**  \n{texte_case(t)}", key=f"t_{t['table_id']}", width="stretch"):
                            ouvrir_table(t["table_id"])


def taches(actives, appels, tables, seuil):
    """File « À faire maintenant » (E7) : appels, additions, plats prêts, nouvelles commandes, tables servies et non
    encaissées depuis plus de `seuil` minutes. Ordre fixe des types, puis du plus ancien au plus récent."""
    t = []
    for a in appels:
        m = minutes_depuis(a["date_heure_appel"])
        if a["motif"] == "addition":
            mode = f", paiement en {MODES_LIB[a['mode_souhaite']]}" if a["mode_souhaite"] else ""
            t.append((1, m, "addition", a["appel_id"], "Addition", "#C2410C", il_y_a(m), f"Table {a['numero_table']} : addition{mode}",
                      "Préparer l'addition", a))
        else:
            quoi = "demande de l'eau" if a["motif"] == "eau" else "appelle un serveur"
            t.append((0, m, "appel", a["appel_id"], "Appel", "#C2410C", il_y_a(m), f"Table {a['numero_table']} {quoi}", "J'y vais", a))
    for c in actives:
        if c["statut_commande"] == "prete":
            m = minutes_depuis(c["date_heure_prete"] or c["date_heure_commande"])
            t.append((2, m, "servir", c["commande_id"], "À servir", BLEU, il_y_a(m),
                      f"Table {c['numero_table']} : {pl(c['nb_articles'], 'article')} prêt{'s' if c['nb_articles'] > 1 else ''} au passe", "Marquer servi", c))
        elif c["statut_commande"] == "nouvelle":
            m = minutes_depuis(c["date_heure_commande"])
            t.append((3, m, "nouvelle", c["commande_id"], "Nouvelle commande", BLEU, il_y_a(m),
                      f"Table {c['numero_table']} : {pl(c['nb_articles'], 'article')}, {prix(c['montant_total_ttc'])}", "Accepter", c))
    for tb in tables:
        if tb["a_encaisser"] and tb["servie_depuis"]:
            m = minutes_depuis(tb["servie_depuis"])
            if m > seuil:
                t.append((4, m, "verifier", tb["table_id"], "À vérifier", VIOLET, f"servie {il_y_a(m)}",
                          f"Table {tb['numero_table']} : {prix(tb['montant_a_encaisser'])} non encaissés", "Ouvrir la table", tb))
    return sorted(t, key=lambda x: (x[0], -x[1]))


def file_a_faire(actives, appels, tables):
    seuil = db.seuil_a_verifier(choix)
    liste = taches(actives, appels, tables, seuil)
    with st.container(key="file"):
        badge = (f'<span style="background:#EA580C;color:#fff;border-radius:999px;min-width:30px;height:30px;display:inline-flex;'
                 f'align-items:center;justify-content:center;font-weight:800">{len(liste)}</span>' if liste else "")
        st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:center"><span class="titre" style="font-size:21px">'
                    f'À faire maintenant</span>{badge}</div>', unsafe_allow_html=True)
        if not liste:
            st.caption("Rien à faire pour l'instant.")
        for _, _, genre, ident, etiquette, couleur, quand, texte, bouton, obj in liste:
            with st.container(key=f"tache_{genre}_{ident}"):
                st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px">'
                            f'<span style="font-size:13px;font-weight:800;letter-spacing:.03em;text-transform:uppercase;color:{couleur}">{etiquette}</span>'
                            f'<span style="font-size:13px;color:#475569;white-space:nowrap">{quand}</span></div>'
                            f'<div style="font-weight:700;font-size:16px;margin:4px 0 2px">{e(texte)}</div>', unsafe_allow_html=True)
                if genre == "appel":
                    st.button(bouton, key=f"b_{genre}_{ident}", on_click=prendre, args=(ident,), width="stretch")
                elif genre == "addition":
                    if st.button(bouton, key=f"b_{genre}_{ident}", width="stretch"):
                        prendre(ident)  # le client voit « le serveur arrive » ; l'encaissement s'ouvre avec le mode annoncé
                        ouvrir_table(obj["table_id"])
                elif genre in ("servir", "nouvelle"):
                    st.button(bouton, key=f"b_{genre}_{ident}", on_click=db.avancer, args=(choix, ident), width="stretch")
                elif st.button(bouton, key=f"b_{genre}_{ident}", width="stretch"):
                    ouvrir_table(ident)
        st.markdown(f'<div style="font-size:13px;color:#475569;margin-top:8px">« À vérifier » : table servie et non encaissée depuis plus de '
                    f'{seuil} minutes (seuil réglé par le gérant, D-59).</div>', unsafe_allow_html=True)


def commandes_en_direct(actives):
    st.markdown('<div class="titre" style="font-size:22px;margin-top:14px">Commandes en direct</div>', unsafe_allow_html=True)
    colonnes = [("nouvelle", "Nouvelles", CLAIR, MARINE), ("en_prepa", "En préparation", "#FEF3C7", "#92400E"), ("prete", "Prêtes à servir", "#DCFCE7", "#166534")]
    for col, (statut, titre, fond, txt) in zip(st.columns(3), colonnes):
        cartes = [c for c in actives if c["statut_commande"] == statut]
        with col.container(key=f"colonne_{statut}"):
            st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:center"><b style="font-size:16px">{titre}</b>'
                        f'<span style="min-width:28px;height:28px;border-radius:999px;background:{fond};color:{txt};font-weight:700;display:flex;align-items:center;justify-content:center">{len(cartes)}</span></div>',
                        unsafe_allow_html=True)
            if not cartes:
                st.caption("Aucune commande.")
            for c in cartes:
                cid = c["commande_id"]
                minutes = minutes_depuis(c["date_heure_commande"])  # heure fraîche : n date du chargement de la page, le fragment tourne toutes les 10 s
                note = (f'<div style="font-size:13px;color:#92400E;background:#FEF3C7;border-radius:8px;padding:6px 8px;margin-top:6px">« {e(c["note"])} »</div>'
                        if c["note"] else "")
                with st.container(key=f"carte_{cid}"):
                    st.markdown(f"""<div style="display:flex;justify-content:space-between;align-items:baseline"><b>Table {c['numero_table']} <span style="font-weight:500;color:#64748B;font-size:13px">· {ZONES.get(c['zone'], e(c['zone'])).lower()}</span></b>
                      {chrono(minutes)}</div>
                      <div style="font-size:14px;color:#334155;margin-top:4px">{e(c['detail'])}</div>{note}
                      <div style="display:flex;justify-content:space-between;margin-top:6px"><b style="color:{BLEU}">{prix(c['montant_total_ttc'])}</b><span style="font-size:12px;color:#64748B">{pl(c['nb_articles'], 'article')} · {cid}</span></div>""",
                                unsafe_allow_html=True)
                    if statut == "nouvelle":
                        b1, b2 = st.columns([3, 2])
                        b1.button("Accepter", key=f"acc_{cid}", type="primary", on_click=db.avancer, args=(choix, cid), width="stretch")
                        b2.button("Annuler", key=f"ann_{cid}", on_click=db.annuler, args=(choix, cid), width="stretch")
                    elif statut == "en_prepa":
                        st.button("Marquer prête", key=f"pre_{cid}", type="primary", on_click=db.avancer, args=(choix, cid), width="stretch")
                    else:
                        st.button("Servie", key=f"ser_{cid}", type="primary", on_click=db.avancer, args=(choix, cid), width="stretch")


def regler_seuil():
    try:
        db.changer_seuil(choix, st.session_state.seuil_verifier)
        st.session_state.message = f"Seuil « À vérifier » : {st.session_state.seuil_verifier} minutes"
    except ValueError as err:
        st.session_state.message = str(err)


@st.fragment(run_every="10s")
def tableau():
    actives = db.commandes_actives(choix)
    tables = db.etat_tables(choix)
    appels = db.appels_en_attente(choix)
    alerter(actives, appels)
    if not gerant:
        # Serveur (maquette Serveur 1) : plan à gauche, file à droite ; sur téléphone, les deux colonnes s'empilent
        with st.container(key="service"):
            g, d = st.columns([1.55, 1], gap="medium")
            with g:
                plan_salle(tables, 4)
            with d:
                file_a_faire(actives, appels, tables)
        commandes_en_direct(actives)
        return

    glissante = db.debut_periode()[1]
    periode = "sur les 30 derniers jours" if glissante else f"depuis le 1er {MOIS[n.month - 1]}"
    if appels:
        st.markdown(f'<div class="titre" style="font-size:20px;margin-top:14px">Appels <span style="font-size:15px;color:#92400E">· {len(appels)} en attente</span></div>',
                    unsafe_allow_html=True)
        for a in appels:
            with st.container(key=f"appel_{a['appel_id']}"):
                c1, c2, c3 = st.columns([5, 2, 2], vertical_alignment="center")
                c1.markdown(f"**Table {a['numero_table']}** · {ZONES.get(a['zone'], e(a['zone'])).lower()} · {motif(a)} · "
                            f"<span style='color:#92400E'>{minutes_depuis(a['date_heure_appel'])} min</span>", unsafe_allow_html=True)
                if c2.button("Voir la table", key=f"va_{a['appel_id']}", width="stretch"):
                    ouvrir_table(a["table_id"])
                if a["motif"] == "addition":
                    # Addition : un clic prend l'appel (le client voit « le serveur arrive ») et ouvre l'encaissement,
                    # avec le mode annoncé déjà coché ; « Je m'en occupe » seul ne sert qu'aux autres appels.
                    if c3.button("Encaisser", key=f"ea_{a['appel_id']}", type="primary", width="stretch", icon=":material/payments:"):
                        prendre(a["appel_id"])
                        ouvrir_table(a["table_id"])
                else:
                    c3.button("Je m'en occupe", key=f"pa_{a['appel_id']}", on_click=prendre, args=(a["appel_id"],), type="primary", width="stretch")

    commandes_en_direct(actives)
    g, d = st.columns(2)
    with g.container(key="carte_ventes"):
        st.markdown(f'<div class="titre" style="font-size:19px">Meilleures ventes</div><div style="font-size:13px;color:#64748B;margin-bottom:8px">{periode}</div>',
                    unsafe_allow_html=True)
        ventes = db.meilleures_ventes(choix)
        if not ventes:
            st.caption("Pas encore de vente sur la période.")
        haut = max([v["q"] for v in ventes] or [1])
        st.markdown("".join(f"""<div style="margin:8px 0"><div style="display:flex;justify-content:space-between;font-size:15px"><b style="font-weight:600">{e(v['nom_article'])}</b><span style="color:{GRIS}">{v['q']} servis</span></div>
          <div style="height:8px;border-radius:4px;background:#E8EEFA;margin-top:4px"><div style="height:8px;border-radius:4px;width:{round(100 * v['q'] / haut)}%;background:{BLEU}"></div></div></div>"""
                            for v in ventes), unsafe_allow_html=True)
    with d.container(key="carte_tables"):
        occ = sum(1 for t in tables if t["appel"] or t["commande"] or t["a_encaisser"] or t["ouvert"])
        t1, t2 = st.columns([3, 1.4], vertical_alignment="center")
        t1.markdown(f'<span class="titre" style="font-size:19px">Tables</span> <span style="font-size:13px;color:#64748B">· '
                    f'{occ} occupée{"s" if occ > 1 else ""} sur {len(tables)}</span>', unsafe_allow_html=True)
        with t2.popover("Réglage", icon=":material/tune:", width="stretch"):
            st.number_input("« À vérifier » après (minutes)", min_value=5, max_value=120, step=5, value=db.seuil_a_verifier(choix),
                            key="seuil_verifier", help="Une table servie et non encaissée depuis plus longtemps apparaît dans la file "
                                                       "« À faire maintenant » des serveurs (D-59).")
            st.button("Enregistrer", type="primary", width="stretch", on_click=regler_seuil, key="b_seuil")
        st.caption("Touchez une table pour voir ses commandes, prendre un appel ou encaisser.")
        plan_salle(tables, 4)


# ---------- Tableau de bord du gérant (évolutions 2.2, tâche 10, maquette Gérant 2, D-66) ----------
# « Aujourd'hui » : état en direct calculé par l'application. « 30 jours » et « Ramadan » : copies de l'entrepôt (D-57).
JOURS_COURTS = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]


def montant(x):
    """1 540,700 DT : séparateur de milliers pour les grands montants du tableau de bord."""
    if abs(float(x)) >= 1000:  # grands montants arrondis au dinar, comme sur la maquette (23 425 DT)
        return f"{float(x):,.0f} DT".replace(",", " ")
    return f"{float(x):,.3f} DT".replace(",", " ").replace(".", ",")


def variation(actuel, precedent):
    """Hausse ou baisse en %, ou multiple (× 34) au-delà de +200 % : un pourcentage à 4 chiffres ne se lit pas."""
    r = float(actuel) / float(precedent)
    v = round((r - 1) * 100)
    if v > 200:
        return v, f"× {r:.0f}"
    return v, f"{'+' if v >= 0 else '−'}{abs(v)} %"


def ecart_txt(actuel, precedent, unite="%", inverse=False):
    """Écart avec la période précédente, en vert s'il est favorable (inverse : une baisse est favorable, ex. le délai)."""
    if actuel is None or not precedent:
        return None, None
    if unite == "%":
        v, t = variation(actuel, precedent)
        txt = f"{t} vs période précédente"
    else:
        v = float(actuel) - float(precedent)
        txt = (f"{'+' if v >= 0 else '−'}{abs(v):.1f} min".replace(".", ",") if unite == "min"
               else f"{'+' if v >= 0 else '−'}{prix(abs(v))}")
    bon = (v <= 0) if inverse else (v >= 0)
    return txt, "#166534" if bon else "#B45309"


@st.fragment(run_every="10s")
def bandeau_direct():
    actives = db.commandes_actives(choix)
    tables = db.etat_tables(choix)
    occ = sum(1 for t in tables if t["appel"] or t["commande"] or t["a_encaisser"] or t["ouvert"])
    cuisine = sum(1 for c in actives if c["statut_commande"] in ("nouvelle", "en_prepa"))
    jour = db.indicateurs_jour(choix)
    appels = db.appels_en_attente(choix)
    prep = f'{jour["delai"]:.0f} min' if jour["delai"] else "–"
    st.markdown(f"""<div style="background:#0F172A;border-radius:18px;padding:16px 22px;margin-bottom:14px;display:flex;flex-wrap:wrap;gap:10px 34px;align-items:center;color:#E2E8F0">
      <span style="color:#4ADE80;font-weight:800;letter-spacing:.04em">● EN DIRECT</span>
      <span><b style="font-size:22px;color:#fff">{occ}/{len(tables)}</b> tables occupées</span>
      <span><b style="font-size:22px;color:#fff">{cuisine}</b> {"commande" if cuisine <= 1 else "commandes"} en cuisine</span>
      <span><b style="font-size:22px;color:#fff">{prep}</b> préparation moyenne</span>
      <span style="color:{'#FACC15' if appels else '#E2E8F0'}"><b style="font-size:22px">{len(appels)}</b> {"appel" if len(appels) <= 1 else "appels"} en attente</span>
    </div>""", unsafe_allow_html=True)


@st.fragment(run_every="10s")
def indicateurs_periode(per, ligne):
    if per == "Aujourd'hui":
        j, i = db.indicateurs_jour(choix), db.indicateurs(choix)
        comp = (None, None)
        if j["n"]:  # V4 : pas de comparaison avant la première vente du jour
            if i["ca_semaine"]:
                v, t = variation(i["ca_jour"], i["ca_semaine"])
                comp = (f"{t} vs {JOURS[i['jour_semaine'].weekday()]} {i['jour_semaine']:%d/%m}, même heure",
                        "#166534" if v >= 0 else "#B45309")
        else:
            comp = ("pas encore de vente aujourd'hui", None)
        kpis([("Chiffre d'affaires", montant(j["ca"]), comp[0] or "", comp[1]),
              ("Commandes", str(j["n"]), "servies aujourd'hui", None),
              ("Panier moyen (K14)", prix(j["panier"]) if j["panier"] else "–", "aujourd'hui", None),
              ("Taux de commande (K13)", f"{100 * float(j['taux']):.1f} %".replace(".", ",") if j["taux"] is not None else "–",
               "sessions avec commande", None),
              ("Délai de service", f"{j['delai']:.0f} min" if j["delai"] else "–", "aujourd'hui", None),
              ("Note des clients", f"{float(j['note']):.1f} / 5".replace(".", ",") if j["note"] else "–",
               pl(j["nb_avis"], "avis"), None)], 150)
        return
    r = ligne
    if r is None:
        st.info("Les indicateurs de cette période ne sont pas encore calculés : ils sont copiés de l'entrepôt chaque nuit.")
        return
    c1 = ecart_txt(r["ca_servi"], r["ca_precedent"])
    c2 = ecart_txt(r["commandes_servies"], r["commandes_precedentes"])
    c3 = ecart_txt(r["panier_moyen"], r["panier_precedent"], unite="DT")
    c5 = ecart_txt(r["delai_service"], r["delai_precedent"], unite="min", inverse=True)
    kpis([("Chiffre d'affaires", montant(r["ca_servi"]), c1[0] or "", c1[1]),
          ("Commandes", f'{r["commandes_servies"]:,}'.replace(",", " "), c2[0] or pl(r["articles_servis"], "article servi", "articles servis"), c2[1]),
          ("Panier moyen (K14)", prix(r["panier_moyen"]) if r["panier_moyen"] else "–", c3[0] or "", c3[1]),
          ("Taux de commande (K13)", f"{100 * float(r['taux_commande']):.1f} %".replace(".", ",") if r["taux_commande"] is not None else "–",
           "sessions avec commande", None),
          ("Délai de service", f"{float(r['delai_service']):.0f} min" if r["delai_service"] is not None else "–", c5[0] or "", c5[1]),
          ("Note des clients", f"{float(r['note_moyenne']):.1f} / 5".replace(".", ",") if r["note_moyenne"] is not None else "–",
           pl(r["nb_avis"], "avis") + (" (avis donnés dans l'application)" if not r["nb_avis"] else ""), None)], 150)


def analyses(per, lignes):
    """Parcours client (K20), affluence (TB-7), « À regarder cette semaine » (PO-12) et prise en charge des appels (D-60)."""
    r = lignes.get("ramadan" if per == "Ramadan" else "30j")
    g, d = st.columns(2, gap="medium")
    with g.container(key="carte_parcours"):
        st.markdown('<div class="titre" style="font-size:20px">Parcours client (K20)</div>', unsafe_allow_html=True)
        if r is None or not r["sessions"]:
            st.caption("Pas de session sur la période.")
        else:
            etapes = [("Sessions (scan du QR)", r["sessions"]), ("Article consulté", r["sessions_article"])]
            if r["sessions_avec_commande_possible"]:
                etapes += [("Panier rempli", r["sessions_panier"]), ("Commande envoyée", r["sessions_commande"])]
            base = r["sessions"]
            html = "".join(f"""<div style="margin:10px 0"><div style="display:flex;justify-content:space-between;font-size:15px">
              <b style="font-weight:600">{t}</b><span style="color:{GRIS}">{v:,} · {100 * v / base:.1f} %</span></div>
              <div style="height:10px;border-radius:5px;background:#E8EEFA;margin-top:4px"><div style="height:10px;border-radius:5px;width:{100 * v / base:.1f}%;background:{BLEU}"></div></div></div>"""
                           .replace(",", " ").replace(".", ",") for t, v in etapes)
            pertes = [(etapes[k][0], etapes[k + 1][0], etapes[k][1] - etapes[k + 1][1]) for k in range(len(etapes) - 1)]
            a, b_, n_ = max(pertes, key=lambda x: x[2])
            st.markdown(html + f'<div style="background:#FFF7ED;color:#9A3412;border-radius:12px;padding:10px 14px;font-size:14px;margin-top:6px">'
                        f'Plus grosse perte : entre « {a} » et « {b_} » ({pl(n_, "session")}).</div>', unsafe_allow_html=True)
            st.caption(f"Du {r['date_debut']:%d/%m/%Y} au {r['date_fin']:%d/%m/%Y}. Taux calculés comme dans Power BI ; "
                       "le panier et la commande ne concernent que les formules avec commande depuis la table.")
    with d.container(key="carte_affluence"):
        st.markdown('<div class="titre" style="font-size:20px">Affluence par jour et heure (TB-7)</div>', unsafe_allow_html=True)
        aff = db.tb_affluence(choix)
        if not aff:
            st.caption("Pas de commande servie sur les 30 derniers jours.")
        else:
            m = {(a["jour_semaine"], a["heure"]): a["commandes_servies"] for a in aff}
            heures_ = range(min(7, min(h for _, h in m)), max(h for _, h in m) + 1)
            haut = max(m.values())
            pic = max(m, key=m.get)
            tete = "".join(f'<div style="font-size:10px;color:{GRIS};text-align:center;white-space:nowrap">{h if h % 2 == 0 else ""}</div>' for h in heures_)
            cases = "".join(f'<div style="font-size:12px;color:{GRIS};align-self:center">{JOURS_COURTS[j - 1]}</div>' + "".join(
                f'<div title="{JOURS_COURTS[j - 1]} {h} h : {pl(m.get((j, h), 0), "commande")}" style="height:26px;border-radius:6px;'
                f'background:{"#F1F5F9" if not m.get((j, h)) else f"rgba(29,78,216,{0.15 + 0.85 * m[(j, h)] / haut:.2f})"}"></div>'
                for h in heures_) for j in range(1, 8))
            st.markdown(f'<div style="display:grid;grid-template-columns:34px repeat({len(heures_)}, minmax(0, 1fr));gap:3px">'
                        f'<div></div>{tete}{cases}</div>', unsafe_allow_html=True)
            st.caption(f"Heures en haut. Plus foncé = plus de commandes servies (30 derniers jours). Pic : {JOURS[pic[0] - 1]} {pic[1]} h.")
    g2, d2 = st.columns([1.35, 1], gap="medium")
    with g2.container(key="carte_regarder"):
        st.markdown('<div class="titre" style="font-size:20px">À regarder cette semaine</div>', unsafe_allow_html=True)
        alertes = db.tb_alertes(choix)
        if not alertes:
            st.caption("Rien de particulier cette semaine.")
        for a in alertes:
            c1, c2 = st.columns([4, 1.4], vertical_alignment="center")
            c1.markdown(f'<div style="font-size:15px;padding:6px 0;border-bottom:1px solid #EEF2F8">{e(a["texte"])}</div>', unsafe_allow_html=True)
            if a["lien"] == "ingenierie" and u["nom_formule"] == "Pro":
                c2.page_link("vues/ingenierie.py", label="Voir", icon=":material/arrow_forward:")
            elif a["lien"] == "menu":
                c2.page_link("vues/menu.py", label="Voir", icon=":material/arrow_forward:")
        st.caption("Calculé chaque nuit sur les 30 derniers jours : plats, délai de préparation, carte saisonnière (3 au plus).")
    with d2.container(key="carte_appels_stats"):
        st.markdown('<div class="titre" style="font-size:20px">Prise en charge des appels</div>', unsafe_allow_html=True)
        ap = db.tb_appels(choix)
        attente = db.appels_en_attente(choix)
        lignes_ap = [("Délai moyen avant prise en charge", f'{float(ap["delai_moyen_min"]):.1f} min'.replace(".", ",") if ap and ap["delai_moyen_min"] is not None else "–"),
                     ("Appels pris en moins de 3 min", f'{100 * float(ap["part_moins_3_min"]):.0f} %' if ap and ap["part_moins_3_min"] is not None else "–"),
                     ("Appels sur 30 jours", str(ap["appels"]) if ap else "0"),
                     ("En attente maintenant", str(len(attente)) + (f' (table {attente[0]["numero_table"]})' if len(attente) == 1 else ""))]
        st.markdown("".join(f'<div style="display:flex;justify-content:space-between;padding:9px 0;border-bottom:1px solid #EEF2F8;font-size:15px">'
                            f'<span>{t}</span><b>{v}</b></div>' for t, v in lignes_ap), unsafe_allow_html=True)
        st.caption("Mesuré sur les appels faits dans l'application, sans détail par serveur (D-60).")


if "message" in st.session_state:
    st.toast(st.session_state.pop("message"), icon=":material/check_circle:")
if gerant:
    bandeau_direct()
    lignes_tb = {r["periode"]: r for r in db.tb_indicateurs(choix)}
    options = ["Aujourd'hui", "30 jours"] + (["Ramadan"] if lignes_tb.get("ramadan") and lignes_tb["ramadan"]["sessions"] else [])
    p1, p2 = st.columns([1.6, 3], vertical_alignment="center")
    with p1:
        per = st.pills("Période", options, default="30 jours", key="periode_tb", label_visibility="collapsed") or "30 jours"
    r_ = lignes_tb.get("ramadan" if per == "Ramadan" else "30j")
    if per == "Aujourd'hui":
        p2.caption("Aujourd'hui, en direct. Le parcours et l'affluence portent sur les 30 derniers jours.")
    elif r_:
        p2.caption(f"Du {r_['date_debut']:%d/%m/%Y} au {r_['date_fin']:%d/%m/%Y} · calculé chaque nuit par l'entrepôt"
                   + (" · le filtre « Ramadan » n'apparaît que s'il a des données (D-61)" if per == "Ramadan" else ""))
    with st.container(key="kpi_tb"):
        indicateurs_periode(per, r_)
    analyses(per, lignes_tb)
tableau()
ouverte = st.session_state.get("table_ouverte")
if ouverte:
    t = next((t for t in db.etat_tables(choix) if t["table_id"] == ouverte), None)  # seulement une table de l'établissement du compte
    if t:
        fenetre_table(t)
