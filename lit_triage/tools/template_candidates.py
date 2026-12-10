#!/usr/bin/env python3
"""Query-template candidate probe (gate 1 evidence tool).

For a candidate arXiv query: fetch the top N results, fetch their abstracts,
label them with the same beam relevance filter used for the corpus, and report
precision (share of non-auxiliary labels). Used to compare a proposed template
against the current one before a human signs off on gate 1 — the tool never
changes `lit_triage/arxiv_queries.json`.

Usage:
  lit_triage/venv/bin/python lit_triage/tools/template_candidates.py \
      --name h3_v2 --query '(all:"error detection" OR ...) AND (cat:cs.HC)' --max 100

Output: lit_triage/output/gate1/candidates/<name>.json
"""
import argparse, json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from relevance_filter import Beam, label_batch, load_env  # noqa: E402

API = "https://export.arxiv.org/api/query"
UA = "lit-triage/0.1"
OUT = os.path.join(ROOT, "lit_triage", "output", "gate1", "candidates")


def fetch(url, timeout=60, attempts=3):
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            last = e
            if i < attempts - 1:
                time.sleep(5)
    raise last


def parse(body):
    root = ET.fromstring(body)
    total = None
    for el in root.iter():
        if el.tag.endswith("totalResults"):
            total = int((el.text or "0").strip())
    papers = []
    for entry in root.findall("{http://www.w3.org/2005/Atom}entry"):
        aid = abstract = title = None
        for child in entry:
            tag = child.tag.split("}", 1)[-1]
            text = " ".join((child.text or "").split())
            if tag == "id":
                m = re.search(r"abs/([0-9]{4}\.[0-9]{4,5}(v\d+)?)", text)
                if m:
                    aid = re.sub(r"v\d+$", "", m.group(1))
            elif tag == "title":
                title = text
            elif tag == "summary":
                abstract = text
        if aid and title:
            papers.append({"id": None, "arxiv_id": aid, "title": title, "abstract": abstract or ""})
    return total, papers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--query", required=True)
    ap.add_argument("--max", type=int, default=100)
    ap.add_argument("--batch", type=int, default=10)
    ap.add_argument("--concurrency", type=int, default=16)
    args = ap.parse_args()

    os.makedirs(OUT, exist_ok=True)
    load_env()
    q = urllib.parse.quote(args.query, safe="")
    body = fetch(f"{API}?search_query={q}&start=0&max_results={min(args.max, 100)}")
    total, papers = parse(body)
    time.sleep(3.5)
    print(f"{args.name}: reported_total={total} sample={len(papers)}")

    # fetch abstracts for the sample (they are already in the feed, reuse them)
    for i, p in enumerate(papers, 1):
        p["id"] = i  # local synthetic id for the labeler
    beam = Beam()
    labelled = {}
    for i in range(0, len(papers), args.batch):
        chunk = papers[i:i + args.batch]
        recs, hit = label_batch(beam, chunk)
        if hit:
            print("429 — aborting probe", file=sys.stderr)
            sys.exit(2)
        labelled.update(recs)

    out = []
    for p in papers:
        rec = labelled.get(p["id"], {})
        out.append({"rank": p["id"], "arxiv_id": p["arxiv_id"], "title": p["title"],
                    "relevant": rec.get("relevant"), "direction": rec.get("direction"),
                    "reason": rec.get("reason")})
    rel = [r for r in out if r["relevant"] == "yes"]
    directional = [r for r in out if r["direction"] in ("for", "against")]
    payload = {"name": args.name, "query": args.query, "reported_total": total,
               "sample_size": len(out), "relevant": len(rel),
               "precision": round(len(rel) / len(out), 3) if out else 0,
               "directional": len(directional), "requests": beam.requests,
               "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "papers": out}
    path = os.path.join(OUT, f"{args.name}.json")
    json.dump(payload, open(path, "w"), ensure_ascii=False, indent=1)
    print(f"precision={payload['precision']} relevant={len(rel)}/{len(out)} "
          f"directional={len(directional)} -> {path}")


if __name__ == "__main__":
    main()
