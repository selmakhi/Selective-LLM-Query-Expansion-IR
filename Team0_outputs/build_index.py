#!/usr/bin/env python3
"""
build_index.py - Construction de l'index Terrier partagé (LongEval 2024, français)
==================================================================================
Lit les fichiers JSON de la collection (liste de {"id": ..., "contents": ...}),
construit UN index Terrier unique et écrit index_build_info.json (statistiques,
durée, versions, configuration française).

Configuration de traitement du texte (documentée pour le README) :
  * Tokeniseur : UTFTokeniser de Terrier (gère les accents, minuscules)
  * Mots vides : liste française NLTK (+ élisions l, d, j, m, n, s, t, c, qu, y)
  * Racinisation : Snowball français de Terrier (FrenchSnowballStemmer)
  * docno : identifiant externe conservé À L'IDENTIQUE (champ "id" du JSON)
La même configuration est relue depuis l'index au moment de la recherche.

Exemple :
    python build_index.py --json-dir "LongEval Train Collection/LongEval Train Collection/2023_01/french/Documents/Json" \
                          --index-dir Team0_outputs/longeval_french_index

Test rapide sur 2 fichiers :  ajouter  --limit-files 2
"""
import argparse
import json
import os
import platform
import sys
import time

EXTRA_STOPWORDS = ["l", "d", "j", "m", "n", "s", "t", "c", "qu", "y"]


def french_stopwords():
    import nltk
    try:
        from nltk.corpus import stopwords
        words = stopwords.words("french")
    except LookupError:
        nltk.download("stopwords", quiet=True)
        from nltk.corpus import stopwords
        words = stopwords.words("french")
    return sorted(set(w.lower() for w in words) | set(EXTRA_STOPWORDS))



def doc_iter(json_dir, limit_files=None):
    """Génère les documents et affiche la progression."""
    files = sorted(
        f for f in os.listdir(json_dir)
        if f.lower().endswith((".txt", ".json"))
    )

    if limit_files:
        files = files[:limit_files]

    total_files = len(files)
    total_docs = 0

    for file_number, fn in enumerate(files, start=1):
        file_path = os.path.join(json_dir, fn)

        with open(file_path, encoding="utf-8") as f:
            documents = json.load(f)

        for d in documents:
            docno = d["id"]
            assert len(docno) <= 20, f"docno trop long : {docno}"

            total_docs += 1

            if total_docs % 10000 == 0:
                print(
                    f"Documents lus : {total_docs:,}",
                    flush=True
                )

            yield {
                "docno": docno,
                "text": d.get("contents") or ""
            }

        print(
            f"Fichier {file_number}/{total_files} terminé : {fn}",
            flush=True
        )

    print(f"Total de documents lus : {total_docs:,}", flush=True)



def init_terrier():
    import pyterrier as pt
    try:
        pt.java.init()          # PyTerrier >= 0.11
    except AttributeError:
        pt.init()               # anciennes versions
    return pt


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--json-dir", required=True)
    ap.add_argument("--index-dir", required=True)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--stemmer", default="FrenchSnowballStemmer",
                    help="classe Terrier de racinisation")
    ap.add_argument("--limit-files", type=int, default=None,
                    help="n'indexer que les N premiers fichiers (tests)")
    a = ap.parse_args(argv)

    pt = init_terrier()
    stop = french_stopwords()
    print(f"{len(stop)} mots vides français | stemmer = {a.stemmer} | tokeniseur = utf")

    indexer = pt.IterDictIndexer(
        a.index_dir,
        meta={"docno": 20}, meta_reverse=["docno"], text_attrs=["text"],
        tokeniser="utf", stemmer=a.stemmer, stopwords=stop,
        threads=a.threads, overwrite=True, verbose=True,
    )

    t0 = time.perf_counter()
    index_ref = indexer.index(doc_iter(a.json_dir, a.limit_files))
    duration = time.perf_counter() - t0

    index = pt.terrier.IndexFactory.of(index_ref) if hasattr(pt, "terrier") \
        else pt.IndexFactory.of(index_ref)
    st = index.getCollectionStatistics()
    info = {
        "index_dir": a.index_dir,
        "build_seconds": round(duration, 1),
        "n_documents": int(st.getNumberOfDocuments()),
        "n_tokens": int(st.getNumberOfTokens()),
        "n_unique_terms": int(st.getNumberOfUniqueTerms()),
        "n_postings": int(st.getNumberOfPointers()),
        "avg_doc_length": float(st.getAverageDocumentLength()),
        "stemmer": a.stemmer, "tokeniser": "UTFTokeniser",
        "n_stopwords": len(stop), "limit_files": a.limit_files,
        "python": sys.version.split()[0], "platform": platform.platform(),
        "pyterrier": getattr(pt, "__version__", "?"),
    }
    out = os.path.join(a.index_dir, "index_build_info.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2, ensure_ascii=False)
    print(json.dumps(info, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
