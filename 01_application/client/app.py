# -*- coding: utf-8 -*-
"""Application client MenuScan TN, ouverte par le QR code de la table (/?table=TBL00001) : menu, panier, suivi de la commande.

Lancement, depuis le dossier 01_application/client, environnement Python activé :
    streamlit run app.py          (port 8501, défini dans .streamlit/config.toml)
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import db, theme  # noqa: E402
from commun.recherche import chercher  # noqa: E402
from commun.theme import BLEU, CLAIR, GRIS, MARINE, e, icone_article, pills_defilantes  # noqa: E402


def prix(x):
    """Prix isolé du sens de lecture : en arabe (de droite à gauche), « 2,000 DT » ne devient pas « DT 2,000 »."""
    return "\u2066" + theme.prix(x) + "\u2069"

st.set_page_config(page_title="Menu · MenuScan TN", page_icon=":material/restaurant_menu:", layout="centered", initial_sidebar_state="collapsed")
theme.appliquer()
db.verifier_connexion(public=True)  # message clair si la base ne répond pas (Docker arrêté) ou si une migration manque

T = {
    "fr": dict(recherche="Rechercher un plat, une boisson…", panier="Voir le panier", ma_commande="Ma commande", envoyer="Envoyer la commande",
               note="Note pour le serveur", note_ex="Ex. : capucin bien chaud, sans sucre", appeler="Appeler le serveur",
               appel_ok="Le serveur a été prévenu.", total="Total TTC", sous_total="Sous-total", nouvelle="Nouvelle commande",
               envoyee="Commande envoyée", ou="Où en est ma commande ?", retour="Retour au menu", populaire="Populaire",
               vide="Votre panier est vide.", articles="articles", reglement="Règlement à table : espèces, carte ou ticket restaurant",
               ajouter_autres="Ajouter autre chose", mon_panier="Mon panier",
               reprise_titre="Une commande est en cours à cette table",
               reprise_txt="Page fermée par erreur, ou plusieurs à table ? Retrouvez la commande et l'addition.",
               reprise_btn="Voir la commande en cours", table_de="Table {n} · {nom}",
               estime2="Servie vers {h} (délai moyen du café sur 30 jours)", appel_court="Appeler (serveur, eau)",
               add_txt="Le mode choisi est coché d'avance à l'encaissement.", deja_regle="Déjà réglé", reste_regler="Reste à régler",
               modes_courts={"especes": "Espèces", "carte_bancaire": "Carte", "ticket_restaurant": "Ticket resto"}, recap="Récapitulatif", annulee="Commande annulée : un article n'était plus disponible. Le serveur passe à votre table.",
               etapes=["Reçue", "En préparation", "Prête", "Servie"], details=["Envoyée au café", "Acceptée par l'équipe", "Le serveur l'apporte", "Bon appétit !"],
               delai="Service en {m} min en moyenne ici (30 derniers jours)", ferme="Les commandes sont fermées pour le moment : le menu reste consultable.",
               essentiel="Menu consultable uniquement : cet établissement ne propose pas la commande depuis la table.",
               autre="Commander autre chose", mes_commandes="Mes commandes", total_visite="Total de la visite", suivre="Suivre ma commande",
               motifs={"serveur": "Appeler le serveur", "addition": "Demander l'addition", "eau": "De l'eau, s'il vous plaît"},
               appels_ok={"serveur": "Le serveur a été prévenu.", "addition": "L'addition arrive.", "eau": "Le serveur apporte de l'eau."},
               deja="Déjà demandé : le serveur arrive.", annulee_court="Annulée", reglee="Réglée", besoin="Besoin de quelque chose ?",
               options="Vos préférences", ajouter="Ajouter", maj="Mettre à jour", retirer_panier="Retirer du panier", unite="l'unité", qte="Quantité",
               estime="Servie vers {h}, dans environ {m} min", bientot="Servie d'un moment à l'autre",
               estime_note="Estimation d'après les commandes servies ici ces 30 derniers jours.",
               prete_titre="Votre commande est prête !", prete_txt="Le serveur vous l'apporte.", onglet_pret="Commande prête !",
               avis_titre="Votre avis", avis_q="Comment s'est passée votre commande ?", avis_com="Un commentaire ? (facultatif)",
               avis_env="Envoyer mon avis", merci="Merci pour votre avis !",
               addition_q="Demander l'addition. Je paierai :", modes={"especes": "En espèces", "carte_bancaire": "Par carte bancaire",
               "ticket_restaurant": "En ticket restaurant"}, sans_pref="Je ne sais pas encore",
               add_demandee="Addition demandée", add_mode={"especes": "en espèces", "carte_bancaire": "par carte bancaire",
               "ticket_restaurant": "en ticket restaurant"}, add_attente="Demandée à {h} : le serveur a été prévenu.",
               add_arrive_titre="Le serveur arrive", add_arrive_carte="Il apporte le terminal de paiement.", add_arrive="Il apporte l'addition.",
               a_regler="À régler", changer_mode="Changer de mode de paiement",
               titres={"nouvelle": "Commande envoyée", "en_prepa": "En préparation", "prete": "Prête !", "servie": "Bon appétit !",
                       "annulee": "Commande annulée"},
               regle_titre="Merci, c'est réglé !", regle_txt="{montant} réglés, {mode}.", avis_cmd="Votre commande de {h}",
               encore="Envie d'autre chose ?", encore_txt="Vous êtes toujours à table : commandez à nouveau ou appelez le serveur.",
               populaires_ici="Populaires ici", souvent_avec="Souvent pris avec", allergenes="Allergènes",
               allerg_inconnu="Allergènes non renseignés par l'établissement : demandez au serveur avant de commander.",
               allerg_aucun="Aucun des 14 allergènes majeurs, selon l'établissement.",
               allerg_note="Information donnée par l'établissement. En cas d'allergie, confirmez avec le serveur.",
               allerg_demo="Exemple de démonstration : allergènes types de la recette, pas la déclaration d'un établissement réel.",
               effacer="Effacer la recherche", aucun_res="Aucun plat ne correspond à « {q} ». Essayez un autre mot.",
               proches="Pas de résultat exact pour « {q} » : voici les plats les plus proches.", tout_menu="Voir tout le menu"),
    "ar": dict(recherche="ابحث عن طبق أو مشروب…", panier="عرض السلة", ma_commande="طلبي", envoyer="إرسال الطلب",
               note="ملاحظة للنادل", note_ex="مثال: كابوسان ساخن جدًا، بدون سكر", appeler="نداء النادل",
               appel_ok="تم إعلام النادل.", total="المجموع", sous_total="المجموع الفرعي", nouvelle="طلب جديد",
               envoyee="تم إرسال الطلب", ou="أين وصل طلبي؟", retour="العودة إلى القائمة", populaire="الأكثر طلبًا",
               vide="سلتك فارغة.", articles="عناصر", reglement="الدفع على الطاولة: نقدًا أو بالبطاقة أو بتذكرة المطعم",
               ajouter_autres="إضافة شيء آخر", mon_panier="سلتي",
               reprise_titre="يوجد طلب جارٍ على هذه الطاولة",
               reprise_txt="أغلقت الصفحة عن طريق الخطأ أو أنتم عدة أشخاص على الطاولة؟ استرجع الطلب والحساب.",
               reprise_btn="عرض الطلب الجاري", table_de="طاولة {n} · {nom}",
               estime2="يُقدَّم حوالي الساعة {h} (متوسط مدة التقديم في المقهى خلال 30 يومًا)", appel_court="نداء (النادل، ماء)",
               add_txt="الطريقة المختارة تكون محددة مسبقًا عند الدفع.", deja_regle="مدفوع مسبقًا", reste_regler="المتبقي للدفع",
               modes_courts={"especes": "نقدًا", "carte_bancaire": "بطاقة", "ticket_restaurant": "تذكرة مطعم"}, recap="ملخص الطلب", annulee="أُلغي الطلب: أحد العناصر غير متوفر. سيأتي النادل إلى طاولتك.",
               etapes=["تم الاستلام", "قيد التحضير", "جاهز", "تم التقديم"], details=["أُرسل إلى المقهى", "قبله الفريق", "النادل في الطريق", "بالهناء والشفاء!"],
               delai="مدة التقديم هنا {m} دقيقة في المتوسط (آخر 30 يومًا)", ferme="الطلبات مغلقة حاليًا: يمكنك تصفح القائمة.",
               essentiel="القائمة للاطلاع فقط: هذا المحل لا يوفر الطلب من الطاولة.",
               autre="طلب شيء آخر", mes_commandes="طلباتي", total_visite="مجموع الزيارة", suivre="متابعة طلبي",
               motifs={"serveur": "نداء النادل", "addition": "طلب الحساب", "eau": "ماء من فضلك"},
               appels_ok={"serveur": "تم إعلام النادل.", "addition": "الحساب في الطريق.", "eau": "النادل سيحضر الماء."},
               deja="تم الطلب مسبقًا: النادل في الطريق.", annulee_court="ملغى", reglee="مدفوع", besoin="هل تحتاج شيئًا؟",
               options="تفضيلاتك", ajouter="إضافة", maj="تحديث", retirer_panier="حذف من السلة", unite="للوحدة", qte="الكمية",
               estime="يُقدَّم حوالي الساعة {h}، بعد {m} دقيقة تقريبًا", bientot="يُقدَّم بعد قليل",
               estime_note="تقدير حسب الطلبات المقدَّمة هنا خلال آخر 30 يومًا.",
               prete_titre="طلبك جاهز!", prete_txt="النادل في الطريق إليك.", onglet_pret="الطلب جاهز!",
               avis_titre="رأيك", avis_q="كيف كان طلبك؟", avis_com="تعليق؟ (اختياري)",
               avis_env="إرسال رأيي", merci="شكرًا على رأيك!",
               addition_q="طلب الحساب. سأدفع:", modes={"especes": "نقدًا", "carte_bancaire": "بالبطاقة البنكية",
               "ticket_restaurant": "بتذكرة المطعم"}, sans_pref="لم أقرر بعد",
               add_demandee="تم طلب الحساب", add_mode={"especes": "نقدًا", "carte_bancaire": "بالبطاقة البنكية",
               "ticket_restaurant": "بتذكرة المطعم"}, add_attente="طُلب الساعة {h}: تم إعلام النادل.",
               add_arrive_titre="النادل في الطريق", add_arrive_carte="يحمل معه جهاز الدفع.", add_arrive="يحمل معه الحساب.",
               a_regler="المبلغ المطلوب", changer_mode="تغيير طريقة الدفع",
               titres={"nouvelle": "تم إرسال الطلب", "en_prepa": "قيد التحضير", "prete": "جاهز!", "servie": "بالهناء والشفاء!",
                       "annulee": "أُلغي الطلب"},
               regle_titre="شكرًا، تم الدفع!", regle_txt="تم دفع {montant}، {mode}.", avis_cmd="طلبك الساعة {h}",
               encore="هل ترغب في شيء آخر؟", encore_txt="ما زلت على الطاولة: اطلب من جديد أو نادِ النادل.",
               populaires_ici="الأكثر طلبًا هنا", souvent_avec="يُطلب غالبًا مع", allergenes="مسببات الحساسية",
               allerg_inconnu="لم يحدد المحل مسببات الحساسية: اسأل النادل قبل الطلب.",
               allerg_aucun="لا يحتوي على أي من مسببات الحساسية الأربعة عشر الرئيسية، حسب المحل.",
               allerg_note="معلومة يقدمها المحل. في حالة الحساسية، تأكد مع النادل.",
               allerg_demo="مثال للعرض التوضيحي: مسببات الحساسية المعتادة في الوصفة، وليست تصريحًا من محل حقيقي.",
               effacer="مسح البحث", aucun_res="لا يوجد طبق يطابق « {q} ». جرّب كلمة أخرى.",
               proches="لا توجد نتيجة مطابقة لـ « {q} »: إليك الأطباق الأقرب.", tout_menu="عرض القائمة كاملة"),
}

# Options sans effet sur le prix, par type de plat (enregistrées en français pour l'équipe, affichées dans la langue du client)
OPTIONS = {
    "Boissons chaudes": ["Sans sucre", "Peu sucré", "Bien chaud", "Lait à part"],
    "Thés et infusions": ["Sans sucre", "Peu sucré", "Menthe en plus"],
    "Boissons fraîches": ["Sans glaçons", "Sans sucre"], "Jus frais": ["Sans glaçons", "Sans sucre"],
    "Crêpes et gaufres": ["Sans chantilly"], "Desserts": ["Sans chantilly"],
    "Sandwichs": ["Sans oignon", "Sans piment"], "Burgers": ["Sans oignon", "Sans piment", "Bien cuit"],
    "Tacos": ["Sans oignon", "Sans piment"], "Grillades": ["Sans piment", "Bien cuit"], "Plats": ["Sans piment"],
    "Pizzas": ["Sans piment"], "Pâtes": ["Sans piment"], "Entrées": ["Sans oignon", "Sans piment"],
}
# Noms des catégories en arabe (les 20 du jeu de données) ; les noms des plats restent en français pour l'instant.
CATEGORIES_AR = {"Accompagnements": "أطباق جانبية", "Boissons chaudes": "مشروبات ساخنة", "Boissons fraîches": "مشروبات باردة",
                 "Burgers": "برغر", "Chicha": "شيشة", "Crêpes et gaufres": "كريب ووافل", "Desserts": "حلويات", "Entrées": "مقبلات",
                 "Glaces": "مثلجات", "Grillades": "مشويات", "Jus frais": "عصائر طازجة", "Petit-déjeuner": "فطور الصباح",
                 "Pizzas": "بيتزا", "Plats": "أطباق رئيسية", "Pâtes": "معكرونة", "Pâtisseries": "مرطبات", "Sandwichs": "سندويتشات",
                 "Tacos": "تاكوس", "Thés et infusions": "شاي وأعشاب", "Viennoiseries": "معجنات"}
OPTIONS_AR = {"Sans sucre": "بدون سكر", "Peu sucré": "سكر قليل", "Bien chaud": "ساخن جدًا", "Lait à part": "الحليب على حدة",
              "Menthe en plus": "نعناع إضافي", "Sans glaçons": "بدون ثلج", "Sans chantilly": "بدون كريمة",
              "Sans oignon": "بدون بصل", "Sans piment": "بدون فلفل حار", "Bien cuit": "مطهو جيدًا"}


def appareil():
    ua = (st.context.headers.get("User-Agent") or "").lower()
    if "iphone" in ua or "ipad" in ua:
        return "ios"
    if "android" in ua:
        return "android"
    return "web"  # ordinateur : valeur propre à l'application, absente des données générées


table_id = st.query_params.get("table")
if not table_id and db.demo_en_ligne():
    # Démonstration publique : pas de QR code à scanner, on choisit un établissement et on ouvre sa première table
    etapes = "".join(
        f'<div style="display:flex;gap:10px;align-items:flex-start;margin-bottom:6px"><span style="flex:0 0 26px;height:26px;border-radius:50%;'
        f'background:{BLEU};color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;font-size:14px">{n}</span>'
        f'<span style="padding-top:2px">{t}</span></div>' for n, t in (
            (1, "Ouvrez le menu du <b>Café Les Arcades</b> et passez une commande, comme un client à sa table."),
            (2, f'Ouvrez l\'<a href="{db.url_equipe()}/connexion" target="_blank">espace équipe</a> et touchez '
                '<b>« Gérant · Café Les Arcades »</b> : vous êtes connecté, sans rien taper.'),
            (3, "Votre commande arrive en direct sur le tableau du gérant : acceptez-la, préparez-la, servez-la. "
                "Le suivi du client se met à jour tout seul.")))
    theme.bandeau_demo(("fr", "ar"))   # ajout AJ-4
    st.markdown('<div class="titre" style="font-size:24px;line-height:1.2">Démonstration MenuScan TN</div>'
                f'<div style="background:#fff;border-radius:16px;padding:14px 16px;margin:8px 0 12px">'
                f'<div style="font-weight:700;margin-bottom:8px">Essayez en trois minutes</div>{etapes}</div>'
                f'<div style="color:{GRIS};margin-bottom:10px;font-size:14px">Chaque établissement s\'ouvre comme après le scan du QR code '
                'de sa table. Les formules Commande et Pro permettent de commander ; Essentiel permet seulement de consulter. '
                'Données fictives, remises à zéro chaque nuit.</div>', unsafe_allow_html=True)
    for t in db.tables_demo():
        c1, c2 = st.columns([3, 1.2], vertical_alignment="center")
        c1.markdown(f"**{e(t['nom_etablissement'])}** · {e(t['nom_ville'] or '')}<br>"
                    f"<span style='color:{GRIS}'>Formule {e(t['nom_formule'])} · table {t['numero_table']}</span>", unsafe_allow_html=True)
        if c2.button("Ouvrir le menu", key=f"demo_{t['table_id']}", width="stretch",
                     type="primary" if t["inclut_commande"] else "secondary"):
            st.query_params["table"] = t["table_id"]  # même onglet, comme après le scan du QR code
            st.rerun()
    st.caption(f"Espace de l'équipe (serveur, gérant, succès client) : {db.url_equipe()}")
    st.stop()
if not table_id:
    st.warning("Scannez le QR code de votre table pour ouvrir le menu.")
    st.stop()
info = db.table_et_etablissement(table_id)
if info is None:
    st.error("Ce QR code ne correspond à aucune table.")
    st.stop()
if info["table_retiree"]:
    st.error("Cette table n'est plus en service. Demandez au serveur le QR code d'une autre table.")
    st.stop()
if info["statut_etablissement"] != "actif" or info["formule_id"] is None:
    st.error("Le menu de cet établissement n'est plus disponible.")
    st.stop()

etab = info["etablissement_id"]
if db.demo_en_ligne():
    # Streamlit Community Cloud ajoute ses propres boutons en bas à droite : la barre du panier passe au-dessus
    st.markdown("<style>.st-key-barre { bottom: 76px !important; } .block-container { padding-bottom: 190px !important; }</style>",
                unsafe_allow_html=True)
etat = st.session_state
jeton = st.query_params.get("s")
# Le panier, la langue, la vue et la commande sont gardés en base (migration 003) et retrouvés grâce au jeton
# placé dans l'adresse : une actualisation de la page ne fait plus rien perdre, et ne compte plus comme un nouveau scan.
if etat.get("jeton") is None or etat.get("jeton") != jeton or etat.get("table") != table_id:
    ec = db.etat_client(jeton, table_id) or db.nouvel_etat_client(table_id, etab, appareil(), etat.get("langue", "fr"))
    etat.jeton, etat.table, etat.session_id = ec["jeton"], table_id, ec["session_id"]
    etat.panier = {k: int(v) for k, v in ec["panier"].items()}
    etat.langue, etat.vue, etat.commande = ec["langue"], ec["vue"], ec["commande_id"]
    etat.commandes = list(ec["commandes"] or [])
    etat.options = dict(ec.get("options") or {})
    if jeton != ec["jeton"]:
        st.query_params["s"] = ec["jeton"]
L = T[etat.get("langue", "fr")]
ARABE = etat.get("langue", "fr") == "ar"
if ARABE:  # lecture de droite à gauche : la page, la fiche d'un article et le menu de la cloche
    st.markdown('<style>.block-container, [role="dialog"], [data-testid="stPopoverBody"] { direction: rtl; }'
                '.block-container input, .block-container textarea, .block-container [data-testid="stMarkdownContainer"] { text-align: right; }</style>', unsafe_allow_html=True)


ZONES_LIB = {"fr": {"terrasse": "terrasse", "salle": "salle", "etage": "étage"}, "ar": {"terrasse": "التراس", "salle": "القاعة", "etage": "الطابق"}}


def zone_lib(zone):
    return ZONES_LIB["ar" if ARABE else "fr"].get(zone, zone)


def categorie(nom):
    return CATEGORIES_AR.get(nom, nom) if ARABE else nom
peut_commander = bool(info["inclut_commande"])
ouvert = peut_commander and bool(info["commandes_ouvertes"])


def sauver():
    db.sauver_etat_client(etat.jeton, etat.session_id, etat.panier, etat.langue, etat.vue, etat.commande, etat.commandes, etat.options)


def changer_langue():
    etat.langue = "fr" if etat.get("langue", "fr") == "ar" else "ar"
    db.changer_langue(etat.session_id, etat.langue)
    sauver()


def appeler(motif, mode=None):
    etat.cloche_n = etat.get("cloche_n", 0) + 1  # nouveau nom interne du menu de la cloche : il se referme après le choix
    if db.appeler(etat.session_id, table_id, etab, motif, mode):
        st.toast(L["appels_ok"][motif])
    else:
        st.toast(L["appels_ok"][motif] if mode else L["deja"])  # addition redemandée avec un mode : le mode est mis à jour


def bouton_appel(cle, plein=False, addition=True, libelle=None):
    """Cloche : appel du serveur avec un motif (serveur, addition, eau). addition=False : visite réglée, pas d'addition à demander."""
    cle = f"{cle}_{etat.get('cloche_n', 0)}"
    with st.popover("" if not plein else (libelle or L["besoin"]), icon=":material/notifications:", width="stretch", key=cle):
        for motif, texte in L["motifs"].items():
            if motif != "addition":
                st.button(texte, key=f"{cle}_{motif}", on_click=appeler, args=(motif,), width="stretch")
        add = db.derniere_addition(etat.session_id) if addition and etat.commandes else None
        if add:  # déjà demandée : la carte « Addition » du suivi montre où en est la demande et permet de changer de mode
            st.button(L["add_demandee"], key=f"{cle}_addition_faite", disabled=True, width="stretch", icon=":material/receipt_long:")
        elif addition and etat.commandes:  # l'addition, avec le mode de paiement annoncé : le serveur apporte le terminal ou la monnaie
            st.markdown(f"**{L['addition_q']}**")
            for mode, texte in L["modes"].items():
                st.button(texte, key=f"{cle}_addition_{mode}", on_click=appeler, args=("addition", mode), width="stretch", type="primary")
            st.button(L["sans_pref"], key=f"{cle}_addition", on_click=appeler, args=("addition",), width="stretch")


