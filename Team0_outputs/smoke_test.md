# Smoke test
_Exécuté le 2026-11-28 16:59_

| Vérification | Résultat |
|---|---|
| Documents indexés = documents du corpus | 2,049,729 / 2,049,729 (OK) |
| docno récupérés (200 tirés au hasard) | 200/200 |
| QID lus correctement | OK (599 requêtes, 599 éligibles) |
| Racinisation | recouvrement top-10 = 10/10 |
| Mots vides | recouvrement top-10 = 0/10 |

## Métriques BM25 (k1=1.2, b=0.75)

| Métrique | Valeur |
|---|---|
| P@5 | 0.2207 |
| R@5 | 0.1573 |
| AP | 0.2167 |
| NDCG@5 | 0.1728 |

Latence : moyenne 158.1 ms, médiane 130.9 ms, P95 320.4 ms.