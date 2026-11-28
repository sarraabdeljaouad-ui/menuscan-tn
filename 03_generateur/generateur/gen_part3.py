# -*- coding: utf-8 -*-
"""MenuScan TN - partie 3 : activité en salle (sessions QR, événements de navigation, commandes et lignes)."""
from gen_part2 import *

TAILLE_GROUPE = 2.2
cal_idx = cal.set_index("date")
mois_info = etab_mois.set_index(["etablissement_id", "mois"])
res_of = dict(zip(etab.etablissement_id, etab.date_resiliation))

# --- prix en vigueur : tableaux par article
px = articles_prix.sort_values(["article_id", "date_debut"])
PX = {a: (g.date_debut.values.astype("datetime64[D]"), g.prix_ttc.values) for a, g in px.groupby("article_id")}
ART = articles.set_index("article_id")
BANDS = [(6, 11), (11, 15), (15, 19), (19, 23), (23, 30)]  # matin, midi, après-midi, soir, nuit (23h-5h)


def band_of(h):
    for i, (a, b) in enumerate(BANDS):
        if a <= h < b or (i == 4 and (h >= 23 or h < 6)):
            return i
    return 4


def prix_a(a, d64):
    starts, prices = PX[a]
    return prices[np.searchsorted(starts, d64, side="right") - 1]


def HEURE_CAT_RAMADAN_FACT(cats):
    # pendant le Ramadan, la consommation se fait après la rupture du jeûne : profil « soir » renforcé
    return np.array([HEURE_CAT[c][21] * (1.4 if c in ("Boissons chaudes", "Chicha", "Pâtisseries", "Thés et infusions") else 1.0)
                     for c in cats])


sess_cols = {k: [] for k in ["session_id", "etablissement_id", "table_id", "debut_session", "fin_session", "appareil",
                             "langue", "nb_articles_vus", "a_ajoute_panier", "a_commande"]}
ev_sid, ev_ts, ev_type, ev_art, ev_qty = [], [], [], [], []
cmd_rows, lig_rows = [], []
n_s = n_c = n_l = 0
TYPES_EV = ["scan_qr", "vue_menu", "vue_article", "ajout_panier", "retrait_panier", "commande_envoyee", "appel_serveur"]
EV_CODE = {t: i for i, t in enumerate(TYPES_EV)}
tables_by_etab = tables_salle.groupby("etablissement_id").table_id.apply(list).to_dict()
arts_by_etab = articles.groupby("etablissement_id")