def modifier(article_id, d):
    q = etat.panier.get(article_id, 0) + d
    if q > 0:
        etat.panier[article_id] = q
    else:
        etat.panier.pop(article_id, None)
        etat.options.pop(article_id, None)
    db.journaliser(etat.session_id, etab, "ajout_panier" if d > 0 else "retrait_panier", article_id, 1)
    sauver()


def ouvrir_fiche(article_id):
    """Ouvrir la fiche d'un article = l'avoir regardé : événement vue_article, comme dans les données générées."""
    etat.fiche = article_id
    db.journaliser(etat.session_id, etab, "vue_article", article_id)


def fermer_fiche():
    etat.pop("fiche", None)
    for k in [k for k in etat if str(k).startswith("qf_")]:  # le compteur repart de la quantité du panier
        del etat[k]


def traduire(opts):
    return [OPTIONS_AR.get(o, o) for o in opts] if etat.get("langue", "fr") == "ar" else list(opts)


def aller(vue):
    etat.vue = vue
    sauver()


def nouvelle_visite():
    """Après le règlement : nouvelle visite à la même table (nouvelle session, liste « Mes commandes » vide), même jeton."""
    etat.session_id = db.ouvrir_session(table_id, etab, appareil(), etat.langue)
    etat.commande, etat.commandes, etat.panier, etat.options = None, [], {}, {}
    aller("menu")


