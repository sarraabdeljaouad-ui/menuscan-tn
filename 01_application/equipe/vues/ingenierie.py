# -*- coding: utf-8 -*-
"""Ingénierie de menu (gérant, formule Pro ; évolutions 2.2 de la version 2, tâche 8, B1, maquette Gérant 3).

Classe de chaque article selon la règle exacte de K22 (page Power BI TB-6) : popularité (part des quantités servies
au moins égale à 70 % de la moyenne) et marge unitaire (au moins égale à la marge moyenne pondérée).
Calculée par dbt (application.app_ingenierie_menu) et copiée chaque nuit (migration 016) : l'application ne recalcule
rien (D-57). Jours de rupture exclus de la popularité (D-62). Coût saisi par le gérant, sinon taux estimé de la
catégorie, toujours affiché « estimé » (D-67, R9)."""
import altair as alt
import pandas as pd
import streamlit as st

from commun import db
from commun.theme import GRIS, e, pl, prix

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

for c in ["quantite_ajustee", "marge_unitaire", "seuil_popularite", "seuil_marge_unitaire", "cout_revient"]:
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
if morceaux:
    c1, c2 = st.columns([4, 1], vertical_alignment="center")
    c1.markdown('<div style="background:#fff;border-radius:16px;padding:12px 18px;line-height:1.6">'
                + "<br>".join(morceaux) + "</div>", unsafe_allow_html=True)
    if estimes or len(sans_cout):
        c2.page_link("vues/menu.py", label="Saisir les coûts", icon=":material/arrow_forward:")

# Tableau détaillé
filtre = st.segmented_control("Classe", ["Toutes"] + list(CLASSES), default="Toutes", key="ingenierie_classe")
vue = classes if filtre in (None, "Toutes") else classes[classes.classe == filtre]
tableau = pd.DataFrame({
    "Article": vue.nom_article + vue.statut_article.map(lambda s: " (retiré)" if s == "retire" else ""),
    "Vues fiche": vue.vues_fiche, "Commandes": vue.commandes, "Servis": vue.quantite,
    "Jours en rupture": vue.jours_rupture.map(lambda j: str(j) if j else "–"),
    "Hors saison": vue.jours_hors_saison.map(lambda j: f"{j} j" if j else "–"),
    "Marge unitaire": vue.marge_unitaire.map(prix), "Coût": vue.statut_cout,
    "Classe": vue.classe, "Action suggérée": vue.classe.map(lambda k: CLASSES[k][2])})
st.dataframe(tableau.style.apply(lambda col: [f"color:{CLASSES[k][0]};font-weight:600" for k in vue.classe], subset=["Classe"]),
             hide_index=True, width="stretch", height=min(38 + 35 * max(len(tableau), 1), 600))
with st.expander("Comment lire cette page"):
    st.markdown(
        "- **Populaire** : un plat servi au moins à 70 % de la moyenne des plats de votre carte. Un plat en rupture "
        "ou hors saison est jugé sur ses jours disponibles, pour qu'une rupture ou une saison ne le fasse pas passer pour impopulaire.\n"
        "- **Rentable** : une marge unitaire au moins égale à la marge moyenne de vos plats, pondérée par les quantités.\n"
        "- **Vues fiche** : ouvertures de la fiche du plat. **Commandes** : commandes contenant le plat ; on peut "
        "commander sans ouvrir la fiche. **Servis** : quantités servies, celles de K22.\n"
        "- **Coût** : « saisi » quand vous l'avez entré dans Menu, sinon « estimé » avec le taux de coût de la catégorie "
        "(hypothèse documentée). Saisir vos coûts rend la marge exacte.\n"
        "- Les classes sont recalculées chaque nuit sur les 30 derniers jours. Données simulées.")
