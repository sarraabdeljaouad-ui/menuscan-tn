# -*- coding: utf-8 -*-
"""Maquettes corrigées (D-55 : publiées, donc corrigées). Mêmes écrans que les maquettes d'origine, avec les règles R1 à R9
et les décisions D-59, D-61, D-65 appliquées. Chiffres fictifs, recalculés ici pour rester cohérents entre eux et avec
les cinq maquettes complémentaires (même café, même période de 30 jours, mêmes prix)."""
from generer import GERANT, SUCCES, dt, fr, kpis, rendre

# ---------------------------------------------------------------- Gérant 2 · Tableau de bord (D-65)
CA, CMD, SESS = 23425.0, 1446, 2410
ETAPES = [("Sessions (scan du QR)", SESS), ("Article consulté", 2087), ("Panier rempli", 1639), ("Commande envoyée", CMD)]
assert round(100 * CMD / SESS, 1) == 60.0
HEAT = {"Lun": [2, 1, 3, 2, 1, 2, 3, 1], "Mar": [2, 1, 3, 2, 1, 2, 3, 1], "Mer": [2, 1, 3, 2, 1, 2, 3, 2], "Jeu": [2, 1, 3, 2, 1, 3, 3, 2],
        "Ven": [2, 1, 2, 2, 1, 3, 4, 3], "Sam": [3, 2, 3, 3, 2, 4, 5, 4], "Dim": [3, 3, 4, 3, 2, 3, 4, 2]}
TEINTE = ["#EFF4FF", "#DBE7FF", "#BFD4FD", "#93B5FB", "#3B82F6", "#1D4ED8"]
heat = ('<table style="border-collapse:separate;border-spacing:5px;font-size:13px"><tr><td></td>' + "".join(
    f'<td style="color:#475569;text-align:center;border:none;padding:0">{h}h</td>' for h in range(8, 24, 2)) + "</tr>" + "".join(
    f'<tr><td style="color:#475569;border:none;padding:0 8px 0 0">{j}</td>' + "".join(
        f'<td style="background:{TEINTE[v]};width:62px;height:30px;border-radius:6px;border:none;padding:0"></td>' for v in vals) + "</tr>"
    for j, vals in HEAT.items()) + "</table>")
entonnoir = "".join(
    f'<div style="margin-bottom:14px"><div style="display:flex;justify-content:space-between;font-size:15px"><b>{n}</b>'
    f'<span style="color:#475569">{fr(v)} · {fr(100 * v / SESS, 1)} %</span></div>'
    f'<div style="background:#EEF2F8;border-radius:999px;height:16px;margin-top:6px"><div style="width:{100 * v / SESS:.1f}%;background:#1D4ED8;height:16px;border-radius:999px"></div></div></div>'
    for n, v in ETAPES)
