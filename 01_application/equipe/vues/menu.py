# -*- coding: utf-8 -*-
"""Menu (lot 2) : gestion de la carte par l'équipe.

Serveur et gérant : mettre un article en rupture pour aujourd'hui (il disparaît du menu client), ou le rendre disponible.
Gérant seulement : changer un prix, modifier une description, retirer ou remettre un article, ajouter un article.
Règle des prix (décision D-27) : voir db.changer_prix.
Nouvelles fonctions (tâche 9, maquette Gérant 1, V5) : liste en colonnes Prix, Coût de revient, Marge, Visible, Disponibilité,
Action ; cartes saisonnières programmées (C1, D-69) ; horaires de visibilité ; allergènes (liste fermée, PO-10).
"""
from datetime import time

import streamlit as st

from commun import db
from commun.recherche import chercher
from commun.theme import BLEU, GRIS, e, icone_article, pills_defilantes, pl, prix

u = st.session_state.get("utilisateur")
if not u:
    st.warning("Connexion requise.")
    st.stop()
etab, gerant = u["etablissement_id"], u["role"] == "gerant"

if "message_menu" in st.session_state:
    st.toast(st.session_state.pop("message_menu"), icon=":material/check_circle:")


def retirer(article_id, nom, oui):
    db.retirer_article(etab, article_id, oui)
    st.session_state.message_menu = f"{nom} : {'retiré de la carte' if oui else 'remis sur la carte'}"


articles = db.carte(etab)
actifs = [a for a in articles if not a["retire"] and not a["a_venir"]]
retires = [a for a in articles if a["retire"]]
a_venir = [a for a in articles if a["a_venir"] and not a["retire"]]
ruptures = [a for a in actifs if a["rupture"]]
hors_saison = [a for a in actifs if not a["en_saison"]]

st.markdown(f'<div class="titre" style="font-size:32px">Menu</div>'
            f'<div style="color:{GRIS}">{e(u["nom_etablissement"])} · {pl(len(actifs), "article")}'
            f'{"" if gerant else " · signalez les articles en rupture : ils disparaissent du menu des clients"}</div>',
            unsafe_allow_html=True)


def heure(t):
    return f"{t.hour} h" + (f" {t.minute:02d}" if t.minute else "")


def visible(a):
    """Colonne Visible : horaires du jour, puis cartes saisonnières (dates saisies par le gérant, D-69)."""
    h = "Toute la journée" if a["heure_debut"] is None else f"{heure(a['heure_debut'])} à {heure(a['heure_fin'])}"
    return h + (f'<div style="font-size:12px;color:{GRIS}">{e(a["cartes"])}</div>' if a["cartes"] else "")


def dispo(a):
    if a["rupture"]:
        return ("En rupture", "#FFEDD5", "#9A3412")
    if not a["en_saison"]:
        return ("Hors saison", "#F1F5F9", "#475569")
    return ("Disponible", "#DCFCE7", "#166534")


