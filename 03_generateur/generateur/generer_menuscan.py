# -*- coding: utf-8 -*-
"""Régénère intégralement MenuScan TN : simulation -> contrôles -> exports (couche de référence, couche brute, docs générées).
Usage : python generer_menuscan.py
Variables facultatives : MENUSCAN_OUT (dossier de sortie, défaut : 03_generateur/sortie/), MENUSCAN_ECHELLE (volume d'activité, défaut 0.15)."""
import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, os.path.join(here, "gen_part5_export.py")], check=True, cwd=here)
print("Terminé.")
