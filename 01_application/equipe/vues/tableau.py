# -*- coding: utf-8 -*-
"""Écran de l'équipe, selon le rôle du compte connecté.

Gérant : ouverture des commandes, indicateurs, appels, commandes en direct, meilleures ventes, plan de salle.
Serveur (tâche 11, maquette Serveur 1) : plan de salle à gauche, file « À faire maintenant » à droite, commandes en direct
en dessous ; sans chiffre d'affaires ni réglages.
Plan de salle cliquable (lot 1) : une table ouvre une fenêtre avec ses appels, ses commandes et l'encaissement.
Les droits sont vérifiés ici à chaque exécution, et chaque écriture est limitée à l'établissement du compte.
"""
from decimal import ROUND_HALF_UP, Decimal

import streamlit as st

from commun import db
from commun.theme import tableau_html, BLEU, CASES, CLAIR, GRIS, MARINE, VIOLET, e, kpis, pl, prix

MODES = {"Espèces": "especes", "Carte bancaire": "carte_bancaire", "Ticket restaurant": "ticket_restaurant"}
MODES_LIB = {v: k.lower() for k, v in MODES.items()}  # mode annoncé par le client : « espèces », « carte bancaire »…
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
ZONES = {"terrasse": "Terrasse", "salle": "Salle", "etage": "Étage"}
MOTIFS = {"serveur": "appelle le serveur", "addition": "demande l'addition", "eau": "demande de l'eau"}
STATUTS = {"nouvelle": ("Nouvelle · à accepter", "#FFEDD5", "#9A3412"), "en_prepa": ("En préparation", "#FEF3C7", "#92400E"),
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
    # pastille sur une seule ligne, largeur selon le texte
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


PARTAGES = {"Un seul": "un_seul", "Par personne": "par_personne", "Par article": "par_article"}
PARTAGES_LIB = {v: k.lower() for k, v in PARTAGES.items()}


def encaisser(table_id, partage, montant, lignes=None, parts_total=None, part_txt=""):
    """Appelée dans la fenêtre. La fermer depuis l'intérieur casse l'affichage (page blanche) : on relance toute la page.
    Encaissement partiel (une part, une sélection d'articles) : la fenêtre reste ouverte pour la suite."""
    mode = st.session_state.get(f"mode_{table_id}")
    if not mode:
        st.session_state[f"err_enc_{table_id}"] = "Choisissez le mode de règlement."
        return
    try:
        r = db.encaisser(choix, table_id, MODES[mode], partage, lignes, parts_total)
    except ValueError as err:
        st.session_state[f"err_enc_{table_id}"] = str(err)
        return
    for k in [k for k in st.session_state if str(k).startswith(f"art_{table_id}_")]:
        st.session_state.pop(k)
    if r["libere"]:
        for k in (f"mode_{table_id}", f"partage_{table_id}", f"pers_{table_id}"):
            st.session_state.pop(k, None)  # la visite suivante repart de zéro
        st.session_state.message = f"Table encaissée et libérée : {prix(r['montant'])} ({mode.lower()})"
        fermer_table()
        st.rerun(scope="app")
    # le mode reste coché pour la part suivante : le serveur le change si la personne suivante paie autrement
    st.session_state[f"ok_eq_{table_id}"] = f"{part_txt}{prix(r['montant'])} encaissés ({mode.lower()}). Reste {prix(r['reste'])}."


def transferer(source):
    cible = st.session_state.get(f"cible_{source}")
    if not cible:
        return
    try:
        n = db.transferer(choix, source, cible)
    except ValueError as err:
        st.session_state[f"err_tr_{source}"] = str(err)
        return
    st.session_state.message = f"{pl(n, 'commande')} transférée{'s' if n > 1 else ''} vers la table {st.session_state[f'lib_cible_{source}'][cible]}"
    fermer_table()
    st.session_state.table_ouverte = cible  # la fenêtre se rouvre sur la nouvelle table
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
        l1.markdown(f"**{e(a['nom_article'])}** <span style='color:#475569'>· {prix(a['prix_ttc'])}</span>", unsafe_allow_html=True)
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


def ligne_html(l):
    opt = f'<div style="font-size:13px;color:#475569">{e(l["options"])}</div>' if l["options"] else ""
    return (f'<div style="display:flex;gap:12px;align-items:baseline;padding:8px 0;border-bottom:1px solid #EEF2F8">'
            f'<b style="min-width:28px">{l["quantite"]}×</b><div style="flex:1"><div style="font-weight:600">{e(l["nom_article"])}</div>{opt}</div>'
            f'<span style="white-space:nowrap">{prix(l["montant_ligne_ttc"])}</span></div>')


def ligne_somme(libelle, valeur, fort=False, couleur="#334155"):
    taille = "font-size:26px" if fort else "font-size:15px"
    return (f'<div style="display:flex;justify-content:space-between;align-items:baseline;padding:6px 0;{"border-top:1px solid #E2E8F5;margin-top:4px" if fort else ""}">'
            f'<span style="{"font-weight:800;font-size:22px;color:#0F172A" if fort else f"color:{couleur}"}">{libelle}</span>'
            f'<span class="{"titre" if fort else ""}" style="{taille};color:{"#0F172A" if fort else couleur}">{valeur}</span></div>')


def bloc_addition(t, d):
    """Colonne « Addition » (maquette Serveur 2) : montants, partage (un seul, par personne, par article), mode annoncé coché."""
    tid = t["table_id"]
    a_regler = [c for c in d["commandes"] if c["a_encaisser"]]
    en_cours = [c for c in d["commandes"] if not c["a_encaisser"]]
    servi = sum((c["montant_total_ttc"] for c in a_regler), Decimal(0))
    cours = sum((c["montant_total_ttc"] for c in en_cours), Decimal(0))
    regle = sum((c["regle"] for c in a_regler), Decimal(0))
    du = servi - regle
    html = ligne_somme("Déjà servi", prix(servi)) + ligne_somme("Commande en cours", prix(cours))
    if regle:
        html += ligne_somme("Déjà réglé", "− " + prix(regle), couleur="#166534")
    st.markdown('<div class="titre" style="font-size:22px;margin-bottom:6px">Addition</div>' + html
                + ligne_somme("Total" if not regle else "Reste dû", prix(du + cours), fort=True), unsafe_allow_html=True)
    if not a_regler:
        st.caption("Rien à encaisser pour l'instant : les commandes seront à encaisser une fois servies.")
        return
    if cours:
        st.caption(f"À encaisser maintenant : {prix(du)}. La commande en cours s'ajoutera une fois servie.")
    cle_p = f"partage_{tid}"
    if d["partage"]:  # partage commencé : il reste le même jusqu'à la libération de la table
        st.session_state[cle_p] = PARTAGES_LIB[d["partage"]].capitalize()
    elif cle_p not in st.session_state:
        st.session_state[cle_p] = "Un seul"
    st.markdown('<div style="font-weight:700;margin-top:10px">Partager l\'addition</div>', unsafe_allow_html=True)
    choix_p = st.pills("Partager l'addition", list(PARTAGES), key=cle_p, label_visibility="collapsed", disabled=bool(d["partage"])) or "Un seul"
    partage = PARTAGES[choix_p]
    lignes, n, part_txt, montant = None, None, "", du
    if partage == "par_personne":
        if d["partage"]:
            n = int(d["parts_total"])
            st.caption(f"Partage commencé : {d['parts_payees']} part{'s' if d['parts_payees'] > 1 else ''} réglée{'s' if d['parts_payees'] > 1 else ''} sur {n}.")
        else:
            n = st.number_input("Nombre de personnes", min_value=2, max_value=20, value=2, step=1, key=f"pers_{tid}")
        restantes = n - d["parts_payees"]
        part = d["parts_payees"] + 1
        montant = du if restantes <= 1 else (du / restantes).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)  # comme db.encaisser
        part_txt = f"Part {part} sur {n} : "
        st.markdown(f'<div style="font-weight:700;color:{BLEU}">Part {part} sur {n} : {prix(montant)}</div>', unsafe_allow_html=True)
    elif partage == "par_article":
        st.caption("Cochez les articles réglés par cette personne.")
        lignes = {}
        for c in a_regler:
            for l in c["lignes"]:
                dispo = l["quantite"] - l["quantite_reglee"]
                if dispo <= 0:
                    continue
                g, dr = st.columns([3, 1.4], vertical_alignment="center")
                g.markdown(f"**{e(l['nom_article'])}**" + (f" · {e(l['options'])}" if l["options"] else "")
                           + f" <span style='color:#475569'>· {prix(l['prix_unitaire_ttc'])}</span>", unsafe_allow_html=True)
                if dispo == 1:
                    lignes[l["ligne_id"]] = int(dr.checkbox("Réglé", key=f"art_{tid}_{l['ligne_id']}", label_visibility="collapsed"))
                else:
                    lignes[l["ligne_id"]] = dr.number_input("Quantité", min_value=0, max_value=dispo, step=1,
                                                            key=f"art_{tid}_{l['ligne_id']}", label_visibility="collapsed")
        prix_l = {l["ligne_id"]: l["prix_unitaire_ttc"] for c in a_regler for l in c["lignes"]}
        montant = sum((prix_l[k] * q for k, q in lignes.items()), Decimal(0))
    cle_mode = f"mode_{tid}"
    if d["mode_souhaite"] and cle_mode not in st.session_state and not d["partage"]:  # R6 : coché d'avance, modifiable
        st.session_state[cle_mode] = MODES_LIB[d["mode_souhaite"]].capitalize()
    annonce = f" ({MODES_LIB[d['mode_souhaite']]} annoncé par le client, présélectionné)" if d["mode_souhaite"] else ""
    st.markdown(f'<div style="margin-top:10px"><b>Mode de règlement</b><span style="color:#475569">{annonce}</span></div>', unsafe_allow_html=True)
    st.pills("Règlement", list(MODES), key=cle_mode, label_visibility="collapsed")
    if err := st.session_state.pop(f"err_enc_{tid}", None):
        st.error(err)
    libere = montant >= du
    texte = (f"Encaisser et libérer la table · {prix(montant)}" if libere
             else f"Encaisser la part {d['parts_payees'] + 1} sur {n} · {prix(montant)}" if partage == "par_personne"
             else f"Encaisser la sélection · {prix(montant)}")
    with st.container(key=f"b_liberer_{tid}"):
        st.button(texte, key=f"enc_{tid}", width="stretch", disabled=montant <= 0, on_click=encaisser,
                  args=(tid, partage, montant, lignes, n, part_txt))


