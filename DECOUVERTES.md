# Ce que nous avons appris sur la notation

Mesures faites sur 57 réponses (13 partis, 5 questions) avec `mistral-medium-2604`. Les écarts viennent de quelques exécutions seulement.

1. **Un modèle de langage juge mieux qu'un encodeur croisé.** Sur 10 bonnes réponses validées à la main, il en note 10 à 0,5 ou plus, contre 4 pour l'encodeur. Il note bas les 4 textes sans réponse, l'encodeur aucun.
2. **Une note unique sature.** 0,95 revenait 24 fois sur 57. Avec trois sous-notes, la valeur la plus fréquente ne revient que 9 fois.
3. **Trois passages stabilisent la note finale.** Le pire écart entre deux exécutions passe de 0,10 à environ 0,05. Température 0 et graine fixe ne suffisent pas.
4. **Demander un raisonnement écrit rend les notes moins stables.** L'écart moyen entre deux passages passe de 0,010 à 0,037.
5. **Mistral lit le modèle Pydantic.** Il suit les bornes et les descriptions des champs : le prompt n'a pas à dire comment noter.
6. **Les sous-notes s'influencent.** Sans le critère d'impact (alors `ampleur`), `lien` bouge d'au moins un point pour 5 réponses sur 57, à la hausse comme à la baisse. Avec lui, il est stable d'une exécution à l'autre.
7. **Le nom d'un critère compte, à description identique.** Passer de `lien` et `ampleur` à `pertinence` et `impact` change 9 à 11 scores de plus de 0,05 (0,13 au pire).
8. **Certains textes sont à la limite.** Nouvelle Énergie Q5, une intention sans mesure concrète, va de 0,37 à 0,60 selon les noms et les exécutions.
9. **Les poids changent peu les scores.** 0,4 / 0,3 / 0,2 ou poids égaux : 0,05 d'écart au plus. Nous gardons des poids égaux, plus simples à défendre.
10. **Les six critères de l'OCDE ne conviennent pas ici.** Leurs notes sont corrélées à 95-98 % : le modèle répète une impression générale. Ils visent surtout des interventions en cours ou terminées, et juger l'efficience ou la viabilité sur quelques lignes est spéculatif. Nous en reprenons deux termes, `pertinence` et `impact`.
11. **Nos trois sous-notes restent très liées** (corrélées à 91-95 %) : elles nuancent la note, ce ne sont pas trois mesures indépendantes.
12. **Le score ne dépend pas du nombre d'extraits.** Les comptes et les scores se lisent séparément.