def visite_reglee(cs):
    """Vrai quand toutes les commandes de la visite (hors annulées) sont servies et encaissées par l'équipe."""
    actives = [c for c in cs if c["statut_commande"] != "annulee"]
    return bool(actives) and all(c["date_heure_reglement"] for c in actives)


def commander_autre():
    """Une commande par session (DQ-12) : retour au menu après une commande = nouvelle session, même jeton, même visite."""
    if etat.commande:
        etat.session_id = db.ouvrir_session(table_id, etab, appareil(), etat.langue)
        etat.commande = None
    aller("menu")


initiales = "".join(m[0] for m in info["nom_etablissement"].split() if m[0].isupper())[:2] or "MS"
with st.container(key="entete"):
    c1, c2 = st.columns([3, 1], vertical_alignment="center")
    c1.markdown(f"""<div style="display:flex;align-items:center;gap:12px">
      <span class="titre" style="width:46px;height:46px;flex:none;border-radius:12px;background:#fff;color:{MARINE} !important;display:flex;align-items:center;justify-content:center;font-size:17px">{e(initiales)}</span>
      <div><div class="titre" style="font-size:21px;color:#fff">{e(info['nom_etablissement'])}</div>
      <div style="font-size:13px;color:#C7D7F5">{e(info['nom_ville'])} · {'طاولة' if ARABE else 'table'} {info['numero_table']} · {e(zone_lib(info['zone']))}</div></div></div>""",
                unsafe_allow_html=True)
    c2.button("FR · ع" if etat.get("langue", "fr") == "fr" else "ع · FR", key="langue_btn", on_click=changer_langue,
              help="Français / العربية", width="stretch")
