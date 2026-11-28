import re

from menuscan_analytics import publication


def test_toutes_les_tables_publiees_existent_dans_le_script():
    ddl = publication.SCRIPT_DDL.read_text(encoding="utf-8")
    tables = set(re.findall(r"create table if not exists ml\.(\w+)", ddl))
    assert set(publication.ORDRE) | {"journal_publication"} == tables


def test_controle_journal_couvre_toutes_les_tables():
    """P8 cherche, pour chaque table publiable, au moins une ligne de journal."""
    p8 = dict((c, sql) for c, _, sql in publication.CONTROLES)["P8"]
    assert all(f"'{t}'" in p8 for t in publication.ORDRE)
