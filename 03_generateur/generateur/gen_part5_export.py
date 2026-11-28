# -*- coding: utf-8 -*-
"""MenuScan TN - partie 5 : export de la couche de référence, base SQLite, couche brute avec anomalies, vérité terrain,
dictionnaire de données, DDL PostgreSQL et rapport de vérification."""
import gzip, json, sqlite3, shutil
from gen_part4_checks import *
from meta import META, ORDRE

# Sortie par défaut : 03_generateur/sortie/ (ignorée par Git). Pour remplacer le jeu complet : MENUSCAN_OUT=menuscan_dataset
OUT = os.environ.get("MENUSCAN_OUT", os.path.abspath(os.path.join(HERE, "..", "sortie")))
REF, RAW, SOL, DOC, SQL = (os.path.join(OUT, d) for d in ["donnees_reference", "donnees_brutes", "solutions", "docs", "sql"])
for d in [REF, RAW, SOL, DOC, SQL]:
    os.makedirs(d, exist_ok=True)
ar = np.random.default_rng(SEED + 1)  # graine dédiée aux anomalies

# ---------------------------------------------------------------- 1. Tables de référence (colonnes finales)
etab["statut_etablissement"] = np.where(etab.date_resiliation.notna(), "resilie", "actif")
last_ab = abonnements.sort_values("date_debut").groupby("etablissement_id").formule_id.last()
etab["formule_actuelle_id"] = etab.etablissement_id.map(last_ab)
cur_px = articles_prix[articles_prix.date_fin.isna()].set_index("article_id").prix_ttc
articles["prix_actuel_ttc"] = articles.article_id.map(cur_px)
articles["statut_article"] = np.where(articles.date_retrait.notna(), "retire", "propose")
articles_prix["est_prix_actuel"] = articles_prix.date_fin.isna()
TABLES = {
    "dim_calendrier": dim_calendrier, "ref_villes": ref_villes, "formules": formules, "canaux_acquisition": canaux,
    "campagnes_marketing": campagnes, "marketing_depenses_quotidiennes": marketing_depenses, "prospects": prospects,
    "etablissements": etab, "abonnements": abonnements, "factures": factures, "paiements": paiements, "tickets_support": tickets_support,
    "categories_menu": categories_menu, "articles": articles, "articles_prix_historique": articles_prix, "tables_salle": tables_salle,
    "sessions": sessions, "evenements": evenements, "commandes": commandes, "lignes_commande": lignes_commande,
}
DATE_COLS = {c for t in META.values() for c, (_, ty) in t[3].items() if ty == "DATE"}
TS_COLS = {c for t in META.values() for c, (_, ty) in t[3].items() if ty == "TIMESTAMP"}


def fmt(name, df):
    cols = list(META[name][3].keys())
    x = df[cols].copy()
    for c in cols:
        ty = META[name][3][c][1]
        if ty == "DATE":
            x[c] = pd.to_datetime(x[c]).dt.strftime("%Y-%m-%d")
        elif ty == "TIMESTAMP":
            x[c] = pd.to_datetime(x[c]).dt.strftime("%Y-%m-%d %H:%M:%S")
        elif ty.startswith("NUMERIC"):
            x[c] = x[c].astype(float).round(3)
        elif ty in ("SMALLINT", "INTEGER"):
            x[c] = pd.to_numeric(x[c]).astype("Int64")
    return x


REFT = {n: fmt(n, TABLES[n]) for n in ORDRE}
VOL = []
for n in ORDRE:
    df = REFT[n]
    VOL.append((n, len(df), df.shape[1], META[n][1]))
    if n == "evenements":
        os.makedirs(os.path.join(REF, "evenements"), exist_ok=True)
        m = df.horodatage.str[:7]
        for k, g in df.groupby(m):
            g.to_csv(os.path.join(REF, "evenements", f"evenements_{k.replace('-', '_')}.csv"), index=False)
    else:
        df.to_csv(os.path.join(REF, f"{n}.csv"), index=False)
dbp = os.path.join(REF, "menuscan_reference.sqlite")
if os.path.exists(dbp):
    os.remove(dbp)