perte = 2087 - 1639
tdb = (
    '<div style="display:flex;justify-content:space-between;align-items:flex-end"><div><h1>Tableau de bord</h1>'
    '<div class="meta">Remplace la page « Vue 360 restaurant » (D-65) : ses éléments vont dans le tableau de bord existant. '
    'Café El Medina · samedi 12 décembre · 20:14</div></div><span class="btn" style="background:#DCFCE7;border-color:#DCFCE7;color:#166534">● Commandes ouvertes</span></div>'
    '<div style="background:#0F172A;color:#fff;border-radius:18px;padding:18px 24px;margin-top:20px;display:flex;gap:40px;font-size:17px">'
    '<span style="color:#86EFAC;font-weight:700">● EN DIRECT</span><span><b style="font-size:22px">9/14</b> tables occupées</span>'
    '<span><b style="font-size:22px">6</b> commandes en cuisine</span><span><b style="font-size:22px">14 min</b> préparation moyenne</span>'
    '<span style="color:#FCD34D"><b style="font-size:22px">1</b> appel en attente</span></div>'
    '<div style="margin-top:18px"><span class="pill">Aujourd\'hui</span><span class="pill on">30 jours</span><span class="pill">Ramadan</span>'
    '<span class="meta" style="margin-left:10px">du 13/11 au 12/12/2026 · le filtre « Été » n\'apparaît que s\'il a des données (D-60)</span></div>'
    + kpis([("Chiffre d'affaires", f"{fr(CA)} DT", "+6 % vs période précédente", "#15803D"), ("Commandes", fr(CMD), "+4 %", "#15803D"),
            ("Panier moyen (K14)", dt(CA / CMD), "+0,800 DT", "#15803D"), ("Taux de commande (K13)", f"{fr(100 * CMD / SESS, 1)} %", "sessions avec commande", None),
            ("Délai de service", "14 min", "+2 min", "#B91C1C"), ("Note des clients", "4,4 / 5", "212 avis", None)], 6).replace('<div class="kpis"', '<div class="kpis k6"')
    + '<div class="grille2" style="grid-template-columns:1fr 1fr"><div class="carte"><div class="h2">Parcours client (K20)</div>' + entonnoir
    + f'<div style="background:#FFF7ED;color:#9A3412;border-radius:12px;padding:12px 14px;font-size:14px">Plus grosse perte : article consulté sans ajout au panier '
    f'({perte} sessions). Les commandes prises par le serveur sont exclues.</div></div>'
    '<div class="carte"><div class="h2">Affluence par jour et heure (TB-7)</div>' + heat
    + '<div class="note">Plus foncé = plus de commandes. Pic : samedi 20 h.</div></div></div>'
    '<div class="grille2" style="grid-template-columns:1.3fr 1fr"><div class="carte"><div class="h2">À regarder cette semaine</div>' + "".join(
        f'<div style="padding:12px 0;border-bottom:1px solid #EEF2F8;font-size:15px">{x}</div>' for x in [
            'Kafteji : en rupture 9 jours sur 30 ; hors rupture, il reste peu commandé. <span class="lien">Voir l\'ingénierie de menu</span>',
            'Samedi soir : préparation à 22 min, contre 14 min en moyenne.',
            'Ramadan 2027 : aucune carte ftour programmée. Les dates se saisissent dans Menu (D-68).'])
    + '</div><div class="carte"><div class="h2">Prise en charge des appels</div>' + "".join(
        f'<div style="display:flex;justify-content:space-between;padding:12px 0;border-bottom:1px solid #EEF2F8;font-size:15px"><span>{a}</span><b>{b}</b></div>'
        for a, b in [("Délai moyen avant prise en charge", "1 min 50"), ("Appels pris en moins de 3 min", "91 %"), ("Appels sur 30 jours", "350"),
                     ("En attente maintenant", "1 (table 7)")])
    + '<div class="note">Mesuré sur les appels faits dans l\'application, sans détail par serveur (D-59).</div></div></div>'
    '<div class="note" style="margin-top:16px">Plus bas, inchangés : commandes en direct, meilleures ventes et plan de salle.</div>')

# ---------------------------------------------------------------- Gérant 3 · Ingénierie de menu (règle exacte de K22, D-61)
JOURS = 30
ART = [("Ojja merguez", 1900, 290, 0, 7.8), ("Lablabi", 1600, 310, 0, 4.6), ("Kafteji", 1480, 60, 9, 4.9), ("Capucin", 2000, 610, 0, 1.9),
       ("Thé aux pignons", 1500, 350, 0, 2.9), ("Brik à l'œuf", 1200, 280, 0, 2.4), ("Makroudh", 700, 90, 0, 2.1)]
lignes = []
for n, vues, q, rupt, m in ART:
    q_eq = q * JOURS / (JOURS - rupt)  # R3 : popularité sur les jours où le plat était disponible
    lignes.append(dict(n=n, vues=vues, q=q, rupt=rupt, q_eq=q_eq, m=m))
seuil_pop = 0.7 * sum(l["q_eq"] for l in lignes) / len(lignes)           # K22 : part >= 0,7 / nombre de plats
seuil_marge = sum(l["q"] * l["m"] for l in lignes) / sum(l["q"] for l in lignes)  # K22 : marge unitaire >= marge moyenne pondérée
ACTIONS = {"Vedette": ("Garder en tête du menu", "#1D4ED8"), "Cheval de labour": ("Hausse de prix légère ou formule", "#15803D"),
           "Énigme": ("Revoir photo, nom, position", "#7C3AED"), "Poids mort": ("Retravailler ou retirer", "#C2410C")}
