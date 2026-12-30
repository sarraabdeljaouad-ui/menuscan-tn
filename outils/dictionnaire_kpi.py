# -*- coding: utf-8 -*-
"""Dictionnaire des KPI (nouvelles fonctions, ajout AJ-2, PO-A2).

Génère docs/2-Guides techniques/Dictionnaire des KPI.md depuis l'onglet 4_KPI du référentiel
(00_cadrage/4-Gouvernance des données/1-Referentiel Donnees et KPI.xlsx) et contrôle sa cohérence avec le code :

  1. chaque code Kxx cité dans le code (application, dbt, ML, Power BI) a une fiche dans le référentiel ;
  2. chaque fiche est mise en œuvre quelque part (mesure Power BI, modèle dbt, écran de l'application ou module ML) ;
  3. chaque fiche a un grain, une règle de période et une valeur de contrôle.

La fiche liste aussi, pour chaque KPI, les lignes de la table Recette de Power BI qui portent son code (valeurs attendues
de la recette T6.4), pour rapprocher les deux sources à la lecture.

Usage :
    python outils/dictionnaire_kpi.py              écrit la page et affiche le contrôle
    python outils/dictionnaire_kpi.py --verifier   n'écrit rien ; échoue si la page n'est pas à jour ou si un contrôle échoue

Code de sortie : 0 si tout est cohérent, 1 sinon.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import openpyxl

RACINE = Path(__file__).resolve().parents[1]
REFERENTIEL = RACINE / "00_cadrage" / "4-Gouvernance des données" / "1-Referentiel Donnees et KPI.xlsx"
PAGE = RACINE / "docs" / "2-Guides techniques" / "Dictionnaire des KPI.md"
CODE = re.compile(r"\bK(\d{2})\b")

# Écrans de l'application, par fichier (01_application). Les modules communs (db.py, theme.py) ne sont pas des écrans.
ECRANS = {
    "equipe/vues/tableau.py": "Tableau de bord (gérant)",
    "equipe/vues/menu.py": "Menu (gérant)",
    "equipe/vues/activite.py": "Activité des tables",
    "equipe/vues/cloture.py": "Clôture de la journée",
    "equipe/vues/ingenierie.py": "Ingénierie de menu",
    "equipe/vues/recommandations.py": "Plats recommandés",
    "equipe/vues/risques.py": "Établissements à risque",
    "equipe/vues/vue360_etablissement.py": "Vue 360 établissement",
    "equipe/vues/pilotage_ml.py": "Pilotage ML",
    "client/app.py": "Application client",
}
COLONNES = ["Code", "Indicateur", "Domaine", "Définition", "Formule", "Unité", "Dimensions d'analyse", "Fréquence",
            "Sources", "Filtres", "Besoin", "Propriétaire", "Valeur de contrôle", "Grain", "Règle de période"]


def lire_referentiel():
    ws = openpyxl.load_workbook(REFERENTIEL, read_only=True, data_only=True)["4_KPI"]
    lignes = list(ws.iter_rows(values_only=True))
    entete = [str(x).strip() if x else "" for x in lignes[0]]
    manquantes = [c for c in COLONNES if c not in entete]
    if manquantes:
        raise SystemExit(f"Colonnes absentes de 4_KPI : {', '.join(manquantes)}")
    fiches = {}
    for ligne in lignes[1:]:
        if not ligne[0]:
            continue
        f = {c: ("" if ligne[entete.index(c)] is None else str(ligne[entete.index(c)]).strip()) for c in COLONNES}
        fiches[f["Code"]] = f
    return fiches


def citations(fichiers):
    """{code: {fichier relatif}} pour une liste de fichiers."""
    out = {}
    for p in fichiers:
        try:
            texte = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for n in set(CODE.findall(texte)):
            out.setdefault(f"K{n}", set()).add(p.relative_to(RACINE).as_posix())
    return out


def mesures_power_bi():
    """Mesures de _Mesures.tmdl dont le nom commence par un code : {code: [noms]}."""
    p = RACINE / "07_powerbi" / "MenuScan.SemanticModel" / "definition" / "tables" / "_Mesures.tmdl"
    out = {}
    for nom in re.findall(r"^\s*measure '(K\d{2}[^']*)'", p.read_text(encoding="utf-8"), flags=re.M):
        out.setdefault(nom[:3], []).append(nom)
    return out


def dependances_mesures():
    """Codes Kxx atteints par chaque mesure de _Mesures.tmdl, directement ou par les mesures qu'elle appelle."""
    p = RACINE / "07_powerbi" / "MenuScan.SemanticModel" / "definition" / "tables" / "_Mesures.tmdl"
    blocs = re.split(r"^\s*measure '", p.read_text(encoding="utf-8"), flags=re.M)[1:]
    expr = {b[:b.index("'")]: b[b.index("'") + 1:] for b in blocs}
    appels = {m: set(re.findall(r"\[([^\]]+)\]", e)) & set(expr) for m, e in expr.items()}
    codes = {}

    def atteints(m, vus):
        if m in codes:
            return codes[m]
        out = {m[:3]} if CODE.match(m) else set()
        for a in appels.get(m, ()):
            if a not in vus:
                out |= atteints(a, vus | {a})
        codes[m] = out
        return out
    for m in expr:
        atteints(m, {m})
    return codes


