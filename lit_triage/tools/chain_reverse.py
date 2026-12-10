#!/usr/bin/env python3
"""Chain reaction — reverse direction: who CITES our evidence papers?

Forward snowballing followed the seeds' bibliographies and converged on the same
text-only lineage (no paper compares text vs voice vs face). The reverse direction is
the remaining chance to surface a study that BUILDS ON those papers and adds a
delivery-modality condition.

Input : evidence papers from paper_evidence (quote_verified=1) plus chain seeds
Sources: Semantic Scholar citations endpoint (titles + arXiv ids), OpenCitations
         /citations/{doi} as a keyless fallback
Filter : year >= --min-year and a modality/trust keyword in the title
Output : lit_triage/output/chain/hop<N>_refs.json in the same shape chain_hop.py consumes

Usage:
  lit_triage/venv/bin/python lit_triage/tools/chain_reverse.py --hop 4 --min-year 2021 --max 400
"""
import argparse, json, os, re, sqlite3, sys, threading, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DB = os.path.join(ROOT, "pipeline_tools", "pipeline_state.db")
OUT = os.path.join(ROOT, "lit_triage", "output", "chain")
UA = "lit-triage-chain/0.1 (mailto:hynkinglin@gmail.com)"

KEYWORDS = re.compile(
    r"modalit|voice|speech|spoken|audio|avatar|anthropomorph|human-?like|face|facial|"
    r"embodied|multimodal|chatbot|conversational|interface|medium|channel", re.I)


def http_json(url, timeout=30, attempts=3):
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                      "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            last = e
            time.sleep(4 * (i + 1))
        except Exception as e:
            last = e
            time.sleep(3)
    print(f"  WARN {url[:80]}: {last}", file=sys.stderr)
    return None


def citations_s2(paper_key):
    """paper_key: arXiv id or DOI string. Returns list of citing paper dicts."""
    if re.match(r"^\d{4}\.\d{4,5}$", paper_key):
        pid = f"arXiv:{paper_key}"
    elif "doi:" in paper_key:
        pid = f"DOI:{paper_key.split('doi:', 1)[1]}"
    elif paper_key.startswith("10."):
        pid = f"DOI:{paper_key}"
    else:
        return []
    url = (f"https://api.semanticscholar.org/graph/v1/paper/{urllib.parse.quote(pid)}"
           f"/citations?fields=title,year,externalIds&limit=200")
    data = http_json(url, timeout=40)
    if not data:
        return []
    out = []
    for item in data.get("data") or []:
        p = item.get("citingPaper") or {}
        ext = p.get("externalIds") or {}
        out.append({"title": p.get("title"), "year": p.get("year"),
                    "arxiv_id": ext.get("ArXiv"), "doi": ext.get("DOI")})
    return out


def citations_coci(doi):
    url = f"https://opencitations.net/index/coci/api/v1/citations/{urllib.parse.quote(doi)}"
    data = http_json(url, timeout=30)
    if not isinstance(data, list):
        return []
    return [{"title": None, "year": None, "arxiv_id": None, "doi": d.get("citing")}
            for d in data if d.get("citing")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hop", type=int, default=4)
    ap.add_argument("--min-year", type=int, default=2021)
    ap.add_argument("--max", type=int, default=400)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--no-coci", action="store_true")
    args = ap.parse_args()

    con = sqlite3.connect(DB)
    keys = []
    for (aid,) in con.execute("SELECT DISTINCT arxiv_id FROM paper_evidence WHERE quote_verified=1"):
        if aid:
            keys.append(aid)
    for (aid,) in con.execute("SELECT DISTINCT arxiv_id FROM chain_seeds"):
        if aid and aid not in keys:
            keys.append(aid)
    print(f"reverse search from {len(keys)} evidence-bearing papers")

    lock = threading.Lock()
    citing = {}

    def work(key):
        rows = citations_s2(key)
        if not rows and not args.no_coci and key.startswith("doi:"):
            rows = citations_coci(key.split("doi:", 1)[1])
        with lock:
            for r in rows:
                k = (r.get("doi") or r.get("arxiv_id") or r.get("title") or "").lower()
                if not k:
                    continue
                if k not in citing:
                    citing[k] = r
                    citing[k]["via"] = key

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(work, keys))
    print(f"citing records collected: {len(citing)}")

    keep, dropped_year, dropped_kw = [], 0, 0
    for r in citing.values():
        title = r.get("title") or ""
        if r.get("year") and r["year"] < args.min_year:
            dropped_year += 1
            continue
        if title and not KEYWORDS.search(title):
            dropped_kw += 1
            continue
        keep.append(r)
    keep.sort(key=lambda r: (-(r.get("year") or 0)))
    keep = keep[:args.max]
    print(f"after filter: {len(keep)} (dropped {dropped_year} old, {dropped_kw} off-topic titles)")

    refs = []
    for r in keep:
        refs.append({"title": r.get("title") or f"[citing {r['doi']}]", "year": r.get("year"),
                     "authors": None, "venue": None, "seeds": [f"reverse:{r.get('via')}"],
                     "doi": r.get("doi"), "arxiv_id": r.get("arxiv_id"),
                     "resolve_source": "reverse-s2" if r.get("arxiv_id") else "reverse-doi",
                     "similarity": 1.0})
    path = os.path.join(OUT, f"hop{args.hop}_refs.json")
    json.dump({"hop": args.hop, "seeds": [{"key": k, "title": "evidence", "pdf": None} for k in keys],
               "n_refs": len(refs),
               "n_resolved_arxiv": sum(1 for r in refs if r["arxiv_id"]),
               "coverage": round(sum(1 for r in refs if r["arxiv_id"]) / max(1, len(refs)), 3),
               "references": refs}, open(path, "w"), ensure_ascii=False, indent=1)
    print(f"{len(refs)} reverse candidates -> {path}")
    con.close()


if __name__ == "__main__":
    main()
