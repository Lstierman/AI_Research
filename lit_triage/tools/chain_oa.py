#!/usr/bin/env python3
"""Chain reaction — DOI -> open-access full text via Unpaywall (free, no key).

arXiv only covers part of a bibliography (measured 2026-12-10: 4-9% of the seed
references resolved to arXiv). Unpaywall answers per DOI in ~0.2 s and returned an
OA pdf/url for 11/20 sampled DOIs, so it is the cheapest way to lift coverage.

Only open-access locations are used; nothing here attempts to bypass a paywall.

Usage:
  lit_triage/venv/bin/python lit_triage/tools/chain_oa.py --hop 1 --max 260 --workers 8
Writes back into lit_triage/output/chain/hop<N>_refs.json: oa_url / oa_host_type / oa_status
"""
import argparse, json, os, threading, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "lit_triage", "output", "chain")
MAILTO = "hynkinglin@gmail.com"


def unpaywall(doi):
    url = f"https://api.unpaywall.org/v2/{urllib.parse.quote(doi)}?email={MAILTO}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "lit-triage-chain/0.1"})
        with urllib.request.urlopen(req, timeout=25) as r:
            j = json.load(r)
    except Exception as e:
        return {"oa_status": "error", "oa_error": str(e)[:80]}
    best = j.get("best_oa_location") or {}
    pdf = best.get("url_for_pdf") or ""
    page = best.get("url") or ""
    return {"oa_status": "oa" if (pdf or page) else "closed",
            "oa_url": pdf or page,
            "oa_is_pdf": bool(pdf),
            "oa_host_type": best.get("host_type"),
            "oa_version": best.get("version"),
            "oa_title": (j.get("title") or "")[:160],
            "oa_year": j.get("year")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hop", type=int, default=1)
    ap.add_argument("--max", type=int, default=300)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--rps", type=float, default=5.0)
    args = ap.parse_args()

    path = os.path.join(OUT, f"hop{args.hop}_refs.json")
    data = json.load(open(path))
    todo = [r for r in data["references"]
            if r.get("doi") and not r.get("arxiv_id") and not r.get("oa_status")]
    todo = todo[:args.max]
    print(f"hop {args.hop}: {len(todo)} DOIs for Unpaywall ({args.rps}/s)")

    lock = threading.Lock()
    next_slot = [time.monotonic()]

    def gate():
        with lock:
            now = time.monotonic()
            slot = max(now, next_slot[0])
            next_slot[0] = slot + 1.0 / args.rps
        d = slot - time.monotonic()
        if d > 0:
            time.sleep(d)

    def work(r):
        gate()
        return r, unpaywall(r["doi"])

    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for r, res in ex.map(work, todo):
            r.update(res)
            done += 1
            if done % 50 == 0:
                print(f"  {done}/{len(todo)}")

    oa = sum(1 for r in todo if r.get("oa_status") == "oa")
    pdf = sum(1 for r in todo if r.get("oa_is_pdf"))
    data["oa_resolved"] = oa
    data["oa_pdf"] = pdf
    json.dump(data, open(path, "w"), ensure_ascii=False, indent=1)
    print(f"OA: {oa}/{len(todo)} with a location, {pdf} direct PDFs -> {path}")


if __name__ == "__main__":
    main()
