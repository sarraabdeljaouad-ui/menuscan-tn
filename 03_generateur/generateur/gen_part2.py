# -*- coding: utf-8 -*-
"""MenuScan TN - partie 2 : cycle de vie SaaS (adoption, formules, résiliations, facturation, paiements, support, dépenses marketing)."""
from gen_part1 import *

INCIDENT_DEBUT = pd.Timestamp("2025-09-12 10:00")   # panne de la plateforme (scénario caché)
INCIDENT_FIN = pd.Timestamp("2025-09-12 16:00")

MODES_PAIEMENT = ["virement", "especes", "cheque", "paiement_mobile"]
etab["mode_paiement_habituel"] = rng.choice(MODES_PAIEMENT, len(etab), p=[0.30, 0.25, 0.15, 0.30])
etab["mois_declin"] = np.where(etab.persona == "decrocheur", rng.integers(3, 15, len(etab)), 999)

ab_rows, fac_rows, pay_rows, tck_rows, mois_rows = [], [], [], [], []
etab["date_resiliation"] = pd.NaT
etab["motif_resiliation"] = None
etab["cause_reelle_resiliation"] = None
nab = nfac = npay = ntck = 0
remise_due = {}  # etablissement -> nb de mois offerts (parrainage)

# récompenses de parrainage : 1 mois offert au parrain, à la mise en service du filleul
filleuls = prospects[prospects.parrain_etablissement_id.notna() & prospects.etablissement_id.notna()]
parrainage_evt = []
for r in filleuls.itertuples():
    d = etab.set_index("etablissement_id").date_mise_en_service[r.etablissement_id]
    parrainage_evt.append((r.parrain_etablissement_id, d, r.etablissement_id))
parrainage_evt.sort(key=lambda x: x[1])

TICKET_CATS = ["formation", "bug_application", "impression_qr", "modification_menu", "facturation", "demande_fonctionnalite"]


def _ticket(e, d, cat, decline):
    global ntck
    ntck += 1
    h = float(rng.lognormal(np.log(5 if cat != "bug_application" else 9), 0.9))
    if decline:
        h *= 1.8
    sat = int(np.clip(np.round(rng.normal(4.4 - 0.05 * h - (0.8 if decline else 0), 0.7)), 1, 5))
    return dict(ticket_id=f"TCK{ntck:05d}", etablissement_id=e, date_ouverture=d, categorie=cat,
                canal_contact=rng.choice(["telephone", "whatsapp", "email"], p=[0.45, 0.45, 0.10]),
                delai_resolution_heures=round(h, 1), date_resolution=d + pd.Timedelta(hours=h),
                statut_ticket="resolu", note_satisfaction=sat if rng.random() < 0.7 else None)


