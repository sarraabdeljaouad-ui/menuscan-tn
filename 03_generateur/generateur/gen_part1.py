# -*- coding: utf-8 -*-
"""MenuScan TN - générateur de données synthétiques (partie 1 : paramètres, référentiels, marketing, établissements, menus)."""
import os, math
import numpy as np, pandas as pd

SEED = 2027
rng = np.random.default_rng(SEED)
START = pd.Timestamp("2024-01-01")
END = pd.Timestamp("2026-12-31")
CUTOFF = pd.Timestamp("2026-12-31 23:59:59")
DAYS = pd.date_range(START, END, freq="D")
MONTHS = pd.period_range(START, END, freq="M")

# Volume d'activité : 1.0 = volumes cibles du dossier projet (~3,5 M sessions) ; 0.15 = jeu livré.
ECHELLE_ACTIVITE = float(os.environ.get("MENUSCAN_ECHELLE", "0.15"))
N_ETAB = 413                     # établissements signés sur la période
FRAIS_MISE_EN_PLACE_HT = 150.0   # vidéo Ebtikarat : 150 DT par établissement
TVA_SERVICES = 19                # TVA sur les prestations de la startup (%)
HERE = os.path.dirname(os.path.abspath(__file__))


def r3(x):
    return np.round(np.asarray(x, dtype=float), 3)


def prix_menu(x):
    """Prix de carte tunisien : pas de 0,100 DT sous 10 DT, de 0,500 DT au-dessus."""
    x = float(x)
    return round(round(x * 10) / 10, 3) if x < 10 else round(round(x * 2) / 2, 3)


# ---------------------------------------------------------------- Calendrier (repris du référentiel TuniShop validé)
cal = pd.read_csv(os.path.join(HERE, "dim_calendrier_source.csv"))
cal["date"] = pd.to_datetime(cal["date"])
cal = cal[(cal["date"] >= START) & (cal["date"] <= END)].drop_duplicates("date").sort_values("date").reset_index(drop=True)
assert len(cal) == len(DAYS), "calendrier incomplet"
for c in ["est_weekend", "est_jour_ferie", "est_ramadan"]:
    cal[c] = cal[c].astype(str).str.lower().eq("true")
# Périodes propres à la restauration (remplace les périodes e-commerce de TuniShop)
cal["periode_activite"] = "normale"
cal.loc[cal["date"].dt.month.isin([7, 8]), "periode_activite"] = "ete"
cal.loc[cal["est_ramadan"], "periode_activite"] = "ramadan"
_aid = cal.loc[cal["nom_jour_ferie"].fillna("").str.contains("Fitr"), "date"]
cal.loc[cal["date"].isin(_aid), "periode_activite"] = "aid_el_fitr"
cal = cal.drop(columns=["periode_commerciale"])
dim_calendrier = cal.copy()
dim_calendrier["date"] = dim_calendrier["date"].dt.strftime("%Y-%m-%d")

# ---------------------------------------------------------------- Villes couvertes (ouverture progressive)
VILLES = [  # id, ville, gouvernorat, région, côtière, poids, ouverture commerciale
    ("V01", "Tunis Centre", "Tunis", "Grand Tunis", False, 0.20, "2024-01-01"),
    ("V02", "La Marsa", "Tunis", "Grand Tunis", True, 0.12, "2024-01-01"),
    ("V03", "Ariana", "Ariana", "Grand Tunis", False, 0.13, "2024-01-01"),
    ("V04", "Ben Arous", "Ben Arous", "Grand Tunis", False, 0.08, "2024-03-01"),
    ("V05", "Sousse", "Sousse", "Centre-Est", True, 0.15, "2024-06-01"),
    ("V06", "Sfax", "Sfax", "Centre-Est", False, 0.13, "2025-01-01"),
    ("V07", "Monastir", "Monastir", "Centre-Est", True, 0.08, "2025-04-01"),
    ("V08", "Hammamet", "Nabeul", "Nord-Est", True, 0.11, "2025-04-01"),
]
ref_villes = pd.DataFrame(VILLES, columns=["ville_id", "ville", "gouvernorat", "region", "est_cotiere",
                                           "poids_marche", "date_ouverture_commerciale"])
VILLE_OPEN = dict(zip(ref_villes.ville_id, pd.to_datetime(ref_villes.date_ouverture_commerciale)))
VILLE_COAST = dict(zip(ref_villes.ville_id, ref_villes.est_cotiere))
VILLE_PRIX = {"V01": 1.0, "V02": 1.25, "V03": 1.05, "V04": 0.92, "V05": 1.05, "V06": 0.95, "V07": 1.05, "V08": 1.2}

