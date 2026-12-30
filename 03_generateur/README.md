# 03_generateur : générateur de données et jeu de démonstration

**Auteure :** Sarra Abdeljaouad · **Dates :** 25/11/2026 (démonstration, T2.2), 28/11/2026 (générateur, T9.2)

Ce dossier contient deux choses :

- `generateur/` : le **code qui fabrique tout le jeu MenuScan TN**, publié en phase 9 (décision D-30), une fois les analyses terminées.
- `demo_data/` : un **jeu de démonstration** au format Parquet, pour essayer le projet sans télécharger le jeu complet (Release `v1.1-donnees`, 66,8 Mo).

## Le générateur

**Attention :** le générateur contient les paramètres simulés (élasticités-prix, associations de plats, profils d'usage, anomalies injectées). Ce sont les réponses que les phases 3 à 7 devaient retrouver sans les connaître. Il n'a donc été publié qu'à la clôture (D-16, D-30). Les analyses du dépôt ont été faites sans lui.

| Fichier | Rôle |
|---|---|
| `gen_part1.py` | Paramètres (graine 2027, période 2024 à 2026, volumes), calendrier, villes, formules, canaux, campagnes, prospects, établissements, menus, tables et historique des prix |
| `gen_part2.py` | Cycle de vie des abonnements (adoption, profils d'usage, montées et descentes de gamme, résiliations), facturation, paiements, parrainage, support, panne du 12/09/2025, dépenses marketing |
| `gen_part3.py` | Activité en salle jour par jour : sessions QR, événements, paniers, commandes et lignes, avec saisonnalité, Ramadan, élasticité-prix et associations |
| `gen_part4_checks.py` | 28 contrôles de règles métier et de qualité (attendu : 0 violation) |
| `gen_part5_export.py` | Export de la couche de référence et de la base SQLite, couche brute avec anomalies, vérité terrain, dictionnaire, DDL et rapport |
| `meta.py` | Descriptions, types et clés des tables et colonnes |
| `dim_calendrier_source.csv` | Calendrier repris du référentiel TuniShop (jours fériés tunisiens, Ramadan) |
| `generer_menuscan.py` | Point d'entrée : lance les cinq parties dans l'ordre |

### Lancer

Depuis la racine du dépôt, venv activé (seuls `numpy` et `pandas` sont nécessaires) :

```powershell
python 03_generateur/generateur/generer_menuscan.py
```

La sortie va dans `03_generateur/sortie/`, ignoré par Git : `donnees_reference/`, `donnees_brutes/`, `solutions/` (vérité terrain), `docs/` et `sql/`. Compter 2 à 5 minutes.

Variables facultatives :

- `MENUSCAN_OUT` : autre dossier de sortie. `menuscan_dataset` remplace le jeu complet utilisé par l'ingestion.
- `MENUSCAN_ECHELLE` : volume des sessions et commandes (défaut 0.15).

Pour un autre jeu cohérent, change `SEED = 2027` dans `gen_part1.py`. Les autres réglages faciles sont dans le même fichier : `N_ETAB`, `START` / `END`, `VILLES`, `CATALOGUE`, `ELASTICITE_CAT`, `ASSOCIATIONS`. Un autre jeu change tous les chiffres des notes de validation : ils ne valent que pour la graine 2027.

### Reproductibilité (vérifiée le 28/11/2026)

Relancé avec la graine 2027, le générateur redonne le jeu publié :

- `donnees_reference/` : 55 fichiers identiques octet pour octet ;
- `donnees_brutes/` : 124 fichiers au contenu identique. Les 36 fichiers `tracking/*.jsonl.gz` diffèrent seulement par la date de compression écrite dans l'en-tête gzip : une fois décompressés, ils sont identiques ;
- 28 contrôles, 0 violation.

Les documents rédigés à la main (README du jeu, règles métier, parcours, SQL de contrôle et KPI, scénarios cachés) ne sont pas régénérés.

## Le jeu de démonstration

### Contenu

- `demo_data/` : 20 tables au format Parquet (compression zstd), 75 994 lignes, 1,3 Mo.
- `demo_data/manifeste.json` : établissements retenus, formule de chacun, nombre de lignes et empreinte SHA-256 de chaque fichier.
- `creer_demo.py` : le script qui extrait la démonstration du jeu complet. Il est déterministe : relancé, il redonne les mêmes données, table par table.
  Les empreintes SHA-256 du manifeste portent sur les fichiers eux-mêmes. Elles ne se retrouvent à l'identique qu'avec la même version de pandas, car chaque fichier Parquet enregistre la version de pandas qui l'a écrit (3.0.5 pour les fichiers publiés). Avec une autre version, le contenu reste identique mais l'empreinte change : contrôlé le 20/12/2026 avec pandas 3.1.2, 20 tables sur 20 au contenu identique.

| Table | Lignes |
|---|---|
| `abonnements` | 23 |
| `articles` | 527 |
| `articles_prix_historique` | 736 |
| `campagnes_marketing` | 134 |
| `canaux_acquisition` | 5 |
| `categories_menu` | 135 |
| `commandes` | 3 919 |
| `dim_calendrier` | 1 096 |
| `etablissements` | 20 |
| `evenements` | 49 995 |
| `factures` | 254 |
| `formules` | 3 |
| `lignes_commande` | 8 814 |
| `marketing_depenses_quotidiennes` | 548 |
| `paiements` | 260 |
| `prospects` | 358 |
| `ref_villes` | 8 |
| `sessions` | 8 717 |
| `tables_salle` | 367 |
| `tickets_support` | 75 |
| **Total** | **75 994** |

### Règles de découpage

- **20 établissements** tirés au sort (graine 2027) parmi les 250 abonnés entre janvier et juin 2026 : 7 en formule Essentiel, 8 en Commande, 5 en Pro (formule au 01/04/2026). ETB0005, le Café Les Arcades utilisé dans l'application, en fait partie. Le jeu compte 3 signatures et 3 résiliations pendant la période, 6 villes et 4 types d'établissement.
- **Activité du 01/01/2026 au 30/06/2026** (sessions, événements, commandes, lignes, dépenses marketing). La période couvre le Ramadan 2026.
- **Historique complet** des abonnements, factures, paiements, tickets, menus, prix et tables de ces 20 établissements. Les colonnes d'état des établissements (statut, formule actuelle, résiliation) sont une photo au 31/12/2026, comme dans le jeu complet.
- **Complets :** calendrier, villes, formules, canaux et campagnes.
- **Prospects :** ceux convertis en l'un des 20 établissements, et les prospects non convertis contactés pendant la période. Un parrain hors de la démonstration est mis à vide (1 cas).

### Vérifications

- Les 20 tables se chargent dans PostgreSQL avec **toutes les clés étrangères actives**, y compris les deux clés circulaires entre prospects et établissements.
- Les **23 contrôles qualité** de `02_oltp/controles_qualite.sql` donnent **0 violation**.
- Chaque colonne garde le type du schéma `02_oltp/schema_postgres.sql` : un entier reste un entier même avec des cases vides, une date reste une date.

### Utiliser la démonstration

```python
import pandas as pd
commandes = pd.read_parquet("03_generateur/demo_data/commandes.parquet")
```

DuckDB lit les fichiers directement (`SELECT * FROM '03_generateur/demo_data/commandes.parquet'`), et Power BI Desktop aussi (Obtenir les données, Parquet).

### Régénérer la démonstration

Après avoir décompressé le jeu complet à la racine du dépôt :

```powershell
python 03_generateur/creer_demo.py --source menuscan_dataset/donnees_reference
```

### Limites

- C'est un extrait de la **couche de référence** (données propres). La couche brute, avec ses anomalies, n'existe que dans le jeu complet : la phase 3 (ingestion) s'en sert.
- Les données créées par l'application (appels, avis, encaissements) ne sont pas dans la démonstration : elles vivent dans la base applicative.