for e in etab.itertuples():
    ms = e.date_mise_en_service
    p0 = ms.to_period("M")
    formule = e.formule_initiale_id
    annual = e.periodicite_facturation == "annuelle"
    nab += 1
    cur_ab = dict(abonnement_id=f"ABN{nab:05d}", etablissement_id=e.etablissement_id, formule_id=formule, date_debut=ms,
                  date_fin=pd.NaT, periodicite=e.periodicite_facturation, prix_mensuel_ht=FRM_PRIX[formule],
                  type_mouvement="nouveau", motif_fin=None)
    # facture de mise en place
    nfac += 1
    fac_rows.append(dict(facture_id=f"FAC{nfac:06d}", etablissement_id=e.etablissement_id, abonnement_id=cur_ab["abonnement_id"],
                         type_facture="mise_en_place", periode_debut=e.date_signature, periode_fin=e.date_signature,
                         date_emission=e.date_signature, montant_ht=FRAIS_MISE_EN_PLACE_HT, remise_ht=0.0, motif_remise=None))
    impaye_en_cours = 0
    decline_tickets = 0
    churned = False
    annual_anchor = None
    k = 0
    for p in MONTHS[MONTHS >= p0]:
        m0 = p.start_time
        declin = e.persona == "decrocheur" and k >= e.mois_declin
        # adoption du mois (part des clients qui utilisent le QR)
        ad = e.adoption_plateau * (1 - math.exp(-(k + 0.5) / 1.5))
        if declin:
            ad *= 0.70 ** (k - e.mois_declin + 1)
        mois_rows.append(dict(etablissement_id=e.etablissement_id, mois=str(p), k=k, formule_id=formule, adoption=ad, declin=declin))
        # facturation (le mois de mise en service est offert)
        if k >= 1:
            bill = (not annual) or annual_anchor is None or ((k - annual_anchor) % 12 == 0)
            if annual and annual_anchor is None:
                annual_anchor = k
            if bill:
                nfac += 1
                mt = FRM_PRIX[formule] * (10 if annual else 1)
                rem, motif = 0.0, None
                if remise_due.get(e.etablissement_id, 0) > 0:
                    rem, motif = FRM_PRIX[formule], "mois_offert_parrainage"
                    remise_due[e.etablissement_id] -= 1
                fac_rows.append(dict(facture_id=f"FAC{nfac:06d}", etablissement_id=e.etablissement_id,
                                     abonnement_id=cur_ab["abonnement_id"],
                                     type_facture="abonnement_annuel" if annual else "abonnement_mensuel",
                                     periode_debut=m0, periode_fin=(p + (11 if annual else 0)).end_time.normalize(),
                                     date_emission=m0, montant_ht=mt, remise_ht=rem, motif_remise=motif,
                                     x_declin=declin, x_persona=e.persona))
        # récompenses de parrainage gagnées ce mois
        for (par, d, fil) in parrainage_evt:
            if par == e.etablissement_id and d.to_period("M") == p:
                remise_due[par] = remise_due.get(par, 0) + 1
        # tickets de support
        rate = 0.9 if k == 0 else 0.16
        if declin:
            rate *= 3
        if e.persona == "tiede":
            rate *= 1.3
        nt = rng.poisson(rate)
        for _ in range(nt):
            if k == 0:
                cat = rng.choice(TICKET_CATS, p=[0.45, 0.10, 0.20, 0.20, 0.0, 0.05])
            else:
                cat = rng.choice(TICKET_CATS, p=[0.05, 0.35, 0.10, 0.25, 0.20, 0.05] if declin
                                 else [0.08, 0.22, 0.15, 0.30, 0.12, 0.13])
            day = m0 + pd.Timedelta(days=int(rng.integers(0, p.days_in_month)), hours=int(rng.integers(8, 20)),
                                    minutes=int(rng.integers(0, 60)))
            if day <= CUTOFF and day >= ms:
                tck_rows.append(_ticket(e.etablissement_id, day, cat, declin))
        # changement de formule (abonnés mensuels, effet au 1er du mois suivant)
        new_f = None
        if not annual and k >= 1:
            r_ = FRM_RANK[formule]
            if declin and r_ > 0 and rng.random() < 0.12:
                new_f = ["FRM01", "FRM02", "FRM03"][r_ - 1]
            elif e.persona == "engage" and not declin:
                if r_ == 0 and k >= 4 and ad > 0.22 and rng.random() < 0.05:
                    new_f = "FRM02"
                elif r_ == 1 and k >= 6 and rng.random() < 0.02:
                    new_f = "FRM03"
        # résiliation (fin de mois)
        if k >= 1:
            if e.persona == "tiede":
                h = 0.075
            elif declin:
                h = min(0.16 * (k - e.mois_declin + 1), 0.6)
            else:
                h = 0.011
            h *= {"FRM01": 1.4, "FRM02": 1.0, "FRM03": 0.7}[formule]
            h *= {"CAN04": 0.6, "CAN02": 1.3}.get(e.canal_id, 1.0)
            if k <= 3:
                h *= 1.4
            if annual:
                h = 1 - (1 - h) ** 12 if (annual_anchor is not None and (k - annual_anchor) % 12 == 11) else 0.0
            if rng.random() < h and p.end_time < END:
                churned = True
        if churned:
            fin = p.end_time.normalize()
            etab.loc[etab.etablissement_id == e.etablissement_id, "date_resiliation"] = fin
            if declin:
                cause, motif = "baisse_usage", rng.choice(["peu_utilise_par_les_clients", "prix_trop_eleve", "sans_motif"], p=[0.6, 0.25, 0.15])
            elif e.persona == "tiede":
                cause, motif = "faible_adoption", rng.choice(["peu_utilise_par_les_clients", "prix_trop_eleve", "sans_motif"], p=[0.45, 0.4, 0.15])
            else:
                cause, motif = "evenement_externe", rng.choice(["fermeture_etablissement", "changement_proprietaire", "passage_concurrent"],
                                                               p=[0.5, 0.3, 0.2])
            etab.loc[etab.etablissement_id == e.etablissement_id, ["motif_resiliation", "cause_reelle_resiliation"]] = [motif, cause]
            cur_ab.update(date_fin=fin, motif_fin="resiliation")
            ab_rows.append(cur_ab)
            break
        if new_f:
            fin = p.end_time.normalize()
            cur_ab.update(date_fin=fin, motif_fin="changement_formule")
            ab_rows.append(cur_ab)
            nab += 1
            cur_ab = dict(abonnement_id=f"ABN{nab:05d}", etablissement_id=e.etablissement_id, formule_id=new_f,
                          date_debut=fin + pd.Timedelta(days=1), date_fin=pd.NaT, periodicite=e.periodicite_facturation,
                          prix_mensuel_ht=FRM_PRIX[new_f],
                          type_mouvement="montee_gamme" if FRM_RANK[new_f] > FRM_RANK[formule] else "descente_gamme",
                          motif_fin=None)
            formule = new_f
        k += 1
    if not churned:
        ab_rows.append(cur_ab)