# ---------------------------------------------------------------- Formules et canaux
formules = pd.DataFrame([
    ("FRM01", "Essentiel", 15.0, False, False, "Menu consultable par QR code, mises à jour illimitées des prix et des plats"),
    ("FRM02", "Commande", 35.0, True, False, "Essentiel + commande depuis la table, suivi des commandes, appel du serveur"),
    ("FRM03", "Pro", 60.0, True, True, "Commande + statistiques, plats recommandés, menu en 3 langues"),
], columns=["formule_id", "nom_formule", "prix_mensuel_ht", "inclut_commande", "inclut_statistiques", "description"])
formules["prix_annuel_ht"] = formules["prix_mensuel_ht"] * 10  # 2 mois offerts
formules["frais_mise_en_place_ht"] = FRAIS_MISE_EN_PLACE_HT
FRM_PRIX = dict(zip(formules.formule_id, formules.prix_mensuel_ht))
FRM_RANK = {"FRM01": 0, "FRM02": 1, "FRM03": 2}

canaux = pd.DataFrame([
    ("CAN01", "Publicité Facebook / Instagram", "en_ligne", 0.14),
    ("CAN02", "Publicité TikTok", "en_ligne", 0.07),
    ("CAN03", "Prospection terrain", "terrain", 0.36),
    ("CAN04", "Parrainage", "recommandation", 0.55),
    ("CAN05", "Salons professionnels", "evenement", 0.22),
], columns=["canal_id", "nom_canal", "type_canal", "taux_conversion_cible"])
CAN_CONV = dict(zip(canaux.canal_id, canaux.taux_conversion_cible))
CAN_SHARE = {"CAN01": 0.30, "CAN02": 0.14, "CAN03": 0.31, "CAN04": 0.15, "CAN05": 0.10}
CAN_START = {"CAN01": "2024-01-01", "CAN02": "2024-09-01", "CAN03": "2024-01-01", "CAN04": "2024-04-01", "CAN05": "2024-05-01"}

# ---------------------------------------------------------------- Types d'établissement
TYPES = {  # part, visiteurs/jour, tables (min,max), mix formule E/C/P
    "cafe": (0.45, 120, (10, 30), (0.60, 0.30, 0.10)),
    "salon_de_the": (0.15, 80, (8, 20), (0.50, 0.35, 0.15)),
    "restaurant": (0.22, 70, (10, 35), (0.35, 0.45, 0.20)),
    "fast_food": (0.18, 100, (5, 15), (0.40, 0.45, 0.15)),
}
TYPE_LABEL = {"cafe": "Café", "salon_de_the": "Salon de thé", "restaurant": "Restaurant", "fast_food": "Snack"}
NOMS_ENSEIGNE = ["Le Jasmin", "El Wafa", "Ennour", "Dar Zitoun", "La Médina", "Le Palmier", "Yasmine", "El Bey", "Zitouna",
                 "El Kasbah", "Le Phare", "La Corniche", "Tanit", "Didon", "Le Patio", "Les Arcades", "El Fell", "Bab Bhar",
                 "Le Port", "Le Golfe", "Sidi Mehrez", "El Boustène", "La Rotonde", "Le Kiosque", "El Manar", "Les Oliviers",
                 "Dar El Jeld", "Le Belvédère", "El Hana", "Le Cèdre", "La Terrasse", "El Mida", "Le Bastion", "Nakhla",
                 "El Morjane", "Le Minaret", "Les Dunes", "El Marsa", "La Kantara", "Le Sahel", "El Wahat", "Bab Jdid",
                 "La Falaise", "Le Riad", "El Khadra", "La Fontaine", "Le Quai", "El Andalous", "Les Remparts", "Ech-Chams"]
FN_F = ["Amira", "Yasmine", "Salma", "Ines", "Mariem", "Rania", "Sarra", "Nour", "Emna", "Fatma", "Asma", "Khadija", "Hiba", "Mouna",
        "Olfa", "Rim", "Siwar", "Wafa", "Leila", "Sonia", "Imen", "Nesrine", "Chaima", "Eya", "Houda", "Samia", "Dorra", "Lamia"]
FN_M = ["Mohamed", "Ahmed", "Ali", "Youssef", "Amine", "Hamza", "Karim", "Mehdi", "Omar", "Walid", "Sami", "Anis", "Bilel", "Firas",
        "Hichem", "Nizar", "Riadh", "Skander", "Slim", "Tarek", "Wassim", "Zied", "Aymen", "Fares", "Habib", "Moez", "Nabil", "Rami"]
LN = ["Ben Ali", "Trabelsi", "Jebali", "Gharbi", "Mejri", "Ayari", "Hammami", "Bouazizi", "Dridi", "Chaabane", "Ben Salah",
      "Ben Ammar", "Khelifi", "Mansouri", "Sassi", "Jlassi", "Saidi", "Hamdi", "Tlili", "Zouari", "Ferchichi", "Baccouche",
      "Masmoudi", "Karoui", "Kammoun", "Ellouze", "Chebbi", "Bouslama", "Mabrouk", "Riahi", "Abidi", "Belhadj", "Brahmi",
      "Fourati", "Haddad", "Jaziri", "Lahmar", "Marzouki", "Nasri", "Ouali", "Rekik", "Sfar", "Turki", "Zaouali", "Arfaoui"]

