#!/usr/bin/env python3
"""COCI snowball client (P1-3, gap-list item 3).

Full COCI dump is 83-160 GB zip (uncompressed up to 5 TB) -> not feasible locally.
This client uses the OpenCitations Index REST API for targeted snowballing from
the seed set (lit_triage/coci_seeds.json), storing edges in SQLite table
`coci_citations` so one SQL query answers "citing/cited counts per paper".

API endpoints (verified 2026-12-10):
  GET https://opencitations.net/index/coci/api/v1/citations/{doi}   -> papers citing the DOI (incoming)
  GET https://opencitations.net/index/coci/api/v1/references/{doi}  -> references of the DOI (outgoing)
Notes:
  - arXiv-only papers: DataCite DOI form 10.48550/arXiv.<id> (responses use lowercase 'arxiv').
  - COCI does not index very recent papers yet (CHI 2026 / SSRN 2026 probes: 0 records).

Rate limit: 1 request/second (polite default).

Usage:
  python3 lit_triage/tools/coci_client.py --depth 1
  python3 lit_triage/tools/coci_client.py --depth 2 --max-papers 50
"""
import argparse, json, sqlite3, sys, time
import urllib.parse, urllib.request

import os

HERE = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_DB = os.path.join(ROOT, "pipeline_tools", "pipeline_state.db")
SEEDS_FILE = os.path.join(ROOT, "lit_triage", "coci_seeds.json")
API = "https://opencitations.net/index/coci/api/v1"
RPS = 1.0  # seconds between requests

SCHEMA = """
CREATE TABLE IF NOT EXISTS coci_citations (
    oci TEXT PRIMARY KEY,
    citing TEXT,
    cited TEXT,
    time TEXT,
    direction TEXT,                -- 'cited_by' (incoming) | 'references' (outgoing)
    seed_key TEXT,                 -- seed this edge was discovered from
    fetched_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_coci_citing ON coci_citations(citing);
CREATE INDEX IF NOT EXISTS idx_coci_cited ON coci_citations(cited);
CREATE INDEX IF NOT EXISTS idx_coci_seed ON coci_citations(seed_key);
"""

def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "lit-triage-coci/0.1",
                                              "Accept": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return []
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))
        except Exception:
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))

def store(con, records, direction, seed_key):
    n = 0
    for rec in records:
        cur = con.execute(
            "INSERT OR IGNORE INTO coci_citations(oci,citing,cited,time,direction,seed_key) "
            "VALUES(?,?,?,?,?,?)",
            (rec.get("oci"), rec.get("citing"), rec.get("cited"),
             rec.get("creation") or "", direction, seed_key))
        if cur.rowcount:
            n += 1
    con.commit()
    return n

def snowball(con, start_doi, seed_key, depth, max_papers, stats):
    """BFS over the citation graph: incoming + outgoing edges per paper."""
    queue = [(start_doi, seed_key)]
    seen = {start_doi.lower()}
    for level in range(depth):
        while queue:
            if stats["fetched"] >= max_papers:
                print(f"  cap {max_papers} papers reached; stopping after depth {level+1}")
                break
            doi, sk = queue.pop(0)
            stats["fetched"] += 1
            for direction, endpoint in (("cited_by", "citations"), ("references", "references")):
                url = f"{API}/{endpoint}/{urllib.parse.quote(doi, safe='')}"
                try:
                    recs = fetch(url)
                except Exception as e:
                    print(f"  WARN fetch failed {doi} [{direction}]: {e}", file=sys.stderr)
                    recs = []
                stats["requests"] += 1
                store(con, recs, direction, seed_key if level == 0 else None)
                time.sleep(RPS)
            if level + 1 < depth:
                for (nd,) in con.execute(
                    "SELECT DISTINCT citing FROM coci_citations "
                    "WHERE cited=? AND direction='references'", (doi,)):
                    if nd and nd.lower() != doi.lower() and nd not in seen:
                        seen.add(nd.lower())
                        queue.append((nd, seed_key))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--seeds", default=SEEDS_FILE)
    ap.add_argument("--depth", type=int, default=1)
    ap.add_argument("--max-papers", type=int, default=100)
    args = ap.parse_args()

    con = sqlite3.connect(args.db)
    con.executescript(SCHEMA)
    seeds = json.load(open(args.seeds))["seeds"]
    stats = {"fetched": 0, "requests": 0}
    for s in seeds:
        dois = [v for k, v in s["identifiers"].items() if "doi" in k]
        # arXiv-only seeds: also probe the DataCite DOI form COCI uses
        ax = s["identifiers"].get("arxiv")
        if ax:
            doi_candidates = [f"10.48550/arXiv.{ax}"] + dois
        else:
            doi_candidates = dois
        best, best_n = None, -1
        for d in doi_candidates:
            recs = fetch(f"{API}/citations/{urllib.parse.quote(d, safe='')}")
            stats["requests"] += 1
            time.sleep(RPS)
            if len(recs) > best_n:
                best, best_n = d, len(recs)
            if best_n > 0:
                break
        if best is None or best_n <= 0:
            print(f"seed #{s['n']} {s['key']}: not in COCI (probed {dois}) -> snowball skipped, use arXiv layer")
            continue
        print(f"seed #{s['n']} {s['key']}: using {best} ({best_n} incoming), depth={args.depth}")
        snowball(con, best, s["key"], args.depth, args.max_papers, stats)

    print("\nPer-seed edge counts (acceptance check):")
    for row in con.execute(
        "SELECT seed_key, direction, COUNT(*) FROM coci_citations "
        "WHERE seed_key IS NOT NULL GROUP BY seed_key, direction ORDER BY seed_key"):
        print(f"  {row[0]:30} {row[1]:11} {row[2]}")
    total = con.execute("SELECT COUNT(*) FROM coci_citations").fetchone()[0]
    print(f"total edges in coci_citations: {total}")
    con.close()

if __name__ == "__main__":
    main()
