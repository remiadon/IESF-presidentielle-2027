# Règles pour les agents

- **Pas de script Python par défaut.** Une étape DVC est d'abord une commande dans `dvc.yaml`, dans cet ordre de préférence :
  1. un appel en ligne de commande (`curl`, `jq`, …), par exemple pour une extraction via l'API Mistral ;
  2. quelques lignes de `python -c`, avec Polars pour les données ;
  3. un script dans `src/`, seulement si la logique est trop longue pour `python -c` ou partagée entre plusieurs étapes.
- Les prompts, modèles et liens vont dans `params.yaml`, pas dans le code.
- **Le prompt ne dit pas comment noter.** L'échelle, les bornes et le sens de chaque note sont imposés par le modèle Pydantic (`Field(ge=…, le=…, description=…)`), jamais par `params.yaml`.
