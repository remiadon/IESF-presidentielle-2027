"""Donne trois sous-notes à la réponse de chaque parti à chaque question, avec un modèle Mistral et Outlines."""

import json
import sys
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import fmean

import outlines
import polars as pl
import yaml
from mistralai import Mistral
from mistralai.utils import BackoffStrategy, RetryConfig
from pydantic import BaseModel, Field


class Satisfaction(BaseModel):
    """Trois notes entières. Utilise toute l'échelle : 5 est une note moyenne, 9 et 10 sont exceptionnels."""

    pertinence: int = Field(
        ge=1,
        le=10,
        description="Les mesures répondent-elles directement à la question ? Répondre à une seule de ses parties suffit. "
        "1 : aucune mesure n'y répond, ou seulement un constat, une opinion ou une intention vague. "
        "5 : lien indirect. 10 : réponse directe et explicite.",
    )
    precision: int = Field(
        ge=1,
        le=10,
        description="Les mesures qui répondent à la question sont-elles précises ? 1 : aucune précision. "
        "5 : l'action est claire, sans chiffre ni calendrier. "
        "10 : moyens, montants, échéances et institutions sont donnés.",
    )
    impact: int = Field(
        ge=1,
        le=10,
        description="Les mesures qui répondent à la question peuvent-elles changer la situation ? 1 : aucun effet. "
        "5 : effet réel mais limité à un secteur ou à un public. "
        "10 : transformation à l'échelle du pays ou de l'Europe.",
    )


def lire_reponses(source: str) -> pl.DataFrame:
    """Une ligne par parti et par question, avec tous les extraits réunis."""
    return (
        pl.read_csv(source)
        .drop_nulls("n")
        .group_by("Parti", "n", "question", maintain_order=True)
        .agg(pl.col("extrait").str.join("\n\n"))
    )


def ecrire(df: pl.DataFrame, valeurs: Iterable, sortie: str) -> None:
    """{parti: {"Q1": valeur, …}}, pour « dvc metrics diff »."""
    resultat = {}
    for parti, n, valeur in zip(df["Parti"], df["n"], valeurs, strict=True):
        resultat.setdefault(parti, {})[f"Q{n}"] = valeur
    Path(sortie).write_text(json.dumps(resultat, ensure_ascii=False, indent=2))


def evaluer(questions: Iterable[str], reponses: Iterable[str]) -> list[dict[str, float]]:
    """Les trois sous-notes de chaque réponse, en moyenne sur plusieurs passages : le modèle varie un peu à chaque fois."""
    params = yaml.safe_load(Path("params.yaml").read_text())["satisfaction"]
    cle = yaml.safe_load(Path("secrets.yaml").read_text())["mistral_api_key"]
    # réessaie pendant 2 minutes au plus si l'API est saturée
    client = Mistral(cle, retry_config=RetryConfig("backoff", BackoffStrategy(1000, 20000, 2, 120000), False))
    modele = outlines.from_mistral(client, params["model"])

    def evaluation(question: str, reponse: str) -> dict[str, float]:
        prompt = params["prompt"].format(question=question, reponse=reponse)
        runs = [modele(prompt, Satisfaction, temperature=0, random_seed=42) for _ in range(params["runs"])]
        runs = [Satisfaction.model_validate_json(run).model_dump() for run in runs]
        return {nom: round(fmean(run[nom] for run in runs), 2) for nom in Satisfaction.model_fields}

    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(evaluation, questions, reponses))


def score(sous_notes: dict[str, float]) -> float:
    """Moyenne des trois sous-notes, ramenée entre 0,1 et 1."""
    return round(fmean(sous_notes.values()) / 10, 2)


if __name__ == "__main__":
    source, sous_notes, scores = sys.argv[1:]
    df = lire_reponses(source)
    evaluations = evaluer(df["question"], df["extrait"])
    ecrire(df, evaluations, sous_notes)
    ecrire(df, map(score, evaluations), scores)
