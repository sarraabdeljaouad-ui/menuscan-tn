# -*- coding: utf-8 -*-
"""Cinq maquettes complémentaires MenuScan TN, dans le style des maquettes des plateformes (13/12/2026).
Pages existantes sans maquette : Activité des tables, Clôture de la journée, Tables et QR codes, Plats recommandés,
Pilotage ML. Chiffres fictifs mais cohérents entre eux (sommes, moyennes et marges recalculées ici)."""
import base64
import io
import random
from pathlib import Path

import qrcode
from playwright.sync_api import sync_playwright

ICI = Path(__file__).resolve().parent
SORTIE = ICI / "png"
SORTIE.mkdir(exist_ok=True)
random.seed(2027)


def fonte(nom):
    return base64.b64encode((ICI / "fonts" / nom).read_bytes()).decode()


def fr(x, d=0):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def dt(x):
    return f"{fr(x, 3)} DT"


CSS = f"""
@font-face {{ font-family: 'PJS'; font-weight: 700; src: url(data:font/woff2;base64,{fonte('plus-jakarta-sans-latin-700-normal.woff2')}); }}
@font-face {{ font-family: 'PJS'; font-weight: 800; src: url(data:font/woff2;base64,{fonte('plus-jakarta-sans-latin-800-normal.woff2')}); }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: Inter, sans-serif; color: #0F172A; background: #F3F6FC; width: 1440px; }}
.app {{ display: flex; min-height: 100vh; }}
.side {{ width: 248px; background: #1E3A8A; color: #fff; padding: 28px 16px; flex: none; }}
.side .nom {{ font-family: PJS; font-weight: 800; font-size: 24px; padding: 0 10px; }}
.side .sous {{ color: #C7D7F5; font-size: 14px; padding: 4px 10px 0; }}
.side .sec {{ color: #A9BEEB; font-size: 12px; letter-spacing: .12em; margin: 30px 10px 10px; text-transform: uppercase; }}
.side .it {{ font-size: 16px; padding: 11px 12px; border-radius: 12px; margin-bottom: 4px; }}
.side .it.on {{ background: #fff; color: #1E3A8A; font-weight: 600; }}
.main {{ flex: 1; padding: 40px 44px 48px; }}
h1 {{ font-family: PJS; font-weight: 800; font-size: 40px; letter-spacing: -.01em; }}
.meta {{ color: #475569; font-size: 15px; margin-top: 6px; }}
.carte {{ background: #fff; border-radius: 18px; padding: 20px 22px; box-shadow: 0 1px 3px rgba(15,23,42,.06); }}
.kpis {{ display: grid; gap: 14px; margin-top: 22px; }}
.kpi .l {{ color: #475569; font-size: 14px; }}
.kpi .v {{ font-family: PJS; font-weight: 800; font-size: 30px; color: #1E3A8A; margin-top: 6px; }}
.k6 .kpi .v {{ font-size: 24px; }}
.kpi .s {{ font-size: 13px; color: #475569; margin-top: 4px; }}
.h2 {{ font-family: PJS; font-weight: 800; font-size: 20px; margin-bottom: 12px; }}
table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
th {{ text-align: left; color: #475569; font-weight: 600; padding: 12px 12px; background: #F8FAFD; border-bottom: 1px solid #E2E8F5; }}
td {{ padding: 12px 12px; border-bottom: 1px solid #EEF2F8; }}
th.n, td.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
tr.sel td {{ background: #EFF4FF; }}
.pill {{ display: inline-block; border-radius: 999px; padding: 8px 16px; font-size: 14px; border: 1px solid #D5DEEF; background: #fff; margin-right: 6px; }}
.pill.on {{ background: #0F172A; color: #fff; border-color: #0F172A; font-weight: 600; }}
.badge {{ display: inline-block; border-radius: 999px; padding: 3px 10px; font-size: 12px; font-weight: 700; }}
.btn {{ white-space: nowrap; display: inline-flex; align-items: center; gap: 8px; border-radius: 12px; padding: 12px 18px; font-weight: 600; font-size: 15px; border: 1px solid #D5DEEF; background: #fff; min-height: 46px; }}
.btn.p {{ background: #1D4ED8; color: #fff; border-color: #1D4ED8; }}
.grille2 {{ display: grid; grid-template-columns: 1.35fr 1fr; gap: 18px; margin-top: 18px; }}
.note {{ color: #475569; font-size: 13px; margin-top: 10px; }}
.bandeau {{ border-radius: 16px; padding: 14px 18px; margin-top: 18px; display: flex; justify-content: space-between; align-items: center; }}
.lien {{ color: #1D4ED8; font-weight: 600; }}
"""

