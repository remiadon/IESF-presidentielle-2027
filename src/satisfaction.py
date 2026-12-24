"""Note de 0 à 1 la réponse de chaque parti à chaque question, avec un modèle Mistral et Outlines."""

import json
import sys
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import outlines
import polars as pl
import yaml
from mistralai import Mistral
from mistralai.utils import BackoffStrategy, RetryConfig
from pydantic import BaseModel, Field


class Satisfaction(BaseModel):
    raisonnement: str  # avant le score, pour que le modèle raisonne d'abord
    score: float = Field(ge=0, le=1)


def lire_reponses(source: str) -> pl.DataFrame:
    """Une ligne par parti et par question, avec tous les extraits réunis."""
    return (
        pl.read_csv(source)
        .drop_nulls("n")
        .group_by("Parti", "n", "question", maintain_order=True)
        .agg(pl.col("extrait").str.join("\n\n"))
    )


def ecrire_scores(df: pl.DataFrame, notes: Iterable[float | str], sortie: str) -> None:
    """{parti: {"Q1": score ou raisonnement, …}}, pour « dvc metrics diff »."""
    scores = {}
    for parti, n, note in zip(df["Parti"], df["n"], notes, strict=True):
        scores.setdefault(parti, {})[f"Q{n}"] = note
    Path(sortie).write_text(json.dumps(scores, ensure_ascii=False, indent=2))


def evaluer(questions: Iterable[str], reponses: Iterable[str]) -> list[Satisfaction]:
    params = yaml.safe_load(Path("params.yaml").read_text())["satisfaction"]
    cle = yaml.safe_load(Path("secrets.yaml").read_text())["mistral_api_key"]
    # réessaie pendant 2 minutes au plus si l'API est saturée
    client = Mistral(cle, retry_config=RetryConfig("backoff", BackoffStrategy(1000, 20000, 2, 120000), False))
    modele = outlines.from_mistral(client, params["model"])

    def evaluation(question: str, reponse: str) -> Satisfaction:
        prompt = params["prompt"].format(question=question, reponse=reponse)
        resultat = modele(prompt, Satisfaction, temperature=0, random_seed=42)
        return Satisfaction.model_validate_json(resultat)

    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(evaluation, questions, reponses))


def noter(questions: Iterable[str], reponses: Iterable[str]) -> list[float]:
    return [e.score for e in evaluer(questions, reponses)]


if __name__ == "__main__":
    source, scores, raisonnements = sys.argv[1:]
    df = lire_reponses(source)
    evaluations = evaluer(df["question"], df["extrait"])
    ecrire_scores(df, [e.score for e in evaluations], scores)
    ecrire_scores(df, [e.raisonnement for e in evaluations], raisonnements)