con = sqlite3.connect(dbp)
for n in ORDRE:
    if n != "evenements":
        REFT[n].to_sql(n, con, index=False)
con.execute("CREATE INDEX ix_cmd_etab ON commandes(etablissement_id)")
con.execute("CREATE INDEX ix_lig_cmd ON lignes_commande(commande_id)")
con.execute("CREATE INDEX ix_ses_etab ON sessions(etablissement_id)")
con.commit(); con.close()
print("[part5] référence exportée")

# ---------------------------------------------------------------- 2. Vérité terrain (solutions)
vt = etab[["etablissement_id", "persona", "adoption_plateau", "mois_declin", "date_mise_en_service", "date_resiliation",
           "cause_reelle_resiliation", "motif_resiliation"]].copy()
vt["debut_declin_simule"] = [(ms.to_period("M") + int(k)).start_time.strftime("%Y-%m-%d") if p == "decrocheur" else None
                             for ms, k, p in zip(vt.date_mise_en_service, vt.mois_declin, vt.persona)]
vt["adoption_plateau"] = vt.adoption_plateau.round(3)
vt = vt.drop(columns=["mois_declin", "date_mise_en_service"])
vt["date_resiliation"] = vt.date_resiliation.dt.strftime("%Y-%m-%d")
vt.rename(columns={"persona": "persona_usage"}).to_csv(os.path.join(SOL, "verite_terrain_etablissements.csv"), index=False)
etab_mois.assign(adoption=etab_mois.adoption.round(4)).to_csv(os.path.join(SOL, "verite_terrain_adoption_mensuelle.csv"), index=False)
articles[["article_id", "etablissement_id", "nom_article", "categorie_type", "popularite", "elasticite"]].rename(
    columns={"categorie_type": "categorie", "popularite": "popularite_latente", "elasticite": "elasticite_prix_simulee"}
).round(4).to_csv(os.path.join(SOL, "verite_terrain_articles.csv"), index=False)
pd.DataFrame(ASSOCIATIONS, columns=["categorie_antecedent", "categorie_consequent", "multiplicateur_probabilite"]).to_csv(
    os.path.join(SOL, "associations_simulees.csv"), index=False)

# ---------------------------------------------------------------- 3. Couche brute avec anomalies
ANO = []


def log(fichier, table, ident, col, typ, regle, brute, attendue):
    ANO.append((fichier, table, ident, col, typ, regle, None if brute is None else str(brute), None if attendue is None else str(attendue)))


def pick(n, frac, k=None):
    k = k if k is not None else max(1, int(round(n * frac)))
    return ar.choice(n, size=min(k, n), replace=False)


def phone_variant(p):
    d = p[4:]
    return ar.choice([d, f"00216{d}", f"{d[:2]} {d[2:5]} {d[5:]}", f"+216 {d[:2]} {d[2:5]} {d[5:]}", f"{d[:2]}-{d[2:5]}-{d[5:]}"])


def mess_case(s):
    return ar.choice([s.upper(), s.lower(), f"  {s}", f"{s}  ", s.replace(" ", "  ")])


def wpath(*p):
    os.makedirs(os.path.join(RAW, *p[:-1]), exist_ok=True)
    return os.path.join(RAW, *p)


# 3.1 référentiels (sans anomalie)
os.makedirs(os.path.join(RAW, "referentiels"), exist_ok=True)
REFT["dim_calendrier"].to_csv(wpath("referentiels", "dim_calendrier.csv"), index=False)
REFT["ref_villes"].to_csv(wpath("referentiels", "ref_villes.csv"), index=False)
REFT["canaux_acquisition"].to_csv(wpath("referentiels", "canaux_acquisition.csv"), index=False)

# 3.2 back-office SaaS
F = "backoffice/etablissements.csv"
b = REFT["etablissements"].copy()
for i in pick(len(b), 0.04):
    v = phone_variant(b.at[i, "telephone"]); log(F, "etablissements", b.at[i, "etablissement_id"], "telephone", "format_telephone_non_normalise", "DQ-31", v, b.at[i, "telephone"]); b.at[i, "telephone"] = v
