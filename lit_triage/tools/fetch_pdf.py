#!/usr/bin/env python3
"""Layer-3 arXiv PDF fetch (prefetch + later layer-3 writeback).

Downloads open-access arXiv PDFs for a list of paper ids, validates the file,
and records the result in a manifest. Prefetch by default (no DB writes);
`--write-db` sets source_file / source_type='pdf' / layer_reached=3 later,
after gate 2 inclusion.

Usage:
  python3 lit_triage/tools/fetch_pdf.py --from-review lit_triage/output/layer2/top_review_30.md
  python3 lit_triage/tools/fetch_pdf.py --ids 16,98,8 --spacing 3.5
  python3 lit_triage/tools/fetch_pdf.py --ids 16 --write-db
"""
import argparse, json, os, re, sqlite3, sys, time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DB = os.path.join(ROOT, "pipeline_tools", "pipeline_state.db")
OUT = os.path.join(ROOT, "lit_triage", "output", "pdf")
MANIFEST = os.path.join(OUT, "manifest.json")
UA = "lit-triage/0.1 (research pipeline; contact: repo owner)"


def ids_from_review(path, limit=None):
    ids = []
    for line in open(path):
        m = re.match(r"\|\s*\d+\s*\|\s*(\d+)\s*\|", line.strip())
        if m:
            ids.append(int(m.group(1)))
    return ids[:limit] if limit else ids


def download(arxiv_id, dest, attempts=3):
    url = f"https://arxiv.org/pdf/{arxiv_id}"
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            if not data.startswith(b"%PDF"):
                raise ValueError("not a PDF payload")
            if len(data) < 50_000:
                raise ValueError(f"payload too small ({len(data)} bytes)")
            with open(dest, "wb") as fh:
                fh.write(data)
            return True, len(data), ""
        except Exception as e:
            last = e
            if i < attempts - 1:
                time.sleep(5)
    return False, 0, str(last)[:160]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", help="comma separated paper ids")
    ap.add_argument("--from-review", help="markdown table with '| n | id | ...' rows")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--spacing", type=float, default=3.5)
    ap.add_argument("--write-db", action="store_true")
    args = ap.parse_args()

    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    if args.ids:
        ids = [int(x) for x in args.ids.split(",") if x.strip()]
    elif args.from_review:
        ids = ids_from_review(args.from_review, args.limit)
    else:
        ap.error("pass --ids or --from-review")
    ids = list(dict.fromkeys(ids))
    print(f"fetch_pdf: {len(ids)} ids, spacing {args.spacing}s, write_db={args.write_db}")

    os.makedirs(OUT, exist_ok=True)
    manifest = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "papers": []}
    if os.path.exists(MANIFEST):
        try:
            old = json.load(open(MANIFEST))
            manifest["papers"] = [p for p in old.get("papers", []) if p.get("id") not in ids]
        except Exception:
            pass

    ok = fail = 0
    for n, pid in enumerate(ids, 1):
        row = con.execute("SELECT arxiv_id FROM papers WHERE id=?", (pid,)).fetchone()
        if not row or not row["arxiv_id"]:
            print(f"{pid} - fail no arxiv_id")
            manifest["papers"].append({"id": pid, "arxiv_id": None, "path": None,
                                       "bytes": 0, "ok": False, "error": "no arxiv_id"})
            fail += 1
            continue
        aid = row["arxiv_id"]
        dest = os.path.join(OUT, f"{aid}.pdf")
        if os.path.exists(dest) and os.path.getsize(dest) > 50_000:
            print(f"{pid} {aid} ok cached {os.path.getsize(dest)}")
            manifest["papers"].append({"id": pid, "arxiv_id": aid, "path": os.path.relpath(dest, ROOT),
                                       "bytes": os.path.getsize(dest), "ok": True, "error": ""})
            ok += 1
            continue
        good, size, err = download(aid, dest)
        print(f"{pid} {aid} {'ok' if good else 'fail'} {size if good else err}")
        manifest["papers"].append({"id": pid, "arxiv_id": aid,
                                   "path": os.path.relpath(dest, ROOT) if good else None,
                                   "bytes": size, "ok": good, "error": err})
        if good:
            ok += 1
        else:
            fail += 1
        if n < len(ids):
            time.sleep(args.spacing)

    json.dump(manifest, open(MANIFEST, "w"), ensure_ascii=False, indent=1)
    print(f"\nmanifest: total={len(manifest['papers'])} ok={ok} fail={fail}")

    if args.write_db:
        n = 0
        for p in manifest["papers"]:
            if p["ok"]:
                con.execute(
                    "UPDATE papers SET source_file=?, source_type='pdf', layer_reached=3, "
                    "status='done', updated_at=datetime('now') WHERE id=?",
                    (p["path"], p["id"]))
                n += 1
        con.execute("PRAGMA busy_timeout=30000")
        con.commit()
        print(f"writeback: {n} papers -> layer_reached=3, source_type=pdf, status=done")
    con.close()


if __name__ == "__main__":
    main()