# ---------- Cartes saisonnières (gérant, C1, D-69) ----------
if gerant:
    cartes = db.cartes_saisonnieres(etab)
    with st.container(key="bandeau_cartes"):
        b1, b2 = st.columns([4, 1.3], vertical_alignment="center")
        b1.markdown(f"""<div style="color:{BLEU};font-weight:700;font-size:17px">Cartes saisonnières</div>
          <div style="color:#1E3A8A;font-size:14px">Préparez la carte Ramadan (ftour, shour) ou la carte d'été à l'avance : ses articles
          ne s'affichent qu'entre les dates choisies. Les prix ne changent pas.</div>""", unsafe_allow_html=True)
        with b2.popover("Programmer une carte", icon=":material/event:", width="stretch"):
            with st.form("prog_saison", clear_on_submit=True, border=False):
                nom_c = st.text_input("Nom de la carte", max_chars=40, placeholder="Ex. : Ramadan, Été")
                d1, d2 = st.columns(2)
                deb = d1.date_input("Du", value=db.maintenant().date(), format="DD/MM/YYYY")
                fin = d2.date_input("Au", value=db.maintenant().date(), format="DD/MM/YYYY")
                choix_a = st.multiselect("Articles de cette carte", [a["article_id"] for a in actifs],
                                         format_func=lambda x: next(a["nom_article"] for a in actifs if a["article_id"] == x),
                                         placeholder="Choisir les articles")
                st.caption("Les dates sont celles que vous saisissez : elles ne sont jamais calculées (le calendrier du Ramadan "
                           "varie). En dehors de ces dates, ces articles n'apparaissent pas dans le menu des clients.")
                if st.form_submit_button("Programmer", type="primary", width="stretch"):
                    try:
                        db.programmer_carte(etab, nom_c, deb, fin, choix_a)
                        st.session_state.message_menu = f"Carte « {nom_c.strip()} » programmée du {deb:%d/%m} au {fin:%d/%m}"
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))
        # C2 (nouvelles fonctions) : suggestion tirée de K23, calculée par l'entrepôt (migration 025). Rien n'est programmé
        # sans le gérant : il choisit les dates (D-69) et peut retirer des plats avant de valider.
        sugg = [x for x in db.suggestion_carte(etab) if x["a_la_carte"]]
        if sugg:
            x0 = sugg[0]
            s1, s2 = st.columns([4, 1.3], vertical_alignment="center")
            s1.markdown(f'<div style="background:#F5F3FF;border-radius:12px;padding:10px 14px;font-size:14px;color:#4C1D95">'
                        f'<b>Suggestion :</b> pendant le Ramadan {x0["annee_ramadan"]}, {100 * float(x0["part_soir_ramadan"]):.0f} % de vos '
                        f'commandes étaient servies le soir (19 h à 2 h), contre {100 * float(x0["part_soir_hors"]):.0f} % le reste de l\'année. '
                        f'Une carte du soir pour le prochain Ramadan pourrait reprendre vos plats les plus servis le soir : '
                        f'{e(", ".join(x["nom_article"] for x in sugg))}.</div>', unsafe_allow_html=True)
            with s2.popover("Préparer cette carte", icon=":material/lightbulb:", width="stretch"):
                with st.form("prog_suggestion", clear_on_submit=True, border=False):
                    nom_s = st.text_input("Nom de la carte", value="Ramadan soir", max_chars=40)
                    d1, d2 = st.columns(2)
                    deb_s = d1.date_input("Du", value=db.maintenant().date(), format="DD/MM/YYYY", key="sugg_du")
                    fin_s = d2.date_input("Au", value=db.maintenant().date(), format="DD/MM/YYYY", key="sugg_au")
                    ids_actifs = {a["article_id"] for a in actifs}
                    choix_s = st.multiselect("Articles", [a["article_id"] for a in actifs],
                                             default=[x["article_id"] for x in sugg if x["article_id"] in ids_actifs],
                                             format_func=lambda i: next(a["nom_article"] for a in actifs if a["article_id"] == i))
                    st.caption("Saisissez les dates du prochain Ramadan : elles ne sont jamais calculées (D-69).")
                    if st.form_submit_button("Programmer", type="primary", width="stretch"):
                        try:
                            db.programmer_carte(etab, nom_s, deb_s, fin_s, choix_s)
                            st.session_state.message_menu = f"Carte « {nom_s.strip()} » programmée du {deb_s:%d/%m} au {fin_s:%d/%m}"
                            st.rerun()
                        except ValueError as err:
                            st.error(str(err))
        for k in cartes:
            k1, k2 = st.columns([4, 1.3], vertical_alignment="center")
            k1.markdown(f'<div style="font-size:14px"><b>{e(k["nom"])}</b> · du {k["date_debut"]:%d/%m/%Y} au {k["date_fin"]:%d/%m/%Y}'
                        f'{" · <b style=color:#166534>en cours</b>" if k["active"] else ""} · '
                        f'{e(", ".join(k["articles"])) or "aucun article"}</div>', unsafe_allow_html=True)
            k2.button("Supprimer", key=f"supp_carte_{k['carte_id']}", on_click=db.supprimer_carte, args=(etab, k["carte_id"]),
                      icon=":material/delete:", width="stretch", type="tertiary")

    # ---------- Ajouter un article (gérant) ----------
    with st.expander("＋ Nouvel article"):
        cats = db.categories(etab)
        with st.form("ajout", clear_on_submit=True, border=False):
            c1, c2, c3 = st.columns([2, 3, 1.4])
            cat = c1.selectbox("Catégorie", cats, format_func=lambda c: c["nom_categorie"])
            nom = c2.text_input("Nom", max_chars=40, placeholder="Ex. : Café glacé")
            p = c3.number_input("Prix TTC (DT)", min_value=0.0, max_value=500.0, step=0.1, format="%.3f")
            desc = st.text_input("Description (facultative)", max_chars=120, placeholder="Ex. : Express, glaçons et lait frais")
            if st.form_submit_button("Ajouter à la carte", type="primary", icon=":material/add:"):
                try:
                    db.ajouter_article(etab, cat["categorie_id"], nom, desc, p)
                    st.session_state.message_menu = f"{nom.strip()} ajouté à la carte à {prix(p)}"
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))