for i in pick(len(b), 0.03):
    v = mess_case(b.at[i, "nom_etablissement"]); log(F, "etablissements", b.at[i, "etablissement_id"], "nom_etablissement", "libelle_non_normalise", "DQ-32", v, b.at[i, "nom_etablissement"]); b.at[i, "nom_etablissement"] = v
em = b.email.notna()
for i in pick(em.sum(), 0.02):
    j = b.index[em][i]; v = b.at[j, "email"].replace("@", " @ ") if ar.random() < 0.5 else b.at[j, "email"].replace("@", "")
    log(F, "etablissements", b.at[j, "etablissement_id"], "email", "email_invalide", "DQ-31", v, b.at[j, "email"]); b.at[j, "email"] = v
for i in pick(len(b), 0.01):
    log(F, "etablissements", b.at[i, "etablissement_id"], "nb_tables", "champ_obligatoire_vide", "DQ-38", None, b.at[i, "nb_tables"]); b.at[i, "nb_tables"] = pd.NA
dups = []
for k, i in enumerate(pick(len(b), 0, 6)):
    r = b.loc[i].copy(); old = r.etablissement_id
    r["etablissement_id"] = f"ETB9{k+1:03d}"
    r["nom_etablissement"] = r.nom_etablissement.upper() if k % 2 else r.nom_etablissement
    log(F, "etablissements", r.etablissement_id, "etablissement_id", "doublon_metier_etablissement", "DQ-30", r.etablissement_id, old)
    dups.append(r)
b = pd.concat([b, pd.DataFrame(dups)], ignore_index=True)
b.to_csv(wpath("backoffice", "etablissements.csv"), index=False)

F = "backoffice/abonnements.csv"
a = REFT["abonnements"].copy()
for i in pick(len(a), 0.03):
    v = ar.choice(["Mensuel", "MENSUELLE", "mois"]) if a.at[i, "periodicite"] == "mensuelle" else ar.choice(["Annuel", "ANNUELLE", "an"])
    log(F, "abonnements", a.at[i, "abonnement_id"], "periodicite", "libelle_non_normalise", "DQ-32", v, a.at[i, "periodicite"]); a.at[i, "periodicite"] = v
a.to_csv(wpath("backoffice", "abonnements.csv"), index=False)
REFT["formules"].to_csv(wpath("backoffice", "formules.csv"), index=False)
REFT["tables_salle"].to_csv(wpath("backoffice", "tables_salle.csv"), index=False)

F = "support/tickets_support.csv"
t = REFT["tickets_support"].copy()
for i in pick(len(t), 0.04):
    v = ar.choice(["Résolu", "RESOLU", "closed", "fermé"]) if t.at[i, "statut_ticket"] == "resolu" else "Open"
    log(F, "tickets_support", t.at[i, "ticket_id"], "statut_ticket", "libelle_non_normalise", "DQ-32", v, t.at[i, "statut_ticket"]); t.at[i, "statut_ticket"] = v
for i in pick(len(t), 0.01):
    log(F, "tickets_support", t.at[i, "ticket_id"], "categorie", "champ_obligatoire_vide", "DQ-38", None, t.at[i, "categorie"]); t.at[i, "categorie"] = None
t.to_csv(wpath("support", "tickets_support.csv"), index=False)

# 3.3 menus (API du back-office)
F = "menus/articles.csv"
a = REFT["articles"].copy()
for i in pick(len(a), 0.02):
    v = mess_case(a.at[i, "nom_article"]); log(F, "articles", a.at[i, "article_id"], "nom_article", "libelle_non_normalise", "DQ-32", v, a.at[i, "nom_article"]); a.at[i, "nom_article"] = v
dd = a.iloc[pick(len(a), 0.003)]
for r in dd.itertuples():
    log(F, "articles", r.article_id, "*", "doublon_ingestion", "DQ-29", "ligne en double", "1 seule ligne")