for l in lignes:
    pop, rent = l["q_eq"] >= seuil_pop, l["m"] >= seuil_marge
    l["c"] = "Vedette" if pop and rent else "Cheval de labour" if pop else "Énigme" if rent else "Poids mort"
assert [l["c"] for l in lignes] == ["Vedette", "Vedette", "Énigme", "Cheval de labour", "Cheval de labour", "Cheval de labour", "Poids mort"]
W, H, X0, Y0 = 730, 440, 60, 20
xmax, ymax = 760, 8.5
X = lambda q: X0 + q / xmax * (W - X0 - 20)
Y = lambda m: Y0 + (1 - m / ymax) * (H - Y0 - 40)
points = "".join(
    f'<circle cx="{X(l["q_eq"]):.0f}" cy="{Y(l["m"]):.0f}" r="9" fill="{ACTIONS[l["c"]][1]}"/>'
    f'<text x="{X(l["q_eq"]) + 14:.0f}" y="{Y(l["m"]) + 5:.0f}" font-size="15" font-family="Inter" font-weight="600" fill="#0F172A">{l["n"]}</text>' for l in lignes)
svg = (f'<svg width="{W}" height="{H}"><line x1="{X0}" x2="{X0}" y1="{Y0}" y2="{H - 40}" stroke="#94A3B8"/>'
       f'<line x1="{X0}" x2="{W - 20}" y1="{H - 40}" y2="{H - 40}" stroke="#94A3B8"/>'
       f'<line x1="{X(seuil_pop):.0f}" x2="{X(seuil_pop):.0f}" y1="{Y0}" y2="{H - 40}" stroke="#94A3B8" stroke-dasharray="5 5"/>'
       f'<line x1="{X0}" x2="{W - 20}" y1="{Y(seuil_marge):.0f}" y2="{Y(seuil_marge):.0f}" stroke="#94A3B8" stroke-dasharray="5 5"/>'
       f'<text x="{X0 + 8}" y="{Y0 + 14}" font-size="13" font-weight="700" fill="#7C3AED" font-family="Inter">ÉNIGMES</text>'
       f'<text x="{W - 30}" y="{Y0 + 14}" font-size="13" font-weight="700" fill="#1D4ED8" font-family="Inter" text-anchor="end">VEDETTES</text>'
       f'<text x="{X0 + 8}" y="{H - 50}" font-size="13" font-weight="700" fill="#C2410C" font-family="Inter">POIDS MORTS</text>'
       f'<text x="{W - 30}" y="{H - 50}" font-size="13" font-weight="700" fill="#15803D" font-family="Inter" text-anchor="end">CHEVAUX DE LABOUR</text>'
       f'<text x="{W - 20}" y="{H - 14}" font-size="13" fill="#475569" font-family="Inter" text-anchor="end">Commandes sur 30 jours (jours de rupture exclus) →</text>'
       f'<text x="18" y="{Y0 + 200}" font-size="13" fill="#475569" font-family="Inter" transform="rotate(-90 18 {Y0 + 200})">Marge unitaire (DT) →</text>'
       + points + "</svg>")