abonnements = pd.DataFrame(ab_rows)
etab_mois = pd.DataFrame(mois_rows)
# un établissement résilié n'a plus de ligne mensuelle après sa résiliation (le mois de résiliation est conservé)
factures = pd.DataFrame(fac_rows)
factures["montant_net_ht"] = factures.montant_ht - factures.remise_ht
factures["montant_tva"] = r3(factures.montant_net_ht * TVA_SERVICES / 100)
factures["montant_ttc"] = r3(factures.montant_net_ht + factures.montant_tva)
factures["date_echeance"] = factures.date_emission + pd.Timedelta(days=15)

# ---------------------------------------------------------------- Paiements
mode_of = dict(zip(etab.etablissement_id, etab.mode_paiement_habituel))
res_of = dict(zip(etab.etablissement_id, etab.date_resiliation))
statuts = []
for f in factures.itertuples():
    if f.montant_ttc <= 0:
        statuts.append("soldee_par_remise"); continue
    declin = f.x_declin is True or f.x_declin == True
    pers = f.x_persona if isinstance(f.x_persona, str) else "engage"
    res = res_of[f.etablissement_id]
    last = pd.notna(res) and f.date_emission.to_period("M") == res.to_period("M")
    p_unpaid = 0.0
    if declin:
        p_unpaid = 0.35 if last else 0.12
    elif pers == "tiede":
        p_unpaid = 0.05
    if f.type_facture == "mise_en_place":
        p_unpaid = 0.0
    if rng.random() < p_unpaid:
        statuts.append("impayee"); continue
    if f.type_facture == "mise_en_place":
        delay = int(rng.integers(0, 4))
    elif declin:
        delay = int(rng.integers(5, 55))
    elif pers == "tiede":
        delay = int(rng.integers(0, 30))
    else:
        delay = int(np.clip(rng.exponential(5), 0, 40))
    d = f.date_emission + pd.Timedelta(days=delay, hours=int(rng.integers(8, 19)), minutes=int(rng.integers(0, 60)))
    if d > CUTOFF:
        statuts.append("en_attente"); continue
    mode = mode_of[f.etablissement_id]
    # tentatives échouées (paiement mobile)
    if mode == "paiement_mobile" and rng.random() < 0.09:
        for t in range(int(rng.integers(1, 3))):
            npay += 1
            pay_rows.append(dict(paiement_id=f"PAY{npay:06d}", facture_id=f.facture_id, etablissement_id=f.etablissement_id,
                                 date_paiement=d - pd.Timedelta(days=int(rng.integers(1, 4))), mode_paiement=mode,
                                 montant_ttc=f.montant_ttc, statut_paiement="echoue",
                                 code_erreur=rng.choice(["SOLDE_INSUFFISANT", "DELAI_EXPIRE", "REFUS_EMETTEUR"]),
                                 numero_tentative=t + 1))
    npay += 1
    pay_rows.append(dict(paiement_id=f"PAY{npay:06d}", facture_id=f.facture_id, etablissement_id=f.etablissement_id,
                         date_paiement=d, mode_paiement=mode, montant_ttc=f.montant_ttc, statut_paiement="reussi",
                         code_erreur=None, numero_tentative=sum(1 for x in pay_rows if x["facture_id"] == f.facture_id)))
    statuts.append("payee" if d <= f.date_echeance + pd.Timedelta(hours=23, minutes=59) else "payee_en_retard")
factures["statut_facture"] = statuts
factures = factures.drop(columns=["x_declin", "x_persona"])
paiements = pd.DataFrame(pay_rows).sort_values(["date_paiement", "paiement_id"]).reset_index(drop=True)
_pm = dict(zip(paiements.paiement_id, [f"PAY{i+1:06d}" for i in range(len(paiements))]))
paiements["paiement_id"] = paiements.paiement_id.map(_pm)
paiements["numero_tentative"] = paiements.groupby("facture_id").cumcount() + 1