a = pd.concat([a, dd]).sort_values("article_id", kind="stable")
a.to_csv(wpath("menus", "articles.csv"), index=False)
REFT["categories_menu"].to_csv(wpath("menus", "categories_menu.csv"), index=False)
F = "menus/articles_prix_historique.csv"
p = REFT["articles_prix_historique"].copy()
for i in pick(len(p), 0.003):
    v = round(p.at[i, "prix_ttc"] * 1000); log(F, "articles_prix_historique", p.at[i, "prix_id"], "prix_ttc", "montant_en_millimes", "DQ-33", v, p.at[i, "prix_ttc"]); p.at[i, "prix_ttc"] = v
p.to_csv(wpath("menus", "articles_prix_historique.csv"), index=False)

# 3.4 commandes : extractions mensuelles
c = REFT["commandes"].copy()
l = REFT["lignes_commande"].copy()
c["_mois"] = c.date_heure_commande.str[:7]
last2 = c.date_heure_commande.str[8:10].astype(int) >= 27
late_idx = c.index[last2][pick(last2.sum(), 0.01)]
c.loc[late_idx, "_mois"] = [str(pd.Period(m) + 1) for m in c.loc[late_idx, "_mois"]]
c = c[c._mois <= "2026-12"]
for i in late_idx:
    if i in c.index:
        log(f"ventes/commandes/commandes_{c.at[i, '_mois'].replace('-', '_')}.csv", "commandes", c.at[i, "commande_id"], "date_heure_commande",
            "arrivee_tardive", "DQ-35", f"fichier {c.at[i, '_mois']}", f"mois {c.at[i, 'date_heure_commande'][:7]}")
CF = lambda i: f"ventes/commandes/commandes_{c.at[i, '_mois'].replace('-', '_')}.csv"
for i in c.index[pick(len(c), 0.02)]:
    v = ar.choice(["SERVIE", "Servie", "served"]) if c.at[i, "statut_commande"] == "servie" else ar.choice(["ANNULEE", "Annulée", "cancelled"])
    log(CF(i), "commandes", c.at[i, "commande_id"], "statut_commande", "libelle_non_normalise", "DQ-32", v, c.at[i, "statut_commande"]); c.at[i, "statut_commande"] = v
for i in c.index[pick(len(c), 0.01)]:
    ts = pd.Timestamp(c.at[i, "date_heure_commande"]); v = ts.strftime("%d/%m/%Y %H:%M")
    log(CF(i), "commandes", c.at[i, "commande_id"], "date_heure_commande", "format_date_non_iso", "DQ-28", v, c.at[i, "date_heure_commande"]); c.at[i, "date_heure_commande"] = v
for i in c.index[pick(len(c), 0.002)]:
    v = round(c.at[i, "montant_total_ttc"] + float(ar.choice([-1, 1]) * ar.uniform(0.5, 5)), 3)
    log(CF(i), "commandes", c.at[i, "commande_id"], "montant_total_ttc", "montant_incoherent", "DQ-03", v, c.at[i, "montant_total_ttc"]); c.at[i, "montant_total_ttc"] = v
mr = c.mode_reglement.notna()
for i in c.index[mr][pick(mr.sum(), 0.005)]:
    log(CF(i), "commandes", c.at[i, "commande_id"], "mode_reglement", "champ_obligatoire_vide", "DQ-38", None, c.at[i, "mode_reglement"]); c.at[i, "mode_reglement"] = None
dup = c.loc[c.index[pick(len(c), 0.004)]].copy()
for i in dup.index:
    m2 = str(pd.Period(dup.at[i, "_mois"]) + 1)
    if m2 <= "2026-12" and ar.random() < 0.5:
        dup.at[i, "_mois"] = m2  # ré-extraction dans le fichier suivant
    log(f"ventes/commandes/commandes_{dup.at[i, '_mois'].replace('-', '_')}.csv", "commandes", dup.at[i, "commande_id"], "*",
        "doublon_ingestion", "DQ-29", "ligne en double", "1 seule ligne")
