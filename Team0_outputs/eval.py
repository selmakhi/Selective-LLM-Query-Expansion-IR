#!/usr/bin/env python3
"""
eval.py - Script d'évaluation COMMUN à toutes les équipes (Team 0)
===================================================================
Projet : Selective LLM-Based Query Expansion for French IR (LongEval 2024)

Métriques : P@5, R@5, AP (-> MAP en moyenne), NDCG@5  (+ Judged@5 à titre de diagnostic)

Conventions (à recopier dans le README) :
  * Qrels LongEval : relevance in {0, 1, 2}.
  * P@5, R@5, AP : conversion BINAIRE  ->  pertinent  <=>  relevance >= 1.
  * NDCG@5       : utilise les niveaux GRADUÉS (0/1/2), gain linéaire (gain = relevance).
  * P@5 : dénominateur FIXE = 5 (même si moins de 5 documents sont retournés).
  * Requête sans aucun document pertinent dans les qrels : EXCLUE (ids rapportés).
  * Requête sans aucun document retourné : scores = 0 pour toutes les métriques.
  * Document retourné mais non jugé : considéré non pertinent (Judged@5 le mesure).
  * Même implémentation (ir_measures) pour toutes les configurations.

Utilisation en bibliothèque :
    from eval import load_qrels, evaluate
    res = evaluate(run_df, qrels, query_ids=ids)
    res["per_query"], res["aggregate"], res["excluded"]

Utilisation en ligne de commande :
    python eval.py --run run.trec --qrels train.txt --out results/baseline \
                   [--queries allocation_team1.csv]
Le run est au format TREC : qid Q0 docno rank score tag   (ou CSV avec colonnes
query_id, doc_id, score).
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
import ir_measures
from ir_measures import P, R, AP, nDCG, Judged

METRICS = [P(rel=1) @ 5, R(rel=1) @ 5, AP(rel=1), nDCG @ 5, Judged @ 5]
# ir_measures n'affiche pas rel=1 (valeur par défaut) dans le nom des mesures
FRIENDLY = {
    "P@5": "P@5", "P(rel=1)@5": "P@5",
    "R@5": "R@5", "R(rel=1)@5": "R@5",
    "AP": "AP", "AP(rel=1)": "AP",
    "nDCG@5": "NDCG@5",
    "Judged@5": "Judged@5",
}
MAIN_COLS = ["P@5", "R@5", "AP", "NDCG@5"]


# --------------------------------------------------------------------------- #
# Chargement
# --------------------------------------------------------------------------- #
def load_qrels(path):
    """Qrels TREC : qid  iteration  docno  relevance  ->  query_id, doc_id, relevance.
    Les identifiants sont lus comme TEXTE pour être conservés à l'identique."""
    q = pd.read_csv(path, sep=r"\s+", header=None,
                    names=["query_id", "iteration", "doc_id", "relevance"],
                    dtype={"query_id": str, "iteration": str, "doc_id": str})
    q["relevance"] = q["relevance"].astype(int)
    return q[["query_id", "doc_id", "relevance"]]


def load_queries(path):
    """Fichier queries (tsv sans en-tête) : qid <tab> texte."""
    return pd.read_csv(path, sep="\t", header=None, names=["query_id", "query"],
                       dtype=str)


def load_run(path):
    """Lit un run TREC (qid Q0 docno rank score tag) ou un CSV (query_id, doc_id, score)."""
    if path.endswith(".csv"):
        run = pd.read_csv(path, dtype={"query_id": str, "doc_id": str})
    else:
        run = pd.read_csv(path, sep=r"\s+", header=None,
                          names=["query_id", "q0", "doc_id", "rank", "score", "tag"],
                          dtype={"query_id": str, "doc_id": str})
    return run[["query_id", "doc_id", "score"]]


def write_trec_run(run, path, tag="run"):
    """Écrit un run au format TREC standard (rang recalculé par score décroissant)."""
    run = run.sort_values(["query_id", "score"], ascending=[True, False]).copy()
    run["rank"] = run.groupby("query_id").cumcount()
    with open(path, "w", encoding="utf-8") as f:
        for r in run.itertuples(index=False):
            f.write(f"{r.query_id} Q0 {r.doc_id} {r.rank} {r.score:.6f} {tag}\n")


def _normalize_run(run):
    cols = {"qid": "query_id", "docno": "doc_id", "docid": "doc_id"}
    run = run.rename(columns={k: v for k, v in cols.items() if k in run.columns})
    missing = {"query_id", "doc_id", "score"} - set(run.columns)
    if missing:
        raise ValueError(f"Colonnes manquantes dans le run : {sorted(missing)}")
    run = run[["query_id", "doc_id", "score"]].copy()
    run["query_id"] = run["query_id"].astype(str)
    run["doc_id"] = run["doc_id"].astype(str)
    run["score"] = run["score"].astype(float)
    # un document ne doit apparaître qu'une fois par requête
    run = (run.sort_values("score", ascending=False)
              .drop_duplicates(["query_id", "doc_id"]))
    return run


