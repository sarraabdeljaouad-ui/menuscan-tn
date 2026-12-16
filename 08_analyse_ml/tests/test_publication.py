import re

from menuscan_analytics import publication


def test_toutes_les_tables_publiees_existent_dans_le_script():
    ddl = publication.SCRIPT_DDL.read_text(encoding="utf-8")
    tables = set(re.findall(r"create table if not exists ml\.(\w+)", ddl))
    assert set(publication.ORDRE) | {"journal_publication"} == tables


def test_controle_journal_couvre_toutes_les_tables():
    """P8 cherche, pour chaque table publiée par le notebook 04, au moins une ligne de journal ; les tables de la chaîne
    de nuit seule (suivi de la dérive, tâche 13) ont leurs propres contrôles P9 et P10."""
    controles = dict((c, sql) for c, _, sql in publication.CONTROLES)
    assert all(f"'{t}'" in controles["P8"] for t in publication.ORDRE if t not in publication.NUIT)
    assert all(f"'{t}'" not in controles["P8"] for t in publication.NUIT)
    assert "ml.suivi_derive" in controles["P9"] and "ml.suivi_derive" in controles["P10"]
