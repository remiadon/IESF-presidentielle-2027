"""Met à jour le volet Synthèse dans une copie locale du classeur : comptes et pertinence par question."""

import json
import sys
import unicodedata
from copy import copy
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import PatternFill


def cle(parti: str) -> str:
    """Les noms sont saisis à la main : « Equinoxe » dans un volet, « Équinoxe » dans l'autre."""
    return unicodedata.normalize("NFKD", parti).encode("ascii", "ignore").decode().strip().lower()


entree, comptes, scores, sortie = sys.argv[1:]
comptes, scores = json.loads(Path(comptes).read_text()), json.loads(Path(scores).read_text())

classeur = load_workbook(entree, rich_text=True)
volet = classeur["Synthèse"]

lignes = {cle(c.value): c.row for c in volet["A"][1:] if c.value}
if absents := [parti for parti in comptes if cle(parti) not in lignes]:
    sys.exit(f"Ajoutez ces partis au volet Synthèse du classeur en ligne : {absents}")

QUESTIONS = [f"Q{n}" for n in range(1, 6)]
noms = [*(f"Compte {q}" for q in QUESTIONS), "Total compte", *(f"Pertinence {q}" for q in QUESTIONS)]

# les colonnes sont repérées par leur position, à partir de « Compte Q1 » : les titres sont saisis à la main
debut = next((c.column for c in volet[1] if c.value == "Compte Q1"), None)
if debut is None:
    sys.exit("Colonne « Compte Q1 » introuvable dans le volet Synthèse du classeur en ligne")
colonnes = range(debut, debut + len(noms))
titres = [str(volet.cell(1, c).value or "Compte") for c in colonnes]
if inconnus := [t for t in titres if t.split()[0] not in {"Compte", "Total", "Pertinence"}]:
    sys.exit(f"Ces colonnes du volet Synthèse seraient écrasées, déplacez-les : {inconnus}")

for colonne, nom in zip(colonnes, noms):
    if colonne > debut + 5:  # colonnes ajoutées à droite de « Total compte » : même style
        for ligne in range(1, volet.max_row + 1):
            volet.cell(ligne, colonne)._style = copy(volet.cell(ligne, debut + 5)._style)
        lettre = volet.cell(1, colonne).column_letter
        if lettre in volet.column_dimensions:  # une seule entrée couvre toutes les colonnes de droite
            volet.column_dimensions[lettre].width = 12
    volet.cell(1, colonne, nom)
    if nom.startswith("Pertinence"):
        for ligne in lignes.values():
            volet.cell(ligne, colonne).number_format = "0.00"

for parti, compte in comptes.items():
    score, total = scores.get(parti, {}), compte["Total"]
    vide = "aucun" if total else "—"  # mêmes mots que dans le volet en ligne
    valeurs = [*(compte[q] or vide for q in QUESTIONS), total, *(score.get(q, vide) for q in QUESTIONS)]
    for colonne, valeur in zip(colonnes, valeurs):
        volet.cell(lignes[cle(parti)], colonne, valeur)

# heatmap par colonne : rouge (minimum), jaune (milieu), vert (maximum) ; « aucun » compte pour 0, « — » reste sans couleur
# ponytail: couleurs figées pour survivre au copier-coller ; relancer l'étape si une valeur est corrigée à la main
ROUGE, JAUNE, VERT = (bytes.fromhex(c) for c in ("f8696b", "ffeb84", "63be7b"))
for colonne in colonnes:
    cellules = [volet.cell(ligne, colonne) for ligne in lignes.values()]
    for cellule in cellules:  # efface les couleurs d'une synthèse déjà recopiée en ligne
        cellule.fill = PatternFill()
    valeurs = [(c, 0 if c.value == "aucun" else c.value) for c in cellules if c.value not in ("—", None)]
    bas, haut = min(v for _, v in valeurs), max(v for _, v in valeurs)
    for cellule, valeur in valeurs:
        position = (valeur - bas) / (haut - bas or 1)
        de, vers, part = (ROUGE, JAUNE, 2 * position) if position < 0.5 else (JAUNE, VERT, 2 * position - 1)
        couleur = bytes(round(a + (b - a) * part) for a, b in zip(de, vers)).hex()
        cellule.fill = PatternFill("solid", fgColor=couleur)
classeur.save(sortie)