# ---------------------------------------------------------------- Catalogue type des articles
# catégorie -> liste (article, prix min, prix max) ; propriétés de catégorie : élasticité, affinité horaire
CATALOGUE = {
    "Boissons chaudes": [("Express", 1.4, 2.5), ("Café crème", 2.0, 3.5), ("Capucin", 1.6, 2.8), ("Cappuccino", 3.0, 6.0),
                         ("Café turc", 2.0, 3.5), ("Thé à la menthe", 1.5, 3.0), ("Thé aux pignons", 4.0, 8.0),
                         ("Chocolat chaud", 3.5, 6.5), ("Latte macchiato", 4.0, 7.0)],
    "Boissons fraîches": [("Eau minérale 0,5 L", 0.9, 1.5), ("Eau minérale 1 L", 1.4, 2.2), ("Soda canette", 2.0, 3.5),
                          ("Citronnade", 3.0, 6.0), ("Café glacé", 4.0, 7.5), ("Thé glacé", 3.5, 6.0), ("Mojito sans alcool", 6.0, 10.0)],
    "Jus frais": [("Jus d'orange", 3.5, 7.0), ("Jus de fraise", 4.0, 7.5), ("Jus de citron", 3.0, 5.5), ("Smoothie", 6.0, 11.0),
                  ("Milk-shake", 6.0, 10.0)],
    "Viennoiseries": [("Croissant", 1.2, 2.8), ("Pain au chocolat", 1.5, 3.0), ("Croissant aux amandes", 2.5, 4.5),
                      ("Cake maison", 2.0, 4.0), ("Bambalouni", 1.0, 2.0)],
    "Petit-déjeuner": [("Petit-déjeuner tunisien", 8.0, 16.0), ("Petit-déjeuner continental", 9.0, 18.0), ("Omelette", 5.0, 9.0),
                       ("Ojja merguez", 9.0, 15.0)],
    "Crêpes et gaufres": [("Crêpe Nutella", 6.0, 11.0), ("Crêpe fromage", 6.0, 10.0), ("Gaufre chocolat", 6.0, 10.0),
                          ("Pancakes", 7.0, 12.0)],
    "Chicha": [("Chicha pomme", 8.0, 15.0), ("Chicha raisin", 8.0, 15.0), ("Chicha menthe", 8.0, 15.0)],
    "Thés et infusions": [("Thé vert", 2.0, 4.0), ("Infusion verveine", 2.5, 4.5), ("Thé rouge", 2.0, 3.5)],
    "Pâtisseries": [("Baklawa", 2.0, 4.0), ("Makroudh", 1.0, 2.0), ("Kaak warka", 1.5, 3.0), ("Mille-feuille", 3.0, 5.5),
                    ("Tarte au citron", 4.0, 7.0), ("Cheesecake", 6.0, 10.0)],
    "Glaces": [("Coupe glacée", 6.0, 12.0), ("Bouza", 4.0, 7.0), ("Sorbet citron", 4.0, 7.0)],
    "Entrées": [("Brik à l'oeuf", 2.5, 5.0), ("Salade méchouia", 5.0, 9.0), ("Salade tunisienne", 5.0, 9.0), ("Chorba", 5.0, 8.0),
                ("Lablabi", 4.0, 7.0)],
    "Plats": [("Couscous poisson", 22.0, 38.0), ("Couscous agneau", 20.0, 35.0), ("Kafteji", 8.0, 13.0), ("Ojja fruits de mer", 18.0, 30.0),
              ("Mloukhia", 14.0, 22.0), ("Poisson du jour", 25.0, 45.0)],
    "Grillades": [("Escalope grillée", 16.0, 26.0), ("Côtelettes d'agneau", 24.0, 38.0), ("Brochettes de poulet", 14.0, 22.0),
                  ("Merguez grillées", 12.0, 20.0)],
    "Pâtes": [("Spaghetti fruits de mer", 20.0, 34.0), ("Spaghetti bolognaise", 13.0, 20.0), ("Penne au poulet", 13.0, 20.0)],
    "Desserts": [("Fruits de saison", 4.0, 8.0), ("Assida zgougou", 5.0, 9.0), ("Tiramisu", 6.0, 10.0), ("Crème caramel", 3.5, 6.0)],
    "Sandwichs": [("Mlawi thon", 3.5, 6.0), ("Chapati", 3.5, 6.0), ("Baguette farcie", 4.0, 7.0), ("Libanais", 5.0, 9.0),
                  ("Fricassé", 1.0, 2.0)],
    "Burgers": [("Burger classique", 9.0, 15.0), ("Cheeseburger", 10.0, 16.0), ("Burger poulet", 9.0, 15.0)],
    "Pizzas": [("Pizza margherita", 9.0, 16.0), ("Pizza thon", 11.0, 18.0), ("Pizza 4 fromages", 13.0, 22.0)],
    "Tacos": [("Tacos poulet", 9.0, 15.0), ("Tacos viande hachée", 10.0, 16.0)],
    "Accompagnements": [("Frites", 3.0, 5.0), ("Frites fromage", 4.5, 7.0), ("Salade verte", 3.5, 6.0)],
}
# élasticité-prix simulée (moyenne par catégorie, voir solutions/verite_terrain_elasticites.csv)
ELASTICITE_CAT = {"Boissons chaudes": -0.3, "Thés et infusions": -0.35, "Boissons fraîches": -0.7, "Jus frais": -1.0,
                  "Viennoiseries": -0.6, "Petit-déjeuner": -0.8, "Crêpes et gaufres": -1.1, "Chicha": -0.5, "Pâtisseries": -1.0,
                  "Glaces": -1.2, "Entrées": -0.7, "Plats": -0.8, "Grillades": -0.9, "Pâtes": -0.9, "Desserts": -1.2,
                  "Sandwichs": -0.6, "Burgers": -0.9, "Pizzas": -0.9, "Tacos": -0.9, "Accompagnements": -0.7}