c = pd.concat([c, dup])
mois_cmd = dict(zip(REFT["commandes"].commande_id, c.drop_duplicates("commande_id")._mois.reindex(c.drop_duplicates("commande_id").index)))
mois_cmd = dict(zip(c.drop_duplicates("commande_id").commande_id, c.drop_duplicates("commande_id")._mois))
for m, g in c.groupby("_mois"):
    g.drop(columns="_mois").to_csv(wpath("ventes", "commandes", f"commandes_{m.replace('-', '_')}.csv"), index=False)
l["_mois"] = l.commande_id.map(mois_cmd)
l = l[l._mois.notna()]
LF = lambda i: f"ventes/lignes_commande/lignes_commande_{l.at[i, '_mois'].replace('-', '_')}.csv"
for i in l.index[pick(len(l), 0.001)]:
    v = int(ar.choice([0, -1, -l.at[i, "quantite"]]))
    log(LF(i), "lignes_commande", l.at[i, "ligne_id"], "quantite", "quantite_non_positive", "DQ-05", v, l.at[i, "quantite"]); l.at[i, "quantite"] = v
for i in l.index[pick(len(l), 0.001)]:
    v = round(l.at[i, "prix_unitaire_ttc"] * 1000)
    log(LF(i), "lignes_commande", l.at[i, "ligne_id"], "prix_unitaire_ttc", "montant_en_millimes", "DQ-33", v, l.at[i, "prix_unitaire_ttc"]); l.at[i, "prix_unitaire_ttc"] = v
for k, i in enumerate(l.index[pick(len(l), 0.0005)]):
    v = f"ART9{k+1:05d}"
    log(LF(i), "lignes_commande", l.at[i, "ligne_id"], "article_id", "cle_etrangere_orpheline", "DQ-02", v, l.at[i, "article_id"]); l.at[i, "article_id"] = v
dup = l.loc[l.index[pick(len(l), 0.003)]]
for i in dup.index:
    log(LF(i), "lignes_commande", dup.at[i, "ligne_id"], "*", "doublon_ingestion", "DQ-29", "ligne en double", "1 seule ligne")
l = pd.concat([l, dup]).sort_values(["ligne_id"], kind="stable")
for m, g in l.groupby("_mois"):
    g.drop(columns="_mois").to_csv(wpath("ventes", "lignes_commande", f"lignes_commande_{m.replace('-', '_')}.csv"), index=False)
print("[part5] commandes brutes exportées")

# 3.5 tracking : journaux JSON (UTC, libellés anglais) compressés par mois
EV_EN = {"scan_qr": "qr_scan", "vue_menu": "menu_view", "vue_article": "item_view", "ajout_panier": "cart_add",
         "retrait_panier": "cart_remove", "commande_envoyee": "order_submit", "appel_serveur": "waiter_call"}
ev = evenements.merge(sessions[["session_id", "table_id", "appareil", "langue"]], on="session_id", how="left")
utc = ev.horodatage - pd.Timedelta(hours=1)
ev["ts"] = utc.dt.strftime("%Y-%m-%dT%H:%M:%SZ")
ev["_mois"] = utc.dt.strftime("%Y_%m")
ev["event_type"] = ev.type_evenement.astype(str).map(EV_EN)
n = len(ev)
skew = pick(n, 0.001)
skew = skew[ev.type_evenement.values[skew] != "scan_qr"]
for i in skew:
    v = (utc.iat[i] - pd.Timedelta(minutes=int(ar.integers(2, 10)))).strftime("%Y-%m-%dT%H:%M:%SZ")
    log(f"tracking/events_{ev._mois.iat[i]}.jsonl.gz", "evenements", ev.evenement_id.iat[i], "ts", "horloge_appareil_decalee", "DQ-37", v, ev.ts.iat[i])
    ev.iat[i, ev.columns.get_loc("ts")] = v
has_art = np.nonzero(ev.article_id.notna().values)[0]
for k, i in enumerate(has_art[pick(len(has_art), 0.0003)]):
    v = f"ART8{k+1:05d}"
    log(f"tracking/events_{ev._mois.iat[i]}.jsonl.gz", "evenements", ev.evenement_id.iat[i], "item_id", "cle_etrangere_orpheline", "DQ-02", v, ev.article_id.iat[i])
    ev.iat[i, ev.columns.get_loc("article_id")] = v