if db.demo_en_ligne():   # ajout AJ-4 : bandeau dans la langue du client
    theme.bandeau_demo(("ar",) if ARABE else ("fr",))

articles = db.menu(etab)
noms = {a["article_id"]: a for a in articles}
recos = db.recommandations(etab) if db.groupe_ab(table_id) == "B" else []   # test A/B « Souvent pris avec » (B5)
nb = sum(etat.panier.values())
total = sum(q * noms[a]["prix_ttc"] for a, q in etat.panier.items() if a in noms)


# ---------- Vue : visite réglée ----------
# L'équipe a encaissé toutes les commandes de la visite : merci, avis sur chaque commande, nouvelle commande ou appel.
# Rien n'est enregistré en plus : l'état vient des commandes en base, une actualisation retombe donc sur cette page.
if etat.vue == "suivi" and etat.commandes and visite_reglee(visite := db.commandes_visite(etat.commandes)):
    payees = [c for c in visite if c["statut_commande"] != "annulee"]
    modes = list(dict.fromkeys(c["mode_reglement"] for c in payees if c["mode_reglement"]))
    mode_txt = " · ".join(L["modes"].get(m, m).lower() for m in modes)
    montant = prix(sum(c["montant_total_ttc"] for c in payees))
    sous_titre = L["regle_txt"].format(montant=montant, mode=mode_txt)
    st.markdown(f"""<div style="text-align:center;padding:14px 0 6px"><div style="width:62px;height:62px;margin:0 auto 10px;border-radius:50%;background:#DCFCE7;display:flex;align-items:center;justify-content:center">
      <svg aria-hidden="true" width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#16A34A" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg></div>
      <div class="titre" style="font-size:25px">{L['regle_titre']}</div>
      <div style="color:{GRIS};font-size:15px">{sous_titre}</div></div>""",
                unsafe_allow_html=True)
    st.html("<script>document.title = 'Menu · MenuScan TN';</script>", unsafe_allow_javascript=True, width=1)
    for c in payees:  # un avis par commande, s'il n'est pas déjà donné
        cid = c["commande_id"]
        with st.container(key=f"carte_avis_{cid}"):
            if db.avis_de(cid) or etat.get(f"avis_ok_{cid}"):
                st.markdown(f'<div style="text-align:center;font-weight:700;color:#166534">{L["merci"]}</div>', unsafe_allow_html=True)
                continue
            detail = " · ".join(f"{l['quantite']} × {e(l['nom_article'])}" for l in db.suivi(cid)["lignes"])
            titre_avis = L["avis_cmd"].format(h=c["date_heure_commande"].strftime("%H:%M"))
            st.markdown(f'<div class="titre" style="font-size:17px">{titre_avis}</div>'
                        f'<div style="color:#475569;font-size:14px">{detail}</div>'
                        f'<div style="color:#475569;font-size:14px;margin-top:4px">{L["avis_q"]}</div>', unsafe_allow_html=True)
            note = st.feedback("stars", key=f"etoiles_{cid}")
            com = st.text_input(L["avis_com"], max_chars=300, key=f"com_{cid}", label_visibility="collapsed", placeholder=L["avis_com"])
            if st.button(L["avis_env"], type="primary", width="stretch", disabled=note is None, key=f"env_{cid}"):
                db.donner_avis(cid, note + 1, com)
                etat[f"avis_ok_{cid}"] = True
                st.rerun()
    st.markdown(f'<div class="titre" style="font-size:19px;margin-top:14px">{L["encore"]}</div>'
                f'<div style="color:{GRIS};font-size:14px;margin-bottom:6px">{L["encore_txt"]}</div>', unsafe_allow_html=True)
    b1, b2 = st.columns(2)
    with b1:
        bouton_appel("cloche_regle", plein=True, addition=False)
    if ouvert:
        b2.button(L["nouvelle"], type="primary", width="stretch", on_click=nouvelle_visite, icon=":material/add:")
    st.stop()