# ---------- Filtres : catégories, ruptures, hors saison ----------
noms_cat = list(dict.fromkeys(a["nom_categorie"] for a in actifs))
options = {f"Tout ({len(actifs)})": lambda a: True}
for c in noms_cat:
    options[f"{c} ({sum(a['nom_categorie'] == c for a in actifs)})"] = (lambda c: lambda a: a["nom_categorie"] == c)(c)
if ruptures:
    options[f"En rupture ({len(ruptures)})"] = lambda a: a["rupture"]
if hors_saison:
    options[f"Hors saison ({len(hors_saison)})"] = lambda a: not a["en_saison"]
def effacer_recherche():
    st.session_state["recherche_gerant"] = ""


f1, f2 = st.columns([3, 1.3], vertical_alignment="center")
with f1:  # flèches ‹ › : la rangée de filtres glisse d'une bulle à la fois (nouvelles fonctions)
    choix = pills_defilantes("Filtre", list(options), "filtre_menu", default=list(options)[0]) or list(options)[0]
with f2.container(key="recherche_gerant_bloc"):
    r1, r2 = st.columns([6, 1], vertical_alignment="center")
    q = r1.text_input("Rechercher", placeholder="Rechercher un article", icon=":material/search:", label_visibility="collapsed",
                      key="recherche_gerant").strip()
    if q:
        r2.button("×", key="effacer_recherche", on_click=effacer_recherche, help="Effacer la recherche", width="stretch")
liste = [a for a in actifs if options.get(choix, options[list(options)[0]])(a)]
exact = True
if q:  # sans accents ni majuscules, articles proches en cas de faute de frappe
    liste, exact = chercher(liste, q)
    if not liste:
        st.info(f"Aucun article ne correspond à « {q} ». Essayez un autre mot.")
        st.button("Voir tous les articles", on_click=effacer_recherche, icon=":material/restaurant_menu:")
    elif not exact:
        st.caption(f"Pas de résultat exact pour « {q} » : voici les articles les plus proches.")
rangs = {c: i for i, c in enumerate(noms_cat)}

# ---------- Liste en colonnes (V5) ----------
LARGEURS = [3, 1.4, 1.4, 0.8, 1.6, 1.3, 1.9] if gerant else [4, 1.6, 1.5, 1.6]
ENTETES = (["Article", "Prix", "Coût de revient", "Marge", "Visible", "Disponibilité", "Action"] if gerant
           else ["Article", "Prix", "Disponibilité", "Action"])
