# Infrastructure partagée — LongEval 2024 (français) — Team 0

## Source et fichiers
- Collection : LongEval CLEF 2024, partie française.
- Documents : `LongEval Train Collection\LongEval Train Collection\2023_01\french\Documents\Json` — 0 fichiers JSON.
- Requêtes : `LongEval Train Collection\LongEval Train Collection\2023_01\french\Queries\train.tsv` — 599 requêtes.
- Qrels : `LongEval Train Collection\LongEval Train Collection\2023_01\french\Qrels\train.txt` — 9,785 jugements.
- Documents indexés : 2,049,729.

## Versions logicielles
Python 3.11.9 · Java : openjdk version "17.0.21.1" 2026-11-17 · python-terrier 1.0 · pandas 3.1.1 · nltk 3.10.4

## Configuration d'indexation
- Tokeniseur : UTFTokeniser.
- Mots vides : liste française NLTK + élisions.
- Racinisation : FrenchSnowballStemmer.
- docno = identifiant original du JSON.
- Documents : 2,049,729.
- Termes uniques : 5,362,963.
- Tokens : 1,265,171,518.
- Postings : 618,453,755.

## BM25
- Modèle : BM25, k1=1.2, b=0.75.

## Évaluation
- Évaluateur utilisé : évaluateur commun du projet.
- Métriques calculées : MAP, P@5, R@5, AP, NDCG@5 et Judged@5.
- Nombre de requêtes évaluées : 599.

## Résultats
- Voir `smoke_test.md`.

## Limites
- Les qrels sont incomplets : les documents non jugés ne sont pas nécessairement non pertinents.
- Les performances dépendent du corpus, des requêtes et du protocole d'évaluation.