def carte_addition():
    """Où en est la demande d'addition : demandée, puis le serveur arrive (avec le terminal si carte), puis la page « réglé »."""
    add = db.derniere_addition(etat.session_id)
    if not add:
        return
    visite = db.commandes_visite(etat.commandes)
    dues = [c for c in visite if c["statut_commande"] != "annulee" and not c["date_heure_reglement"]]
    reste = sum(c["montant_total_ttc"] for c in dues) - db.regle_visite([c["commande_id"] for c in dues])  # partage (tâche 12)
    mode = add["mode_souhaite"]
    if add["date_heure_prise"]:  # le serveur a pris l'appel : le titre le dit
        titre, etape, fond, bord = L["add_arrive_titre"], (L["add_arrive_carte"] if mode == "carte_bancaire" else L["add_arrive"]), "#DCFCE7", "#86EFAC"
    else:
        titre, etape, fond, bord = L["add_demandee"], L["add_attente"].format(h=f"\u2066{add['date_heure_appel']:%H:%M}\u2069"), "#FEF3C7", "#FCD34D"
    with st.container(key="carte_addition"):
        st.markdown(f"""<div style="background:{fond};border:1px solid {bord};border-radius:16px;padding:12px 16px;display:flex;gap:12px;align-items:center">
          <span style="font-size:24px">🧾</span><div style="flex:1"><div style="font-weight:700;color:#0F172A">{titre}</div>
          {f'<div style="font-size:14px;font-weight:600;color:#0F172A">{L["add_mode"][mode].capitalize()}</div>' if mode else ''}
          <div style="font-size:14px;color:#334155">{etape}</div></div>
          <div style="text-align:end"><div style="font-size:12px;color:#475569">{L['a_regler']}</div>
          <div class="titre" style="font-size:19px;color:{MARINE}">{prix(reste)}</div></div></div>""", unsafe_allow_html=True)
        with st.popover(L["changer_mode"], icon=":material/swap_horiz:", width="stretch", key=f"changer_mode_{etat.get('cloche_n', 0)}"):
            for m, texte in L["modes"].items():
                if m != mode:
                    st.button(texte, key=f"mode_{m}_{etat.get('cloche_n', 0)}", on_click=appeler, args=("addition", m), width="stretch")


# ---------- Vue : suivi de la commande (maquette Client 4) ----------
def demande_addition():
    """Carte « Demander l'addition » : le client choisit son mode, coché d'avance à l'encaissement (R6).
    Une fois demandée, la carte montre où en est la demande (carte_addition) et permet de changer de mode."""
    if db.derniere_addition(etat.session_id):
        carte_addition()
        return
    with st.container(key="carte_demande_add"):
        st.markdown(f'<div class="titre" style="font-size:19px">{L["motifs"]["addition"]}</div>'
                    f'<div style="color:#475569;font-size:15px;margin:4px 0 8px">{L["add_txt"]}</div>', unsafe_allow_html=True)
        mode = st.segmented_control(L["motifs"]["addition"], list(L["modes_courts"]), key="mode_add", width="stretch",
                                    format_func=lambda m: L["modes_courts"][m], label_visibility="collapsed")
        st.button(L["motifs"]["addition"], key="b_demande_add", type="primary", width="stretch", on_click=appeler, args=("addition", mode))


