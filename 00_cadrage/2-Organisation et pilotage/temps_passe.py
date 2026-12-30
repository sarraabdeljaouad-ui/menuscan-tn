"""temps_passe.py : temps de travail visible dans les traces du dépôt (contrôles finaux, 30/12/2026).

Aucun temps n'a été noté pendant le projet. Ce script le reconstitue à partir des seules traces horodatées :
- l'heure de chaque commit Git ;
- la date de création et de modification des fichiers Word, Excel et PowerPoint (docProps/core.xml) ;
- l'heure d'exécution des cellules des notebooks ;
- la date de création des PDF.

Méthode : les traces espacées de moins de 60 minutes forment une même séance ; chaque séance compte
30 minutes de plus avant sa première trace (préparation). Le résultat est un plancher : le travail fait
entre deux traces éloignées, ou sans rien enregistrer, n'est pas visible. Le plafond indiqué est la somme,
jour par jour, de la plage entre la première et la dernière trace, plus 30 minutes.

Usage, à la racine du dépôt : python "00_cadrage/2-Organisation et pilotage/temps_passe.py"
Écrit temps_passe.csv à côté du script.
"""
import csv, datetime as dt, json, os, re, subprocess, zipfile
from zoneinfo import ZoneInfo

PARIS, UTC = ZoneInfo("Europe/Paris"), ZoneInfo("UTC")
DEBUT = dt.datetime(2026, 11, 20, tzinfo=PARIS)
ECART, AVANT = dt.timedelta(minutes=60), dt.timedelta(minutes=30)
ICI = os.path.dirname(os.path.abspath(__file__))


def traces():
    t = [dt.datetime.fromisoformat(l).astimezone(PARIS)
         for l in subprocess.run(["git", "log", "--format=%aI"], capture_output=True, text=True).stdout.split()]
    for racine, _, fichiers in os.walk("."):
        if ".git" in racine.split(os.sep):
            continue
        for f in fichiers:
            p = os.path.join(racine, f)
            try:
                if f.endswith((".docx", ".xlsx", ".pptx")):
                    z = zipfile.ZipFile(p)
                    if "docProps/core.xml" in z.namelist():
                        c = z.read("docProps/core.xml").decode()
                        for v in re.findall(r"dcterms:(?:created|modified)[^>]*>([^<]+)", c):
                            t.append(dt.datetime.fromisoformat(v.replace("Z", "+00:00")).astimezone(PARIS))
                elif f.endswith(".ipynb"):
                    for cell in json.load(open(p, encoding="utf-8")).get("cells", []):
                        for v in cell.get("metadata", {}).get("execution", {}).values():
                            t.append(dt.datetime.fromisoformat(v.replace("Z", "+00:00")).astimezone(PARIS))
                elif f.endswith(".pdf"):
                    for v in re.findall(rb"/CreationDate\s*\(D:(\d{12})", open(p, "rb").read(200_000)):
                        t.append(dt.datetime.strptime(v.decode(), "%Y%m%d%H%M").replace(tzinfo=PARIS))
            except Exception:
                pass
    return sorted({x.replace(second=0, microsecond=0) for x in t if x >= DEBUT})


def main():
    t = traces()
    seances, debut, fin = [], None, None
    for x in t:
        if debut is None or x - fin > ECART:
            if debut:
                seances.append((debut, fin))
            debut = fin = x
        else:
            fin = x
    seances.append((debut, fin))
    jours = {}
    for a, b in seances:
        jours.setdefault(a.date(), []).append((a, b))
    lignes, plancher, plafond = [], 0.0, 0.0
    for j, s in sorted(jours.items()):
        h_min = sum((b - a + AVANT).total_seconds() for a, b in s) / 3600
        h_max = (s[-1][1] - s[0][0] + AVANT).total_seconds() / 3600
        plancher, plafond = plancher + h_min, plafond + h_max
        lignes.append([j.strftime("%d/%m/%Y"), " ; ".join(f"{a:%H:%M}-{b:%H:%M}" for a, b in s),
                       f"{h_min:.1f}".replace(".", ","), f"{h_max:.1f}".replace(".", ",")])
    with open(os.path.join(ICI, "temps_passe.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\n")
        w.writerow(["Jour", "Séances visibles", "Heures (plancher)", "Heures (plafond)"])
        w.writerows(lignes)
        w.writerow(["Total", f"{len(lignes)} jours", f"{plancher:.1f}".replace(".", ","), f"{plafond:.1f}".replace(".", ",")])
    print(f"{len(lignes)} jours avec des traces ; {plancher:.1f} h (plancher) à {plafond:.1f} h (plafond)")


if __name__ == "__main__":
    main()