late = pick(n, 0.005)
for i in late:
    m2 = (pd.Period(ev._mois.iat[i].replace("_", "-")) + 1)
    if str(m2) <= "2026-12":
        log(f"tracking/events_{m2.strftime('%Y_%m')}.jsonl.gz", "evenements", ev.evenement_id.iat[i], "ts", "arrivee_tardive", "DQ-35",
            f"fichier {m2}", f"mois {ev._mois.iat[i].replace('_', '-')}")
        ev.iat[i, ev.columns.get_loc("_mois")] = m2.strftime("%Y_%m")
dupi = pick(n, 0.01)
dup = ev.iloc[dupi]
for m_, eid_ in zip(dup._mois, dup.evenement_id):
    log(f"tracking/events_{m_}.jsonl.gz", "evenements", eid_, "*", "doublon_ingestion", "DQ-29", "événement renvoyé (retry SDK)", "1 seul événement")
ev = pd.concat([ev, dup]).sort_values(["_mois", "ts"], kind="stable")
os.makedirs(os.path.join(RAW, "tracking"), exist_ok=True)
qty = ev.quantite.astype(object).where(ev.quantite.notna(), None)
recs = pd.DataFrame({"event_id": ev.evenement_id, "event_type": ev.event_type, "ts": ev.ts, "session_token": ev.session_id,
                     "venue_id": ev.etablissement_id, "table_ref": ev.table_id, "device": ev.appareil, "lang": ev.langue,
                     "item_id": ev.article_id.where(ev.article_id.notna(), None), "qty": qty, "_mois": ev._mois})
for m, g in recs.groupby("_mois"):
    with gzip.open(os.path.join(RAW, "tracking", f"events_{m}.jsonl.gz"), "wt", encoding="utf-8") as fh:
        for rec in g.drop(columns="_mois").to_dict("records"):
            if not isinstance(rec["item_id"], str):
                rec["item_id"] = None
            if rec["qty"] is not None and not pd.isna(rec["qty"]):
                rec["qty"] = int(rec["qty"])
            else:
                rec["qty"] = None
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
del ev, recs
print("[part5] tracking brut exporté")

# 3.6 facturation (logiciel comptable : format français) et paiements (API, UTC)
F = "facturation/factures.csv"
f = REFT["factures"].copy()
for i in pick(len(f), 0.005):
    v = round(f.at[i, "montant_ttc"] * float(ar.choice([1.19, 0.84])), 3)
    log(F, "factures", f.at[i, "facture_id"], "montant_ttc", "montant_incoherent", "DQ-15", v, f.at[i, "montant_ttc"]); f.at[i, "montant_ttc"] = v
dup = f.iloc[pick(len(f), 0.003)]
for r in dup.itertuples():
    log(F, "factures", r.facture_id, "*", "doublon_ingestion", "DQ-29", "ligne en double", "1 seule ligne")
f = pd.concat([f, dup]).sort_values("facture_id", kind="stable")
for col in ["periode_debut", "periode_fin", "date_emission", "date_echeance"]:
    f[col] = pd.to_datetime(f[col]).dt.strftime("%d/%m/%Y")
f.to_csv(wpath("facturation", "factures.csv"), index=False, sep=";", decimal=",")

F = "paiements_api/paiements.jsonl"
METH = {"virement": "BANK_TRANSFER", "especes": "CASH", "cheque": "CHEQUE", "paiement_mobile": "MOBILE_WALLET"}
p = REFT["paiements"].copy()
p["_ts"] = (pd.to_datetime(p.date_paiement) - pd.Timedelta(hours=1)).dt.strftime("%Y-%m-%dT%H:%M:%SZ")
mill = set(pick(len(p), 0.02).tolist())
rows = []
for i, r in p.iterrows():
    val = r.montant_ttc
    if i in mill:
        val = int(round(r.montant_ttc * 1000)); log(F, "paiements", r.paiement_id, "amount.value", "montant_en_millimes", "DQ-33", val, r.montant_ttc)
    rows.append({"payment_id": r.paiement_id, "invoice_ref": r.facture_id, "customer_ref": r.etablissement_id,
                 "method": METH[r.mode_paiement], "amount": {"value": val, "currency": "TND"},
                 "status": "SUCCEEDED" if r.statut_paiement == "reussi" else "FAILED", "error_code": r.code_erreur if isinstance(r.code_erreur, str) else None,
                 "attempt": int(r.numero_tentative), "created_at": r._ts})