if etat.vue == "suivi" and etat.commandes:
    @st.fragment(run_every="10s")
    def afficher_suivi():
        if visite_reglee(db.commandes_visite(etat.commandes)):
            st.rerun(scope="app")  # l'équipe vient d'encaisser : page « réglé »
        c = db.suivi(etat.commandes[-1])
        statut = c["statut_commande"]
        # En-tête de couleur : bleu en cours, vert une fois prête ou servie, rouge si annulée
        fond = {"prete": "#15803D", "servie": "#15803D", "annulee": "#B91C1C"}.get(statut, MARINE)
        sous = ""
        if statut in ("nouvelle", "en_prepa"):
            est = db.estimation(etab, c)
            sous = L["estime2"].format(h=f"\u2066{est[0]:%H:%M}\u2069") if est else ""
        elif statut == "prete":
            sous = L["prete_txt"]
        elif statut == "servie":
            sous = L["details"][3]
        st.markdown(f"""<div style="background:{fond};border-radius:24px;margin:0 0 14px;padding:18px 22px 20px;color:#fff">
          <div class="titre" style="font-size:30px;color:#fff;margin:4px 0">{L['titres'].get(statut, L['envoyee'])}</div>
          <div style="font-size:16px;color:#fff">{sous}</div></div>""", unsafe_allow_html=True)
        # titre de l'onglet : visible même quand le client regarde un autre onglet ; vibration sur Android (l'iPhone l'ignore)
        titre = f"✅ {L['onglet_pret']}" if statut == "prete" else "Menu · MenuScan TN"
        st.html(f"<script>document.title = {titre!r}; {'try{{navigator.vibrate&&navigator.vibrate([200,100,200])}}catch(e){{}}' if statut == 'prete' else ''}</script>",
                unsafe_allow_javascript=True, width=1)
        if statut == "servie" and not etat.get(f"avis_vu_{c['commande_id']}"):
            etat[f"avis_vu_{c['commande_id']}"] = True
            st.rerun(scope="app")  # affiche la carte « Votre avis », placée hors de la zone rafraîchie toutes les 10 s
        if statut == "annulee":
            st.error(L["annulee"])
        else:
            heures = [c["date_heure_commande"], c["date_heure_acceptation"], c["date_heure_prete"], c["date_heure_service"]]
            rang = ["nouvelle", "en_prepa", "prete", "servie"].index(statut)
            lignes = ""
            for i, (nom, det, h) in enumerate(zip(L["etapes"], L["details"], heures)):
                if i < rang or (i == rang == 3):  # étape passée : pastille pleine
                    pastille = f'<span style="width:30px;height:30px;border-radius:50%;background:{BLEU};display:block"></span>'
                elif i == rang:  # étape en cours : cerclée
                    pastille = f'<span style="width:30px;height:30px;border-radius:50%;background:{CLAIR};border:3px solid {BLEU};box-sizing:border-box;display:block"></span>'
                else:
                    pastille = '<span style="width:30px;height:30px;border-radius:50%;border:2px solid #CBD5E1;box-sizing:border-box;display:block"></span>'
                fait = i <= rang
                lignes += (f'<div style="display:flex;gap:14px;align-items:flex-start;margin:6px 0"><div style="width:30px;flex:none">{pastille}</div>'
                           f'<div style="flex:1;display:flex;justify-content:space-between"><div><div style="font-weight:{700 if fait else 500};color:{"#0F172A" if fait else "#475569"}">{nom}</div>'
                           f'<div style="font-size:14px;color:#475569">{det}</div></div><span style="font-size:14px;color:{GRIS}">{h.strftime("%H:%M") if h else ""}</span></div></div>')
            st.markdown(f'<div style="background:#fff;border-radius:20px;padding:14px 18px">{lignes}</div>', unsafe_allow_html=True)
        # « Mes commandes » : tous les articles de la visite, total, et ce qui est déjà réglé en cas d'addition partagée
        visite = db.commandes_visite(etat.commandes)
        arts = db.lignes_visite(etat.commandes)
        recap = "".join(f'<div style="display:flex;justify-content:space-between;gap:8px"><span>{l["quantite"]} × {e(l["nom_article"])}'
                        + (f' ({" · ".join(e(o) for o in traduire(l["options"].split(" · ")))})' if l["options"] else "")
                        + f'</span><span style="white-space:nowrap">{prix(l["montant_ligne_ttc"])}</span></div>' for l in arts)
        total_visite = sum(v["montant_total_ttc"] for v in visite if v["statut_commande"] != "annulee")
        dues = [v["commande_id"] for v in visite if v["statut_commande"] != "annulee" and not v["date_heure_reglement"]]
        regle = db.regle_visite([v["commande_id"] for v in visite if v["statut_commande"] != "annulee"])
        partiel = ""
        if regle and dues:
            reste = total_visite - regle
            partiel = (f'<div style="display:flex;justify-content:space-between;color:#166534"><span>{L["deja_regle"]}</span><span>− {prix(regle)}</span></div>'
                       f'<div style="display:flex;justify-content:space-between;font-weight:700"><span>{L["reste_regler"]}</span><span>{prix(reste)}</span></div>')
        note = f'<div style="font-size:13px;color:#475569">« {e(c["note"])} »</div>' if c["note"] else ""
        st.markdown(f"""<div style="background:#fff;border-radius:20px;padding:16px 18px;margin-top:12px;display:flex;flex-direction:column;gap:6px">
          <div style="font-weight:700;color:#475569">{L['mes_commandes']}</div>{recap}{note}
          <div style="border-top:1px solid #E2E8F5;padding-top:8px;display:flex;justify-content:space-between;align-items:baseline"><b>{L['total_visite']}</b>
          <b style="font-size:17px">{prix(total_visite)}</b></div>{partiel}</div>""", unsafe_allow_html=True)

    derniere = etat.commandes[-1]
    servie = db.suivi(derniere)["statut_commande"] == "servie"
    if servie:
        etat[f"avis_vu_{derniere}"] = True  # déjà servie à l'ouverture : pas de rechargement en plus
    afficher_suivi()
    if db.demo_en_ligne():
        st.markdown(f'<div style="background:#fff;border:1px dashed #C7D2E5;border-radius:16px;padding:12px 16px;font-size:14px;margin-bottom:10px">'
                    f'<b>Démonstration</b> · voyez cette commande arriver chez le gérant : '
                    f'<a href="{db.url_equipe()}/connexion" target="_blank">espace équipe</a>, compte <code>gerant.{etab.lower()}</code>, '
                    'mot de passe <code>Demo2026!</code>.</div>', unsafe_allow_html=True)
    st.write("")
    b1, b2 = st.columns(2)
    with b1:
        bouton_appel("cloche_suivi", plein=True, addition=False, libelle=L["appel_court"])
    if ouvert:
        with b2.container(key="autre_chose"):
            st.button(L["autre"], width="stretch", on_click=commander_autre)

    @st.fragment(run_every="10s")
    def afficher_addition():
        demande_addition()

    afficher_addition()

    if servie:
        deja = db.avis_de(derniere)
        with st.container(key="carte_avis"):
            if deja or etat.get(f"avis_ok_{derniere}"):
                st.markdown(f'<div style="text-align:center;font-weight:700;color:#166534">{L["merci"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="titre" style="font-size:17px">{L["avis_titre"]}</div><div style="color:#475569;font-size:14px">{L["avis_q"]}</div>',
                            unsafe_allow_html=True)
                note = st.feedback("stars", key=f"etoiles_{derniere}")
                com = st.text_input(L["avis_com"], max_chars=300, key=f"com_{derniere}", label_visibility="collapsed", placeholder=L["avis_com"])
                if st.button(L["avis_env"], type="primary", width="stretch", disabled=note is None, key=f"env_{derniere}"):
                    db.donner_avis(derniere, note + 1, com)
                    etat[f"avis_ok_{derniere}"] = True
                    st.rerun()
    st.stop()