# ---------------------------------------------------------------- Support : incident plateforme
active_at_incident = etab[(etab.date_mise_en_service < INCIDENT_DEBUT) &
                          (etab.date_resiliation.isna() | (etab.date_resiliation > INCIDENT_DEBUT))]
for e in active_at_incident.sample(frac=0.18, random_state=7).etablissement_id:
    d = INCIDENT_DEBUT + pd.Timedelta(minutes=int(rng.integers(5, 300)))
    t = _ticket(e, d, "bug_application", False)
    t["date_resolution"] = INCIDENT_FIN + pd.Timedelta(minutes=int(rng.integers(0, 40)))
    t["delai_resolution_heures"] = round((t["date_resolution"] - d).total_seconds() / 3600, 1)
    tck_rows.append(t)
tickets_support = pd.DataFrame(tck_rows).sort_values("date_ouverture").reset_index(drop=True)
tickets_support["ticket_id"] = [f"TCK{i+1:05d}" for i in range(len(tickets_support))]
late = tickets_support.date_resolution > CUTOFF
tickets_support.loc[late, ["date_resolution", "delai_resolution_heures", "note_satisfaction"]] = [pd.NaT, np.nan, np.nan]
tickets_support.loc[late, "statut_ticket"] = "ouvert"

# ---------------------------------------------------------------- Dépenses marketing quotidiennes
dep_rows = []
cmp_of_reward = campagnes[campagnes.canal_id == "CAN04"].campagne_id.iloc[0]
reward_by_day = {}
fac_rem = factures[factures.motif_remise == "mois_offert_parrainage"]
for f in fac_rem.itertuples():
    reward_by_day[f.date_emission.normalize()] = reward_by_day.get(f.date_emission.normalize(), 0) + f.remise_ht
pros_day = prospects.assign(j=prospects.date_contact.dt.normalize()).groupby(["campagne_id", "j"]).size().to_dict()
for c in campagnes.itertuples():
    days = pd.date_range(c.date_debut, min(c.date_fin, END), freq="D")
    if len(days) == 0:
        continue
    if c.canal_id in ("CAN01", "CAN02"):
        w = rng.gamma(4, 1, len(days)); w /= w.sum()
        spend = c.budget_prevu * w * rng.uniform(0.9, 1.05)
        cpm = 2.2 if c.canal_id == "CAN01" else 1.1
        impr = np.round(spend / cpm * 1000 * rng.uniform(0.8, 1.2, len(days))).astype(int)
        ctr = 0.012 if c.canal_id == "CAN01" else 0.021
        clics = rng.binomial(impr, ctr)
    elif c.canal_id == "CAN03":
        act = rng.random(len(days)) < 0.06
        spend = np.where(act, rng.uniform(15, 35, len(days)), 0.0)
        impr = np.zeros(len(days), int); clics = np.zeros(len(days), int)
    elif c.canal_id == "CAN05":
        spend = np.full(len(days), c.budget_prevu / len(days)); impr = np.zeros(len(days), int); clics = np.zeros(len(days), int)
    else:
        spend = np.array([reward_by_day.get(d, 0.0) for d in days]); impr = np.zeros(len(days), int); clics = np.zeros(len(days), int)
    for i, d in enumerate(days):
        npros = pros_day.get((c.campagne_id, d), 0)
        if spend[i] == 0 and npros == 0 and c.canal_id in ("CAN03", "CAN04"):
            continue
        dep_rows.append(dict(campagne_id=c.campagne_id, date=d, depense_ttc=round(float(spend[i]), 3),
                             impressions=int(impr[i]) if c.canal_id in ("CAN01", "CAN02") else None,
                             clics=int(clics[i]) if c.canal_id in ("CAN01", "CAN02") else None, nb_prospects=int(npros)))
marketing_depenses = pd.DataFrame(dep_rows)
marketing_depenses.insert(0, "depense_id", [f"DEP{i+1:05d}" for i in range(len(marketing_depenses))])
campagnes["budget_prevu"] = np.where(campagnes.canal_id == "CAN04", np.nan, campagnes.budget_prevu)

print(f"[part2] abonnements={len(abonnements)} résiliations={etab.date_resiliation.notna().sum()} factures={len(factures)} "
      f"paiements={len(paiements)} tickets={len(tickets_support)} dépenses={len(marketing_depenses)}")
