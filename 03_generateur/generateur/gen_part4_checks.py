# -*- coding: utf-8 -*-
"""MenuScan TN - partie 4 : contrôles de règles métier et de qualité sur la couche de référence (attendu : 0 violation)."""
from gen_part3 import *

RESULTS = []


def check(code, libelle, nb):
    RESULTS.append((code, libelle, int(nb)))


def run_checks():
    RESULTS.clear()
    T = {"etablissements": (etab, "etablissement_id"), "prospects": (prospects, "prospect_id"), "campagnes": (campagnes, "campagne_id"),
         "abonnements": (abonnements, "abonnement_id"), "factures": (factures, "facture_id"), "paiements": (paiements, "paiement_id"),
         "tickets_support": (tickets_support, "ticket_id"), "categories_menu": (categories_menu, "categorie_id"),
         "articles": (articles, "article_id"), "articles_prix_historique": (articles_prix, "prix_id"), "tables_salle": (tables_salle, "table_id"),
         "sessions": (sessions, "session_id"), "evenements": (evenements, "evenement_id"), "commandes": (commandes, "commande_id"),
         "lignes_commande": (lignes_commande, "ligne_id"), "marketing_depenses_quotidiennes": (marketing_depenses, "depense_id")}
    check("DQ-01", "Clés primaires uniques et non nulles (16 tables)",
          sum(df[k].isna().sum() + df[k].duplicated().sum() for df, k in T.values()))

    def fk(child, col, parent, pcol, nullable=False):
        v = child[col]
        if nullable:
            v = v.dropna()
        return (~v.isin(parent[pcol])).sum()
    nfk = (fk(etab, "ville_id", ref_villes, "ville_id") + fk(etab, "canal_id", canaux, "canal_id") +
           fk(etab, "campagne_id", campagnes, "campagne_id") + fk(etab, "prospect_id", prospects, "prospect_id") +
           fk(prospects, "campagne_id", campagnes, "campagne_id") + fk(prospects, "etablissement_id", etab, "etablissement_id", True) +
           fk(prospects, "parrain_etablissement_id", etab, "etablissement_id", True) + fk(campagnes, "canal_id", canaux, "canal_id") +
           fk(abonnements, "etablissement_id", etab, "etablissement_id") + fk(abonnements, "formule_id", formules, "formule_id") +
           fk(factures, "abonnement_id", abonnements, "abonnement_id") + fk(paiements, "facture_id", factures, "facture_id") +
           fk(tickets_support, "etablissement_id", etab, "etablissement_id") + fk(categories_menu, "etablissement_id", etab, "etablissement_id") +
           fk(articles, "categorie_id", categories_menu, "categorie_id") + fk(articles_prix, "article_id", articles, "article_id") +
           fk(tables_salle, "etablissement_id", etab, "etablissement_id") + fk(sessions, "table_id", tables_salle, "table_id") +
           fk(evenements, "session_id", sessions, "session_id") + fk(evenements, "article_id", articles, "article_id", True) +
           fk(commandes, "session_id", sessions, "session_id") + fk(lignes_commande, "commande_id", commandes, "commande_id") +
           fk(lignes_commande, "article_id", articles, "article_id") + fk(marketing_depenses, "campagne_id", campagnes, "campagne_id"))
    check("DQ-02", "Intégrité référentielle (24 clés étrangères)", nfk)

    agg = lignes_commande.groupby("commande_id").agg(s=("montant_ligne_ttc", "sum"), n=("ligne_id", "size"), q=("quantite", "sum"))
    c = commandes.set_index("commande_id").join(agg)
    check("DQ-03", "Montant commande = somme des lignes ; nb_lignes et nb_articles cohérents",
          ((c.montant_total_ttc - c.s).abs() > 0.0015).sum() + (c.nb_lignes != c.n).sum() + (c.nb_articles != c.q).sum())
    check("DQ-04", "Montant de ligne = prix unitaire x quantité",
          ((lignes_commande.montant_ligne_ttc - lignes_commande.prix_unitaire_ttc * lignes_commande.quantite).abs() > 0.0015).sum())
    check("DQ-05", "Quantités strictement positives", (lignes_commande.quantite <= 0).sum() + (evenements.quantite.dropna() <= 0).sum())

    L = lignes_commande.merge(commandes[["commande_id", "etablissement_id", "date_heure_commande", "table_id"]], on="commande_id")
    L = L.merge(articles[["article_id", "etablissement_id", "date_ajout", "date_retrait"]], on="article_id", suffixes=("", "_art"))
    d = L.date_heure_commande.values.astype("datetime64[D]")
    pv = np.array([prix_a(a, x) for a, x in zip(L.article_id.values, d)])
    check("DQ-06", "Prix unitaire = prix en vigueur à la date de commande", (np.abs(pv - L.prix_unitaire_ttc.values) > 0.0005).sum())
    dn = L.date_heure_commande.dt.normalize()
    check("DQ-07", "Article commandé : même établissement et disponible à la date",
          ((L.etablissement_id != L.etablissement_id_art) | (dn < L.date_ajout) | (L.date_retrait.notna() & (dn >= L.date_retrait))).sum())
    tc = commandes.merge(tables_salle[["table_id", "etablissement_id"]], on="table_id", suffixes=("", "_t"))
    ts = sessions.merge(tables_salle[["table_id", "etablissement_id"]], on="table_id", suffixes=("", "_t"))
    check("DQ-08", "Table de la commande / session rattachée au même établissement",
          (tc.etablissement_id != tc.etablissement_id_t).sum() + (ts.etablissement_id != ts.etablissement_id_t).sum())

    ab = abonnements.copy()
    ab["fin"] = ab.date_fin.fillna(END)
    cm = commandes.merge(ab[["etablissement_id", "formule_id", "date_debut", "fin"]], on="etablissement_id")
    cm = cm[(cm.date_heure_commande.dt.normalize() >= cm.date_debut) & (cm.date_heure_commande.dt.normalize() <= cm.fin)]
    check("DQ-09", "Commande uniquement sous formule Commande ou Pro",
          (~cm.formule_id.isin(["FRM02", "FRM03"])).sum() + (len(commandes) - len(cm)))

    life = etab.set_index("etablissement_id")
    endlife = life.date_resiliation.fillna(END) + pd.Timedelta(hours=23, minutes=59, seconds=59)

    def out_of_life(df, ecol, dcol):
        s = life.date_mise_en_service.reindex(df[ecol]).values
        e_ = endlife.reindex(df[ecol]).values
        x = df[dcol].values
        return ((x < s) | (x > e_)).sum()
    check("DQ-10", "Activité dans la période de service (sessions, commandes, tickets)",
          out_of_life(sessions, "etablissement_id", "debut_session") + out_of_life(commandes, "etablissement_id", "date_heure_commande") +
          out_of_life(tickets_support, "etablissement_id", "date_ouverture"))

    g = evenements.groupby("session_id").agg(tmin=("horodatage", "min"), tmax=("horodatage", "max"))
    first = evenements.drop_duplicates("session_id")  # trié par horodatage
    s2 = sessions.set_index("session_id").join(g)
    check("DQ-11", "Session : début <= fin, événements dans la session, premier événement = scan_qr",
          (s2.debut_session > s2.fin_session).sum() + (s2.tmin < s2.debut_session).sum() + (s2.tmax > s2.fin_session).sum() +
          (first.type_evenement != "scan_qr").sum())
    nce = evenements[evenements.type_evenement == "commande_envoyee"].groupby("session_id").size()
    ncm = commandes.groupby("session_id").size()
    s3 = sessions.set_index("session_id")
    check("DQ-12", "Cohérence session / commande (a_commande, une commande au plus, événement commande_envoyee)",
          (ncm > 1).sum() + (s3.a_commande != s3.index.isin(ncm.index)).sum() + (nce.reindex(s3.index).fillna(0) != ncm.reindex(s3.index).fillna(0)).sum())
    ev = evenements[evenements.type_evenement.isin(["ajout_panier", "retrait_panier"])].copy()
    ev["q"] = np.where(ev.type_evenement == "ajout_panier", ev.quantite, -ev.quantite)
    pan = ev[ev.session_id.isin(commandes.session_id)].groupby(["session_id", "article_id"]).q.sum()
    lc = L.merge(commandes[["commande_id", "session_id"]], on="commande_id").groupby(["session_id", "article_id"]).quantite.sum()
    pan = pan[pan != 0]
    check("DQ-13", "Panier : ajouts - retraits = lignes de la commande", (pan.reindex(lc.index).fillna(0) != lc).sum() + (~pan.index.isin(lc.index)).sum())

    bad = 0
    for eid_, gg in abonnements.sort_values("date_debut").groupby("etablissement_id"):
        e_ = life.loc[eid_]
        bad += int(gg.date_debut.iloc[0] != e_.date_mise_en_service)
        bad += int((gg.date_debut.iloc[1:].values != (gg.date_fin.iloc[:-1] + pd.Timedelta(days=1)).values).sum())
        bad += int(gg.date_fin.iloc[:-1].isna().sum())
        last = gg.date_fin.iloc[-1]
        bad += int(not ((pd.isna(last) and pd.isna(e_.date_resiliation)) or last == e_.date_resiliation))
    check("DQ-14", "Abonnements contigus, sans chevauchement, alignés sur mise en service et résiliation", bad)

    f = factures
    check("DQ-15", "Facture : net = HT - remise, TVA 19 %, TTC = net + TVA",
          ((f.montant_net_ht - (f.montant_ht - f.remise_ht)).abs() > 0.0015).sum() +
          ((f.montant_tva - np.round(f.montant_net_ht * 0.19, 3)).abs() > 0.0015).sum() +
          ((f.montant_ttc - (f.montant_net_ht + f.montant_tva)).abs() > 0.0015).sum())
    fa = f.merge(abonnements[["abonnement_id", "formule_id", "date_debut", "fin"]] if "fin" in abonnements else
                 ab[["abonnement_id", "formule_id", "date_debut", "fin"]], on="abonnement_id")
    fab = fa[fa.type_facture != "mise_en_place"]
    attendu = fab.formule_id.map(FRM_PRIX) * np.where(fab.type_facture == "abonnement_annuel", 10, 1)
    check("DQ-16", "Montant facturé = prix de la formule en vigueur (x10 en annuel)",
          ((fab.montant_ht - attendu).abs() > 0.0015).sum() + ((fab.periode_debut < fab.date_debut) | (fab.periode_debut > fab.fin)).sum())
    fm = fab.merge(etab[["etablissement_id", "date_mise_en_service", "date_resiliation"]], on="etablissement_id")
    check("DQ-17", "Pas de facture d'abonnement le mois de mise en service ni après la résiliation",
          (fm.periode_debut.dt.to_period("M") <= fm.date_mise_en_service.dt.to_period("M")).sum() +
          (fm.date_resiliation.notna() & (fm.periode_debut > fm.date_resiliation)).sum())
    ok = paiements[paiements.statut_paiement == "reussi"].merge(f[["facture_id", "montant_ttc", "date_emission"]], on="facture_id",
                                                                 suffixes=("", "_f"))
    check("DQ-18", "Paiement : au plus 1 réussi par facture, montant = TTC, date >= émission",
          ok.facture_id.duplicated().sum() + ((ok.montant_ttc - ok.montant_ttc_f).abs() > 0.0015).sum() +
          (ok.date_paiement < ok.date_emission).sum())
    st = f.set_index("facture_id").join(ok.set_index("facture_id")[["date_paiement"]])
    exp = np.where(st.montant_ttc <= 0, "soldee_par_remise",
                   np.where(st.date_paiement.isna(), st.statut_facture.where(st.statut_facture.isin(["impayee", "en_attente"]), "?"),
                            np.where(st.date_paiement <= st.date_echeance + pd.Timedelta(hours=23, minutes=59), "payee", "payee_en_retard")))
    check("DQ-19", "Statut de facture cohérent avec les paiements", (exp != st.statut_facture.values).sum())
    t = tickets_support
    check("DQ-20", "Ticket : résolution >= ouverture ; résolu <=> date de résolution",
          (t.date_resolution < t.date_ouverture).sum() + ((t.statut_ticket == "resolu") != t.date_resolution.notna()).sum())
    pr = prospects
    pe = pr[pr.statut_prospect == "converti"].merge(etab[["etablissement_id", "date_signature", "prospect_id"]], on="etablissement_id",
                                                     suffixes=("", "_e"))
    check("DQ-21", "Prospect converti <=> établissement ; contact <= conversion = signature",
          ((pr.statut_prospect == "converti") != pr.etablissement_id.notna()).sum() + (pe.date_contact > pe.date_conversion).sum() +
          (pe.date_conversion != pe.date_signature).sum() + (pe.prospect_id != pe.prospect_id_e).sum())
    pc = pr.merge(campagnes[["campagne_id", "canal_id", "date_debut", "date_fin"]], on="campagne_id", suffixes=("", "_c"))
    check("DQ-22", "Campagne du même canal et active à la date de contact (salons : jusqu'à 3 jours après)",
          (pc.canal_id != pc.canal_id_c).sum() + ((pc.date_contact < pc.date_debut) | (pc.date_contact > pc.date_fin + pd.Timedelta(days=3))).sum())
    md = marketing_depenses.merge(campagnes[["campagne_id", "date_debut", "date_fin"]], on="campagne_id")
    rec = prospects.assign(date=prospects.date_contact.dt.normalize()).groupby(["campagne_id", "date"]).size()
    mdx = md.set_index(["campagne_id", "date"])
    check("DQ-23", "Dépenses : jour dans la campagne, clics <= impressions, dépense >= 0, prospects réconciliés",
          ((md.date < md.date_debut) | (md.date > md.date_fin)).sum() + (md.clics.fillna(0) > md.impressions.fillna(0)).sum() +
          (md.depense_ttc < 0).sum() + (mdx.nb_prospects != rec.reindex(mdx.index).fillna(0)).sum() +
          (~rec.index.isin(mdx.index)).sum())
    bad = 0
    for a, gg in articles_prix.groupby("article_id"):
        bad += int((gg.date_debut.iloc[1:].values != (gg.date_fin.iloc[:-1] + pd.Timedelta(days=1)).values).sum())
        bad += int(gg.date_fin.isna().sum() != 1)
    bad += int((~articles.article_id.isin(articles_prix.article_id)).sum())
    first_px = articles_prix.groupby("article_id").date_debut.min()
    bad += int((first_px.reindex(articles.article_id).values != articles.date_ajout.values).sum())
    check("DQ-24", "Historique des prix contigu, 1 prix en vigueur par article, début = date d'ajout", bad)
    vo = etab.ville_id.map(VILLE_OPEN)
    check("DQ-25", "Chronologie : ouverture de la ville <= signature <= mise en service <= résiliation",
          (etab.date_signature < vo).sum() + (etab.date_mise_en_service < etab.date_signature).sum() +
          (etab.date_resiliation.notna() & (etab.date_resiliation < etab.date_mise_en_service)).sum())
    se = sessions[sessions.langue == "en"].merge(ab[["etablissement_id", "formule_id", "date_debut", "fin"]], on="etablissement_id")
    se = se[(se.debut_session.dt.normalize() >= se.date_debut) & (se.debut_session.dt.normalize() <= se.fin)]
    check("DQ-26", "Menu en anglais uniquement sous formule Pro", (se.formule_id != "FRM03").sum())
    late = 0
    for df in [sessions, evenements, commandes, factures, paiements, tickets_support, prospects, marketing_depenses]:
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]) and col not in ("date_fin", "periode_fin", "date_echeance"):
                late += (df[col] > CUTOFF).sum()
    check("DQ-27", "Aucune date d'événement après la date d'arrêté (31/12/2026)", late)
    check("DQ-27b", "Panne du 12/09/2025 de 10 h à 16 h : aucun événement enregistré",
          ((evenements.horodatage >= INCIDENT_DEBUT) & (evenements.horodatage < INCIDENT_FIN)).sum())
    return RESULTS


if __name__ == "__main__":
    for r in run_checks():
        print(r)