# ---------- Vue : panier (maquette Client 3) ----------
if etat.vue == "panier":
    h1, h2 = st.columns([1, 6], vertical_alignment="center")
    h1.button("", icon=":material/arrow_back:", on_click=aller, args=("menu",), key="retour_panier", help=L["retour"])
    h2.markdown(f'<div class="titre" style="font-size:26px;line-height:1.1">{L["mon_panier"]}</div>'
                f'<div style="color:#475569;font-size:14px">{L["table_de"].format(n=info["numero_table"], nom=e(info["nom_etablissement"]))}</div>',
                unsafe_allow_html=True)
    if not etat.panier:
        st.caption(L["vide"])
    for aid, q in list(etat.panier.items()):
        a = noms[aid]
        with st.container(key=f"carte_p_{aid}"):
            c1, c2 = st.columns([5, 3], vertical_alignment="center")
            opts = " · ".join(e(o) for o in traduire(etat.options.get(aid, [])))
            c1.markdown(f'<div style="font-weight:700;font-size:17px">{e(a["nom_article"])}</div>'
                        + (f'<div style="font-size:14px;color:#475569">{opts}</div>' if opts else '')
                        + f'<div style="font-weight:700;color:{BLEU}">{prix(q * a["prix_ttc"])}</div>', unsafe_allow_html=True)
            with c2.container(key=f"pas_{aid}"):
                m1, m2, m3 = st.columns(3, vertical_alignment="center")
                m1.button("−", key=f"pm_{aid}", on_click=modifier, args=(aid, -1), type="tertiary")
                m2.markdown(f"<div style='text-align:center;font-weight:700;font-size:18px'>{q}</div>", unsafe_allow_html=True)
                m3.button("+", key=f"pp_{aid}", on_click=modifier, args=(aid, 1), type="tertiary")
    st.button(L["ajouter_autres"], icon=":material/add:", on_click=aller, args=("menu",), type="tertiary")
    with st.container(key="carte_note"):
        note = st.text_area(L["note"], placeholder=L["note_ex"], max_chars=200, key="note")
    if etat.panier:
        st.markdown(f"""<div style="display:flex;justify-content:space-between;color:#475569;padding:6px 2px"><span>{L['sous_total']}</span><span>{prix(total)}</span></div>
          <div style="border-top:1px solid #E2E8F5;padding:10px 2px;display:flex;justify-content:space-between;align-items:baseline"><b style="font-size:19px">{L['total']}</b>
          <b style="font-size:19px">{prix(total)}</b></div>""", unsafe_allow_html=True)
        with st.container(key="barre_envoi"):
            if st.button(L["envoyer"], type="primary", width="stretch", disabled=not ouvert, key="envoyer"):
                try:
                    etat.commande = db.passer_commande(etat.session_id, table_id, etab, dict(etat.panier), note,
                                                    {k: v for k, v in etat.options.items() if k in etat.panier})
                    etat.commandes.append(etat.commande)
                    etat.panier, etat.options, etat.vue = {}, {}, "suivi"
                    sauver()
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))
            st.markdown(f'<div style="text-align:center;color:#475569;font-size:14px">{L["reglement"]}</div>', unsafe_allow_html=True)
        if not ouvert:
            st.warning(L["ferme"])
    st.stop()


# ---------- Vue : menu ----------
def reprendre_visite(ids):
    """Rattache ce téléphone à la visite en cours à la table : suivi, « Mes commandes » et demande d'addition."""
    etat.commandes, etat.commande, etat.vue = list(ids), ids[-1], "suivi"
    sauver()


if not etat.commandes and (en_cours := db.visite_table(table_id)):
    # Tâche 12 bis : client qui rescanne le QR après avoir fermé la page, ou deuxième téléphone à la même table.
    # Proposé seulement tant que la table n'est pas libérée (commande en cours ou addition non réglée).
    with st.container(key="carte_reprise"):
        st.markdown(f'<div style="font-weight:700;font-size:17px">{L["reprise_titre"]}</div>'
                    f'<div style="color:#475569;font-size:14px;margin-bottom:6px">{L["reprise_txt"]}</div>', unsafe_allow_html=True)
        st.button(L["reprise_btn"], type="primary", width="stretch", on_click=reprendre_visite, args=(en_cours,),
                  icon=":material/receipt_long:", key="b_reprise")
if etat.commandes:
    st.button(L["suivre"], icon=":material/receipt_long:", on_click=aller, args=("suivi",), width="stretch", key="suivre")
if not peut_commander:
    st.info(L["essentiel"])
elif not ouvert:
    st.warning(L["ferme"])
# Recherche (nouvelles fonctions) : sans accents ni majuscules, plats proches en cas de faute, bouton × pour revenir au menu
def effacer_recherche():
    etat["recherche_menu"] = ""


with st.container(key="recherche_client"):
    r1, r2 = st.columns([9, 1.2], vertical_alignment="center")
    recherche = r1.text_input("Recherche", placeholder=L["recherche"], label_visibility="collapsed", icon=":material/search:",
                              key="recherche_menu").strip()
    if recherche:
        r2.button("×", key="effacer_recherche", on_click=effacer_recherche, help=L["effacer"], width="stretch")
categories = list(dict.fromkeys(a["nom_categorie"] for a in articles))
rangs = {c: i for i, c in enumerate(categories)}
exact = True
if recherche:
    liste, exact = chercher(articles, recherche)
    titre = f"« {recherche} »"
else:
    # Flèches ‹ › : la rangée de catégories glisse d'une bulle à la fois (nouvelles fonctions)
    cat = pills_defilantes("Catégories", categories, "categorie", default=categories[0], format_func=categorie) or categories[0]
    liste, titre = [a for a in articles if a["nom_categorie"] == cat], categorie(cat)
# « Populaires ici » (nouvelles fonctions, PO-11) : même règle que le badge, les 5 plats les plus servis sur 30 jours,
# parmi ceux visibles maintenant (hors rupture du jour, dans leurs horaires et en saison)
pops = [a for a in articles if a["populaire"]]
if pops and not recherche:
    with st.container(key="populaires"):
        st.markdown(f'<div style="font-weight:700;font-size:15px;margin-bottom:4px">{L["populaires_ici"]}</div>', unsafe_allow_html=True)
        cols_pop = st.columns(len(pops))
        for c, a in zip(cols_pop, pops):
            c.button(a["nom_article"], key=f"pop_{a['article_id']}", on_click=ouvrir_fiche, args=(a["article_id"],), width="stretch")
st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin:4px 0"><span class="titre" style="font-size:20px">{e(titre)}</span>'
            f'<span style="font-size:13px;color:#475569">{len(liste)} {L["articles"]}</span></div>', unsafe_allow_html=True)

if recherche and not liste:
    st.info(L["aucun_res"].format(q=recherche))
    st.button(L["tout_menu"], on_click=effacer_recherche, icon=":material/restaurant_menu:", width="stretch", key="tout_menu")
elif recherche and not exact:
    st.caption(L["proches"].format(q=recherche))