def pages_power_bi():
    """Pages des deux rapports dont un visuel affiche le code, directement ou par une mesure qui appelle une mesure
    Kxx (par exemple un texte calculé à partir de K23) : {code: {"Rapport · page"}}."""
    codes_mesure = dependances_mesures()
    out = {}
    for rapport in sorted((RACINE / "07_powerbi").glob("*.Report")):
        for page in sorted((rapport / "definition" / "pages").glob("*/")):
            fichier = page / "page.json"
            if not fichier.exists():
                continue
            nom = json.loads(fichier.read_text(encoding="utf-8")).get("displayName", page.name)
            if nom.startswith("Recette"):
                continue
            libelle = f"{rapport.stem.replace('MenuScan_', '')} · {nom}"
            for visuel in sorted(page.glob("visuals/*/visual.json")):
                texte = visuel.read_text(encoding="utf-8")
                trouves = {f"K{n}" for n in CODE.findall(texte)}
                for prop in re.findall(r'"Property"\s*:\s*"([^"]+)"', texte):
                    trouves |= codes_mesure.get(prop, set())
                for n in trouves:
                    out.setdefault(n, set()).add(libelle)
    return out


def recette_power_bi():
    """Lignes de la table Recette (valeurs attendues de la recette T6.4) : {code: [(R, indicateur, filtre, attendu)]}."""
    p = RACINE / "07_powerbi" / "MenuScan.SemanticModel" / "definition" / "tables" / "Recette.tmdl"
    out = {}
    for r, ind, filtre, attendu in re.findall(r'\{ "(R\d+)", "([^"]+)", "([^"]*)", ([^,]+),', p.read_text(encoding="utf-8")):
        m = CODE.search(ind)
        if m:
            out.setdefault(f"K{m.group(1)}", []).append((r, ind, filtre, attendu.strip()))
    return out


def fichiers(dossier, motifs):
    base = RACINE / dossier
    return sorted({p for m in motifs for p in base.rglob(m) if "__pycache__" not in p.parts and ".venv" not in p.parts})


def mises_en_oeuvre():
    dbt = citations(fichiers("05_dbt/models", ["*.sql"]))
    app = citations([p for p in fichiers("01_application", ["*.py"])
                     if p.relative_to(RACINE / "01_application").as_posix() in ECRANS])
    ml = citations(fichiers("08_analyse_ml", ["*.py"]))
    return {
        "dbt": {k: sorted(Path(f).stem for f in v) for k, v in dbt.items()},
        "app": {k: sorted(ECRANS[Path(f).relative_to("01_application").as_posix()] for f in v) for k, v in app.items()},
        "ml": {k: sorted(v) for k, v in ml.items()},
        "mesures": mesures_power_bi(),
        "pages": {k: sorted(v) for k, v in pages_power_bi().items()},
        "recette": recette_power_bi(),
    }


def codes_cites():
    """Tous les codes cités dans le code, avec un fichier d'exemple (contrôle 1)."""
    cites = {}
    for dossier, motifs in (("01_application", ["*.py"]), ("02_oltp", ["*.py", "*.sql"]), ("05_dbt", ["*.sql", "*.yml"]),
                            ("06_orchestration", ["*.py"]), ("07_powerbi", ["*.tmdl", "*.json", "*.py"]),
                            ("08_analyse_ml", ["*.py", "*.sql"])):
        for k, v in citations(fichiers(dossier, motifs)).items():
            cites.setdefault(k, set()).update(v)
    return cites


def controler(fiches, mo, cites):
    erreurs = []
    for k in sorted(set(cites) - set(fiches)):
        erreurs.append(f"{k} est cité dans le code ({sorted(cites[k])[0]}) mais n'a pas de fiche dans 4_KPI")
    for k, f in fiches.items():
        if not any(mo[t].get(k) for t in ("dbt", "app", "ml", "mesures", "pages")):
            erreurs.append(f"{k} n'est mis en œuvre nulle part (ni mesure Power BI, ni modèle dbt, ni écran, ni module ML)")
        for c in ("Grain", "Règle de période", "Valeur de contrôle"):
            if not f[c]:
                erreurs.append(f"{k} : colonne « {c} » vide")
    return erreurs


