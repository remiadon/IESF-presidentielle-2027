"""Lit le volet Extraits : Parti, n (numéro de la question, vide si la ligne n'est pas un extrait), extrait, question."""

import sys

import polars as pl

QUESTION = pl.col("Question du livre blanc (p. 22)")
ANSWER = pl.col("Extrait du programme (copié mot pour mot)")

workbook, output = sys.argv[1:]
questions = pl.read_excel(workbook, sheet_name="Questions").select(
    pl.col("N°").str.extract(r"(\d+)").alias("n"), pl.nth(1).alias("question")
)
# Les lignes « Toutes » et « Aucun passage du programme… » disent qu'un parti n'a pas d'extrait.
# Seul le numéro de la question est fiable : les libellés sont saisis à la main.
is_quote = (QUESTION.ne_missing("Toutes")) & ~ANSWER.str.starts_with("Aucun passage du programme")
number = pl.coalesce(QUESTION.str.extract(r"^\s*(\d+)"), QUESTION, pl.lit("vide"))
extraits = (
    pl.read_excel(workbook, sheet_name="Extraits")
    .select("Parti", pl.when(is_quote).then(number).alias("n"), ANSWER.alias("extrait"))
    .join(questions, on="n", how="left", maintain_order="left")
)
unknown = extraits.filter(pl.col("n").is_not_null() & pl.col("question").is_null())
if len(unknown):
    sys.exit(f"Volet Extraits : ces extraits ne correspondent à aucune question du volet Questions\n{unknown}")
extraits.write_csv(output)
