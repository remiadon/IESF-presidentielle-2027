"""Met à jour le volet Synthèse du classeur en ligne : nombre d'extraits et pertinence par question."""

import json
import sys
import unicodedata
from copy import copy
from datetime import datetime
from pathlib import Path
from urllib.request import urlretrieve

from dvc.repo import Repo
from openpyxl import load_workbook


def cle(parti: str) -> str:
    """Les noms sont saisis à la main : « Equinoxe » dans un volet, « Équinoxe » dans l'autre."""
    return unicodedata.normalize("NFKD", parti).encode("ascii", "ignore").decode().strip().lower()


file_id, comptes, scores, sortie = sys.argv[1:]
comptes, scores = json.loads(Path(comptes).read_text()), json.loads(Path(scores).read_text())

# repart de la version en ligne du moment, annotée à la main, et en garde une copie
copie = Path("backups", f"{datetime.now():%Y%m%d-%H%M%S}.xlsx")
copie.parent.mkdir(exist_ok=True)
urlretrieve(f"https://docs.google.com/spreadsheets/d/{file_id}/export?format=xlsx", copie)
classeur = load_workbook(copie, rich_text=True)
volet = classeur["Synthèse"]

# « 1. Méthode scientifique… » -> « 1 », « Total » -> « Total »
colonnes = {str(c.value).split(".")[0]: c.column for c in volet[1] if c.value}
lignes = {cle(c.value): c.row for c in volet["A"][1:] if c.value}
if absents := [parti for parti in comptes if cle(parti) not in lignes]:
    sys.exit(f"Ajoutez ces partis au volet Synthèse du classeur en ligne : {absents}")

for nom in [f"Pertinence Q{n}" for n in range(1, 6)]:
    if nom not in colonnes:  # première fois : ajoute les colonnes de pertinence à droite
        colonnes[nom] = max(colonnes.values()) + 1
        for ligne in range(1, volet.max_row + 1):
            volet.cell(ligne, colonnes[nom])._style = copy(volet.cell(ligne, colonnes["Total"])._style)
        lettre = volet.cell(1, colonnes[nom], nom).column_letter
        if lettre in volet.column_dimensions:  # une seule entrée couvre toutes les colonnes de droite
            volet.column_dimensions[lettre].width = 12

for parti, compte in comptes.items():
    ligne, total = lignes[cle(parti)], compte["Total"]
    volet.cell(ligne, colonnes["Total"], total)
    for n in "12345":  # mêmes mots que dans le volet en ligne
        volet.cell(ligne, colonnes[n], compte[f"Q{n}"] or ("aucun" if total else "—"))
        cellule = volet.cell(ligne, colonnes[f"Pertinence Q{n}"], scores.get(parti, {}).get(f"Q{n}", "—"))
        cellule.number_format = "0.00"
classeur.save(sortie)

# connexion Google du remote DVC : la première fois, une page s'ouvre dans le navigateur
fichier = Repo().cloud.get_remote_odb().fs.fs.client.CreateFile({"id": file_id})
fichier.SetContentFile(sortie)
fichier.Upload()
print(f"Mis à jour : https://docs.google.com/spreadsheets/d/{file_id}/edit (version précédente : {copie})")
