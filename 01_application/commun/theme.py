# -*- coding: utf-8 -*-
"""Thème visuel commun (maquettes validées le 24/11/2026) : polices, couleurs, cartes, barre de panier."""
import html

import streamlit as st

MARINE, BLEU, CLAIR, FOND, BORD = "#1E3A8A", "#1D4ED8", "#DBE7FF", "#F3F6FC", "#E2E8F5"
TEXTE, GRIS, ORANGE = "#0F172A", "#475569", "#F59E0B"
VIOLET, VIOLET_CLAIR = "#5B21B6", "#EDE9FE"  # servi, à encaisser
CASES = {  # plan de salle : état -> (libellé, fond, texte), du plus urgent au moins urgent
    "appel": ("Appel", ORANGE, "#422006"), "commande": ("Commande en cours", BLEU, "#FFFFFF"),
    "encaisser": ("Servi, à encaisser", VIOLET_CLAIR, VIOLET), "menu": ("Menu ouvert", CLAIR, MARINE), "libre": ("Libre", "#F1F5F9", "#475569")}  # V9 : contraste 7,0 au lieu de 4,34

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@700;800&display=swap');
.stApp *:not([data-testid="stIconMaterial"]) {{ font-family: Inter, system-ui, sans-serif; }}
.block-container {{ padding-top: 2.2rem; }}
[class*="st-key-carte"] [data-testid="stHorizontalBlock"], .st-key-barre [data-testid="stHorizontalBlock"], .st-key-entete [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 8px; }}
[class*="st-key-carte"] [data-testid="stColumn"], .st-key-barre [data-testid="stColumn"], .st-key-entete [data-testid="stColumn"] {{ min-width: 0 !important; }}
[class*="st-key-carte"] .stButton button {{ min-height: 44px; padding: 0 6px; }}
[data-testid="stIconMaterial"], .material-symbols-rounded {{ font-family: "Material Symbols Rounded" !important; }}
[data-testid="stCaptionContainer"] {{ opacity: 1; color: #475569; }}  /* accessibilité (contrôles finaux) : légendes sans transparence, contraste 7,0 */
[data-testid="stCaptionContainer"] a {{ color: #1D4ED8; text-decoration: underline; }}  /* lien d'une légende : contraste 2,8 -> 6,4 */
h1, h2, h3, .titre, .stApp .titre {{ font-family: 'Plus Jakarta Sans', Inter, sans-serif !important; font-weight: 800 !important; color: {TEXTE}; letter-spacing: -0.01em; }}
.stApp {{ background: {FOND}; }}
[data-testid="stSidebar"] {{ background: {MARINE}; }}
[data-testid="stSidebar"] * {{ color: #FFFFFF; }}
[data-testid="stSidebar"] .stButton button {{ background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.3); }}
[data-testid="stSidebar"] [data-testid="stPopoverButton"] {{ background: transparent !important; border: 1px solid rgba(255,255,255,.3) !important; color: #FFFFFF !important; }}
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{ background: rgba(255,255,255,0.16); }}
[data-testid="stSidebar"] [data-testid="stSelectbox"] input, [data-testid="stSidebar"] [data-testid="stSelectbox"] button, [data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"] {{ color: {TEXTE} !important; -webkit-text-fill-color: {TEXTE}; background: #FFFFFF; }}
.st-key-entete .stButton button {{ background: transparent !important; border: 1px solid rgba(255,255,255,.45) !important; border-radius: 999px; min-height: 44px; }}
[data-testid="stButtonGroup"] button[data-selected="true"] {{ background: {BLEU} !important; border-color: {BLEU} !important; }}
[data-testid="stButtonGroup"] button[data-selected="true"] p {{ color: #FFFFFF !important; }}
.stButton button, .stFormSubmitButton > button, [data-testid="stPopover"] button {{ border-radius: 12px; min-height: 44px; font-weight: 600; }}  /* V8 : 44 px au moins */
.stButton button[kind="primary"] {{ background: {BLEU}; border-color: {BLEU}; }}
.stTextInput input, .stTextArea textarea {{ border-radius: 14px; }}
[class*="st-key-carte"] {{ background: #FFFFFF; border-radius: 18px; padding: 12px 14px; box-shadow: 0 1px 3px rgba(15,23,42,0.08); }}
[class*="st-key-colonne"] {{ background: #E8EEFA; border-radius: 22px; padding: 14px; }}  /* plus de hauteur fixe, une colonne vide reste basse */
.st-key-entete {{ background: {MARINE}; border-radius: 0 0 24px 24px; padding: 18px 18px 22px; }}
.st-key-entete * {{ color: #FFFFFF; }}
.st-key-barre {{ position: fixed; bottom: 14px; left: 50%; transform: translateX(-50%); width: min(680px, calc(100% - 28px)); z-index: 999; background: #FFFFFF; border-radius: 20px; padding: 8px; box-shadow: 0 10px 30px rgba(15,23,42,0.18); }}
.st-key-barre .stButton button[kind="primary"] {{ background: {MARINE}; border-color: {MARINE}; min-height: 52px; font-size: 16px; }}
/* Client 3 et 4 (tâche 12) : stepper du panier, bouton d'envoi collé en bas, boutons du suivi */
[class*="st-key-pas_"] {{ border: 1px solid #CBD5E1; border-radius: 14px; padding: 0 4px; background: #FFFFFF; }}
[class*="st-key-pas_"] .stButton button {{ font-size: 22px; font-weight: 600; color: #0F172A; min-height: 44px; }}
.st-key-barre_envoi {{ position: sticky; bottom: 0; z-index: 50; background: #F4F6FB; padding: 10px 0 6px; }}
.st-key-barre_envoi .stButton button {{ min-height: 56px; font-size: 17px; font-weight: 700; }}
.st-key-autre_chose .stButton button {{ background: #FFFFFF; border: 1px solid #CBD5E1; color: {BLEU}; font-weight: 700; min-height: 60px; }}
[class*="st-key-cloche_suivi"] button {{ background: #FEF3C7 !important; border: 1px solid #FCD34D !important; color: #422006 !important; min-height: 60px; font-weight: 700; }}
.st-key-b_demande_add .stButton button {{ background: {MARINE}; border-color: {MARINE}; min-height: 52px; font-weight: 700; }}
/* Tableaux des maquettes (tâche 12 bis) */
.st-key-bandeau_encaisser {{ background: #EDE9FE; border-radius: 14px; padding: 6px 16px; color: #4C1D95; }}
.st-key-bandeau_encaisser .stButton button {{ color: #5B21B6; font-weight: 700; }}
.tab-maquette {{ overflow-x: auto; }}
.tab-maquette table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
.tab-maquette table, .tab-maquette th, .tab-maquette td, .tab-maquette tr {{ border-left: none !important; border-right: none !important; border-top: none !important; }}
.tab-maquette table {{ border: none !important; }}
.grille {{ margin-bottom: 14px; }}
.tab-maquette th {{ background: #F8FAFD; color: #475569; font-weight: 600; font-size: 13px; padding: 10px 12px; border-bottom: 1px solid #E2E8F5 !important; white-space: nowrap; }}
.tab-maquette td {{ padding: 10px 12px; border-bottom: 1px solid #EEF2F8 !important; color: #0F172A; }}
.tab-maquette tr.total td {{ border-bottom: none !important; border-top: 1px solid #E2E8F5 !important; }}
.tab-maquette tbody tr:hover td {{ background: #F8FAFF; }}
.espace-bas {{ height: 96px; }}
.badge {{ display: inline-block; font-size: 11px; font-weight: 700; border-radius: 999px; padding: 2px 8px; margin-left: 6px; vertical-align: middle; }}
.kpi {{ background: #FFFFFF; border-radius: 20px; padding: 18px 20px; box-shadow: 0 1px 3px rgba(15,23,42,0.06); height: 100%; }}
.kpi .l {{ font-size: 14px; color: {GRIS}; }}
.kpi .v {{ font-family: 'Plus Jakarta Sans', sans-serif; font-size: 28px; font-weight: 800; color: {MARINE}; line-height: 1.2; }}
.kpi .s {{ font-size: 13px; font-weight: 500; color: {GRIS}; }}
.grille {{ display: grid; gap: 14px; }}
.st-key-plan [data-testid="stHorizontalBlock"], [class*="st-key-appel_"] [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 6px; }}
.st-key-plan [data-testid="stColumn"], [class*="st-key-appel_"] [data-testid="stColumn"] {{ min-width: 0 !important; }}
/* Plan de salle (tâche 11, maquette Serveur 1, V3) : grandes cases, numéro en haut, état écrit en 12 px au moins, aligné à gauche */
[class*="st-key-case_"] .stButton button {{ min-height: 96px; padding: 10px 12px; border: none; line-height: 1.2; border-radius: 16px;
  display: flex; align-items: stretch; justify-content: flex-start; text-align: left; }}
[class*="st-key-case_"] .stButton button > div, [class*="st-key-case_"] .stButton button [data-testid="stMarkdownContainer"] {{ width: 100%; text-align: left; justify-content: flex-start; }}
[class*="st-key-case_"] .stButton button p {{ font-size: 13px; font-weight: 600; color: inherit !important; white-space: normal; text-align: left;
  display: flex; flex-direction: column; justify-content: space-between; align-items: flex-start; width: 100%; min-height: 74px; margin: 0; }}
[class*="st-key-case_"] .stButton button p strong {{ display: block; font-family: 'Plus Jakarta Sans', sans-serif; font-size: 24px; font-weight: 800; }}
[class*="st-key-case_"] .stButton button p {{ word-break: normal; overflow-wrap: normal; hyphens: none; }}
@media (max-width: 640px) {{
  [class*="st-key-case_"] .stButton button {{ padding: 8px; min-height: 84px; }}
  [class*="st-key-case_"] .stButton button p {{ font-size: 12px; min-height: 66px; }}
  [class*="st-key-case_"] .stButton button p strong {{ font-size: 20px; }}
  .st-key-service [data-testid="stHorizontalBlock"]:has(.st-key-file) {{ flex-direction: column-reverse; }}  /* téléphone : la file avant le plan */
}}
/* Fenêtre d'une table (tâche 12, maquette Serveur 2) */
[class*="st-key-f_commande_"], [class*="st-key-f_addition_"] {{ background: #FFFFFF; border-radius: 20px; padding: 18px; box-shadow: 0 1px 3px rgba(15,23,42,0.08); }}
[class*="st-key-b_liberer_"] .stButton button {{ background: #0F172A; border-color: #0F172A; color: #FFFFFF; min-height: 52px; font-weight: 700; }}
[class*="st-key-b_liberer_"] .stButton button:disabled {{ background: #CBD5E1; border-color: #CBD5E1; }}
[class*="st-key-prendre_cmd_"] .stButton button {{ border: 2px dashed #CBD5E1; background: transparent; min-height: 48px; font-weight: 600; }}
.legende-plan {{ display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 14px; color: #334155; margin: 2px 0 10px; }}
.legende-plan span.c {{ width: 16px; height: 16px; border-radius: 4px; display: inline-block; vertical-align: -3px; margin-right: 6px; }}
/* File « À faire maintenant » */
.st-key-file {{ background: #FFFFFF; border-radius: 22px; padding: 16px; box-shadow: 0 1px 3px rgba(15,23,42,0.08); }}
[class*="st-key-tache_"] {{ border: 1px solid {BORD}; border-radius: 16px; padding: 12px 14px; }}
[class*="st-key-tache_"] .stButton button {{ min-height: 44px; font-weight: 700; }}
[class*="st-key-tache_appel_"] .stButton button, [class*="st-key-tache_addition_"] .stButton button {{ background: {ORANGE}; border-color: {ORANGE}; color: #422006; }}
[class*="st-key-tache_servir_"] .stButton button {{ background: {BLEU}; border-color: {BLEU}; color: #FFFFFF; }}
[class*="st-key-tache_nouvelle_"] .stButton button {{ background: #EEF3FF; border-color: #EEF3FF; color: {BLEU}; }}
[class*="st-key-tache_verifier_"] .stButton button {{ background: {VIOLET_CLAIR}; border-color: {VIOLET_CLAIR}; color: {VIOLET}; }}
[class*="st-key-case_"] .stButton button:hover {{ filter: brightness(0.95); outline: 2px solid {MARINE}; }}
[class*="st-key-appel_"] {{ background: #FEF3C7; border: 1px solid #FCD34D; border-radius: 16px; padding: 10px 14px; }}
.st-key-barre [data-testid="stPopover"] button {{ min-height: 52px; border-radius: 12px; }}
[class*="st-key-carte_art_"] {{ position: relative; }}
[class*="st-key-voile_"] {{ position: absolute !important; inset: 0; width: auto !important; z-index: 1; margin: 0 !important; }}
.st-key-bandeau_cartes {{ background: #EFF5FF; border: 1px solid #C9D9F5; border-radius: 18px; padding: 14px 18px; }}
.st-key-tableau_menu {{ background: #FFFFFF; border-radius: 18px; padding: 6px 16px 10px; box-shadow: 0 1px 3px rgba(15,23,42,0.08); }}
.st-key-tableau_menu [data-testid="stHorizontalBlock"] {{ border-bottom: 1px solid #EEF2F8; padding: 6px 0 12px; flex-wrap: nowrap !important; }}
.st-key-tableau_menu [data-testid="stColumn"] {{ min-width: 0 !important; }}
.st-key-tableau_menu .stButton button, .st-key-tableau_menu [data-testid="stPopover"] button {{ min-height: 44px; }}
[class*="st-key-compteur_"] [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 8px; }}
[class*="st-key-compteur_"] [data-testid="stColumn"] {{ min-width: 0 !important; }}
[class*="st-key-compteur_"] .stButton button {{ min-height: 44px; border-radius: 12px; }}
[class*="st-key-compteur_"] .stButton button p {{ font-size: 26px; font-weight: 700; line-height: 1; }}
[class*="st-key-compteur_"] .stMarkdown p, [class*="st-key-compteur_"] .stMarkdown div {{ margin: 0; line-height: 44px; }}
.st-key-populaires {{ background: #FFFBEB; border: 1px solid #FDE68A; border-radius: 16px; padding: 10px 12px; }}
.st-key-populaires [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap !important; gap: 8px; }}
.st-key-populaires [data-testid="stColumn"] {{ flex: 0 1 auto !important; width: auto !important; min-width: 0 !important; }}
.st-key-populaires .stButton button {{ min-height: 44px; border-radius: 16px; background: #FFFFFF; padding: 4px 10px; }}
.st-key-populaires .stButton button p {{ white-space: nowrap; font-size: 14px; }}
[class*="st-key-recherche_"] [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 6px; }}
[class*="st-key-recherche_"] [data-testid="stColumn"] {{ min-width: 0 !important; }}
[class*="st-key-defil_"] {{ position: relative; padding: 0 46px; }}
[class*="st-key-defil_"] [role="radiogroup"] {{ flex-wrap: nowrap !important; overflow-x: auto; scrollbar-width: none; scroll-behavior: smooth; }}
[class*="st-key-defil_"] [role="radiogroup"]::-webkit-scrollbar {{ display: none; }}
[class*="st-key-defil_"] [role="radiogroup"] button {{ flex: 0 0 auto; }}
.fleche-defil {{ position: absolute; top: 50%; transform: translateY(-50%); width: 38px; height: 38px; border-radius: 999px; border: 1px solid #CBD5E1; background: #FFFFFF; color: #0F172A; font-size: 24px; font-weight: 700; line-height: 1; cursor: pointer; z-index: 2; }}
.fleche-defil.gauche {{ left: 0; }}
.fleche-defil.droite {{ right: 0; }}
.fleche-defil:disabled {{ color: #CBD5E1; cursor: default; }}
[class*="st-key-carte_parcours"], [class*="st-key-carte_affluence"], .st-key-carte_regarder, .st-key-carte_appels_stats {{ background: #FFFFFF; border-radius: 18px; padding: 16px 20px; box-shadow: 0 1px 3px rgba(15,23,42,0.08); }}
.st-key-kpi_tb .kpi .v {{ font-size: 26px !important; white-space: nowrap; }}
.entete-menu {{ font-size: 14px; font-weight: 600; color: #475569; }}
[class*="st-key-voile_"] .stButton, [class*="st-key-voile_"] button {{ width: 100% !important; height: 100% !important; opacity: 0; cursor: pointer; }}
[class*="st-key-carte_art_"] [data-testid="stElementContainer"]:not([class*="st-key-voile_"]),
[class*="st-key-carte_art_"] [data-testid="stHorizontalBlock"] {{ position: relative; z-index: 2; pointer-events: none; }}
[class*="st-key-carte_art_"] [data-testid="stElementContainer"]:not([class*="st-key-voile_"]) button {{ pointer-events: auto; }}
[class*="st-key-case_appel_"] .stButton button {{ background: {ORANGE}; color: #422006; }}
/* Menu client : boutons + et − ronds (ajout, compteur du menu et du panier) */
[class*="st-key-a_"] .stButton, [class*="st-key-p_"] .stButton, [class*="st-key-m_"] .stButton,
[class*="st-key-pp_"] .stButton, [class*="st-key-pm_"] .stButton {{ display: flex; justify-content: center; }}
[class*="st-key-a_"] .stButton button {{ width: 44px !important; height: 44px; min-height: 44px !important; border-radius: 50% !important; padding: 0 !important; margin-left: auto; }}
[class*="st-key-a_"] {{ align-self: flex-end !important; }}
[class*="st-key-a_"] .stButton {{ justify-content: flex-end; }}
[class*="st-key-p_"] .stButton button, [class*="st-key-m_"] .stButton button,
[class*="st-key-pp_"] .stButton button, [class*="st-key-pm_"] .stButton button {{ width: 44px !important; height: 44px; min-height: 44px !important; border-radius: 50% !important; padding: 0 !important; }}
[class*="st-key-a_"] .stButton button p, [class*="st-key-p_"] .stButton button p, [class*="st-key-pp_"] .stButton button p {{ font-size: 22px; font-weight: 500; line-height: 1; }}
/* Panier vide : seule la cloche reste, en bas à gauche (les boutons de Streamlit Cloud sont à droite) */
.st-key-cloche_flottante {{ position: fixed; bottom: 14px; left: 14px; width: auto !important; z-index: 999; }}
.st-key-cloche_flottante [data-testid="stPopover"] button {{ min-height: 52px; min-width: 64px; border-radius: 16px; background: #FFFFFF; box-shadow: 0 6px 20px rgba(15,23,42,0.18); }}
/* Catégories du menu client : une seule ligne qui défile horizontalement */
.st-key-categorie [data-testid="stButtonGroup"] > div {{ flex-wrap: nowrap !important; overflow-x: auto; scrollbar-width: none; padding-bottom: 2px; }}
.st-key-categorie [data-testid="stButtonGroup"] > div::-webkit-scrollbar {{ display: none; }}
.st-key-categorie [data-testid="stButtonGroup"] button {{ flex: none; white-space: nowrap; }}
[class*="st-key-case_commande_"] .stButton button {{ background: {BLEU}; color: #FFFFFF; }}
[class*="st-key-case_encaisser_"] .stButton button {{ background: {VIOLET_CLAIR}; color: {VIOLET}; }}
[class*="st-key-case_menu_"] .stButton button {{ background: {CLAIR}; color: {MARINE}; }}
[class*="st-key-case_libre_"] .stButton button {{ background: #F1F5F9; color: #475569; outline: 2px dashed #CBD5E1; outline-offset: -2px; }}  /* V9 */
</style>
"""


def appliquer():
    st.markdown(CSS, unsafe_allow_html=True)


def e(x):
    """Échappe un texte venant de la base avant de l'insérer dans du HTML."""
    return html.escape(str(x))


def prix(x):
    return f"{float(x):.3f} DT".replace(".", ",")


def pl(n, singulier, pluriel=None):
    """« 1 commande », « 3 commandes » ; 0 reste au singulier, comme en français courant."""
    return f"{n} {singulier if abs(int(n)) <= 1 else (pluriel or singulier + 's')}"


def kpis(items, min_px=190):
    """items : liste de (libellé, valeur, sous-titre, couleur du sous-titre ou None)."""
    cartes = "".join(
        f'<div class="kpi"><div class="l">{e(l)}</div><div class="v">{e(v)}</div>'
        f'<div class="s" style="color:{c or GRIS}">{e(s)}</div></div>' for l, v, s, c in items)
    st.markdown(f'<div class="grille" style="grid-template-columns: repeat(auto-fit, minmax({min_px}px, 1fr))">{cartes}</div>',
                unsafe_allow_html=True)


ICONES = {
    "tasse": "M17 8h1a4 4 0 0 1 0 8h-1M3 8h14v9a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4ZM7 2v2M11 2v2",
    "verre": "M5 3h14l-2 18H7ZM6 9h12",
    "viennoiserie": "M4 16c0-5 4-9 8-9s8 4 8 9ZM8 12l1 4M12 11v5M16 12l-1 4",
    "assiette": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z",
    # Icônes par famille de plat (dessinées pour MenuScan, traits simples sur une grille de 24)
    "the": "M4 10h12v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5ZM16 12h1.5a2.5 2.5 0 0 1 0 5H16M10 10V5h3v3h-3",
    "paille": "M6 7h12l-1.5 14h-9ZM6.5 11h11M13 7l2-5h3",
    "bouteille": "M10 2h4v3l2 3v12a2 2 0 0 1-2 2h-4a2 2 0 0 1-2-2V8l2-3ZM8 12h8",
    "croissant": "M3 15c2-6 5.5-9 9-9s7 3 9 9c-2 1-4 0-5-2-1 2.5-2.5 4-4 4s-3-1.5-4-4c-1 2-3 3-5 2ZM10 8l1 5M14 8l-1 5",
    "beignet": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM12 14.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM5 9c2 1 3-1 5 0M14.5 8.5c2 1 3-1 4.5 0",
    "gateau": "M4 11h16v9H4ZM4 15c1.3 1 2.7 1 4 0s2.7-1 4 0 2.7 1 4 0 2.7-1 4 0M12 11V7M12 4c.8.8.8 1.7 0 2.5-.8-.8-.8-1.7 0-2.5Z",
    "gaufre": "M4 4h16v16H4ZM4 9.3h16M4 14.6h16M9.3 4v16M14.6 4v16",
    "crepe": "M4 9c0-2 3.6-3 8-3s8 1 8 3-3.6 3-8 3-8-1-8-3ZM4 9v3c0 2 3.6 3 8 3s8-1 8-3V9M4 12v3c0 2 3.6 3 8 3s8-1 8-3v-3",
    "glace": "M7 11a5 5 0 1 1 10 0ZM7 11l5 11 5-11M9 15h6",
    "pizza": "M12 21 3 6a15 15 0 0 1 18 0ZM4.6 8.6a13 13 0 0 1 14.8 0M10 11h.01M14 12h.01M12 15.5h.01",
    "burger": "M4 10a8 5 0 0 1 16 0ZM3 13h18M4 16h16v1a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3Z",
    "sandwich": "M4 15 15 4a3 3 0 0 1 4.2 4.2L8.2 19.2A3 3 0 0 1 4 15ZM9 9l1.5 1.5M12 6l1.5 1.5M6 12l1.5 1.5",
    "chicha": "M9 2h6M12 2v6M10 8h4l1 4H9ZM8 16a4 4 0 0 1 8 0v5H8ZM15 14c3 0 5-2 5-6",
    "brochette": "M3 21 21 3M8 14a2 2 0 1 0 4 0 2 2 0 1 0-4 0ZM12 10a2 2 0 1 0 4 0 2 2 0 1 0-4 0ZM16 6a2 2 0 1 0 4 0 2 2 0 1 0-4 0Z",
    "poisson": "M2 12c3-5 9-6 14-2l5-3v10l-5-3c-5 4-11 3-14-2ZM7 11h.01",
    "bol": "M3 11h18a9 9 0 0 1-18 0ZM8 7c0-1 1-1.5 1-2.5M12 7c0-1 1-1.5 1-2.5M16 7c0-1 1-1.5 1-2.5",
    "pates": "M3 12h18a9 9 0 0 1-18 0ZM7 12c0-3 2-5 5-5s5 2 5 5M10 12c0-1.5 1-2.5 2-2.5s2 1 2 2.5M15 3l-2 6",
    "salade": "M5 19C5 10 10 5 20 4c-1 10-6 15-15 15ZM5 19l8-8",
    "frites": "M6 10h12l-1.5 11h-9ZM8 10V4M11 10V3M14 10V4M16.5 10V5",
    "oeuf": "M12 4c4 0 8 3 8 8s-4 8-8 8-8-2-8-6 4-10 8-10ZM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z",
    "fruit": "M12 7c-4-2-8 0-8 5s3 9 6 9c1 0 1.5-.5 2-.5s1 .5 2 .5c3 0 6-4 6-9s-4-7-8-5ZM12 7c0-2 1-4 3-4",
}
# Mots du nom de l'article -> icône, dans cet ordre (« coupe glacée » est une glace, pas une boisson glacée ;
# « spaghetti fruits de mer » des pâtes et « ojja merguez » un plat aux œufs). Sans correspondance : l'icône de la catégorie.
FAMILLES = [
    (("bouza", "sorbet", "coupe glacée"), "glace"), (("eau minérale",), "bouteille"),
    (("glacé", "jus", "citronnade", "mojito", "smoothie", "milk-shake", "soda"), "paille"),
    (("gaufre",), "gaufre"), (("crêpe", "pancake"), "crepe"), (("thé", "infusion", "verveine"), "the"),
    (("café", "cappuccino", "capucin", "express", "latte", "chocolat chaud"), "tasse"),
    (("croissant", "pain au chocolat"), "croissant"), (("bambalouni",), "beignet"),
    (("cake", "tarte", "cheesecake", "tiramisu", "mille-feuille", "baklawa", "makroudh", "kaak", "crème caramel", "assida"), "gateau"),
    (("fruits de saison",), "fruit"), (("pizza",), "pizza"), (("burger",), "burger"), (("frites",), "frites"),
    (("chicha",), "chicha"), (("omelette", "oeuf", "œuf", "ojja", "petit-déjeuner"), "oeuf"),
    (("brochette", "merguez", "côtelette"), "brochette"), (("spaghetti", "penne", "pâtes"), "pates"),
    (("chorba", "lablabi", "couscous", "mloukhia", "kafteji"), "bol"), (("poisson", "fruits de mer"), "poisson"),
    (("salade",), "salade"),
    (("baguette", "chapati", "fricassé", "libanais", "mlawi", "tacos", "sandwich"), "sandwich"),
]
TEINTES = ["#DBE7FF", "#DCF3EC", "#FFEDD5", "#FEF3C7", "#E7F0DC", "#F3E8FF", "#EDE9FE", "#FCE7F3"]


def icone_article(nom_article, nom_categorie, rang):
    """Icône d'après le nom de l'article (tasse, théière, verre, pizza…) ; sinon celle de sa catégorie. Couleur de fond : la catégorie."""
    n = nom_article.lower()
    cle = next((icone for mots, icone in FAMILLES if any(m in n for m in mots)), None)
    return icone_categorie(nom_categorie, rang, cle)


def icone_categorie(nom_categorie, rang, cle=None):
    n = nom_categorie.lower()
    if cle:
        pass
    elif any(m in n for m in ("chaud", "café", "thé", "infusion")):
        cle = "tasse"
    elif any(m in n for m in ("boisson", "jus", "fraîch", "soda", "smoothie")):
        cle = "verre"
    elif any(m in n for m in ("viennois", "crêpe", "gaufre", "pâtiss", "dessert", "gâteau")):
        cle = "viennoiserie"
    else:
        cle = "assiette"
    fond = TEINTES[rang % len(TEINTES)]
    return (f'<div style="width:52px;height:52px;flex:none;border-radius:14px;background:{fond};display:flex;align-items:center;justify-content:center">'
            f'<svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{MARINE}" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round"><path d="{ICONES[cle]}"/></svg></div>')



_SCRIPT_DEFIL = """<script>
// Nouvelles fonctions : flèches ‹ › qui font glisser la rangée de catégories d'une bulle à la fois (la rangée reste entière).
const doc = window.parent.document;
function pas(rg, sens) {
  const r = rg.getBoundingClientRect();
  const bulles = [...rg.querySelectorAll('button')];
  if (sens > 0) {
    const b = bulles.find(x => x.getBoundingClientRect().right > r.right + 1);
    return b ? b.getBoundingClientRect().right - r.right + 8 : 0;
  }
  const b = bulles.slice().reverse().find(x => x.getBoundingClientRect().left < r.left - 1);
  return b ? b.getBoundingClientRect().left - r.left - 8 : 0;
}
function installer() {
  doc.querySelectorAll('[class*="st-key-defil_"]').forEach(c => {
    const rg = c.querySelector('[role="radiogroup"]');
    if (!rg) return;
    let g = c.querySelector(':scope > .fleche-defil.gauche'), d = c.querySelector(':scope > .fleche-defil.droite');
    if (!g) {
      g = doc.createElement('button'); g.className = 'fleche-defil gauche'; g.type = 'button'; g.textContent = '\u2039';
      g.title = 'Catégorie précédente'; c.appendChild(g);
      d = doc.createElement('button'); d.className = 'fleche-defil droite'; d.type = 'button'; d.textContent = '\u203a';
      d.title = 'Catégorie suivante'; c.appendChild(d);
    }
    const maj = () => {
      g.disabled = rg.scrollLeft <= 1;
      d.disabled = rg.scrollLeft + rg.clientWidth >= rg.scrollWidth - 1;
    };
    g.onclick = () => rg.scrollBy({left: pas(rg, -1), behavior: 'smooth'});
    d.onclick = () => rg.scrollBy({left: pas(rg, 1), behavior: 'smooth'});
    rg.onscroll = maj;
    maj();
  });
}
installer();
setInterval(installer, 400);
</script>"""


def pills_defilantes(label, options, key, default=None, format_func=str):
    """Rangée de bulles (st.pills) qui reste entière sur une ligne, avec deux flèches ‹ › qui la font glisser d'une bulle
    (nouvelles fonctions). Les flèches sont ajoutées dans la page par un petit script : elles ne relancent pas l'application."""
    import streamlit.components.v1 as components
    with st.container(key=f"defil_{key}"):
        choix = st.pills(label, options, default=default, key=key, format_func=format_func, label_visibility="collapsed")
    components.html(_SCRIPT_DEFIL, height=0)
    return choix


# ---------- Tableaux et pastilles des maquettes (tâche 12 bis, passe visuelle Gérant 4 à 7 et Succès client 2) ----------
def badge(texte, fond="#F1F5F9", couleur="#334155"):
    return (f'<span style="display:inline-block;background:{fond};color:{couleur};border-radius:999px;padding:2px 10px;'
            f'font-size:12px;font-weight:700;white-space:nowrap">{texte}</span>')


def tableau_html(entetes, lignes, droite=(), total=None, gras=(), note=None):
    """Tableau HTML au style des maquettes : en-tête gris clair, lignes fines, colonnes numériques à droite.
    entetes : libellés ; lignes : listes de cellules déjà formatées (HTML permis) ; droite : indices alignés à droite ;
    total : ligne finale en gras ; gras : indices de colonnes en gras ; note : texte gris sous le tableau."""
    def cellule(i, v, balise="td", fort=False):
        al = "right" if i in droite else "left"
        poids = "font-weight:700;" if (fort or i in gras) else ""
        return f'<{balise} style="text-align:{al};{poids}">{v}</{balise}>'
    tete = "".join(cellule(i, h, "th") for i, h in enumerate(entetes))
    corps = "".join("<tr>" + "".join(cellule(i, v) for i, v in enumerate(l)) + "</tr>" for l in lignes)
    if total:
        corps += '<tr class="total">' + "".join(cellule(i, v, fort=True) for i, v in enumerate(total)) + "</tr>"
    bas = f'<div style="font-size:13px;color:#475569;margin-top:8px">{note}</div>' if note else ""
    return f'<div class="tab-maquette"><table><thead><tr>{tete}</tr></thead><tbody>{corps}</tbody></table></div>{bas}'


# Ajout AJ-4 (nouvelles fonctions, PO-A3) : bandeau de la démonstration publique, dans les deux applications.
# Seulement si DEMO_EN_LIGNE vaut « 1 » (db.demo_en_ligne()). La note complète est dans docs/3-Exploitation.
NOTE_DONNEES = "https://github.com/sarraabdeljaouad-ui/menuscan-tn/blob/main/docs/3-Exploitation/Protection%20des%20donnees.md"
BANDEAU_DEMO = {
    "fr": ("Démonstration publique : n'y saisissez aucune donnée personnelle réelle (nom, téléphone, e-mail). "
           "Tout est effacé chaque nuit.", "Protection des données"),
    "ar": ("عرض توضيحي عام: لا تُدخل أي بيانات شخصية حقيقية (الاسم، الهاتف، البريد الإلكتروني). "
           "يُحذف كل شيء كل ليلة.", "حماية البيانات"),
}


def bandeau_demo(langues=("fr",)):
    """Bandeau jaune « pas de données personnelles réelles », dans une ou deux langues (AJ-4)."""
    lignes = "".join(
        f'<div dir="{"rtl" if l == "ar" else "ltr"}" style="text-align:{"right" if l == "ar" else "left"}">'
        f'{BANDEAU_DEMO[l][0]} <a href="{NOTE_DONNEES}" target="_blank" rel="noopener" style="color:#7C2D12;font-weight:600">'
        f'{BANDEAU_DEMO[l][1]}</a></div>' for l in langues)
    st.markdown(f'<div role="note" style="background:#FEF3C7;border:1px solid #FCD34D;color:#7C2D12;border-radius:12px;'
                f'padding:8px 12px;margin:0 0 10px;font-size:13.5px;line-height:1.45">{lignes}</div>', unsafe_allow_html=True)