for i in pick(len(rows), 0.01):
    rows.append(dict(rows[i])); log(F, "paiements", rows[i]["payment_id"], "*", "doublon_ingestion", "DQ-29", "webhook renvoyé", "1 seul paiement")
rows.sort(key=lambda x: x["created_at"])
with open(wpath("paiements_api", "paiements.jsonl"), "w", encoding="utf-8") as fh:
    for r in rows:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")

# 3.7 marketing (export de la régie au format français) et CRM
REFT["campagnes_marketing"].to_csv(wpath("marketing", "campagnes_marketing.csv"), index=False)
F = "marketing/depenses_quotidiennes.csv"
dpp = REFT["marketing_depenses_quotidiennes"].copy()
onl = dpp.impressions.notna() & (dpp.clics.fillna(0) >= 2)
for i in dpp.index[onl][pick(onl.sum(), 0.005)]:
    v = int(dpp.at[i, "impressions"]) // 50
    v = min(v, max(int(dpp.at[i, "clics"]) - 1, 0))
    log(F, "marketing_depenses_quotidiennes", dpp.at[i, "depense_id"], "impressions", "clics_superieurs_aux_impressions", "DQ-23", v, dpp.at[i, "impressions"]); dpp.at[i, "impressions"] = v
pos = dpp.depense_ttc > 0
for i in dpp.index[pos][pick(pos.sum(), 0.002)]:
    v = -dpp.at[i, "depense_ttc"]
    log(F, "marketing_depenses_quotidiennes", dpp.at[i, "depense_id"], "depense_ttc", "montant_negatif", "DQ-23", v, dpp.at[i, "depense_ttc"]); dpp.at[i, "depense_ttc"] = v
dpp["date"] = pd.to_datetime(dpp["date"]).dt.strftime("%d/%m/%Y")
dpp.to_csv(wpath("marketing", "depenses_quotidiennes.csv"), index=False, sep=";", decimal=",")
F = "crm/prospects.csv"
pr = REFT["prospects"].copy()
for i in pick(len(pr), 0.04):
    v = phone_variant(pr.at[i, "telephone"]); log(F, "prospects", pr.at[i, "prospect_id"], "telephone", "format_telephone_non_normalise", "DQ-31", v, pr.at[i, "telephone"]); pr.at[i, "telephone"] = v
for i in pick(len(pr), 0.03):
    v = mess_case(pr.at[i, "nom_etablissement"]); log(F, "prospects", pr.at[i, "prospect_id"], "nom_etablissement", "libelle_non_normalise", "DQ-32", v, pr.at[i, "nom_etablissement"]); pr.at[i, "nom_etablissement"] = v
dup = pr.iloc[pick(len(pr), 0.01)]
for r in dup.itertuples():
    log(F, "prospects", r.prospect_id, "*", "doublon_ingestion", "DQ-29", "ligne en double", "1 seule ligne")
pr = pd.concat([pr, dup]).sort_values("prospect_id", kind="stable")
pr.to_csv(wpath("crm", "prospects.csv"), index=False)

ano = pd.DataFrame(ANO, columns=["fichier", "table", "identifiant", "colonne", "type_anomalie", "regle_dq", "valeur_brute", "valeur_attendue"])
ano.insert(0, "anomalie_id", [f"ANO{i+1:06d}" for i in range(len(ano))])
ano.to_csv(os.path.join(SOL, "anomalies_injectees.csv"), index=False)
print(f"[part5] couche brute exportée ({len(ano)} anomalies)")