# --------------------------------------------------------------------------- #
# Évaluation
# --------------------------------------------------------------------------- #
def evaluate(run, qrels, query_ids=None):
    """Évalue un run.

    Retourne un dict :
      per_query : DataFrame (query_id, P@5, R@5, AP, NDCG@5, Judged@5)
      aggregate : dict (MAP, P@5, R@5, NDCG@5, Judged@5, n_queries)
      excluded  : liste de (query_id, raison)
      no_results: ids évalués mais sans aucun document retourné (scores = 0)
    """
    run = _normalize_run(run)
    qrels = qrels.copy()
    qrels["query_id"] = qrels["query_id"].astype(str)
    qrels["doc_id"] = qrels["doc_id"].astype(str)

    requested = set(map(str, query_ids)) if query_ids is not None \
        else set(qrels["query_id"])
    with_rel = set(qrels.loc[qrels["relevance"] >= 1, "query_id"])

    excluded = [(q, "aucun document pertinent dans les qrels")
                for q in sorted(requested - with_rel)]
    eval_ids = sorted(requested & with_rel)
    if not eval_ids:
        raise ValueError("Aucune requête évaluable (qrels sans pertinent ?).")

    q_sub = qrels[qrels["query_id"].isin(eval_ids)]
    r_sub = run[run["query_id"].isin(eval_ids)]
    no_results = sorted(set(eval_ids) - set(r_sub["query_id"]))

    rows = {}
    for m in ir_measures.iter_calc(METRICS, q_sub, r_sub):
        rows.setdefault(m.query_id, {})[FRIENDLY[str(m.measure)]] = m.value
    per_query = pd.DataFrame.from_dict(rows, orient="index")
    per_query = per_query.reindex(eval_ids).fillna(0.0)          # sans résultat -> 0
    per_query = per_query[MAIN_COLS + ["Judged@5"]]
    per_query.index.name = "query_id"
    per_query = per_query.reset_index()

    aggregate = {
        "MAP": float(per_query["AP"].mean()),
        "P@5": float(per_query["P@5"].mean()),
        "R@5": float(per_query["R@5"].mean()),
        "NDCG@5": float(per_query["NDCG@5"].mean()),
        "Judged@5": float(per_query["Judged@5"].mean()),
        "n_queries": int(len(per_query)),
    }
    return {"per_query": per_query, "aggregate": aggregate,
            "excluded": excluded, "no_results": no_results}


def compare(per_a, per_b, metric="AP"):
    """Comparaison appariée de deux configurations (même requêtes).
    Retourne moyenne A/B, différence, victoires/défaites/égalités et tests de
    significativité (t-test apparié, Wilcoxon). Utile pour 'les gains sont-ils
    portés par quelques requêtes seulement ?'."""
    from scipy import stats
    m = per_a[["query_id", metric]].merge(per_b[["query_id", metric]],
                                          on="query_id", suffixes=("_a", "_b"))
    a, b = m[f"{metric}_a"].values, m[f"{metric}_b"].values
    d = b - a
    out = {"metric": metric, "n": int(len(m)), "mean_A": float(a.mean()),
           "mean_B": float(b.mean()), "mean_diff_B_minus_A": float(d.mean()),
           "wins_B": int((d > 1e-12).sum()), "losses_B": int((d < -1e-12).sum()),
           "ties": int((np.abs(d) <= 1e-12).sum())}
    if len(m) > 1 and np.any(d != 0):
        out["p_ttest"] = float(stats.ttest_rel(b, a).pvalue)
        try:
            out["p_wilcoxon"] = float(stats.wilcoxon(b, a).pvalue)
        except ValueError:
            out["p_wilcoxon"] = None
    else:
        out["p_ttest"] = out["p_wilcoxon"] = None
    return out


def save_results(result, out_prefix):
    """Écrit <prefix>_per_query.csv et <prefix>_aggregate.json."""
    os.makedirs(os.path.dirname(out_prefix) or ".", exist_ok=True)
    result["per_query"].to_csv(out_prefix + "_per_query.csv", index=False)
    meta = {"aggregate": result["aggregate"],
            "excluded": result["excluded"],
            "no_results": result["no_results"]}
    with open(out_prefix + "_aggregate.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv=None):
    ap = argparse.ArgumentParser(description="Évaluation commune P@5/R@5/MAP/NDCG@5")
    ap.add_argument("--run", required=True, help="run TREC ou CSV")
    ap.add_argument("--qrels", required=True, help="fichier qrels officiel")
    ap.add_argument("--queries", help="CSV/TSV des qid à évaluer (colonne qid ou query_id)")
    ap.add_argument("--out", help="préfixe de sortie (sans extension)")
    a = ap.parse_args(argv)

    qrels = load_qrels(a.qrels)
    run = load_run(a.run)
    ids = None
    if a.queries:
        sep = "\t" if a.queries.endswith(".tsv") else ","
        q = pd.read_csv(a.queries, sep=sep, dtype=str)
        col = "query_id" if "query_id" in q.columns else "qid"
        ids = q[col].tolist()

    res = evaluate(run, qrels, ids)
    print(json.dumps(res["aggregate"], indent=2))
    if res["excluded"]:
        print(f"{len(res['excluded'])} requête(s) exclue(s) :", res["excluded"][:5], "...")
    if res["no_results"]:
        print(f"{len(res['no_results'])} requête(s) sans résultat (scores = 0)")
    if a.out:
        save_results(res, a.out)
        print("Résultats écrits dans", a.out + "_*")


if __name__ == "__main__":
    sys.exit(main())