for e in etab.itertuples():
    eid = e.etablissement_id
    A = arts_by_etab.get_group(eid).reset_index(drop=True)
    a_ids = A.article_id.values
    a_cat = A.categorie_type.values
    a_pop = A.popularite.values
    a_el = A.elasticite.values
    a_p0 = A.prix_initial_ttc.values
    a_add = A.date_ajout.values.astype("datetime64[D]")
    a_ret = A.date_retrait.fillna(pd.Timestamp("2100-01-01")).values.astype("datetime64[D]")
    hour_aff = np.array([[HEURE_CAT[c][(BANDS[b][0] + 1) % 24] for c in a_cat] for b in range(5)])
    cat_codes = {c: (a_cat == c) for c in set(a_cat)}
    boost_of = {}
    for (src, dst, m) in ASSOCIATIONS:
        if src in cat_codes and dst in cat_codes:
            boost_of.setdefault(src, np.ones(len(A)))
            boost_of[src] = boost_of[src] * np.where(cat_codes[dst], m, 1.0)
    tabs = np.array(tables_by_etab[eid])
    d0 = e.date_mise_en_service
    d1 = min(END, res_of[eid]) if pd.notna(res_of[eid]) else END
    days = pd.date_range(d0, d1, freq="D")
    if len(days) == 0:
        continue
    cw = cal_idx.loc[days]
    mkeys = days.to_period("M").astype(str)
    adoption = np.array([mois_info.adoption.get((eid, m), 0.0) for m in mkeys])
    formule_d = np.array([mois_info.formule_id.get((eid, m), "FRM01") for m in mkeys])
    coast = VILLE_COAST[e.ville_id]
    mth = days.month.values
    season = np.where(np.isin(mth, [7, 8]), 1.45 if coast else 0.9, np.where(np.isin(mth, [12, 1, 2]), 0.85 if coast else 1.0, 1.0))
    wd = np.where(cw.est_weekend.values, 1.2 if e.type_etablissement in ("cafe", "salon_de_the") else 1.12, 1.0)
    ram = np.where(cw.est_ramadan.values, 0.85, 1.0)
    fer = np.where(cw.periode_activite.values == "aid_el_fitr", 0.6, np.where(cw.est_jour_ferie.values, 1.1, 1.0))
    lam = e.visiteurs_jour * adoption / TAILLE_GROUPE * season * wd * ram * fer * ECHELLE_ACTIVITE
    counts = rng.poisson(lam)
    weight_cache = {}
    chg = np.unique(np.concatenate([PX[a][0] for a in a_ids]))
    for di in np.nonzero(counts)[0]:
        day = days[di]
        d64 = np.datetime64(day.date())
        is_ram = bool(cw.est_ramadan.values[di])
        prof = FREQ_HEURE_RAMADAN[e.type_etablissement] if is_ram else FREQ_HEURE[e.type_etablissement]
        prof = prof / prof.sum()
        n = counts[di]
        hours = rng.choice(24, n, p=prof)
        form = formule_d[di]
        can_order = form in ("FRM02", "FRM03")
        avail = (a_add <= d64) & (a_ret > d64)
        if not avail.any():
            continue
        mk = mkeys[di]
        for h in hours:
            start = day + pd.Timedelta(hours=int(h), minutes=int(rng.integers(0, 60)), seconds=int(rng.integers(0, 60)))
            if INCIDENT_DEBUT <= start < INCIDENT_FIN:
                continue  # panne plateforme : aucun scan enregistré
            b = band_of(int(h))
            key = (int(np.searchsorted(chg, d64, side="right")), b, is_ram)
            if key not in weight_cache:
                pr = np.array([prix_a(a, d64) for a in a_ids])
                aff = hour_aff[b] if not is_ram else HEURE_CAT_RAMADAN_FACT(a_cat)
                w = a_pop * aff * (pr / a_p0) ** a_el
                weight_cache[key] = (w, pr)
            w, pr = weight_cache[key]
            w = np.where(avail, w, 0.0)
            if w.sum() <= 0:
                continue
            n_s += 1
            sid = f"SES{n_s:07d}"
            t = start
            evs = [("scan_qr", t, None, None)]
            t += pd.Timedelta(seconds=int(rng.integers(3, 15)))
            evs.append(("vue_menu", t, None, None))
            nv = rng.poisson(2.0)
            cum = np.cumsum(w / w.sum())
            viewed = np.searchsorted(cum, rng.random(nv))
            for j in viewed:
                t += pd.Timedelta(seconds=int(rng.integers(4, 40)))
                evs.append(("vue_article", t, a_ids[j], None))
            panier, ordered = False, False
            conv = 0.60 if form == "FRM02" else 0.67
            lines = []
            if can_order and rng.random() < conv + 0.08:
                nlines = min(1 + rng.poisson(1.3), 6)
                ww = w.copy()
                chosen = []
                for _ in range(nlines):
                    if chosen:
                        for c in {a_cat[x] for x in chosen}:
                            if c in boost_of:
                                ww = ww * boost_of[c]
                        ww[chosen] = 0
                    if ww.sum() <= 0:
                        break
                    cc = np.cumsum(ww / ww.sum())
                    j = int(np.searchsorted(cc, rng.random()))
                    j = min(j, len(ww) - 1)
                    chosen.append(j)
                    q = 1 + rng.poisson(0.35)
                    t += pd.Timedelta(seconds=int(rng.integers(5, 45)))
                    evs.append(("ajout_panier", t, a_ids[j], int(q)))
                    lines.append((j, int(q)))
                panier = True
                if len(lines) > 1 and rng.random() < 0.08:
                    j, q = lines.pop()
                    t += pd.Timedelta(seconds=int(rng.integers(5, 30)))
                    evs.append(("retrait_panier", t, a_ids[j], q))
                if rng.random() < conv / (conv + 0.08) and lines:
                    t += pd.Timedelta(seconds=int(rng.integers(10, 60)))
                    evs.append(("commande_envoyee", t, None, None))
                    ordered = True
            if can_order and rng.random() < 0.15:
                t += pd.Timedelta(seconds=int(rng.integers(30, 900)))
                evs.append(("appel_serveur", t, None, None))
            tab = tabs[rng.integers(0, len(tabs))]
            if form == "FRM03":
                lang = rng.choice(["fr", "ar", "en"], p=[0.45, 0.30, 0.25] if (coast and day.month in (6, 7, 8, 9)) else [0.52, 0.38, 0.10])
            else:
                lang = rng.choice(["fr", "ar"], p=[0.58, 0.42])
            for (ty, ts, art, q) in evs:
                ev_sid.append(n_s); ev_ts.append(ts.value); ev_type.append(EV_CODE[ty]); ev_art.append(art); ev_qty.append(q)
            sess_cols["session_id"].append(sid); sess_cols["etablissement_id"].append(eid); sess_cols["table_id"].append(tab)
            sess_cols["debut_session"].append(start); sess_cols["fin_session"].append(t)
            sess_cols["appareil"].append("android" if rng.random() < 0.72 else "ios"); sess_cols["langue"].append(lang)
            sess_cols["nb_articles_vus"].append(int(nv)); sess_cols["a_ajoute_panier"].append(panier)
            sess_cols["a_commande"].append(ordered)
            if ordered:
                n_c += 1
                cid = f"CMD{n_c:07d}"
                tcmd = evs[-1][1] if evs[-1][0] == "commande_envoyee" else [x for x in evs if x[0] == "commande_envoyee"][0][1]
                annulee = rng.random() < 0.03
                tot = 0.0; nart = 0
                for (j, q) in lines:
                    n_l += 1
                    pu = float(pr[j]); mt = round(pu * q, 3)
                    lig_rows.append((f"LIG{n_l:07d}", cid, a_ids[j], q, pu, mt))
                    tot += mt; nart += q
                if e.type_etablissement in ("restaurant", "fast_food"):
                    mode = rng.choice(["especes", "carte_bancaire", "ticket_restaurant"], p=[0.78, 0.14, 0.08])
                else:
                    mode = rng.choice(["especes", "carte_bancaire"], p=[0.9, 0.1])
                cmd_rows.append((cid, sid, eid, tab, tcmd, "annulee" if annulee else "servie",
                                 None if annulee else tcmd + pd.Timedelta(minutes=int(rng.integers(3, 25))),
                                 len(lines), nart, round(tot, 3), None if annulee else mode,
                                 "article_indisponible" if annulee else None))