# affinité horaire (0-23) : matin, midi, après-midi, soir, nuit
def _profil(m, mi, am, s, n):
    h = np.ones(24) * 0.02
    h[6:11] = m; h[11:15] = mi; h[15:19] = am; h[19:23] = s; h[23] = n; h[0:2] = n
    return h
HEURE_CAT = {
    "Boissons chaudes": _profil(1.6, 0.8, 1.2, 0.9, 0.6), "Thés et infusions": _profil(0.8, 0.7, 1.2, 1.3, 0.8),
    "Boissons fraîches": _profil(0.6, 1.2, 1.2, 1.1, 0.8), "Jus frais": _profil(1.2, 1.0, 1.3, 0.9, 0.5),
    "Viennoiseries": _profil(2.5, 0.4, 0.8, 0.2, 0.1), "Petit-déjeuner": _profil(3.0, 0.5, 0.2, 0.05, 0.02),
    "Crêpes et gaufres": _profil(0.3, 0.6, 1.6, 1.3, 0.6), "Chicha": _profil(0.1, 0.4, 1.0, 1.8, 1.6),
    "Pâtisseries": _profil(0.8, 0.7, 1.5, 1.2, 0.6), "Glaces": _profil(0.1, 0.9, 1.7, 1.3, 0.5),
    "Entrées": _profil(0.05, 1.5, 0.3, 1.4, 0.3), "Plats": _profil(0.05, 1.8, 0.3, 1.6, 0.3),
    "Grillades": _profil(0.02, 1.5, 0.2, 1.8, 0.4), "Pâtes": _profil(0.02, 1.6, 0.4, 1.5, 0.3),
    "Desserts": _profil(0.05, 1.3, 0.8, 1.4, 0.4), "Sandwichs": _profil(0.8, 1.8, 0.9, 1.2, 0.8),
    "Burgers": _profil(0.1, 1.6, 0.7, 1.6, 1.0), "Pizzas": _profil(0.05, 1.5, 0.6, 1.7, 0.9),
    "Tacos": _profil(0.05, 1.6, 0.7, 1.6, 1.0), "Accompagnements": _profil(0.05, 1.6, 0.6, 1.6, 0.9),
}
CATS_PAR_TYPE = {
    "cafe": ["Boissons chaudes", "Boissons fraîches", "Jus frais", "Viennoiseries", "Petit-déjeuner", "Crêpes et gaufres", "Chicha"],
    "salon_de_the": ["Boissons chaudes", "Thés et infusions", "Jus frais", "Pâtisseries", "Glaces", "Crêpes et gaufres", "Boissons fraîches"],
    "restaurant": ["Entrées", "Plats", "Grillades", "Pâtes", "Desserts", "Boissons fraîches", "Boissons chaudes"],
    "fast_food": ["Sandwichs", "Burgers", "Pizzas", "Tacos", "Accompagnements", "Boissons fraîches", "Desserts"],
}
# associations simulées (antécédent -> conséquent, multiplicateur de probabilité)
ASSOCIATIONS = [("Viennoiseries", "Boissons chaudes", 3.0), ("Petit-déjeuner", "Jus frais", 2.5), ("Chicha", "Boissons chaudes", 2.2),
                ("Chicha", "Boissons fraîches", 1.8), ("Crêpes et gaufres", "Boissons chaudes", 2.0), ("Pâtisseries", "Thés et infusions", 2.8),
                ("Plats", "Boissons fraîches", 2.5), ("Grillades", "Entrées", 2.2), ("Plats", "Entrées", 1.8), ("Pâtes", "Desserts", 1.6),
                ("Burgers", "Accompagnements", 3.5), ("Tacos", "Boissons fraîches", 2.5), ("Pizzas", "Boissons fraîches", 2.2),
                ("Sandwichs", "Boissons fraîches", 2.4)]
