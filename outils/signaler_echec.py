# -*- coding: utf-8 -*-
"""Alerte en cas d'échec de la chaîne de nuit (nouvelles fonctions, ajout AJ-1, PO-A1 tranché : journal et Pilotage ML).

Appelé par Airflow à l'échec définitif d'une tâche du DAG menuscan_chaine_complete (fonction alerter_echec du DAG),
ou à la main pour un essai. Écrit une ligne dans 06_orchestration/logs/echecs_chaine.log (dossier non publié, monté dans
les conteneurs) et une ligne dans la table journal_chaine de l'application (migration 025), lue par la page Pilotage ML.
Si la base ne répond pas, la ligne du fichier suffit : le script ne lève jamais d'erreur (une alerte ne doit pas échouer).

Notification poussée (contrôles finaux, D-93, remplace la partie « sans notification » de D-87) : si le fichier .env
les renseigne, l'alerte part aussi
  - par Telegram : ALERTE_TELEGRAM_TOKEN (jeton du bot) et ALERTE_TELEGRAM_CHAT (identifiant de la discussion) ;
  - par e-mail : ALERTE_SMTP_HOTE, ALERTE_SMTP_PORT (587 par défaut), ALERTE_SMTP_UTILISATEUR, ALERTE_SMTP_MOT_DE_PASSE
    et ALERTE_EMAIL_DESTINATAIRE.
Sans ces variables, rien ne part et rien ne change. Le message ne contient ni mot de passe ni donnée personnelle.

Usage, depuis la racine du dépôt :
    python outils/signaler_echec.py <dag> <tâche> <exécution> "<message>"
Dépendance : psycopg2 (présent dans l'environnement Python d'Airflow).
"""
import json
import os
import smtplib
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "02_oltp"))


try:  # certificats de Windows (antivirus, proxy d'entreprise) si le paquet truststore est installé
    import truststore
    truststore.inject_into_ssl()
except Exception:  # noqa: BLE001
    pass


def reglages():
    """Variables d'alerte : celles de l'environnement (conteneurs Airflow, qui lisent .env), sinon le fichier .env
    à la racine du dépôt (essai à la main depuis un terminal)."""
    valeurs = {}
    fichier = RACINE / ".env"
    if fichier.exists():
        for ligne in fichier.read_text(encoding="utf-8-sig").splitlines():
            if "=" in ligne and not ligne.lstrip().startswith("#"):
                cle, val = ligne.split("=", 1)
                valeurs[cle.strip()] = val.strip().strip('"').strip("'")
    valeurs.update({k: v for k, v in os.environ.items() if k.startswith("ALERTE_") and v})
    return valeurs


def notifier(texte):
    """Envoie le texte sur les canaux configurés ; renvoie la liste des canaux qui ont réussi. Ne lève jamais d'erreur."""
    envoyes = []
    r = reglages()
    jeton, discussion = r.get("ALERTE_TELEGRAM_TOKEN"), r.get("ALERTE_TELEGRAM_CHAT")
    if jeton and discussion:
        try:
            donnees = urllib.parse.urlencode({"chat_id": discussion, "text": texte}).encode()
            with urllib.request.urlopen(f"https://api.telegram.org/bot{jeton}/sendMessage", donnees, timeout=15) as reponse:
                if json.load(reponse).get("ok"):
                    envoyes.append("Telegram")
        except urllib.error.HTTPError as err:   # Telegram a répondu : la raison est dans sa réponse (sans le jeton)
            try:
                raison = json.load(err).get("description", "")
            except Exception:  # noqa: BLE001
                raison = ""
            print(f"Telegram non envoyé : HTTP {err.code} {raison}")
        except Exception as err:  # noqa: BLE001 - réseau, certificat, proxy : la raison, jamais l'adresse (elle contient le jeton)
            raison = getattr(err, "reason", err)
            print(f"Telegram non envoyé : {type(err).__name__} ({str(raison).replace(jeton, '<jeton>')[:200]})")
    hote, dest = r.get("ALERTE_SMTP_HOTE"), r.get("ALERTE_EMAIL_DESTINATAIRE")
    if hote and dest:
        try:
            m = EmailMessage()
            m["Subject"] = "MenuScan TN : la chaîne de nuit a échoué"
            m["From"] = r.get("ALERTE_SMTP_UTILISATEUR") or dest
            m["To"] = dest
            m.set_content(texte)
            with smtplib.SMTP(hote, int(r.get("ALERTE_SMTP_PORT") or "587"), timeout=20) as s:
                s.ehlo()
                if s.has_extn("starttls"):   # chiffrement dès que le serveur le propose (Gmail, Outlook)
                    s.starttls()
                    s.ehlo()
                if r.get("ALERTE_SMTP_UTILISATEUR"):
                    s.login(r.get("ALERTE_SMTP_UTILISATEUR"), r.get("ALERTE_SMTP_MOT_DE_PASSE", ""))
                s.send_message(m)
            envoyes.append("e-mail")
        except Exception as err:  # noqa: BLE001
            print(f"E-mail non envoyé : {type(err).__name__}")
    return envoyes


def main():
    dag, tache, execution, message = (sys.argv[1:5] + ["", "", "", ""])[:4]
    message = " ".join(message.split())[:500] or "échec sans message"
    quand = datetime.now(ZoneInfo("Africa/Tunis")).replace(tzinfo=None, microsecond=0)
    journal = RACINE / "06_orchestration" / "logs" / "echecs_chaine.log"
    journal.parent.mkdir(parents=True, exist_ok=True)
    with open(journal, "a", encoding="utf-8") as f:
        f.write(f"{quand:%Y-%m-%d %H:%M:%S}\t{dag}\t{tache}\t{execution}\t{message}\n")
    try:
        from charger_base_app import connecter
        cnx = connecter()
        with cnx.cursor() as cur:
            cur.execute("SET search_path TO menuscan")
            cur.execute("INSERT INTO journal_chaine (date_heure, dag, tache, execution, message) VALUES (%s, %s, %s, %s, %s)",
                        (quand, dag, tache, execution, message))
        cnx.commit()
        cnx.close()
        print(f"Échec signalé : {tache} ({execution}) à {quand:%d/%m/%Y %H:%M}, journal et application")
    except Exception as err:  # noqa: BLE001 - l'alerte ne doit jamais faire échouer autre chose
        print(f"Échec signalé dans le journal seulement (base injoignable : {err})")
    canaux = notifier(f"MenuScan TN : échec de la tâche {tache} ({dag}) le {quand:%d/%m/%Y à %H:%M}.\n"
                      f"Exécution : {execution}\nMessage : {message[:300]}\n"
                      "Détail : page Pilotage ML ou interface Airflow (http://localhost:8080).")
    if canaux:
        print("Notification envoyée par " + " et ".join(canaux))
    elif not any(reglages().get(k) for k in ("ALERTE_TELEGRAM_TOKEN", "ALERTE_SMTP_HOTE")):
        print("Aucune notification configurée (ALERTE_TELEGRAM_TOKEN ou ALERTE_SMTP_HOTE vides dans .env)")


if __name__ == "__main__":
    main()
