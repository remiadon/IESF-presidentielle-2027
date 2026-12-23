"""Note de 0 à 1 la réponse de chaque parti à chaque question, avec un modèle Mistral et Outlines."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import outlines
import polars as pl
import yaml
from mistralai import Mistral
from pydantic import BaseModel, Field


class Satisfaction(BaseModel):
    raisonnement: str  # avant le score, pour que le modèle raisonne d'abord ; il n'est pas conservé
    score: float = Field(ge=0, le=1)


if __name__ == "__main__":
    source, sortie = sys.argv[1:]
    params = yaml.safe_load(Path("params.yaml").read_text())["satisfaction"]
    client = Mistral(yaml.safe_load(Path("secrets.yaml").read_text())["mistral_api_key"])
    modele = outlines.from_mistral(client, params["model"])

    def noter(question: str, reponse: str) -> float:
        prompt = params["prompt"].format(question=question, reponse=reponse)
        resultat = modele(prompt, Satisfaction, temperature=0, random_seed=42)
        return Satisfaction.model_validate_json(resultat).score

    df = (
        pl.read_csv(source)
        .drop_nulls("n")
        .group_by("Parti", "n", "question", maintain_order=True)
        .agg(pl.col("extrait").str.join("\n\n"))
    )
    with ThreadPoolExecutor(4) as pool:
        notes = list(pool.map(noter, df["question"], df["extrait"]))
    scores = {}
    for parti, n, note in zip(df["Parti"], df["n"], notes, strict=True):
        scores.setdefault(parti, {})[f"Q{n}"] = note
    Path(sortie).write_text(json.dumps(scores, ensure_ascii=False, indent=2))