ing = (
    '<h1>Ingénierie de menu <span class="badge" style="background:#EDE9FE;color:#5B21B6;font-size:14px;vertical-align:middle">Formule Pro</span></h1>'
    '<div class="meta">Nouveau dans l\'app. Règle exacte de K22 (Power BI TB-6), calculée par dbt avec le coût saisi par le gérant (D-61, D-66).</div>'
    '<div class="grille2" style="grid-template-columns:1fr 300px"><div class="carte">' + svg
    + f'<div class="note">Lignes pointillées : 70 % de la popularité moyenne ({fr(seuil_pop)} commandes) et marge moyenne pondérée ({dt(seuil_marge)}), '
    'comme K22. Popularité du Kafteji calculée sur ses 21 jours disponibles.</div></div><div style="display:flex;flex-direction:column;gap:12px">' + "".join(
        f'<div class="carte" style="flex:1;display:flex;flex-direction:column;justify-content:center;border-left:6px solid {c}"><div class="h2" style="color:{c};margin-bottom:4px">{k}s</div>'
        f'<div style="font-size:14px;color:#475569">{a}.</div></div>'.replace("Cheval de labours", "Chevaux de labour").replace("Poids morts", "Poids morts")
        for k, (a, c) in ACTIONS.items())
    + '</div></div>'
    '<div class="bandeau" style="background:#fff;border:1px solid #E2E8F5;gap:32px;font-size:15px;justify-content:flex-start">'
    '<span><b>Hors saison sur la période :</b> Jus de fraise (visible de mars à juin), jugé en saison avec K23.</span>'
    '<span style="white-space:nowrap"><b>Sans coût saisi :</b> Bambalouni, listé à part.</span>'
    '<span class="lien" style="white-space:nowrap;margin-left:auto">Saisir dans Menu →</span></div>'
    '<div class="carte" style="margin-top:18px;padding:0;overflow:hidden"><table><tr><th>Article</th><th class="n">Vues fiche</th><th class="n">Commandes</th>'
    '<th class="n">Jours en rupture</th><th class="n">Vue → commande</th><th class="n">Marge unitaire</th><th>Classe</th><th>Action suggérée</th></tr>' + "".join(
        f'<tr><td><b>{l["n"]}</b></td><td class="n">{fr(l["vues"])}</td><td class="n">{fr(l["q"])}</td><td class="n">{l["rupt"] or "–"}</td>'
        f'<td class="n">{fr(100 * l["q"] / l["vues"])} %</td><td class="n">{dt(l["m"])}</td>'
        f'<td style="color:{ACTIONS[l["c"]][1]};font-weight:600">{l["c"]}</td><td>{ACTIONS[l["c"]][0]}</td></tr>' for l in lignes)
    + '</table></div>')

# ---------------------------------------------------------------- Succès client 1 · Vue 360 établissement (R1 : K12 cohérent)
USAGE = [("Juil.", 38), ("Août", 35), ("Sept.", 30), ("Oct.", 24), ("Nov.", 17), ("Déc.", 11)]
TABLES_JOURS = 8 * 184
K12 = sum(v for _, v in USAGE) / TABLES_JOURS
assert round(K12, 3) == 0.105
barres = "".join(
    f'<div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:6px">'
    f'<div style="font-size:13px;color:#475569">{v}</div><div style="width:70%;height:{round(170 * v / 38)}px;background:#1D4ED8;border-radius:6px 6px 0 0"></div>'
    f'<div style="font-size:13px;color:#475569">{m}</div></div>' for m, v in USAGE)
HISTO = [("02/12/2026", "Ticket", "#B91C1C", "Ticket impression des QR codes · en cours"),
         ("20/11/2026", "Facture", "#B91C1C", "Facture payée avec 19 jours de retard"),
         ("04/11/2026", "Ticket", "#B91C1C", "Ticket bug de l'application · résolu en 31 h · note 2/5"),
         ("15/10/2026", "Formule", "#1D4ED8", "Passage Essentiel → Commande"),
         ("12/03/2025", "Signature", "#15803D", "Signature · canal : Terrain")]