# profil horaire de fréquentation par type (hors Ramadan) et pendant le Ramadan
FREQ_HEURE = {
    "cafe": _profil(1.6, 0.9, 1.4, 1.2, 0.4), "salon_de_the": _profil(0.6, 0.8, 1.7, 1.4, 0.3),
    "restaurant": _profil(0.05, 2.0, 0.4, 1.9, 0.2), "fast_food": _profil(0.3, 2.0, 0.9, 1.6, 0.6),
}
FREQ_HEURE_RAMADAN = {}
for _t in TYPES:
    h = np.ones(24) * 0.03
    h[19:24] = [1.4, 2.2, 2.4, 2.2, 1.8]; h[0:2] = [1.4, 0.8]  # après la rupture du jeûne
    if _t in ("restaurant", "fast_food"):
        h[18] = 1.0; h[19] = 2.6  # repas de rupture
    h[10:17] = 0.05
    FREQ_HEURE_RAMADAN[_t] = h

# ---------------------------------------------------------------- Calendrier des signatures (croissance)
def _signatures_par_mois():
    w = []
    for p in MONTHS:
        i = (p.year - 2024) * 12 + p.month - 1
        base = 6 + 0.42 * i
        d = pd.Timestamp(p.start_time)
        r = cal[(cal.date.dt.to_period("M") == p)]
        if r.est_ramadan.mean() > 0.5:
            base *= 0.55          # peu de signatures pendant le Ramadan
        if p.month in (5, 6):
            base *= 1.25          # préparation de la saison d'été
        if p.month == 8:
            base *= 0.7
        w.append(base)
    w = np.array(w)
    n = np.floor(w / w.sum() * N_ETAB).astype(int)
    n[np.argsort(-(w / w.sum() * N_ETAB - n))[: N_ETAB - n.sum()]] += 1
    return n

SIG_MOIS = _signatures_par_mois()

# ---------------------------------------------------------------- Campagnes marketing
camp_rows = []
def _add_camp(canal, nom, d0, d1, budget, ville=None):
    camp_rows.append(dict(campagne_id=f"CMP{len(camp_rows)+1:03d}", canal_id=canal, nom_campagne=nom,
                          date_debut=pd.Timestamp(d0), date_fin=pd.Timestamp(d1), budget_prevu=float(budget), ville_id_cible=ville))

for p in MONTHS:  # Facebook / Instagram : une campagne par mois, budget croissant
    i = (p.year - 2024) * 12 + p.month - 1
    _add_camp("CAN01", f"Meta - Menu QR {p.strftime('%m/%Y')}", p.start_time, p.end_time.normalize(), 110 + 7 * i)
for p in MONTHS[MONTHS >= pd.Period("2024-09")]:
    if p.month % 3 == 0 or p == pd.Period("2024-09"):
        d1 = (p + 2).end_time.normalize() if (p + 2) <= MONTHS[-1] else MONTHS[-1].end_time.normalize()
        _add_camp("CAN02", f"TikTok - Commande à table {p.strftime('%m/%Y')}", p.start_time, d1, 240)
for vid, vo in VILLE_OPEN.items():  # tournées terrain par ville, chaque trimestre après ouverture
    q = pd.Period(vo, freq="Q")
    while q <= pd.Period(END, freq="Q"):
        d0 = max(q.start_time, vo)
        _add_camp("CAN03", f"Tournée terrain {ref_villes.set_index('ville_id').ville[vid]} T{q.quarter}-{q.year}", d0,
                  q.end_time.normalize(), 150, vid)
        q += 1
_add_camp("CAN04", "Programme de parrainage", "2024-04-01", END, 0)
for d0, nom in [("2024-05-14", "Salon de la restauration et du café - Tunis 2024"), ("2024-11-19", "Rencontres CHR Sahel - Sousse 2024"),
                ("2025-05-13", "Salon de la restauration et du café - Tunis 2025"), ("2025-11-18", "Rencontres CHR Sahel - Sousse 2025"),
                ("2026-05-12", "Salon de la restauration et du café - Tunis 2026"), ("2026-11-17", "Rencontres CHR Sahel - Sousse 2026")]:
    _add_camp("CAN05", nom, d0, pd.Timestamp(d0) + pd.Timedelta(days=3), 700)
campagnes = pd.DataFrame(camp_rows)

