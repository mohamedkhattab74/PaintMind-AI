"""Run labeled retrieval evaluation. Never evaluates a live language model."""
import csv
import json
from pathlib import Path
from src.config import ROOT
from src.rag import build_index, retrieve


def main():
    cases = list(csv.DictReader((ROOT / "data" / "retrieval_cases.csv").open(encoding="utf-8")))
    store = build_index(save=False)
    rows = []
    for case in cases:
        found = [doc.metadata.get("product_id", "") for doc in retrieve(store, case["question"], k=3)]
        rows.append({**case, "retrieved_ids": ";".join(found),
                     "hit_at_3": int(case["expected_product_id"] in found)})
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    with (out / "retrieval_results.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    metrics = {"sample_size": len(rows), "hits": sum(row["hit_at_3"] for row in rows),
               "hit_at_3": sum(row["hit_at_3"] for row in rows) / len(rows),
               "note": "FAISS candidate search plus lexical reranking on 30 authored labels; no LLM calls"}
    (out / "retrieval_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