sessions = pd.DataFrame(sess_cols)
evenements = pd.DataFrame({"session_num": ev_sid, "horodatage": pd.to_datetime(np.array(ev_ts, dtype="int64")),
                           "type_evenement": pd.Categorical.from_codes(ev_type, TYPES_EV), "article_id": ev_art, "quantite": ev_qty})
evenements["session_id"] = "SES" + evenements.session_num.astype(str).str.zfill(7)
evenements = evenements.merge(sessions[["session_id", "etablissement_id"]], on="session_id", how="left")
evenements = evenements.sort_values(["horodatage", "session_num"], kind="stable").reset_index(drop=True)
evenements.insert(0, "evenement_id", "EVT" + pd.Series(np.arange(1, len(evenements) + 1)).astype(str).str.zfill(9))
evenements = evenements[["evenement_id", "session_id", "etablissement_id", "horodatage", "type_evenement", "article_id", "quantite"]]
evenements["quantite"] = evenements["quantite"].astype("Int64")
sessions["nb_evenements"] = sessions.session_id.map(evenements.groupby("session_id").size())
commandes = pd.DataFrame(cmd_rows, columns=["commande_id", "session_id", "etablissement_id", "table_id", "date_heure_commande",
                                            "statut_commande", "date_heure_service", "nb_lignes", "nb_articles", "montant_total_ttc",
                                            "mode_reglement", "motif_annulation"])
lignes_commande = pd.DataFrame(lig_rows, columns=["ligne_id", "commande_id", "article_id", "quantite", "prix_unitaire_ttc",
                                                  "montant_ligne_ttc"])
print(f"[part3] sessions={len(sessions)} événements={len(evenements)} commandes={len(commandes)} lignes={len(lignes_commande)}")