def cellule(x):
    return x.replace("|", "\\|").replace("\n", " ") if x else "–"


def liste(v):
    return ", ".join(v) if v else "–"


def page(fiches, mo):
    out = ["# Dictionnaire des KPI", "",
           "> Page générée par `outils/dictionnaire_kpi.py` depuis l'onglet `4_KPI` du référentiel "
           "(`00_cadrage/4-Gouvernance des données/1-Referentiel Donnees et KPI.xlsx`). Ne pas la modifier à la main : "
           "corriger le référentiel puis relancer le script. Les emplacements (modèles dbt, écrans, pages et mesures "
           "Power BI, modules ML) sont relevés dans le code par le code Kxx.", "",
           f"{len(fiches)} indicateurs. Toute modification d'une définition passe par le registre des décisions.", "",
           "## Vue d'ensemble", "",
           "| Code | Indicateur | Domaine | Grain | Fréquence | Propriétaire | Power BI | Application |",
           "|---|---|---|---|---|---|---|---|"]
    for k, f in fiches.items():
        out.append(f"| [{k}](#{k.lower()}) | {cellule(f['Indicateur'])} | {cellule(f['Domaine'])} | {cellule(f['Grain'])} | "
                   f"{cellule(f['Fréquence'])} | {cellule(f['Propriétaire'])} | {'oui' if mo['mesures'].get(k) or mo['pages'].get(k) else 'non'} | "
                   f"{'oui' if mo['app'].get(k) else 'non'} |")
    for k, f in fiches.items():
        out += ["", f"## {k}", "", f"**{f['Indicateur']}** · {f['Domaine']} · besoin {f['Besoin']} · propriétaire {f['Propriétaire']}", "",
                "| | |", "|---|---|"]
        for c in ("Définition", "Formule", "Unité", "Grain", "Règle de période", "Dimensions d'analyse", "Fréquence", "Sources",
                  "Filtres", "Valeur de contrôle"):
            out.append(f"| {c} | {cellule(f[c])} |")
        out.append(f"| Modèles dbt | {cellule(liste(mo['dbt'].get(k)))} |")
        out.append(f"| Écrans de l'application | {cellule(liste(mo['app'].get(k)))} |")
        out.append(f"| Pages Power BI | {cellule(liste(mo['pages'].get(k)))} |")
        out.append(f"| Mesures Power BI | {cellule(liste(mo['mesures'].get(k)))} |")
        out.append(f"| Modules ML | {cellule(liste(mo['ml'].get(k)))} |")
        rec = mo["recette"].get(k)
        if rec:
            out += ["", "Valeurs attendues de la recette Power BI (table `Recette`) :", "",
                    "| Ligne | Mesure | Filtre | Attendu |", "|---|---|---|---|"]
            out += [f"| {r} | {cellule(i)} | {cellule(fi)} | {a} |" for r, i, fi, a in rec]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--verifier", action="store_true", help="contrôle seulement : la page doit être à jour")
    args = ap.parse_args()
    fiches = lire_referentiel()
    mo = mises_en_oeuvre()
    erreurs = controler(fiches, mo, codes_cites())
    texte = page(fiches, mo)
    if args.verifier:
        actuel = PAGE.read_text(encoding="utf-8") if PAGE.exists() else ""
        if actuel.replace("\r\n", "\n") != texte:
            erreurs.append(f"{PAGE.relative_to(RACINE).as_posix()} n'est pas à jour : relancer python outils/dictionnaire_kpi.py")
    else:
        PAGE.parent.mkdir(parents=True, exist_ok=True)
        PAGE.write_text(texte, encoding="utf-8", newline="\n")
        print(f"Page écrite : {PAGE.relative_to(RACINE).as_posix()} ({len(fiches)} indicateurs)")
    print(f"Fiches : {len(fiches)} · Power BI : {sum(1 for k in fiches if mo['mesures'].get(k) or mo['pages'].get(k))} · "
          f"écrans : {sum(1 for k in fiches if mo['app'].get(k))} · modèles dbt : {sum(1 for k in fiches if mo['dbt'].get(k))}")
    if erreurs:
        print(f"Contrôle : {len(erreurs)} écart(s)")
        for e in erreurs:
            print(f"  - {e}")
        return 1
    print("Contrôle : OK (chaque code cité a une fiche, chaque fiche est mise en œuvre et complète)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