GERANT = ("Café El Medina", "Pro · Gérant", [
    ("Opérations (existe)", ["Tableau de bord", "Menu", "Activité des tables", "Clôture de la journée", "Tables et QR codes"]),
    ("Analyses (Pro)", ["Ingénierie de menu", "Plats recommandés"])])
SUCCES = ("MenuScan TN", "Succès client · succes.client", [
    ("Suivi des établissements", ["Établissements à risque", "Vue 360 établissement", "Pilotage ML"])])


def page(profil, actif, contenu, largeur=1440):
    nom, sous, sections = profil
    side = f'<div class="nom">{nom}</div><div class="sous">{sous}</div>'
    for titre, items in sections:
        side += f'<div class="sec">{titre}</div>' + "".join(
            f'<div class="it{" on" if i == actif else ""}">{i}</div>' for i in items)
    return (f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="app">'
            f'<style>body{{width:{largeur}px}}</style><div class="side">{side}</div><div class="main">{contenu}</div></div></body></html>')


def kpis(items, cols):
    return (f'<div class="kpis" style="grid-template-columns:repeat({cols},1fr)">' + "".join(
        f'<div class="carte kpi"><div class="l">{l}</div><div class="v">{v}</div><div class="s" style="color:{c or "#475569"}">{s}</div></div>'
        for l, v, s, c in items) + "</div>")


# ---------------------------------------------------------------- 1. Activité des tables (30 jours)
TABLES = [(f"T{i}", "Terrasse" if i > 10 else "Salle", 4 if i % 3 else 2) for i in range(1, 15)]
CA_TOTAL, CMD_TOTAL = 23425.0, 1446  # mêmes totaux que la maquette Gérant 2 (30 jours)
poids = [random.uniform(0.6, 1.4) for _ in TABLES]
cmd = [round(CMD_TOTAL * p / sum(poids)) for p in poids]
cmd[0] += CMD_TOTAL - sum(cmd)
ca = [round(CA_TOTAL * c / CMD_TOTAL * random.uniform(0.9, 1.1), 3) for c in cmd]
ca[0] = round(ca[0] + CA_TOTAL - sum(ca), 3)
lignes = []
for (t, z, cap), c, chiffre in zip(TABLES, cmd, ca):
    annul = random.randint(0, 3)
    visites = c + annul + random.randint(10, 30)
    lignes.append(dict(t=t, z=z, cap=cap, visites=visites, servies=c, annulees=annul, ca=chiffre, panier=chiffre / c,
                       delai=random.uniform(11.5, 17.5), appels=random.randint(8, 45), note=random.choice([4.1, 4.2, 4.3, 4.4, 4.5, 4.6]),
                       der=f"{random.randint(10, 12)}/12 {random.randint(12, 22)}:{random.randint(10, 59)}"))
lignes.sort(key=lambda r: -r["ca"])
assert abs(sum(r["ca"] for r in lignes) - CA_TOTAL) < 0.01 and sum(r["servies"] for r in lignes) == CMD_TOTAL
sel = next(r for r in lignes if r["t"] == "T5")
rows = "".join(
    f'<tr class="{"sel" if r is sel else ""}"><td><b>{r["t"]}</b></td><td>{r["z"]}</td><td class="n">{r["visites"]}</td><td class="n">{r["servies"]}</td>'
    f'<td class="n">{r["annulees"]}</td><td class="n">{fr(r["ca"], 3)}</td><td class="n">{fr(r["panier"], 3)}</td><td class="n">{fr(r["delai"], 1)}</td>'
    f'<td class="n">{r["appels"]}</td><td class="n">{fr(r["note"], 1)}</td><td>{r["der"]}</td></tr>' for r in lignes)