for a in liste:
    aid = a["article_id"]
    # V6 (nouvelles fonctions) : badge sous le nom, aligné à gauche, pour qu'un nom long ne le renvoie pas seul sur une ligne
    badge = (f'<div><span class="badge" style="background:#FEF3C7;color:#92400E;margin:2px 0 2px 0">{L["populaire"]}</span></div>'
             if a["populaire"] else "")
    with st.container(key=f"carte_art_{aid}"):
        # bouton invisible sous la carte : toucher la carte (hors boutons + et −) ouvre la fiche de l'article
        st.button(a["nom_article"], key=f"voile_{aid}", on_click=ouvrir_fiche, args=(aid,))
        if ouvert:
            c1, c2 = st.columns([5, 2], vertical_alignment="center")
        else:
            c1 = st.container()
        c1.markdown(f"""<div style="display:flex;gap:12px;align-items:center">{icone_article(a['nom_article'], a['nom_categorie'], rangs[a['nom_categorie']])}
          <div style="min-width:0"><div style="font-weight:700;font-size:16px">{e(a['nom_article'])}{badge}</div>
          <div style="font-size:13px;color:#475569;line-height:1.35">{e(a['description'] or '')}</div>
          <div style="font-weight:700;color:{BLEU}">{prix(a['prix_ttc'])}
          <span style="font-weight:500;font-size:12px;color:#475569">{" · ".join(e(o) for o in traduire(etat.options.get(aid, []))) if etat.panier.get(aid) else ""}</span></div></div></div>""",
                    unsafe_allow_html=True)
        if ouvert:
            q = etat.panier.get(aid, 0)
            if q:
                m1, m2, m3 = c2.columns(3, vertical_alignment="center")
                m1.button("−", key=f"m_{aid}", on_click=modifier, args=(aid, -1))
                m2.markdown(f"<div style='text-align:center;font-weight:700'>{q}</div>", unsafe_allow_html=True)
                m3.button("+", key=f"p_{aid}", on_click=modifier, args=(aid, 1), type="primary")
            else:
                c2.button("+", key=f"a_{aid}", on_click=modifier, args=(aid, 1), type="primary")

st.markdown('<div class="espace-bas"></div>', unsafe_allow_html=True)
if peut_commander and nb:
    with st.container(key="barre"):
        b1, b2 = st.columns([1, 4], vertical_alignment="center")
        with b1:
            bouton_appel("cloche")
        b2.button(f"\u2066{nb}\u2069  ·  {L['panier']}  ·  \u2066{prix(total)}\u2069", type="primary", on_click=aller, args=("panier",), width="stretch")
elif peut_commander:  # panier vide : la barre n'apporte rien, seule la cloche reste
    with st.container(key="cloche_flottante"):
        bouton_appel("cloche")


# ---------- Fiche article (lot 3) ----------
def fiche(a):
    @st.dialog(a["nom_article"], on_dismiss=fermer_fiche)
    def contenu():
        aid = a["article_id"]
        st.markdown(f"""<div style="display:flex;gap:14px;align-items:center">{icone_article(a['nom_article'], a['nom_categorie'], rangs.get(a['nom_categorie'], 0))}
          <div><div style="color:#475569;font-size:13px">{e(categorie(a['nom_categorie']))}</div>
          <div class="titre" style="font-size:24px;color:{MARINE}">{prix(a['prix_ttc'])}</div></div></div>
          <div style="font-size:15px;color:#334155;margin:10px 0 4px">{e(a['description'] or '')}</div>""", unsafe_allow_html=True)
        # Allergènes (nouvelles fonctions, PO-10 : 14 allergènes de l'UE). NULL = non renseigné, jamais présenté comme « aucun ».
        lang = etat.get("langue", "fr")
        if a["allergenes"] is None:
            texte_all = f'<span style="color:#92400E">{L["allerg_inconnu"]}</span>'
        elif not a["allergenes"]:
            texte_all = L["allerg_aucun"]
        else:
            texte_all = " · ".join(f"<b>{e(db.ALLERGENES[x][1 if lang == 'ar' else 0])}</b>" for x in a["allergenes"])
        st.markdown(f'<div style="background:#F8FAFC;border-radius:12px;padding:8px 12px;font-size:14px;margin:6px 0">'
                    f'<div style="font-weight:700">{L["allergenes"]}</div>{texte_all}'
                    f'<div style="font-size:12px;color:#475569">'
                    f'{L["allerg_demo"] if db.demo_en_ligne() and a["allergenes"] is not None else L["allerg_note"]}</div></div>',
                    unsafe_allow_html=True)
        # Test A/B (nouvelles fonctions, B5) : seules les tables du groupe B voient « Souvent pris avec » (plats recommandés de
        # la phase 7, formule Pro). Le groupe est tiré une fois pour toutes par table (db.groupe_ab) ; la mesure est dans Pilotage ML.
        if db.groupe_ab(table_id) == "B":
            par_nom = {x["nom_article"]: x for x in noms.values()}
            suggeres = [par_nom[r["plat_recommande"]] for r in recos if r["plat"] == a["nom_article"] and r["plat_recommande"] in par_nom]
            if suggeres:
                st.markdown(f'<div style="font-weight:700;font-size:14px;margin:6px 0 2px">{L["souvent_avec"]}</div>', unsafe_allow_html=True)
                cols_s = st.columns(len(suggeres))
                for col, x in zip(cols_s, suggeres):
                    col.button(x["nom_article"], key=f"sugg_{aid}_{x['article_id']}", on_click=ouvrir_fiche, args=(x["article_id"],),
                               width="stretch")
        if not ouvert:
            st.caption(L["essentiel"] if not peut_commander else L["ferme"])
            return
        choix = OPTIONS.get(a["nom_categorie"], [])
        opts = []
        if choix:
            opts = st.pills(L["options"], choix, selection_mode="multi", default=etat.options.get(aid, []),
                            format_func=lambda o: OPTIONS_AR.get(o, o) if etat.get("langue", "fr") == "ar" else o, key=f"opt_{aid}")
        deja = etat.panier.get(aid, 0)
        # V7 (nouvelles fonctions) : compteur − 1 + de 44 px au lieu d'un champ numérique
        cle = f"qf_{aid}"
        if cle not in etat:
            etat[cle] = deja or 1
        with st.container(key=f"compteur_{aid}"):
            k1, k2, k3 = st.columns([1, 1.2, 1], vertical_alignment="center")
            k1.button("−", key=f"moins_{aid}", width="stretch", disabled=etat[cle] <= 1,
                      on_click=lambda: etat.__setitem__(cle, max(1, etat[cle] - 1)))
            k2.markdown(f"<div style='text-align:center;font-weight:800;font-size:22px'>{etat[cle]}</div>", unsafe_allow_html=True)
            k3.button("+", key=f"plus_{aid}", width="stretch", type="primary", disabled=etat[cle] >= 20,
                      on_click=lambda: etat.__setitem__(cle, min(20, etat[cle] + 1)))
        q = etat[cle]
        if st.button(f"{L['maj'] if deja else L['ajouter']} · \u2066{prix(q * a['prix_ttc'])}\u2069", type="primary", width="stretch",
                     icon=":material/add_shopping_cart:"):
            if q != deja:
                db.journaliser(etat.session_id, etab, "ajout_panier" if q > deja else "retrait_panier", aid, abs(q - deja))
            etat.panier[aid] = q
            etat.options[aid] = list(opts)
            fermer_fiche()
            sauver()
            st.rerun()
        if deja and st.button(L["retirer_panier"], type="tertiary", width="stretch"):
            db.journaliser(etat.session_id, etab, "retrait_panier", aid, deja)
            etat.panier.pop(aid, None)
            etat.options.pop(aid, None)
            fermer_fiche()
            sauver()
            st.rerun()
    contenu()


if etat.get("fiche") in noms and etat.vue == "menu":
    fiche(noms[etat.fiche])
