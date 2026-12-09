# Smoke test
_Exécuté le 2026-12-09 13:56_

| Vérification | Résultat |
|---|---|
| Documents indexés = documents du corpus | 2,049,729 / 2,049,729 (OK) |
| docno récupérés (200 tirés au hasard) | 200/200 |
| QID lus correctement | OK (599 requêtes, 599 éligibles) |
| Racinisation | recouvrement top-10 = 10/10 |
| Mots vides | recouvrement top-10 = 10/10 |

## Métriques BM25 (k1=1.2, b=0.75)

| Métrique | Valeur |
|---|---|
| MAP | 0.2167 |
| P@5 | 0.2207 |
| R@5 | 0.1573 |
| NDCG@5 | 0.1904 |
| Judged@5 | 0.3606 |
| n_queries | 599.0000 |

Latence : moyenne 108.84 ms, médiane 85.70 ms, P95 260.51 ms.