commandes_t5 = [("12/12 21:14", "Servie", "2 Lablabi · 1 Kafteji · 2 Thé aux pignons · 1 Capucin", 31.5),
                ("12/12 13:02", "Servie", "2 Ojja merguez · 2 Capucin", 29.0), ("11/12 20:40", "Servie", "3 Brik à l'œuf · 3 Thé aux pignons", 22.5),
                ("11/12 09:18", "Annulée", "1 Bambalouni · 1 Capucin", 4.0)]
act = (
    '<h1>Activité des tables</h1><div class="meta">Existe, remis au style des maquettes. Chiffre, visites et service table par table ; '
    'un clic sur une ligne ouvre l\'historique de la table.</div>'
    '<div style="margin-top:20px"><span class="pill">Aujourd\'hui</span><span class="pill">7 jours</span><span class="pill on">30 jours</span>'
    '<span class="pill">Ramadan</span><span class="pill">Période…</span><span class="meta" style="margin-left:10px">du 13/11 au 12/12/2026</span></div>'
    + kpis([("Chiffre servi", f"{fr(CA_TOTAL)} DT", "14 tables", None), ("Commandes servies", fr(CMD_TOTAL), f"{sum(r['annulees'] for r in lignes)} annulées", None),
            ("Panier moyen (K14)", dt(CA_TOTAL / CMD_TOTAL), "par commande servie", None),
            ("Table la plus active", lignes[0]["t"], f"{dt(lignes[0]['ca'])} · {lignes[0]['z'].lower()}", None)], 4)
    + '<div class="carte" style="margin-top:18px;padding:0;overflow:hidden"><div class="h2" style="padding:18px 20px 0">Tables</div>'
    '<table><tr><th>Table</th><th>Zone</th><th class="n">Visites</th><th class="n">Servies</th><th class="n">Annulées</th><th class="n">Chiffre (DT)</th>'
    '<th class="n">Panier (DT)</th><th class="n">Délai (min)</th><th class="n">Appels</th><th class="n">Note</th><th>Dernière commande</th></tr>'
    + rows + '</table></div>'
    f'<div class="carte" style="margin-top:18px"><div style="display:flex;justify-content:space-between;align-items:baseline">'
    f'<div class="h2">Table 5 · Salle · {sel["cap"]} places</div><span class="btn">Exporter en CSV</span></div>'
    f'<div style="margin-bottom:12px"><span class="pill on">Commandes</span><span class="pill">Appels ({sel["appels"]})</span><span class="pill">Avis</span></div>'
    '<table><tr><th>Heure</th><th>Statut</th><th>Articles</th><th class="n">Montant (DT)</th></tr>' + "".join(
        f'<tr><td>{h}</td><td><span class="badge" style="background:{"#DCFCE7;color:#166534" if s == "Servie" else "#FEE2E2;color:#991B1B"}">{s}</span></td>'
        f'<td>{a}</td><td class="n">{fr(m, 3)}</td></tr>' for h, s, a, m in commandes_t5) + '</table></div>')

# ---------------------------------------------------------------- 2. Clôture de la journée
# Prix et coûts de la maquette Gérant 1 ; thé et brik déduits des marges de la maquette Gérant 3.
ART = [("Ojja merguez", 12.0, 4.2, 16), ("Lablabi", 6.5, 1.9, 24), ("Kafteji", 8.0, 3.1, 10), ("Brik à l'œuf", 3.5, 1.1, 18),
       ("Thé aux pignons", 4.0, 1.1, 62), ("Capucin", 2.5, 0.6, 85), ("Makroudh", 3.0, 0.9, 12), ("Bambalouni", 1.5, None, 20)]