DROITE = {"Prix", "Coût de revient", "Marge"}
with st.container(key="tableau_menu"):
    cols = st.columns(LARGEURS, vertical_alignment="center")
    for c, t in zip(cols, ENTETES):
        c.markdown(f'<div class="entete-menu" style="text-align:{"right" if t in DROITE else "left"}">{t}</div>', unsafe_allow_html=True)
    for a in liste:
        aid = a["article_id"]
        texte, fond, couleur = dispo(a)
        prochain = (f'<div style="font-size:12px;color:{BLEU}">→ {prix(a["prochain_prix"])} dès le {a["prochain_date"]:%d/%m}</div>'
                    if a["prochain_prix"] is not None else "")
        cols = st.columns(LARGEURS, vertical_alignment="center")
        cols[0].markdown(f"""<div style="display:flex;gap:10px;align-items:center">
          {icone_article(a['nom_article'], a['nom_categorie'], rangs.get(a['nom_categorie'], 0))}
          <div style="min-width:0"><div style="font-weight:700">{e(a['nom_article'])}</div>
          <div style="font-size:13px;color:{GRIS}">{e(a['nom_categorie'])}{" · saison" if a["cartes"] else ""}</div></div></div>""",
                         unsafe_allow_html=True)
        cols[1].markdown(f'<div style="text-align:right">{prix(a["prix_ttc"]) if a["prix_ttc"] is not None else "–"}{prochain}</div>',
                         unsafe_allow_html=True)
        i = 2
        if gerant:
            cout = a["cout_revient"]
            cols[2].markdown(f'<div style="text-align:right;{"" if cout is not None else f"color:{GRIS}"}">'
                             f'{prix(cout) if cout is not None else "non saisi"}</div>', unsafe_allow_html=True)
            marge = ("–" if cout is None or not a["prix_ttc"] else
                     f'{100 * (float(a["prix_ttc"]) - float(cout)) / float(a["prix_ttc"]):.0f} %')  # marge seulement si coût saisi
            cols[3].markdown(f'<div style="text-align:right;font-weight:700">{marge}</div>', unsafe_allow_html=True)
            cols[4].markdown(f'<div style="font-size:14px">{visible(a)}</div>', unsafe_allow_html=True)
            i = 5
        cols[i].markdown(f'<span class="badge" style="background:{fond};color:{couleur};margin:0">{texte}</span>', unsafe_allow_html=True)
        action = cols[i + 1]
        if a["rupture"]:
            action.button("Remettre", key=f"rem_rup_{aid}", on_click=db.signaler_rupture, args=(etab, aid, False, u["utilisateur_id"]),
                          type="tertiary", width="stretch")
        elif not gerant:
            action.button("Mettre en rupture", key=f"rup_{aid}", on_click=db.signaler_rupture,
                          args=(etab, aid, True, u["utilisateur_id"]), width="stretch")
        if gerant and not a["rupture"]:
            with action.popover("Saisir le coût" if a["cout_revient"] is None else "Modifier", width="stretch"):
                with st.form(f"modif_{aid}", border=False):
                    nv = st.number_input("Prix TTC (DT)", min_value=0.1, max_value=500.0, step=0.1, format="%.3f",
                                         value=float(a["prix_ttc"] or 1))
                    desc = st.text_input("Description", value=a["description"] or "", max_chars=120)
                    cout = st.number_input("Coût de revient (DT, facultatif)", min_value=0.0, max_value=500.0, step=0.1, format="%.3f",
                                           value=float(a["cout_revient"]) if a["cout_revient"] is not None else None,
                                           help="Ce que l'article coûte au café (ingrédients). Il sert à calculer la marge ; "
                                                "les clients ne le voient pas.")
                    toute = st.toggle("Visible toute la journée", value=a["heure_debut"] is None)
                    h1, h2 = st.columns(2)
                    hd = h1.time_input("De", value=a["heure_debut"] or time(7, 0), step=1800, disabled=False)
                    hf = h2.time_input("À", value=a["heure_fin"] or time(12, 0), step=1800)
                    st.caption("Horaires utilisés seulement si « Visible toute la journée » est désactivé. Une fin plus tôt que "
                               "le début passe minuit (ex. : 22 h à 2 h pour le shour).")
                    connus = a["allergenes"] is not None
                    renseigne = st.toggle("Allergènes renseignés", value=connus,
                                          help="Désactivé : le client lit « allergènes non renseignés, demandez au serveur ».")
                    allerg = st.multiselect("Allergènes présents (14 allergènes de l'UE)", list(db.ALLERGENES),
                                            default=a["allergenes"] or [], format_func=lambda x: db.ALLERGENES[x][0],
                                            placeholder="Aucun des 14")
                    st.caption("Si l'article a déjà été commandé aujourd'hui, le nouveau prix s'applique à partir de demain.")
                    if st.form_submit_button("Enregistrer", type="primary", width="stretch"):
                        msg = []
                        try:
                            if (desc or "") != (a["description"] or ""):
                                db.modifier_description(etab, aid, desc)
                                msg.append("description mise à jour")
                            ancien = float(a["cout_revient"]) if a["cout_revient"] is not None else None
                            if (cout is None) != (ancien is None) or (cout is not None and abs(cout - ancien) > 0.0005):
                                db.changer_cout(etab, aid, cout)
                                msg.append("coût de revient " + (prix(cout) if cout is not None else "effacé"))
                            nd, nf = (None, None) if toute else (hd, hf)
                            if (nd, nf) != (a["heure_debut"], a["heure_fin"]):
                                db.changer_visibilite(etab, aid, nd, nf)
                                msg.append("visible toute la journée" if nd is None else f"visible de {heure(nd)} à {heure(nf)}")
                            nl = sorted(allerg) if renseigne else None
                            if nl != (sorted(a["allergenes"]) if a["allergenes"] is not None else None):
                                db.changer_allergenes(etab, aid, nl)
                                msg.append("allergènes mis à jour")
                            r = db.changer_prix(etab, aid, nv, u["utilisateur_id"])
                            if r:
                                effet, lignes, cmds = r
                                quand = "dès aujourd'hui" if effet == db.maintenant().date() else f"à partir du {effet:%d/%m}"
                                msg.append(f"prix {prix(nv)} {quand}" + (f" ({pl(cmds, 'commande simulée recalculée', 'commandes simulées recalculées')})" if cmds else ""))
                            st.session_state.message_menu = f"{a['nom_article']} : " + (", ".join(msg) if msg else "aucun changement")
                            st.rerun()
                        except ValueError as err:
                            st.error(str(err))
                st.button("Mettre en rupture aujourd'hui", key=f"rup_{aid}", on_click=db.signaler_rupture,
                          args=(etab, aid, True, u["utilisateur_id"]), icon=":material/block:", width="stretch")
                st.button("Retirer de la carte", key=f"ret_{aid}", on_click=retirer, args=(aid, a["nom_article"], True),
                          icon=":material/remove_circle:", width="stretch")

if gerant:
    st.caption("La marge ne s'affiche que si le coût est saisi : aucun coût n'est inventé. Un article en rupture disparaît du menu "
               "des clients pour la journée ; un article hors saison ou hors de ses horaires n'y apparaît pas non plus.")

if retires and gerant:
    with st.expander(f"Articles retirés ({len(retires)})"):
        for a in retires:
            c1, c2 = st.columns([4, 1.5], vertical_alignment="center")
            c1.markdown(f"**{e(a['nom_article'])}** · {e(a['nom_categorie'])} · retiré le {a['date_retrait']:%d/%m/%Y}")
            c2.button("Remettre", key=f"rem_{a['article_id']}", on_click=retirer, args=(a["article_id"], a["nom_article"], False), width="stretch")
if a_venir:
    st.caption(f"{pl(len(a_venir), 'article')} du jeu simulé {'arrive' if len(a_venir) == 1 else 'arrivent'} plus tard sur la carte : "
               + ", ".join(f"{a['nom_article']} ({a['date_ajout']:%d/%m})" for a in a_venir) + ".")