# ---------------------------------------------------------------- Établissements et prospects
etab_rows, pros_rows = [], []
month_starts = [p.start_time for p in MONTHS]
eid = 0
used_names = set()
for mi, p in enumerate(MONTHS):
    for _ in range(SIG_MOIS[mi]):
        eid += 1
        # canal disponible à cette date
        cans = [c for c in CAN_SHARE if pd.Timestamp(CAN_START[c]) <= p.end_time]
        w = np.array([CAN_SHARE[c] for c in cans]); w /= w.sum()
        canal = rng.choice(cans, p=w)
        # date de signature dans le mois (pour les salons : pendant ou juste après le salon)
        if canal == "CAN05":
            s = campagnes[(campagnes.canal_id == "CAN05") & (campagnes.date_debut <= p.end_time)]
            if len(s) == 0:
                canal = "CAN03"
        villes_ok = ref_villes[pd.to_datetime(ref_villes.date_ouverture_commerciale) <= p.end_time]
        vw = villes_ok.poids_marche.values / villes_ok.poids_marche.sum()
        ville = rng.choice(villes_ok.ville_id.values, p=vw)
        lo = max(p.start_time, VILLE_OPEN[ville])
        dsig = lo + pd.Timedelta(days=int(rng.integers(0, (p.end_time.normalize() - lo).days + 1)))
        typ = rng.choice(list(TYPES), p=[v[0] for v in TYPES.values()])
        mix = TYPES[typ][3]
        formule = rng.choice(["FRM01", "FRM02", "FRM03"], p=mix)
        nom = f"{TYPE_LABEL[typ]} {rng.choice(NOMS_ENSEIGNE)}"
        k = 2
        base_nom = nom
        while (nom, ville) in used_names:
            nom = f"{base_nom} {k}"; k += 1
        used_names.add((nom, ville))
        sexe = rng.choice(["F", "M"], p=[0.3, 0.7])
        prenom = rng.choice(FN_F if sexe == "F" else FN_M)
        nomf = rng.choice(LN)
        tel = f"+216{rng.choice([2, 5, 9])}{rng.integers(0, 10_000_000):07d}"
        email = f"{prenom.lower()}.{nomf.lower().replace(' ', '')}{rng.integers(1, 99)}@exemple.tn" if rng.random() < 0.8 else None
        email = email.translate(str.maketrans("éèêëàâîïôöûüç", "eeeeaaiioouuc")) if email else None
        etab_rows.append(dict(etablissement_id=f"ETB{eid:04d}", nom_etablissement=nom, type_etablissement=typ, ville_id=ville,
                              gerant_prenom=prenom, gerant_nom=nomf, telephone=tel, email=email, canal_id=canal,
                              date_signature=dsig, formule_initiale_id=formule))
etab = pd.DataFrame(etab_rows).sort_values("date_signature").reset_index(drop=True)
etab["etablissement_id"] = [f"ETB{i+1:04d}" for i in range(len(etab))]
etab["date_mise_en_service"] = etab["date_signature"] + pd.to_timedelta(rng.integers(3, 15, len(etab)), unit="D")
lo_t = etab.type_etablissement.map(lambda t: TYPES[t][2][0]); hi_t = etab.type_etablissement.map(lambda t: TYPES[t][2][1])
etab["nb_tables"] = [int(rng.integers(a, b + 1)) for a, b in zip(lo_t, hi_t)]
etab["niveau_prix"] = np.round([VILLE_PRIX[v] * rng.uniform(0.85, 1.2) for v in etab.ville_id], 3)
etab["periodicite_facturation"] = rng.choice(["mensuelle", "annuelle"], len(etab), p=[0.76, 0.24])
# Persona d'usage (vérité terrain, non visible dans les données)
etab["persona"] = rng.choice(["engage", "tiede", "decrocheur"], len(etab), p=[0.51, 0.26, 0.23])
etab["adoption_plateau"] = np.where(etab.persona == "tiede", rng.uniform(0.06, 0.16, len(etab)), rng.uniform(0.22, 0.55, len(etab)))
etab.loc[etab.canal_id == "CAN04", "adoption_plateau"] *= 1.15
etab["visiteurs_jour"] = [TYPES[t][1] * rng.lognormal(0, 0.3) for t in etab.type_etablissement]

# Campagne d'attribution et prospects convertis
def _campagne_pour(canal, d, ville):
    c = campagnes[(campagnes.canal_id == canal) & (campagnes.date_debut <= d) & (campagnes.date_fin >= d)]
    if canal == "CAN03":
        c2 = c[c.ville_id_cible == ville]
        c = c2 if len(c2) else c
    if canal == "CAN05":
        c = campagnes[(campagnes.canal_id == canal) & (campagnes.date_debut <= d)].tail(1)
    return c.campagne_id.iloc[0] if len(c) else None