ventes = [(n, p, c, q, p * q, None if c is None else (p - c) * q) for n, p, c, q in ART]
chiffre = sum(v[4] for v in ventes)
servies, annulees = 64, 2
a_encaisser = 41.5
encaisse = chiffre - a_encaisser
modes = [("Espèces", 49, None), ("Carte bancaire", 10, 172.5), ("Ticket restaurant", 4, 46.0)]
modes[0] = ("Espèces", 49, round(encaisse - 172.5 - 46.0, 3))
assert sum(m[1] for m in modes) == servies - 1  # la commande de la table T8 reste à encaisser
marge_connue = sum(v[5] for v in ventes if v[5] is not None)
ca_connu = sum(v[4] for v in ventes if v[5] is not None)
clo = (
    '<div style="display:flex;justify-content:space-between;align-items:flex-end"><div><h1>Clôture de la journée</h1>'
    '<div class="meta">Existe, remis au style des maquettes. Bilan d\'une journée : encaissements, service et ventes par article.</div></div>'
    '<div style="display:flex;gap:10px"><span class="btn">Samedi 12/12/2026 ▾</span><span class="btn p">Exporter la clôture (CSV)</span></div></div>'
    + kpis([("Encaissé", dt(encaisse), f"{servies - 1} règlements", None), ("Chiffre servi", dt(chiffre), f"{servies} commandes servies", None),
            ("Panier moyen", dt(chiffre / servies), "par commande servie", None), ("Annulées", str(annulees), "rupture et erreur de saisie", None)], 4)
    + f'<div class="bandeau" style="background:#EDE9FE;color:#5B21B6"><span><b>1 table à encaisser :</b> T8 · {dt(a_encaisser)} servis à 22 h 41, non réglés.</span>'
    '<span class="lien" style="color:#5B21B6">Ouvrir la table →</span></div>'
    '<div class="grille2"><div class="carte"><div class="h2">Encaissements par mode de règlement</div>'
    '<table><tr><th>Mode</th><th class="n">Règlements</th><th class="n">Montant (DT)</th><th class="n">Part</th></tr>' + "".join(
        f'<tr><td>{m}</td><td class="n">{n}</td><td class="n">{fr(v, 3)}</td><td class="n">{fr(100 * v / encaisse, 1)} %</td></tr>' for m, n, v in modes)
    + f'<tr><td><b>Total</b></td><td class="n"><b>{servies - 1}</b></td><td class="n"><b>{fr(encaisse, 3)}</b></td><td class="n"><b>100,0 %</b></td></tr></table>'
    '<div class="note">« Encaissé » compte les règlements du jour ; « Chiffre servi » compte les commandes servies du jour, réglées ou non.</div></div>'
    '<div class="carte"><div class="h2">Service</div>' + "".join(
        f'<div style="display:flex;justify-content:space-between;padding:11px 0;border-bottom:1px solid #EEF2F8;font-size:15px"><span>{a}</span><b>{b}</b></div>'
        for a, b in [("Délai moyen de service", "13,6 min"), ("Appels", "37 · attente moyenne 1 min 50"), ("Avis", "11 · moyenne 4,5 / 5"),
                     ("Ruptures du jour", "Makroudh (à partir de 17 h)"), ("Commandes en cours à la clôture", "0")])
    + '</div></div>'
    '<div class="carte" style="margin-top:18px;padding:0;overflow:hidden"><div class="h2" style="padding:18px 20px 0">Ventes par article</div>'
    '<table><tr><th>Article</th><th class="n">Quantité</th><th class="n">Prix (DT)</th><th class="n">Chiffre (DT)</th><th class="n">Coût unitaire (DT)</th><th class="n">Marge (DT)</th></tr>'
    + "".join(f'<tr><td>{n}</td><td class="n">{q}</td><td class="n">{fr(p, 3)}</td><td class="n">{fr(ch, 3)}</td>'
              f'<td class="n">{"non saisi" if c is None else fr(c, 3)}</td><td class="n">{"–" if m is None else fr(m, 3)}</td></tr>'
              for n, p, c, q, ch, m in sorted(ventes, key=lambda v: -v[4]))
    + f'<tr><td><b>Total</b></td><td class="n"><b>{sum(v[3] for v in ventes)}</b></td><td></td><td class="n"><b>{fr(chiffre, 3)}</b></td><td></td>'
    f'<td class="n"><b>{fr(marge_connue, 3)}</b></td></tr></table>'
    f'<div class="note" style="padding:0 20px 18px">Marge sur {len([v for v in ventes if v[5] is not None])} articles sur {len(ventes)} '
    f'({fr(100 * ca_connu / chiffre, 0)} % du chiffre) : le coût de revient du Bambalouni n\'est pas saisi (page Menu).</div></div>')

