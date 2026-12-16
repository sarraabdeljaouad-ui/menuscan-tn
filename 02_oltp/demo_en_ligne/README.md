# Démonstration en ligne

L'application MenuScan (client et équipe) tourne sur Streamlit Community Cloud, avec une base PostgreSQL hébergée chez Neon. La base contient le **jeu de démonstration** (20 établissements, janvier à juin 2026) et les résultats ML de ces établissements. Elle est **remise à zéro chaque nuit** : les commandes et les changements faits par les visiteurs disparaissent. À chaque chargement, toutes les dates du jeu sont **décalées d'un nombre entier de semaines** pour que sa dernière journée d'activité (30/06/2026) tombe dans les 7 derniers jours : les pages du gérant (7 jours, 30 jours, meilleures ventes) montrent une activité récente. Le calendrier de référence (jours fériés, Ramadan) n'est pas décalé ; `--sans-decalage` garde les dates d'origine.

| Fichier | Rôle |
|---|---|
| `charger_demo_en_ligne.py` | Convertit les Parquet de `03_generateur/demo_data` en CSV, lance `charger_base_app.py --reinitialiser` (schéma, migrations 001 à 025, 23 contrôles), puis charge les 24 tables de résultats ML et d'indicateurs copiés |
| `extraire_ml_demo.py` | Extrait du schéma `ml` de l'entrepôt local les résultats des 20 établissements de la démo (à relancer seulement si les modèles changent) |
| `controler_demo.py` | Ajout AJ-1 : compte 14 tables clés de la base chargée et sort en erreur si l'une est vide ; lancé après chaque chargement par les deux workflows. `--simuler-table-vide` ajoute une table vide temporaire pour voir l'échec |
| `ml/` | Résultats ML et indicateurs de la démo : scores, candidats, recommandations, registre et suivi des modèles, groupe témoin, test A/B, Vue 360, tableau de bord, ingénierie de menu, saisons, prévision |
| `../../.github/workflows/demo_remise_a_zero.yml` | Remise à zéro programmée deux fois par nuit, vers 3 h 17 et 5 h 47 (heure de Tunis), et à la demande depuis l'onglet Actions |

Ce qui change dans l'application quand le secret `DEMO_EN_LIGNE` vaut `"1"` : l'application client propose de choisir un établissement (pas de QR code à scanner) et la page de connexion de l'équipe affiche les comptes de démonstration. Sur le poste de travail, sans ce secret, rien ne change.

## Mise en place (une seule fois)

### 1. Base Neon

1. Créer un compte sur neon.tech, puis un projet `menuscan-demo` (région Europe, Francfort).
2. Dans **Databases**, créer une base `menuscan_app`.
3. Dans **Connect**, désactiver **Connection pooling** et noter l'hôte (`ep-….eu-central-1.aws.neon.tech`), l'utilisateur et le mot de passe. Le pooler de Neon refuse l'option `search_path` que l'application envoie à la connexion.

### 2. Premier chargement, depuis le poste de travail

Dans PowerShell, à la racine du dépôt, environnement Python activé (les variables d'environnement passent avant le fichier `.env`) :

```powershell
$env:POSTGRES_HOST = "ep-xxxx.eu-central-1.aws.neon.tech"
$env:POSTGRES_PORT = "5432"
$env:POSTGRES_USER = "neondb_owner"
$env:POSTGRES_PASSWORD = "…"
$env:POSTGRES_DB = "menuscan_app"
$env:POSTGRES_SSLMODE = "require"
python 02_oltp/demo_en_ligne/charger_demo_en_ligne.py
```

Résultat attendu : 20 tables conformes, 23 contrôles à 0, 24 tables de résultats chargées, « Démonstration prête ». Fermer ensuite PowerShell pour effacer les variables.

### 3. Remise à zéro nocturne

Dans le dépôt GitHub, **Settings › Secrets and variables › Actions**, créer trois secrets : `DEMO_POSTGRES_HOST`, `DEMO_POSTGRES_USER`, `DEMO_POSTGRES_PASSWORD`. Puis **Actions › Remise à zéro de la démo › Run workflow** pour la tester une fois.

Le workflow se termine par « Contrôle de la démonstration (aucune table vide) » : si une table clé est vide, il échoue, GitHub envoie son avis d'échec habituel et le badge « Remise à zéro de la démo » du README passe au rouge (ajout AJ-1).

GitHub suspend les actions planifiées d'un dépôt sans activité pendant 60 jours : il suffit alors de les réactiver dans l'onglet Actions.

### 4. Les deux applications sur Streamlit Community Cloud

Sur share.streamlit.io, **Create app**, deux fois, depuis le dépôt `sarraabdeljaouad-ui/menuscan-tn`, branche `main` :

| Application | Fichier principal | Adresse proposée |
|---|---|---|
| Client | `01_application/client/app.py` | `menuscan-tn-client` |
| Équipe | `01_application/equipe/app.py` | `menuscan-tn-equipe` |

Dans **Advanced settings** : Python 3.12, et ces secrets (les mêmes pour les deux applications) :

```toml
POSTGRES_HOST = "ep-xxxx.eu-central-1.aws.neon.tech"
POSTGRES_PORT = "5432"
POSTGRES_USER = "neondb_owner"
POSTGRES_PASSWORD = "…"
POSTGRES_DB = "menuscan_app"
POSTGRES_SSLMODE = "require"
DEMO_EN_LIGNE = "1"
CLIENT_URL = "https://menuscan-tn-client.streamlit.app"
EQUIPE_URL = "https://menuscan-tn-equipe.streamlit.app"
```

Chaque application lit ses dépendances dans le `requirements.txt` de son dossier.

## Comptes de démonstration

Mot de passe commun : `Demo2026!`. Gérant formule Commande : `gerant.etb0005` ; gérant formule Pro : `gerant.etb0019` ; serveur : `serveur.etb0005` ; succès client : `succes.client`.

## Limites

- Les scores et recommandations viennent des modèles entraînés sur le jeu complet ; la démo n'en montre que les 13 établissements actifs (2 en alerte).
- Neon et Streamlit Cloud mettent en veille ce qui ne sert pas : la première ouverture peut prendre quelques secondes, voire une minute pour réveiller une application.
- Les comptes et leur mot de passe sont publics : la remise à zéro nocturne efface tout changement.
- Un bandeau des deux applications demande de ne saisir aucune donnée personnelle réelle (ajout AJ-4) ; voir `docs/3-Exploitation/Protection des donnees.md`.
- La dernière journée d'activité du jeu tombe entre 1 et 7 jours avant la remise à zéro : les indicateurs du gérant portent donc toujours sur les 30 derniers jours en démonstration (et non « depuis le 1er du mois »), et la comparaison avec le même jour de la semaine précédente peut être vide.
- GitHub ne garantit pas l'heure des tâches programmées : en décembre 2026, une nuit a été sautée et les autres exécutions sont parties avec un retard de moins d'une heure à plus de 16 heures. D'où les deux horaires : une remise à zéro faite deux fois ne pose aucun problème. Au besoin, « Run workflow » dans l'onglet Actions la lance tout de suite.
- GitHub désactive les tâches programmées d'un dépôt public après 60 jours sans commit (il prévient par e-mail). Pour les relancer : onglet Actions, « Remise à zéro de la démo », « Enable workflow ».
- Streamlit Community Cloud ne transmet pas les cookies à l'application : en démonstration, la connexion de l'équipe est gardée dans l'adresse de la page (`?s=…`), qui ne doit donc pas être partagée. Sur le poste de travail, c'est le cookie qui sert, comme avant.