v360 = (
    '<div class="lien" style="color:#0F172A">← Établissements à risque</div>'
    '<div class="carte" style="margin-top:14px;padding:12px 16px;font-size:15px">Café Zitouna · Sfax (ETB0142) · alerte ▾</div>'
    '<div style="display:flex;justify-content:space-between;align-items:center;margin-top:18px;gap:20px"><div><h1>Café Zitouna · Sfax</h1>'
    '<div class="meta">Formule Commande (35 DT HT par mois, facturation mensuelle) · client depuis mars 2025 · gérant : Karim · 8 tables</div></div>'
    '<div style="background:#FEF3C7;border:1px solid #FCD34D;border-radius:18px;padding:14px 20px;min-width:330px">'
    '<div style="font-size:12px;font-weight:700;color:#92400E;letter-spacing:.04em">ALERTE · 10 % LES PLUS À RISQUE</div>'
    '<div style="font-family:PJS;font-weight:800;font-size:32px;color:#422006">18,0 % de risque</div>'
    '<div style="font-size:13px;color:#92400E">de résiliation le mois prochain (K19)</div></div></div>'
    '<div class="carte" style="margin-top:16px"><div class="h2">Ce qui augmente le risque (modèle)</div>' + "".join(
        f'<span class="badge" style="background:#FFEDD5;color:#9A3412;font-size:14px;padding:7px 14px;margin-right:8px">{i}. {f}</span>'
        for i, f in enumerate(["Usage du menu", "Retards de paiement", "Satisfaction support"], 1)) + '</div>'
    + kpis([("Sessions par table et par jour (K12)", fr(K12, 3), "parc : 0,133", "#B91C1C"), ("Taux de commande (K13)", "41,0 %", "formule Commande : 59,6 %", "#B91C1C"),
            ("Factures payées en retard (K17)", "3 sur 6", "1 impayée", "#B91C1C"), ("Support (K18)", "2,5 / 5", "4 tickets · résolution 31 h", "#B91C1C")], 4)
    + '<div class="note">Indicateurs du 01/07/2026 au 31/12/2026 (6 mois), calculés par l\'entrepôt comme dans Power BI. '
    f'K12 = {sum(v for _, v in USAGE)} sessions pour 8 tables × 184 jours. En rouge : moins bien que le parc.</div>'
    '<div class="grille2"><div class="carte"><div class="h2">Usage du menu, 6 derniers mois</div>'
    f'<div style="display:flex;align-items:flex-end;gap:8px;height:220px;border-bottom:1px solid #E2E8F5">{barres}</div>'
    '<div class="note">Sessions par mois (scans du QR). Baisse de 71 % entre juillet et décembre.</div></div>'
    '<div class="carte"><div class="h2">Historique</div>' + "".join(
        f'<div style="display:grid;grid-template-columns:110px 90px 1fr;gap:8px;padding:11px 0;border-bottom:1px solid #EEF2F8;font-size:14px">'
        f'<span style="color:#475569">{d}</span><b style="color:{c}">{t}</b><span>{x}</span></div>' for d, t, c, x in HISTO)
    + '<div class="note">Tout l\'historique (9 événements) ▸</div></div></div>'
    '<div class="carte" style="margin-top:18px;display:flex;justify-content:space-between;align-items:center;gap:20px"><div><div class="h2" style="margin-bottom:4px">Que faire ?</div>'
    '<div style="color:#475569;font-size:14px">Premier facteur sur lequel l\'appel peut agir : <b>Usage du menu</b>. Proposer une séance de prise en main, '
    'vérifier l\'état et l\'emplacement des QR codes, rappeler les fonctions utiles au service. Ne jamais dire au gérant qu\'il « va résilier ».</div></div>'
    '<div style="display:flex;gap:10px"><span class="btn">Noter un contact</span><span class="btn p">Procédure de contact</span></div></div>'
    '<div class="carte" style="margin-top:18px;padding:0;overflow:hidden"><div class="h2" style="padding:18px 20px 0">Journal des contacts</div>'
    '<table><tr><th>Date</th><th>Canal</th><th>Joint</th><th>Suite donnée</th><th>Transmis à</th><th>Prochaine action</th><th class="n">Score au contact</th></tr>'
    '<tr><td>07/12/2026 10:12</td><td>Téléphone</td><td>non</td><td>Message laissé au café, rappel prévu</td><td>–</td><td>14/12/2026</td><td class="n">18,0 %</td></tr>'
    '</table></div>')

# ---------------------------------------------------------------- Serveur 1 · Service (R5, D-58)
SERVEUR = ("Café El Medina", "Serveur · Équipe", [("Service", ["Service", "Menu"])])
ETATS = {"appel": ("#F59E0B", "#422006"), "commande": ("#1D4ED8", "#FFFFFF"), "encaisser": ("#EDE9FE", "#5B21B6"),
         "menu": ("#DBE7FF", "#1E3A8A"), "libre": ("#F1F5F9", "#475569")}
PLAN = [("T1", "encaisser", "À encaisser · 25,000 DT"), ("T2", "libre", "Libre"), ("T3", "appel", "Addition (espèces)"),
        ("T4", "commande", "Commande · 3 min"), ("T5", "commande", "Nouvelle · à accepter"), ("T6", "libre", "Libre"),
        ("T7", "appel", "Appel serveur"), ("T8", "encaisser", "À encaisser · 41,500 DT"), ("T9", "menu", "Menu ouvert"),
        ("T10", "commande", "Commande · 7 min"), ("T11", "commande", "Commande · 11 min"), ("T12", "commande", "Prête · à servir"),
        ("T13", "libre", "Libre"), ("T14", "menu", "Menu ouvert")]