# ---------------------------------------------------------------- 3. Tables et QR codes
def qr(texte):
    img = qrcode.make(texte, box_size=6, border=1)
    b = io.BytesIO()
    img.save(b, format="PNG")
    return base64.b64encode(b.getvalue()).decode()


cartes = ""
for i, (t, z, cap) in enumerate(TABLES[:8], start=1):
    lien = f"https://menuscan-tn-client.streamlit.app/?table=TBL{9300 + i:05d}"
    cartes += (f'<div class="carte" style="padding:16px"><div style="display:flex;justify-content:space-between;align-items:baseline">'
               f'<span style="font-family:PJS;font-weight:800;font-size:22px">{t}</span><span class="meta" style="margin:0">{z} · {cap} places</span></div>'
               f'<div style="display:flex;justify-content:center;margin:12px 0"><img src="data:image/png;base64,{qr(lien)}" style="width:150px;height:150px"></div>'
               f'<div style="font-size:12px;color:#475569;text-align:center">TBL{9300 + i:05d} · installé le 08/03/2025</div>'
               f'<div style="display:flex;gap:8px;margin-top:12px"><span class="btn" style="flex:1;justify-content:center">Modifier</span>'
               f'<span class="btn" style="flex:1;justify-content:center">PNG</span></div></div>')
nb_salle = sum(1 for t in TABLES if t[1] == "Salle")
qrp = (
    '<div style="display:flex;justify-content:space-between;align-items:flex-end"><div><h1>Tables et QR codes</h1>'
    '<div class="meta">Existe, remis au style des maquettes. Un QR code par table ; il ne change jamais, même si la table change de zone.</div></div>'
    '<div style="display:flex;gap:10px"><span class="btn">＋ Ajouter une table</span><span class="btn p">Planche à imprimer (PDF, 6 par page A4)</span></div></div>'
    + kpis([("Tables en service", str(len(TABLES)), f"{sum(t[2] for t in TABLES)} places", None), ("Salle", str(nb_salle), "T1 à T10", None),
            ("Terrasse", str(len(TABLES) - nb_salle), "T11 à T14", None), ("Retirées du service", "1", "T15, retirée le 02/11/2026", None)], 4)
    + '<div style="margin-top:20px"><span class="pill on">Toutes (14)</span><span class="pill">Salle (10)</span><span class="pill">Terrasse (4)</span></div>'
    '<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-top:16px">' + cartes + '</div>'
    '<div class="note" style="margin-top:14px">6 autres tables plus bas (T9 à T14) · Tables retirées du service (1) ▸</div>')

# ---------------------------------------------------------------- 4. Plats recommandés (Pro)
RECO = [("Ojja merguez", 1, "Thé aux pignons", "Paire de plats confirmée"), ("Ojja merguez", 2, "Brik à l'œuf", "Paire de catégories"),
        ("Lablabi", 1, "Brik à l'œuf", "Paire de plats confirmée"), ("Lablabi", 2, "Thé aux pignons", "Paire de catégories"),
        ("Kafteji", 1, "Capucin", "Paire de catégories"), ("Capucin", 1, "Makroudh", "Paire de plats confirmée"),
        ("Capucin", 2, "Bambalouni", "Paire de catégories"), ("Thé aux pignons", 1, "Makroudh", "Paire de plats confirmée"),
        ("Brik à l'œuf", 1, "Lablabi", "Paire de plats confirmée")]
avant = {}
for _, _, r, _ in RECO:
    avant[r] = avant.get(r, 0) + 1
