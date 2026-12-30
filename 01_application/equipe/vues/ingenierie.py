# -*- coding: utf-8 -*-
"""Ingénierie de menu (gérant, formule Pro ; évolutions 2.2 de la version 2, tâche 8, B1, maquette Gérant 3).

Classe de chaque article selon la règle exacte de K22 (page Power BI TB-6) : popularité (part des quantités servies
au moins égale à 70 % de la moyenne) et marge unitaire (au moins égale à la marge moyenne pondérée).
Calculée par dbt (application.app_ingenierie_menu) et copiée chaque nuit (migration 016) : l'application ne recalcule
rien (D-57). Jours de rupture exclus de la popularité (D-62). Coût saisi par le gérant, sinon taux estimé de la
catégorie, toujours affiché « estimé » (D-67, R9).
Améliorations après mesure (jalon 4) : B2 historique des classes sur 6 mois (dbt, migration 024), B3 alerte sur un coût
saisi il y a plus de 6 mois, B4 simulation de prix avec l'élasticité de la catégorie (phase 7), en fourchette."""
import altair as alt
import pandas as pd
import streamlit as st

from commun import db
from commun.theme import GRIS, e, pl, prix, tableau_html

u = st.session_state.get("utilisateur")
if not u or u["role"] != "gerant":
    st.warning("Page réservée au gérant.")
    st.stop()

CLASSES = {  # classe : (couleur, pluriel, action suggérée)
    "Vedette": ("#1D4ED8", "Vedettes", "Garder en tête du menu"),
    "Cheval de labour": ("#15803D", "Chevaux de labour", "Hausse de prix légère ou formule"),
    "Énigme": ("#7C3AED", "Énigmes", "Revoir photo, nom, position"),
    "Poids mort": ("#C2410C", "Poids morts", "Retravailler ou retirer"),
}

st.markdown('<div style="display:flex;align-items:center;gap:12px"><div class="titre" style="font-size:32px">Ingénierie de menu</div>'
            '<span style="background:#EDE9FE;color:#5B21B6;border-radius:999px;padding:3px 12px;font-size:13px;font-weight:700">'
            'Formule Pro</span></div>', unsafe_allow_html=True)

if u["nom_formule"] != "Pro":
    # Pas d'exemple tiré d'un autre établissement : ses données ne doivent pas être montrées à un autre client.
    st.markdown(f"""<div style="background:#fff;border-radius:20px;padding:20px 22px;margin-top:14px;max-width:760px">
      <div class="titre" style="font-size:22px;margin:0 0 6px">Savoir quels plats garder, mettre en avant ou retirer</div>
      <div style="color:#334155;line-height:1.6">
        • Chaque plat classé selon sa popularité et sa marge : vedette, cheval de labour, énigme ou poids mort.<br>
        • Une action suggérée pour chaque plat, à partir de vos propres commandes des 30 derniers jours.<br>
        • Les jours de rupture ne pénalisent pas un plat.</div>
      <div style="color:{GRIS};font-size:14px;margin-top:10px">Votre formule actuelle : <b>{e(u['nom_formule'] or '–')}</b>.
        Pour passer en formule Pro, contactez votre conseiller MenuScan.</div></div>""", unsafe_allow_html=True)
    if db.demo_en_ligne():
        st.caption("Démonstration : pour voir cette page remplie, déconnectez-vous puis entrez avec « Gérant · formule Pro ».")
    st.stop()

df = pd.DataFrame(db.ingenierie_menu(u["etablissement_id"]))
if df.empty or df["classe"].isna().all():
    st.info("Pas encore d'ingénierie de menu pour votre carte : elle est calculée chaque nuit à partir des plats servis "
            "sur les 30 derniers jours.")
    st.stop()