# ---------------------------------------------------------------- 4. Dictionnaire de données et DDL
lines = ["# Dictionnaire de données - MenuScan TN", "",
         "Généré à partir de `generateur/meta.py`. Types indiqués pour PostgreSQL. PK = clé primaire, FK = clé étrangère.", ""]
for n in ORDRE:
    desc, grain, pk, cols, fks = META[n]
    lines += [f"## {n}", "", f"{desc}", "", f"**Grain :** {grain}. **Lignes :** {len(REFT[n]):,}".replace(",", " ") + ".", "",
              "| Colonne | Type | Clé | Exemple | Description |", "|---|---|---|---|---|"]
    ex = REFT[n].dropna(how="all")
    for col, (d, ty) in cols.items():
        key = "PK" if col == pk else (f"FK → {fks[col]}" if col in fks else "")
        v = REFT[n][col].dropna()
        e = str(v.iloc[len(v) // 2]) if len(v) else ""
        lines.append(f"| `{col}` | {ty} | {key} | {e[:30]} | {d} |")
    lines.append("")
open(os.path.join(DOC, "dictionnaire_donnees.md"), "w", encoding="utf-8").write("\n".join(lines))

ddl = ["-- MenuScan TN - schéma PostgreSQL de la couche de référence (généré par generateur/gen_part5_export.py)",
       "CREATE SCHEMA IF NOT EXISTS menuscan;", "SET search_path TO menuscan;", ""]
for n in ORDRE:
    desc, grain, pk, cols, fks = META[n]
    body = [f"    {c} {ty}{' NOT NULL' if c == pk else ''}" for c, (_, ty) in cols.items()]
    body.append(f"    CONSTRAINT pk_{n} PRIMARY KEY ({pk})")
    for c, ref in fks.items():
        body.append(f"    CONSTRAINT fk_{n}_{c} FOREIGN KEY ({c}) REFERENCES {ref}({META[ref][2]})")
    ddl += [f"-- {desc.replace(';', ',')} ({grain})", f"CREATE TABLE {n} (", ",\n".join(body), ");", ""]
ddl += ["-- Clés circulaires ajoutées après création", "ALTER TABLE prospects ADD CONSTRAINT fk_prospects_etablissement_id FOREIGN KEY (etablissement_id) REFERENCES etablissements(etablissement_id);",
        "ALTER TABLE prospects ADD CONSTRAINT fk_prospects_parrain FOREIGN KEY (parrain_etablissement_id) REFERENCES etablissements(etablissement_id);",
        "-- Ordre de chargement : " + ", ".join(ORDRE) + " (charger prospects avant etablissements : les clés circulaires sont ajoutées à la fin).", ""]
open(os.path.join(SQL, "schema_postgres.sql"), "w", encoding="utf-8").write("\n".join(ddl))

# ---------------------------------------------------------------- 5. Rapport de vérification
res = run_checks()
rep = ["# Rapport de vérification - couche de référence", "", f"Généré le {pd.Timestamp.now():%d/%m/%Y} par `generateur/gen_part4_checks.py` "
       f"(graine {SEED}, échelle d'activité {ECHELLE_ACTIVITE}).", "", "| Règle | Contrôle | Violations |", "|---|---|---|"]
rep += [f"| {c} | {l_} | {v} |" for c, l_, v in res]
rep += ["", f"**Total : {sum(v for _, _, v in res)} violation.**", "", "## Volumétrie", "", "| Table | Lignes | Colonnes | Grain |", "|---|---|---|---|"]
rep += [f"| `{n}` | {nb:,} | {nc} | {g} |".replace(",", " ") for n, nb, nc, g in VOL]
rep += ["", "## Anomalies injectées dans la couche brute", "", "| Règle | Type | Nombre |", "|---|---|---|"]
for (rg, ty), k in ano.groupby(["regle_dq", "type_anomalie"]).size().items():
    rep.append(f"| {rg} | {ty} | {k:,} |".replace(",", " "))
open(os.path.join(SOL, "rapport_verification.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
print("[part5] terminé :", sum(v for _, _, v in res), "violation(s)")