top = sorted(avant.items(), key=lambda x: -x[1])[:5]
rec = (
    '<h1>Plats recommandés <span class="badge" style="background:#EDE9FE;color:#5B21B6;font-size:14px;vertical-align:middle">Formule Pro</span></h1>'
    '<div class="meta">Existe, remis au style des maquettes. Pour le gérant seulement : rien n\'est montré aux clients sans test A/B (amélioration B5).</div>'
    + kpis([("Plats avec une suggestion", str(len({r[0] for r in RECO})), "plats de votre carte", None),
            ("Suggestions", str(len(RECO)), "jusqu'à 3 par plat", None), ("Dernière publication", "28/11/2026", "analyse 2024-2025, vérifiée sur 2026", None)], 3)
    + '<div class="carte" style="margin-top:18px"><div class="h2">Plats à mettre en avant</div>'
    '<div class="meta" style="margin:0 0 12px">Ceux qui reviennent le plus souvent comme accompagnement : à placer en évidence ou à proposer au moment de la commande.</div>'
    + "".join(f'<span class="pill" style="background:#DBE7FF;border-color:#DBE7FF;color:#1E3A8A;font-weight:600">{n} · {pl} plat{"s" if pl > 1 else ""}</span>' for n, pl in top)
    + '</div><div class="carte" style="margin-top:18px;padding:0;overflow:hidden"><div style="display:flex;justify-content:space-between;align-items:center;padding:18px 20px 12px">'
    '<div class="h2" style="margin:0">Souvent pris avec</div><span class="btn">Tous les plats ▾</span></div>'
    '<table><tr><th>Plat</th><th class="n">Rang</th><th>Souvent pris avec</th><th>Origine</th></tr>' + "".join(
        f'<tr><td>{"<b>" + p + "</b>" if r == 1 else ""}</td><td class="n">{r}</td><td>{q}</td><td><span class="badge" '
        f'style="background:{"#DCFCE7;color:#166534" if "plats" in m else "#F1F5F9;color:#475569"}">{m}</span></td></tr>' for p, r, q, m in RECO)
    + '</table><div class="note" style="padding:0 20px 18px">Paire de plats : association retrouvée en 2024-2025 et confirmée en 2026. '
    'Paire de catégories : suggestion tirée de la catégorie quand le plat seul a trop peu de commandes. Plats retirés de la carte exclus.</div></div>')

# ---------------------------------------------------------------- 5. Pilotage ML (registre réel du projet)
REG = [("Résiliation", "AUC validation 2025", "0,862", "", ""), ("Résiliation", "AUC test 2026", "0,794", "0,738", "0,850"),
       ("Résiliation", "AUC règle simple 2026", "0,668", "", ""), ("Résiliation", "Précision de l'alerte 2026", "0,147", "", ""),
       ("Résiliation", "Rappel de l'alerte 2026", "0,487", "", ""), ("Associations", "Paires de plats retenues", "10", "", ""),
       ("Associations", "Part des paires confirmées en 2026", "1,000", "", ""), ("Élasticité", "Élasticité toutes catégories", "−0,698", "−0,888", "−0,478"),
       ("Élasticité", "Catégories exploitables", "6", "", "")]
COPIES = [("13/12 00:21", "28/11 16:21", 7, "OK"), ("12/12 00:20", "28/11 16:21", 7, "OK"),
          ("11/12 00:22", "28/11 16:21", 7, "OK"), ("10/12 00:19", "28/11 16:21", 7, "OK")]
# Dérive (tâche 13, à construire) : valeurs fictives de maquette, signalées comme telles
DERIVE = [0.80, 0.81, 0.79, 0.80, 0.78, 0.79, 0.77, 0.78, 0.76, 0.77, 0.76, 0.75]
MOIS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
h = 170
pts = " ".join(f"{30 + i * 52},{h - (v - 0.70) / 0.15 * h + 10}" for i, v in enumerate(DERIVE))
seuil_y = h - (0.75 - 0.70) / 0.15 * h + 10
svg = (f'<svg width="640" height="{h + 40}"><line x1="20" x2="630" y1="{seuil_y}" y2="{seuil_y}" stroke="#B91C1C" stroke-dasharray="6 5"/>'
       f'<text x="24" y="{seuil_y + 18}" font-size="12" fill="#B91C1C" font-family="Inter">seuil 0,75</text>'
       f'<polyline points="{pts}" fill="none" stroke="#1D4ED8" stroke-width="3"/>'
       + "".join(f'<circle cx="{30 + i * 52}" cy="{h - (v - 0.70) / 0.15 * h + 10}" r="4" fill="#1D4ED8"/>'
                 f'<text x="{30 + i * 52}" y="{h + 32}" font-size="12" fill="#475569" text-anchor="middle" font-family="Inter">{MOIS[i]}</text>'
                 for i, v in enumerate(DERIVE)) + '</svg>')