assert sum(1 for _, e, _ in PLAN if e != "libre") == 11
cases = "".join(
    f'<div style="background:{ETATS[e][0]};color:{ETATS[e][1]};border-radius:16px;padding:14px;height:118px;display:flex;flex-direction:column;'
    f'justify-content:space-between;{"border:2px dashed #CBD5E1;" if e == "libre" else ""}"><b style="font-family:PJS;font-size:28px">{t}</b>'
    f'<span style="font-size:14px;font-weight:600">{x}</span></div>' for t, e, x in PLAN)
legende = "".join(f'<span style="display:inline-flex;align-items:center;gap:6px;margin-right:16px;font-size:14px">'
                  f'<span style="width:16px;height:16px;border-radius:4px;background:{ETATS[k][0]};border:1px solid #94A3B8;display:inline-block"></span>{n}</span>'
                  for k, n in [("appel", "Appel"), ("commande", "Commande en cours"), ("encaisser", "Servi, à encaisser"), ("menu", "Menu ouvert"), ("libre", "Libre")])
FILE = [("APPEL", "#C2410C", "il y a 2 min", "Table 7 appelle un serveur", "J'y vais", "#F59E0B", "#422006"),
        ("ADDITION", "#C2410C", "il y a 4 min", "Table 3 : addition, paiement en espèces", "Préparer l'addition", "#F59E0B", "#422006"),
        ("À SERVIR", "#1D4ED8", "il y a 1 min", "Table 12 : 3 plats prêts au passe", "Marquer servi", "#1D4ED8", "#fff"),
        ("NOUVELLE COMMANDE", "#1D4ED8", "à l'instant", "Table 5 : 6 articles, 31,500 DT", "Accepter", "#EFF4FF", "#1D4ED8"),
        ("À VÉRIFIER", "#5B21B6", "servie il y a 24 min", "Table 8 : 41,500 DT non encaissés", "Ouvrir la table", "#EDE9FE", "#5B21B6")]
fil = "".join(
    f'<div class="carte" style="border:1px solid #E2E8F5;margin-bottom:12px;padding:16px"><div style="display:flex;justify-content:space-between;font-size:13px">'
    f'<b style="color:{c}">{t}</b><span style="color:#475569">{q}</span></div><div style="font-size:16px;font-weight:600;margin:8px 0 12px">{x}</div>'
    f'<div style="background:{bg};color:{fg};border-radius:12px;text-align:center;padding:13px;font-weight:700">{b}</div></div>'
    for t, c, q, x, b, bg, fg in FILE)
srv = (
    '<div style="display:flex;justify-content:space-between;align-items:center"><div><h1 style="font-size:34px">Salle et terrasse</h1>'
    '<div class="meta">Amélioré : file « À faire maintenant » à côté du plan · mis à jour toutes les 10 secondes</div></div>'
    '<span class="badge" style="background:#DCFCE7;color:#166534;font-size:14px;padding:8px 14px">Commandes ouvertes</span></div>'
    f'<div style="margin-top:16px">{legende}</div>'
    '<div style="display:grid;grid-template-columns:1fr 330px;gap:18px;margin-top:14px">'
    f'<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;align-content:start">{cases}</div>'
    '<div class="carte" style="background:#fff"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">'
    '<div class="h2" style="margin:0">À faire maintenant</div><span style="background:#EA580C;color:#fff;border-radius:999px;padding:3px 11px;font-weight:700">5</span></div>'
    + fil + '<div class="note">« À vérifier » : table servie et non encaissée depuis plus de 20 minutes (seuil réglable par le gérant, D-58). '
    'T1 est servie depuis 9 minutes : elle n\'y est pas encore.</div></div></div>')