pid = 0
etab["prospect_id"] = None
etab["campagne_id"] = None
parrains = []
for i, r in etab.iterrows():
    canal = r.canal_id
    d_contact = r.date_signature - pd.Timedelta(days=int(rng.integers(2, 35)))
    d_contact = max(d_contact, pd.Timestamp(CAN_START[canal]), VILLE_OPEN[r.ville_id])
    cmp = _campagne_pour(canal, d_contact, r.ville_id)
    if canal == "CAN05" and cmp is not None:
        d_contact = campagnes.set_index("campagne_id").date_debut[cmp] + pd.Timedelta(days=int(rng.integers(0, 4)))
        if d_contact > r.date_signature:
            etab.at[i, "date_signature"] = d_contact + pd.Timedelta(days=int(rng.integers(5, 30)))
    parrain = None
    if canal == "CAN04":
        anciens = etab[(etab.date_mise_en_service < d_contact - pd.Timedelta(days=30)) & (etab.ville_id == r.ville_id)]
        if len(anciens) == 0:
            anciens = etab[etab.date_mise_en_service < d_contact - pd.Timedelta(days=30)]
        parrain = anciens.etablissement_id.sample(1, random_state=int(rng.integers(1e9))).iloc[0] if len(anciens) else None
    pid += 1
    pros_rows.append(dict(prospect_id=f"PRS{pid:05d}", date_contact=d_contact, canal_id=canal, campagne_id=cmp,
                          ville_id=r.ville_id, type_etablissement=r.type_etablissement, nom_etablissement=r.nom_etablissement,
                          telephone=r.telephone, statut_prospect="converti", date_conversion=r.date_signature,
                          etablissement_id=r.etablissement_id, parrain_etablissement_id=parrain, motif_perte=None))
    etab.at[i, "prospect_id"] = f"PRS{pid:05d}"
    etab.at[i, "campagne_id"] = cmp
# recalage après déplacement des signatures « salon »
etab["date_mise_en_service"] = np.maximum(etab["date_mise_en_service"], etab["date_signature"] + pd.Timedelta(days=3))
etab = etab[etab.date_signature <= END - pd.Timedelta(days=20)].sort_values("date_signature").reset_index(drop=True)
_old = etab.etablissement_id.tolist()
etab["etablissement_id"] = [f"ETB{i+1:04d}" for i in range(len(etab))]
_map = dict(zip(_old, etab.etablissement_id))
for pr in pros_rows:
    pr["etablissement_id"] = _map.get(pr["etablissement_id"]) if pr["etablissement_id"] in _map else None
    if pr["parrain_etablissement_id"]:
        pr["parrain_etablissement_id"] = _map.get(pr["parrain_etablissement_id"])
    if pr["etablissement_id"] is None:
        pr["statut_prospect"] = "en_cours"; pr["date_conversion"] = None
for pr in pros_rows:
    if pr["etablissement_id"]:
        pr["date_conversion"] = etab.set_index("etablissement_id").date_signature[pr["etablissement_id"]]

# Prospects non convertis
MOTIFS = ["prix_trop_eleve", "pas_interesse", "clientele_agee", "deja_equipe", "sans_suite", "fermeture_saisonniere"]
for canal, conv in CAN_CONV.items():
    n_conv = int((etab.canal_id == canal).sum())
    n_perdus = int(round(n_conv / conv - n_conv))
    cs = campagnes[campagnes.canal_id == canal]
    for _ in range(n_perdus):
        c = cs.sample(1, random_state=int(rng.integers(1e9))).iloc[0]
        span = max((min(c.date_fin, END) - c.date_debut).days, 0)
        d = c.date_debut + pd.Timedelta(days=int(rng.integers(0, span + 1)))
        villes_ok = ref_villes[pd.to_datetime(ref_villes.date_ouverture_commerciale) <= d]
        v = c.ville_id_cible if isinstance(c.ville_id_cible, str) else rng.choice(villes_ok.ville_id.values)
        typ = rng.choice(list(TYPES), p=[x[0] for x in TYPES.values()])
        statut = "en_cours" if d > END - pd.Timedelta(days=30) and rng.random() < 0.6 else "perdu"
        pid += 1
        pros_rows.append(dict(prospect_id=f"PRS{pid:05d}", date_contact=d, canal_id=canal, campagne_id=c.campagne_id,
                              ville_id=v, type_etablissement=typ, nom_etablissement=f"{TYPE_LABEL[typ]} {rng.choice(NOMS_ENSEIGNE)}",
                              telephone=f"+216{rng.choice([2, 5, 9])}{rng.integers(0, 10_000_000):07d}",
                              statut_prospect=statut, date_conversion=None, etablissement_id=None, parrain_etablissement_id=None,
                              motif_perte=rng.choice(MOTIFS) if statut == "perdu" else None))
prospects = pd.DataFrame(pros_rows).sort_values(["date_contact", "prospect_id"]).reset_index(drop=True)
_pmap = dict(zip(prospects.prospect_id, [f"PRS{i+1:05d}" for i in range(len(prospects))]))
prospects["prospect_id"] = prospects.prospect_id.map(_pmap)
etab["prospect_id"] = etab.prospect_id.map(_pmap)