pil = (
    '<h1>Pilotage ML</h1><div class="meta">Existe, remis au style des maquettes. Performance des modèles, décision du jalon J8, fraîcheur des copies ; '
    'le suivi de la dérive est nouveau (tâche 13).</div>'
    + kpis([("AUC du modèle K19 sur 2026", "0,794", "intervalle 0,738 à 0,850 · seuil 0,75", None),
            ("Modèle en service", "modèle du 27/11/2026", "logistique, C = 0,03, classes pondérées", None),
            ("Dernière copie", "13/12/2026 00:21", "publication du 28/11/2026 16:21 · chaîne de nuit OK", "#15803D")], 3)
    + '<div class="bandeau" style="background:#FEF3C7;color:#78350F"><span><b>Jalon J8 :</b> validé avec réserve par le sponsor (D-42, 28/11/2026) : '
    'revue de l\'AUC glissante en juillet 2027 (A-21).</span></div>'
    '<div class="carte" style="margin-top:18px;padding:0;overflow:hidden"><div class="h2" style="padding:18px 20px 0">Registre des modèles</div>'
    '<table><tr><th>Modèle</th><th>Mesure</th><th class="n">Valeur</th><th class="n">Bas 95 %</th><th class="n">Haut 95 %</th></tr>' + "".join(
        f'<tr><td>{a}</td><td>{b}</td><td class="n">{c}</td><td class="n">{d or "–"}</td><td class="n">{e or "–"}</td></tr>' for a, b, c, d, e in REG)
    + '</table></div><div class="grille2"><div class="carte"><div style="display:flex;justify-content:space-between;align-items:baseline">'
    '<div class="h2">AUC glissante sur 3 mois</div><span class="badge" style="background:#DBE7FF;color:#1E3A8A">Nouveau</span></div>'
    + svg + '<div class="note">Valeurs fictives de maquette. Alerte si l\'AUC passe sous 0,75 deux mois de suite : réentraîner avant la revue de juillet 2027.</div></div>'
    '<div class="carte" style="padding:0;overflow:hidden"><div class="h2" style="padding:18px 20px 0">Historique des copies</div>'
    '<table><tr><th>Copiée le</th><th>Publiée le</th><th class="n">Tables</th><th>État</th></tr>' + "".join(
        f'<tr><td>{a}</td><td>{b}</td><td class="n">{c}</td><td><span class="badge" style="background:#DCFCE7;color:#166534">{d}</span></td></tr>' for a, b, c, d in COPIES)
    + '</table></div></div>')

PAGES = [("Gerant 4 - Activite des tables", GERANT, "Activité des tables", act),
         ("Gerant 5 - Cloture de la journee", GERANT, "Clôture de la journée", clo),
         ("Gerant 6 - Tables et QR codes", GERANT, "Tables et QR codes", qrp),
         ("Gerant 7 - Plats recommandes", GERANT, "Plats recommandés", rec),
         ("Succes client 2 - Pilotage ML", SUCCES, "Pilotage ML", pil)]

def rendre(pages):
  with sync_playwright() as p:
    b = p.chromium.launch()
    for nom, profil, actif, contenu, *larg in pages:
        largeur = larg[0] if larg else 1440
        pg = b.new_page(viewport={"width": largeur, "height": 900}, device_scale_factor=2)
        pg.set_content(page(profil, actif, contenu, largeur))
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SORTIE / f"{nom}.png"), full_page=True)
        print(nom)
    b.close()


if __name__ == "__main__":
    rendre(PAGES)
    print(f"Clôture : chiffre {chiffre:.3f}, encaissé {encaisse:.3f}, panier {chiffre / servies:.3f}, marge connue {marge_connue:.3f}")