for c in ["quantite_ajustee", "marge_unitaire", "seuil_popularite", "seuil_marge_unitaire", "cout_revient", "prix_actuel", "ca_ttc"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
p = df.iloc[0]
classes = df[df.classe.notna()].copy()
estimes = int((classes.statut_cout == "estimé").sum())
st.markdown(f'<div style="color:{GRIS}">Du {p.date_debut:%d/%m/%Y} au {p.date_fin:%d/%m/%Y} ({p.nb_jours} jours), '
            f'{pl(len(classes), "plat servi", "plats servis")}. Règle de K22, calculée chaque nuit par l\'entrepôt ; '
            'les jours de rupture ne comptent pas.</div>', unsafe_allow_html=True)

# Matrice popularité × marge, avec les deux seuils de K22
seuil_x, seuil_y = float(p.seuil_popularite), float(p.seuil_marge_unitaire)
classes["couleur"] = classes.classe.map(lambda k: CLASSES[k][0])
classes["etiquette"] = classes.nom_article + classes.statut_cout.map(lambda s: " *" if s == "estimé" else "")
base = alt.Chart(classes).encode(
    x=alt.X("quantite_ajustee:Q", title=f"Plats servis sur {p.nb_jours} jours (jours de rupture exclus)",
            scale=alt.Scale(zero=True, domainMax=float(classes.quantite_ajustee.max()) * 1.2)),  # place pour les noms
    y=alt.Y("marge_unitaire:Q", title="Marge unitaire (DT TTC)", scale=alt.Scale(zero=True)),
    tooltip=[alt.Tooltip("nom_article:N", title="Article"), alt.Tooltip("classe:N", title="Classe"),
             alt.Tooltip("quantite:Q", title="Servis"), alt.Tooltip("marge_unitaire:Q", title="Marge unitaire", format=".3f"),
             alt.Tooltip("statut_cout:N", title="Coût")])
points = base.mark_circle(size=140, opacity=0.95).encode(color=alt.Color("couleur:N", scale=None))
etiquettes = base.mark_text(align="left", dx=9, fontSize=11, color="#0F172A").encode(text="etiquette:N")
regles = (alt.Chart(pd.DataFrame({"x": [seuil_x]})).mark_rule(strokeDash=[5, 5], color="#94A3B8").encode(x="x:Q")
          + alt.Chart(pd.DataFrame({"y": [seuil_y]})).mark_rule(strokeDash=[5, 5], color="#94A3B8").encode(y="y:Q"))

gauche, droite = st.columns([2.6, 1], gap="medium")
with gauche:
    with st.container(border=True):
        st.altair_chart((regles + points + etiquettes).properties(height=460), width="stretch")
        st.caption(f"Lignes pointillées : 70 % de la popularité moyenne ({seuil_x:.1f} plats servis) et marge unitaire "
                   f"moyenne pondérée ({prix(seuil_y)}), comme K22.".replace(".", ",", 1)
                   + (" * coût estimé par le taux de la catégorie." if estimes else ""))
with droite:
    for k, (couleur, pluriel, action) in CLASSES.items():
        n = int((classes.classe == k).sum())
        st.markdown(f"""<div style="background:#fff;border-radius:18px;border-left:5px solid {couleur};padding:14px 18px;margin-bottom:12px">
          <div style="display:flex;justify-content:space-between;align-items:baseline">
            <div class="titre" style="font-size:21px;color:{couleur}">{pluriel}</div>
            <div class="titre" style="font-size:24px;color:{couleur}">{n}</div></div>
          <div style="color:{GRIS};font-size:14px">{action}.</div></div>""", unsafe_allow_html=True)

# Bandeau : coûts estimés, articles sans coût, articles non servis
non_servis = df[(df.quantite == 0) & (df.statut_article == "propose") & (df.jours_disponibles > 0)]
sans_cout = df[(df.statut_cout == "sans coût") & (df.quantite > 0)]
morceaux = []
if estimes:
    morceaux.append(f"<b>Coûts estimés :</b> {pl(estimes, 'plat')} sans coût saisi, marge calculée avec le taux de sa catégorie "
                    "(« estimé », pas un coût réel).")
if len(sans_cout):
    morceaux.append(f"<b>Sans coût saisi :</b> {e(', '.join(sans_cout.nom_article))}, listés à part.")
hs = df[(df.jours_hors_saison > 0) & (df.jours_disponibles > 0) & df.classe.notna()]
hs_tout = df[(df.jours_hors_saison > 0) & (df.jours_disponibles == 0)]
if len(hs):  # D-69 : la popularité est jugée sur les jours en saison, comme pour les ruptures
    morceaux.append("<b>Hors saison sur la période :</b> " + e(", ".join(
        f"{a.nom_article} ({pl(int(a.jours_hors_saison), 'jour')} hors saison)" for a in hs.itertuples()))
        + ", jugés sur leurs jours en saison.")
if len(hs_tout):
    morceaux.append(f"<b>Hors saison toute la période :</b> {e(', '.join(hs_tout.nom_article))} (non classés).")
if len(non_servis):
    morceaux.append(f"<b>Non servis sur la période :</b> {e(', '.join(non_servis.nom_article))} (non classés).")
# B3 : un coût saisi il y a plus de 6 mois peut ne plus refléter les prix d'achat, la marge devient douteuse
limite_cout = db.maintenant().date() - pd.Timedelta(days=183)
# Comparaison entre dates pandas : .dt.date sur une colonne toute vide rend un type datetime64 que pandas 3 refuse de
# comparer à une date Python (écran en erreur tant qu'aucun coût n'est saisi, cas de la démonstration remise à zéro).
anciens = df[df.cout_actuel.notna() & df.date_maj_cout.notna()
            & (pd.to_datetime(df.date_maj_cout) < pd.Timestamp(limite_cout))]
if len(anciens):
    morceaux.append("<b>Coûts à vérifier :</b> " + e(", ".join(f"{a.nom_article} (saisi le {pd.Timestamp(a.date_maj_cout):%d/%m/%Y})"
                                                              for a in anciens.itertuples()))
                    + " : saisis il y a plus de 6 mois, la marge peut ne plus être juste.")
if morceaux:
    c1, c2 = st.columns([4, 1], vertical_alignment="center")
    c1.markdown('<div style="background:#fff;border-radius:16px;padding:12px 18px;line-height:1.6">'
                + "<br>".join(morceaux) + "</div>", unsafe_allow_html=True)
    if estimes or len(sans_cout) or len(anciens):
        c2.page_link("vues/menu.py", label="Saisir les coûts", icon=":material/arrow_forward:")

# B2 : classe des 6 derniers mois complets, un carré par mois aux couleurs des classes (calculée par dbt, migration 024)
CARRES = {"Vedette": "🟦", "Cheval de labour": "🟩", "Énigme": "🟪", "Poids mort": "🟧"}
hist = pd.DataFrame(db.ingenierie_historique(u["etablissement_id"]))
mois_hist = sorted(hist.mois.unique()) if not hist.empty else []
def suite(aid):
    if hist.empty:
        return "–"
    h = hist[hist.article_id == aid].set_index("mois")["classe"]
    return "".join(CARRES.get(h.get(m), "⬜") for m in mois_hist)
def changements(aid):
    h = hist[hist.article_id == aid].sort_values("mois")["classe"].tolist() if not hist.empty else []
    return sum(1 for x, y in zip(h, h[1:]) if x != y)
if mois_hist:
    dernier, avant = mois_hist[-1], (mois_hist[-2] if len(mois_hist) > 1 else None)
    hd = hist[hist.mois == dernier].set_index("article_id")["classe"]
    ha = hist[hist.mois == avant].set_index("article_id")["classe"] if avant is not None else pd.Series(dtype=str)
    communs = hd.index.intersection(ha.index)
    bouge = int((hd[communs] != ha[communs]).sum())
    st.markdown(f'<div style="color:{GRIS};font-size:14px;margin:6px 0">Historique (6 derniers mois complets) : '
                f'{pl(bouge, "plat a changé", "plats ont changé")} de classe entre {pd.Timestamp(avant):%m/%Y} et '
                f'{pd.Timestamp(dernier):%m/%Y}. Carrés : 🟦 vedette · 🟩 cheval de labour · 🟪 énigme · 🟧 poids mort · '
                '⬜ non classé ce mois-là.</div>' if avant is not None else "", unsafe_allow_html=True)

# Tableau détaillé
filtre = st.segmented_control("Classe", ["Toutes"] + list(CLASSES), default="Toutes", key="ingenierie_classe")
vue = classes if filtre in (None, "Toutes") else classes[classes.classe == filtre]
tableau = pd.DataFrame({
    "Article": vue.nom_article + vue.statut_article.map(lambda s: " (retiré)" if s == "retire" else ""),
    "Vues fiche": vue.vues_fiche, "Commandes": vue.commandes, "Servis": vue.quantite,
    "Jours en rupture": vue.jours_rupture.map(lambda j: str(j) if j else "–"),
    "Hors saison": vue.jours_hors_saison.map(lambda j: f"{j} j" if j else "–"),
    "Marge unitaire": vue.marge_unitaire.map(prix),
    "Coût": [("saisi, à vérifier" if a in set(anciens.article_id) else c) for a, c in zip(vue.article_id, vue.statut_cout)],
    "6 derniers mois": vue.article_id.map(suite), "Changements": vue.article_id.map(changements),
    "Classe": vue.classe, "Action suggérée": vue.classe.map(lambda k: CLASSES[k][2])})
st.dataframe(tableau.style.apply(lambda col: [f"color:{CLASSES[k][0]};font-weight:600" for k in vue.classe], subset=["Classe"]),
             hide_index=True, width="stretch", height=min(38 + 35 * max(len(tableau), 1), 600),
             column_config={c: st.column_config.Column(width=w) for c, w in
                            [("Vues fiche", 70), ("Commandes", 80), ("Servis", 60), ("Jours en rupture", 70), ("Hors saison", 70),
                             ("Changements", 90), ("6 derniers mois", 130), ("Coût", 110), ("Marge unitaire", 95)]})
# B4 : simulation de prix, avec l'élasticité de la catégorie (phase 7), toujours en fourchette
ELAST = db.elasticites()
with st.container(key="carte_simulation"):
    st.markdown('<div class="titre" style="font-size:21px">Simuler un changement de prix</div>'
                f'<div style="color:{GRIS};font-size:14px;margin-bottom:6px">Effet estimé sur les 30 derniers jours si le prix '
                'avait été différent, avec la sensibilité au prix de la catégorie mesurée sur toute la base (2024-2026).</div>',
                unsafe_allow_html=True)
    simulables = classes[classes.statut_article == "propose"].sort_values("nom_article")
    if simulables.empty or not ELAST:
        st.info("Simulation indisponible : aucune élasticité copiée ou aucun plat classé.")
    else:
        s1, s2 = st.columns([2, 1], vertical_alignment="bottom")
        nom = s1.selectbox("Plat", simulables.nom_article.tolist(), key="simu_plat")
        a = simulables[simulables.nom_article == nom].iloc[0]
        p0 = float(a.prix_actuel) if pd.notna(a.prix_actuel) else float(a.ca_ttc) / max(int(a.quantite), 1)
        p1 = s2.number_input("Nouveau prix (DT)", min_value=0.1, value=round(p0 * 1.05, 1), step=0.1, format="%.3f", key=f"simu_prix_{a.article_id}")
        el = ELAST.get(a.nom_categorie)
        if el is None or el["lecture"] == "non concluant":
            st.markdown(f'<div style="background:#F1F5F9;border-radius:12px;padding:10px 14px;color:#334155">Catégorie '
                        f'<b>{e(a.nom_categorie)}</b> : effet du prix <b>non estimable</b>. Les changements de prix observés '
                        'ne permettent pas de conclure (intervalle trop large ou de signe incertain). Aucune estimation n\'est affichée '
                        'plutôt qu\'un chiffre trompeur.</div>', unsafe_allow_html=True)
        else:
            q0, mu0 = float(a.quantite), float(a.marge_unitaire)
            def scenario(ela):
                q1 = q0 * (p1 / p0) ** float(ela)
                return q1, q1 * p1, q1 * (mu0 + (p1 - p0))
            def q_txt(x):
                return f"{x:.1f}".replace(".", ",")
            lignes = [["Actuel", q_txt(q0), prix(q0 * p0), prix(q0 * mu0)]]
            for lib, ela in (("Si la clientèle réagit fort", el["bas_95"]), ("Estimation centrale", el["elasticite"]),
                             ("Si elle réagit peu", el["haut_95"])):
                q1, ca1, m1 = scenario(ela)
                lignes.append([lib, q_txt(q1), prix(ca1), prix(m1)])
            def fr2(x):
                return f"{float(x):.2f}".replace(".", ",")
            note = (f"Prix actuel {prix(p0)}, simulé {prix(p1)} ({100 * (p1 / p0 - 1):+.1f} %). ".replace(".", ",", 1)
                    + f"Élasticité de la catégorie {e(a.nom_categorie)} : {fr2(el['elasticite'])}, intervalle à 95 % de "
                    f"{fr2(el['bas_95'])} à {fr2(el['haut_95'])} ({e(el['lecture'])}). Quantités = quantités servies × "
                    "(nouveau prix / prix actuel) puissance élasticité. Estimation, pas une prévision : la concurrence, la saison "
                    "et le reste de la carte ne sont pas pris en compte.")
            st.markdown(tableau_html(["Scénario", "Plats servis (30 j)", "Chiffre TTC", "Marge TTC"], lignes, droite=(1, 2, 3), note=note),
                        unsafe_allow_html=True)

with st.expander("Comment lire cette page"):
    st.markdown(
        "- **Populaire** : un plat servi au moins à 70 % de la moyenne des plats de votre carte. Un plat en rupture "
        "ou hors saison est jugé sur ses jours disponibles, pour qu'une rupture ou une saison ne le fasse pas passer pour impopulaire.\n"
        "- **Rentable** : une marge unitaire au moins égale à la marge moyenne de vos plats, pondérée par les quantités.\n"
        "- **Vues fiche** : ouvertures de la fiche du plat. **Commandes** : commandes contenant le plat ; on peut "
        "commander sans ouvrir la fiche. **Servis** : quantités servies, celles de K22.\n"
        "- **Coût** : « saisi » quand vous l'avez entré dans Menu, sinon « estimé » avec le taux de coût de la catégorie "
        "(hypothèse documentée). Saisir vos coûts rend la marge exacte.\n"
        "- **6 derniers mois** : la classe du plat chaque mois complet, calculée avec les mêmes règles ; le coût saisi actuel "
        "s'applique à tous les mois. **Changements** : nombre de fois où la classe a changé.\n"
        "- **Coût à vérifier** : coût saisi il y a plus de 6 mois ; les prix d'achat ont pu bouger.\n"
        "- Les classes sont recalculées chaque nuit sur les 30 derniers jours. Données simulées.")