# ---------------------------------------------------------------- Serveur 2 · Table (R5, R6)
LIGNES = [(2, "Lablabi", "Un sans harissa", 6.5), (1, "Kafteji", "", 8.0), (2, "Thé aux pignons", "Peu sucré", 4.0), (1, "Capucin", "", 2.5)]
total = sum(q * p for q, _, _, p in LIGNES)
unites = sum(q for q, *_ in LIGNES)
assert total == 31.5 and unites == 6
tab = (
    '<div style="display:flex;justify-content:space-between;align-items:center"><div><h1 style="font-size:34px">Table 5</h1>'
    f'<div class="meta">4 couverts · ouverte à 13:41 · commandée par QR · {unites} articles</div></div>'
    '<span class="btn">Transférer de table <span class="badge" style="background:#1D4ED8;color:#fff">Nouveau</span></span></div>'
    '<div style="display:grid;grid-template-columns:1.25fr 1fr;gap:18px;margin-top:18px">'
    '<div class="carte"><div style="display:flex;justify-content:space-between;align-items:center"><div class="h2" style="margin:0">Commande en cours</div>'
    '<span class="badge" style="background:#FFEDD5;color:#9A3412;font-size:13px">Nouvelle · à accepter</span></div>' + "".join(
        f'<div style="display:flex;align-items:center;gap:14px;padding:14px 0;border-bottom:1px solid #EEF2F8"><b style="font-size:18px;width:34px">{q}×</b>'
        f'<div style="flex:1"><div style="font-size:16px;font-weight:600">{n}</div><div style="color:#475569;font-size:14px">{o}</div></div>'
        f'<span style="font-size:16px">{dt(q * p)}</span><span class="btn" style="min-height:44px;padding:8px 12px">✎</span></div>' for q, n, o, p in LIGNES)
    + '<div style="border:1px dashed #CBD5E1;border-radius:12px;padding:13px;text-align:center;font-weight:600;margin-top:14px">+ Prendre une commande pour le client</div>'
    '<div style="display:flex;gap:12px;margin-top:16px"><span class="btn" style="flex:1;justify-content:center">Annuler</span>'
    '<span class="btn p" style="flex:2;justify-content:center">Accepter</span></div></div>'
    '<div class="carte"><div class="h2">Addition</div>'
    f'<div style="display:flex;justify-content:space-between;color:#475569;padding:6px 0"><span>Déjà servi</span><span>0,000 DT</span></div>'
    f'<div style="display:flex;justify-content:space-between;color:#475569;padding:6px 0;border-bottom:1px solid #E2E8F5"><span>Commande en cours</span><span>{dt(total)}</span></div>'
    f'<div style="display:flex;justify-content:space-between;font-family:PJS;font-weight:800;font-size:26px;padding:12px 0"><span>Total</span><span>{dt(total)}</span></div>'
    '<div style="font-weight:700;margin-top:8px">Partager l\'addition <span class="badge" style="background:#1D4ED8;color:#fff">Nouveau</span></div>'
    '<div style="display:flex;gap:8px;margin:10px 0 18px"><span class="btn" style="flex:1;justify-content:center;border:2px solid #1D4ED8;color:#1D4ED8">Un seul</span>'
    '<span class="btn" style="flex:1;justify-content:center">Par personne</span><span class="btn" style="flex:1;justify-content:center">Par article</span></div>'
    '<div style="font-weight:700">Mode de règlement <span style="font-weight:400;color:#475569">(espèces annoncé par le client, présélectionné)</span></div>'
    '<div style="display:flex;gap:8px;margin:10px 0 18px"><span class="btn" style="flex:1;justify-content:center;background:#1D4ED8;color:#fff;border-color:#1D4ED8">Espèces</span>'
    '<span class="btn" style="flex:1;justify-content:center">Carte</span><span class="btn" style="flex:1;justify-content:center">Ticket resto</span></div>'
    '<div style="background:#0F172A;color:#fff;border-radius:12px;text-align:center;padding:15px;font-weight:700">Encaisser et libérer la table</div></div></div>')

rendre([("Gerant 2 - Tableau de bord", GERANT, "Tableau de bord", tdb),
        ("Gerant 3 - Ingenierie de menu", GERANT, "Ingénierie de menu", ing),
        ("Succes client 1 - Vue 360 etablissement", SUCCES, "Vue 360 établissement", v360),
        ("Serveur 1 - Service", SERVEUR, "Service", srv, 1180),
        ("Serveur 2 - Table", SERVEUR, "Service", tab, 1180)])
print(f"K22 : seuil popularité {seuil_pop:.1f}, seuil marge {seuil_marge:.3f}")