def fenetre_table(t):
    """Fenêtre d'une table (maquette Serveur 2) : commande en cours à gauche, addition à droite, transfert en haut.
    Elle reste ouverte après chaque action, sauf quand la table est libérée ou transférée."""
    @st.dialog(f"Table {t['numero_table']} · {ZONES.get(t['zone'], t['zone'])}", width="large", on_dismiss=fermer_table)
    def contenu():
        tid = t["table_id"]
        d = db.detail_table(choix, tid)
        if st.session_state.get(f"saisie_{tid}"):
            saisie_commande(t)
            return
        nb = sum(l["quantite"] for c in d["commandes"] for l in c["lignes"])  # R5 : des unités, pas des lignes
        infos = " · ".join(x for x in [f"ouverte à {d['ouverte']:%H:%M}" if d["ouverte"] else "",
                                       f"commandée {d['origine']}" if d["origine"] else "", pl(nb, "article") if nb else ""] if x)
        h1, h2 = st.columns([3, 1.3], vertical_alignment="center")
        h1.markdown(f'<div style="color:#475569">{infos or "Aucune commande en cours"}</div>', unsafe_allow_html=True)
        if d["commandes"]:
            with h2.popover("Transférer de table", icon=":material/swap_horiz:", width="stretch"):
                libres = [x for x in db.etat_tables(choix) if x["table_id"] != tid
                          and not (x["appel"] or x["commande"] or x["a_encaisser"])]
                st.session_state[f"lib_cible_{tid}"] = {x["table_id"]: x["numero_table"] for x in libres}
                if not libres:
                    st.caption("Aucune table libre.")
                else:
                    st.selectbox("Vers la table", [x["table_id"] for x in libres], key=f"cible_{tid}",
                                 format_func=lambda x: f"T{st.session_state[f'lib_cible_{tid}'][x]}")
                    st.caption("Commandes, addition et appels suivent le client. Le client garde son suivi.")
                    st.button("Transférer", type="primary", width="stretch", key=f"tr_{tid}", on_click=transferer, args=(tid,))
                if err := st.session_state.pop(f"err_tr_{tid}", None):
                    st.error(err)
        if ok := st.session_state.pop(f"ok_eq_{tid}", None):
            st.success(ok)
        g, dr = st.columns([1.1, 1], gap="medium")
        with g.container(key=f"f_commande_{tid}"):
            st.markdown('<div class="titre" style="font-size:22px">Commande en cours</div>', unsafe_allow_html=True)
            for a in d["appels"]:
                with st.container(key=f"appel_f_{a['appel_id']}"):
                    c1, c2 = st.columns([3, 2], vertical_alignment="center")
                    c1.markdown(f"**Le client {motif(a)}** · {minutes_depuis(a['date_heure_appel'])} min")
                    c2.button("Je m'en occupe", key=f"pf_{a['appel_id']}", on_click=prendre, args=(a["appel_id"],), type="primary", width="stretch")
            if not d["commandes"] and not d["appels"]:
                st.caption("Rien en cours à cette table.")
            en_cours = [c for c in d["commandes"] if not c["a_encaisser"]]
            a_regler = [c for c in d["commandes"] if c["a_encaisser"]]
            for c in en_cours + a_regler:
                lib, fond, txt = STATUTS[c["statut_commande"]]
                if c["a_encaisser"] and c["regle"]:
                    lib = f"Réglée en partie ({prix(c['regle'])})"
                note = f'<div style="font-size:13px;color:#92400E;margin-top:4px">« {e(c["note"])} »</div>' if c["note"] else ""
                st.markdown(f"""<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:10px">
                  <span style="font-size:13px;color:#475569">{c['commande_id']} · {c['date_heure_commande']:%H:%M}
                  {chrono(minutes_depuis(c['date_heure_commande'])) if not c['a_encaisser'] else ''}</span>
                  <span style="background:{fond};color:{txt};border-radius:999px;padding:3px 10px;font-size:13px;font-weight:700">{lib}</span></div>
                  {"".join(ligne_html(l) for l in c["lignes"])}{note}""", unsafe_allow_html=True)
                if c["statut_commande"] in ACTIONS:
                    if c["statut_commande"] == "nouvelle":
                        b1, b2 = st.columns([1, 1.6])
                        b1.button("Annuler", key=f"fn_{c['commande_id']}", on_click=db.annuler, args=(choix, c["commande_id"]), width="stretch")
                        b2.button("Accepter", key=f"fa_{c['commande_id']}", type="primary", on_click=db.avancer,
                                  args=(choix, c["commande_id"]), width="stretch")
                    else:
                        st.button(ACTIONS[c["statut_commande"]], key=f"fa_{c['commande_id']}", type="primary", on_click=db.avancer,
                                  args=(choix, c["commande_id"]), width="stretch")
            if commande_possible:
                with st.container(key=f"prendre_cmd_{tid}"):
                    st.button("+ Prendre une commande pour le client", key=f"prendre_{tid}", width="stretch",
                              on_click=lambda: st.session_state.update({f"saisie_{tid}": True}),
                              help="Pour un client sans téléphone : la commande part directement en préparation.")
        with dr.container(key=f"f_addition_{tid}"):
            bloc_addition(t, d)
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
                    st.markdown(f"""<div style="display:flex;justify-content:space-between;align-items:baseline"><b>Table {c['numero_table']} <span style="font-weight:500;color:#475569;font-size:13px">· {ZONES.get(c['zone'], e(c['zone'])).lower()}</span></b>
                      {chrono(minutes)}</div>
                      <div style="font-size:14px;color:#334155;margin-top:4px">{e(c['detail'])}</div>{note}
                      <div style="display:flex;justify-content:space-between;margin-top:6px"><b style="color:{BLEU}">{prix(c['montant_total_ttc'])}</b><span style="font-size:12px;color:#475569">{pl(c['nb_articles'], 'article')} · {cid}</span></div>""",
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
        st.markdown(f'<div class="titre" style="font-size:19px">Meilleures ventes</div><div style="font-size:13px;color:#475569;margin-bottom:8px">{periode}</div>',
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
        t1.markdown(f'<span class="titre" style="font-size:19px">Tables</span> <span style="font-size:13px;color:#475569">· '
                    f'{occ} occupée{"s" if occ > 1 else ""} sur {len(tables)}</span>', unsafe_allow_html=True)
        with t2.popover("Réglage", icon=":material/tune:", width="stretch"):
            st.number_input("« À vérifier » après (minutes)", min_value=5, max_value=120, step=5, value=db.seuil_a_verifier(choix),
                            key="seuil_verifier", help="Une table servie et non encaissée depuis plus longtemps apparaît dans la file "
                                                       "« À faire maintenant » des serveurs (D-59).")
            st.button("Enregistrer", type="primary", width="stretch", on_click=regler_seuil, key="b_seuil")
        st.caption("Touchez une table pour voir ses commandes, prendre un appel ou encaisser.")
        plan_salle(tables, 4)


# ---------- Tableau de bord du gérant (nouvelles fonctions, tâche 10, maquette Gérant 2, D-66) ----------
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
            # format français sur le texte seulement : la largeur CSS garde le point décimal (« 82,7% » serait ignoré, barre pleine)
            html = "".join(f"""<div style="margin:10px 0"><div style="display:flex;justify-content:space-between;font-size:15px">
              <b style="font-weight:600">{t}</b><span style="color:{GRIS}">{f"{v:,}".replace(",", " ")} · {f"{100 * v / base:.1f}".replace(".", ",")} %</span></div>
              <div style="height:10px;border-radius:5px;background:#E8EEFA;margin-top:4px"><div style="height:10px;border-radius:5px;width:{100 * v / base:.1f}%;background:{BLEU}"></div></div></div>"""
                           for t, v in etapes)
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


def saison_precedente():
    """C3 (nouvelles fonctions) : le dernier Ramadan comparé au précédent, calculé par l'entrepôt (migration 025)."""
    saisons = db.tb_saisons(choix)
    if not saisons:
        return
    s_ = saisons[0]
    with st.container(key="carte_saisons"):
        st.markdown(f'<div class="titre" style="font-size:20px">Ramadan {s_["annee"]} comparé au Ramadan '
                    f'{s_["annee_precedente"] or "précédent"}</div>', unsafe_allow_html=True)
        if s_["annee_precedente"] is None:
            st.caption("Pas de Ramadan précédent dans les données de l'établissement : pas de comparaison possible.")
            return
        def pct(x):
            return f"{100 * float(x):.1f} %".replace(".", ",")
        def ev(a, b, unite="%"):
            if a is None or b is None or not float(b):
                return "–"
            if unite == "pts":
                return f"{100 * (float(a) - float(b)):+.1f} pts".replace(".", ",")
            return f"{100 * (float(a) / float(b) - 1):+.1f} %".replace(".", ",")
        lignes = [["Commandes par jour", f'{float(s_["commandes_par_jour_precedentes"]):.1f}'.replace(".", ","),
                   f'{float(s_["commandes_par_jour"]):.1f}'.replace(".", ","), ev(s_["commandes_par_jour"], s_["commandes_par_jour_precedentes"])],
                  ["Chiffre d'affaires", montant(s_["ca_precedent"]), montant(s_["ca_servi"]), ev(s_["ca_servi"], s_["ca_precedent"])],
                  ["Panier moyen (K14)", prix(s_["panier_precedent"]), prix(s_["panier_moyen"]), ev(s_["panier_moyen"], s_["panier_precedent"])],
                  ["Part des commandes du soir (K23)", pct(s_["part_soir_precedente"]), pct(s_["part_soir"]),
                   ev(s_["part_soir"], s_["part_soir_precedente"], "pts")],
                  ["Plats en tête", e(s_["plats_en_tete_precedents"] or "–"), e(s_["plats_en_tete"] or "–"), ""]]
        st.markdown(tableau_html(["", f'Ramadan {s_["annee_precedente"]}', f'Ramadan {s_["annee"]}', "Écart"], lignes, droite=(3,),
                                 note=f'Du {s_["date_debut"]:%d/%m} au {s_["date_fin"]:%d/%m/%Y} ({s_["jours"]} jours). Les Ramadans n\'ont '
                                      'pas la même durée ni les mêmes dates : comparer les commandes par jour plutôt que les totaux. '
                                      'Soir : de 19 h à 2 h, comme K23 dans Power BI.'), unsafe_allow_html=True)


# Indicateur K28 du référentiel des KPI (AJ-2) : erreur de la prévision.
def prevision():
    """C4 (nouvelles fonctions) : affluence attendue la semaine prochaine, moyenne des 8 dernières semaines hors Ramadan, calculée
    par l'entrepôt (migration 025), avec son erreur mesurée sur les 4 dernières semaines contre la prévision naïve."""
    prev = db.prevision_affluence(choix)
    ev_ = db.prevision_evaluation(choix)
    with st.container(key="carte_prevision"):
        st.markdown('<div class="titre" style="font-size:20px">Affluence prévue la semaine prochaine</div>', unsafe_allow_html=True)
        if not prev:
            st.caption("Pas assez d'historique pour prévoir l'affluence.")
            return
        m = {(a["jour_semaine"], a["heure"]): float(a["commandes_prevues"]) for a in prev}
        heures_ = range(min(7, min(h for _, h in m)), max(h for _, h in m) + 1)
        haut = max(m.values())
        par_jour = {j: sum(v for (jj, _), v in m.items() if jj == j) for j in range(1, 8)}
        tete = "".join(f'<div style="font-size:10px;color:{GRIS};text-align:center">{h if h % 2 == 0 else ""}</div>' for h in heures_)
        cases = "".join(f'<div style="font-size:12px;color:{GRIS};align-self:center">{JOURS_COURTS[j - 1]}</div>' + "".join(
            f'<div title="{JOURS_COURTS[j - 1]} {h} h : {m.get((j, h), 0):.1f} commande(s) attendue(s)" style="height:22px;border-radius:6px;'
            f'background:{"#F1F5F9" if not m.get((j, h)) else f"rgba(124,58,237,{0.15 + 0.85 * m[(j, h)] / haut:.2f})"}"></div>'
            for h in heures_) + f'<div style="font-size:12px;color:{GRIS};align-self:center;text-align:right">{par_jour[j]:.1f}</div>'
            for j in range(1, 8))
        st.markdown(f'<div style="display:grid;grid-template-columns:34px repeat({len(heures_)}, minmax(0, 1fr)) 38px;gap:3px">'
                    f'<div></div>{tete}<div style="font-size:10px;color:{GRIS};text-align:right">/ jour</div>{cases}</div>',
                    unsafe_allow_html=True)
        if ev_:
            mieux = float(ev_["erreur_moyenne"]) < float(ev_["erreur_naive"]) if ev_["erreur_naive"] is not None else None
            f2 = lambda x: f"{float(x):.1f}".replace(".", ",")
            verdict = ("meilleure que" if mieux else "pas meilleure que") if mieux is not None else "non comparée à"
            st.markdown(f'<div style="background:{"#ECFDF5" if mieux else "#FFF7ED"};color:{"#166534" if mieux else "#9A3412"};'
                        f'border-radius:12px;padding:10px 14px;font-size:14px;margin-top:8px">Sur les 4 dernières semaines '
                        f'({ev_["date_debut"]:%d/%m} au {ev_["date_fin"]:%d/%m}), la prévision s\'est trompée de <b>{f2(ev_["erreur_moyenne"])} '
                        f'commande(s) par jour</b> en moyenne, pour {f2(ev_["commandes_par_jour"])} servies par jour : {verdict} '
                        f'« comme la semaine dernière » ({f2(ev_["erreur_naive"]) if ev_["erreur_naive"] is not None else "–"}).</div>',
                        unsafe_allow_html=True)
        st.caption("Moyenne des mêmes jour et heure sur les 8 dernières semaines, jours de Ramadan exclus. Plus foncé = plus de "
                   "commandes attendues ; à droite, le total attendu par jour. Une estimation pour préparer le service, pas une promesse.")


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
    if per == "Ramadan":
        saison_precedente()
    analyses(per, lignes_tb)
    prevision()
tableau()
ouverte = st.session_state.get("table_ouverte")
if ouverte:
    t = next((t for t in db.etat_tables(choix) if t["table_id"] == ouverte), None)  # seulement une table de l'établissement du compte
    if t:
        fenetre_table(t)