# ---------------------------------------------------------------- Menus : catégories, articles, tables
cat_rows, art_rows, tab_rows = [], [], []
nc = na = nt = 0
for r in etab.itertuples():
    cats = CATS_PAR_TYPE[r.type_etablissement]
    for ordre, cname in enumerate(cats, 1):
        if cname == "Chicha" and rng.random() < 0.45:
            continue
        nc += 1
        cid = f"CAT{nc:05d}"
        cat_rows.append(dict(categorie_id=cid, etablissement_id=r.etablissement_id, nom_categorie=cname, ordre_affichage=ordre))
        items = CATALOGUE[cname]
        k = int(rng.integers(min(3, len(items)), len(items) + 1))
        pick = rng.choice(len(items), k, replace=False)
        for j in pick:
            nom, pmin, pmax = items[j]
            na += 1
            base = prix_menu(rng.uniform(pmin, pmax) * r.niveau_prix)
            ajout_tardif = rng.random() < 0.10
            d0 = r.date_mise_en_service
            if ajout_tardif:
                d0 = d0 + pd.Timedelta(days=int(rng.integers(60, 500)))
            art_rows.append(dict(article_id=f"ART{na:06d}", etablissement_id=r.etablissement_id, categorie_id=cid,
                                 nom_article=nom, categorie_type=cname, prix_initial_ttc=max(base, 0.5), date_ajout=d0,
                                 popularite=rng.lognormal(0, 0.8),
                                 elasticite=round(ELASTICITE_CAT[cname] + rng.normal(0, 0.12), 3)))
    for t in range(1, r.nb_tables + 1):
        nt += 1
        zone = rng.choice(["salle", "terrasse", "etage"], p=[0.6, 0.3, 0.1])
        tab_rows.append(dict(table_id=f"TBL{nt:05d}", etablissement_id=r.etablissement_id, numero_table=t, zone=zone,
                             capacite=int(rng.choice([2, 4, 4, 6])), qr_code_id=f"QR{nt:05d}",
                             date_installation=r.date_mise_en_service))
categories_menu = pd.DataFrame(cat_rows)
articles = pd.DataFrame(art_rows)
articles = articles[articles.date_ajout <= END].reset_index(drop=True)
tables_salle = pd.DataFrame(tab_rows)
# retraits d'articles (8 %)
articles["date_retrait"] = pd.NaT
ret = rng.random(len(articles)) < 0.08
articles.loc[ret, "date_retrait"] = articles.loc[ret, "date_ajout"] + pd.to_timedelta(rng.integers(90, 700, ret.sum()), unit="D")
articles.loc[articles.date_retrait > END, "date_retrait"] = pd.NaT

# ---------------------------------------------------------------- Historique des prix (SCD2)
HAUSSE_CAFE = pd.Timestamp("2024-10-18")  # révision officielle des prix du café (ministère du Commerce)
prix_rows = []
npx = 0
CAFE_ITEMS = {"Express", "Café crème", "Capucin", "Cappuccino", "Café turc", "Latte macchiato", "Café glacé"}
for a in articles.itertuples():
    p = a.prix_initial_ttc
    changes = []
    # hausse du café fin 2024
    if a.nom_article in CAFE_ITEMS and a.date_ajout < HAUSSE_CAFE and rng.random() < 0.8:
        d = HAUSSE_CAFE + pd.Timedelta(days=int(rng.integers(2, 45)))
        changes.append((d, rng.uniform(1.10, 1.22), "hausse_cout_cafe"))
    for y in (2025, 2026):  # révision annuelle de janvier
        d = pd.Timestamp(f"{y}-01-01") + pd.Timedelta(days=int(rng.integers(0, 25)))
        if d > a.date_ajout + pd.Timedelta(days=60) and rng.random() < 0.40:
            changes.append((d, rng.uniform(1.04, 1.12), "revision_annuelle"))
    if rng.random() < 0.12:  # changement ponctuel (promotion durable ou repositionnement)
        d = a.date_ajout + pd.Timedelta(days=int(rng.integers(60, 900)))
        if d < END:
            changes.append((d, rng.choice([rng.uniform(0.85, 0.95), rng.uniform(1.08, 1.2)]), "repositionnement"))
    changes = sorted([c for c in changes if c[0] > a.date_ajout and (pd.isna(a.date_retrait) or c[0] < a.date_retrait)])
    d_prev, motif_prev = a.date_ajout, "creation"
    for d, f, motif in changes:
        npx += 1
        prix_rows.append(dict(prix_id=f"PRX{npx:06d}", article_id=a.article_id, date_debut=d_prev,
                              date_fin=d - pd.Timedelta(days=1), prix_ttc=p, motif_changement=motif_prev))
        p = prix_menu(p * f); d_prev, motif_prev = d, motif
    npx += 1
    prix_rows.append(dict(prix_id=f"PRX{npx:06d}", article_id=a.article_id, date_debut=d_prev, date_fin=pd.NaT,
                          prix_ttc=p, motif_changement=motif_prev))
articles_prix = pd.DataFrame(prix_rows)
print(f"[part1] établissements={len(etab)} prospects={len(prospects)} campagnes={len(campagnes)} "
      f"articles={len(articles)} prix={len(articles_prix)} tables={len(tables_salle)}")
