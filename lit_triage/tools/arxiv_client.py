#!/usr/bin/env python3
"""arXiv full-text search client (P1-5, gap-list item 5).

Implements HANDOFF-quota-free §4:
  - pagination via start / max_results
  - >=3s spacing between API calls (arXiv API guideline)
  - query templates in lit_triage/arxiv_queries.json (all:/cat: syntax)
  - results upserted into SQLite `papers` (added_by='arxiv_search')

V2 finding (probed 2026-12-10): a single call with max_results=2000 was
accepted (HTTP 200, no hard cap error); we still page at <=100/page.

Usage:
  python3 lit_triage/tools/arxiv_client.py
  python3 lit_triage/tools/arxiv_client.py --only h2_wrong_advice_overreliance
  python3 lit_triage/tools/arxiv_client.py --dry-run
"""
import argparse, json, os, re, sqlite3, sys, time
import urllib.parse, urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_DB = os.path.join(ROOT, "pipeline_tools", "pipeline_state.db")
TEMPLATES = os.path.join(ROOT, "lit_triage", "arxiv_queries.json")
API = "https://export.arxiv.org/api/query"
NS = {"atom": "http://www.w3.org/2005/Atom",
      "os": "http://a9.com/-/spec/opensearch/1.1/"}

def fetch(url, timeout=40):
    req = urllib.request.Request(url=url, headers={"User-Agent": "lit-triage-arxiv/0.1"})
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            last = e
            if attempt < 2:
                print(f"  WARN retry {attempt+1} after: {e}", file=sys.stderr)
                time.sleep(5)
    raise last

def parse_feed(body):
    root = ET.fromstring(body)
    total = None
    for el in root.iter():
        if el.tag.endswith("totalResults"):
            total = int((el.text or "0").strip())
            break
    papers = []
    for entry in root.findall("a:entry", {"a": "http://www.w3.org/2005/Atom"}):
        pid = title = summary = published = None
        cats = []
        for child in entry:
            tag = child.tag.split("}", 1)[-1]
            text = (child.text or "").strip()
            if tag == "id":
                pid = text
            elif tag == "title":
                title = " ".join(text.split())
            elif tag == "summary":
                summary = " ".join(text.split())
            elif tag == "published":
                published = text
        cats = [c.get("term") for c in entry.findall("{http://www.w3.org/2005/Atom}category")]
        arxiv_id = None
        if pid:
            m = re.search(r"abs/([0-9]{4}\.[0-9]{4,5}(v\d+)?)", pid)
            if m:
                arxiv_id = re.sub(r"v\d+$", "", m.group(1))
        papers.append({"arxiv_id": arxiv_id, "title": title, "summary": summary,
                       "published": published, "categories": cats, "url": pid})
    return total, papers

def upsert(con, p):
    """Dedup on arxiv_id (UNIQUE). Returns 'new' or 'exists'."""
    if not p["arxiv_id"]:
        return "skip"
    cur = con.execute("SELECT 1 FROM papers WHERE arxiv_id=?", (p["arxiv_id"],))
    if cur.fetchone():
        con.execute("UPDATE papers SET title=COALESCE(NULLIF(title,''),?) WHERE arxiv_id=?",
                    (p["title"], p["arxiv_id"]))
        return "exists"
    con.execute(
        "INSERT INTO papers(arxiv_id, title, source_file, source_type, status, added_by) "
        "VALUES(?,?,?,?,?,?)",
        (p["arxiv_id"], p["title"], p["url"], "none", "pending", "arxiv_search"))
    return "new"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "pipeline_tools", "pipeline_state.db"))
    ap.add_argument("--templates", default=TEMPLATES)
    ap.add_argument("--only", help="run a single template by name")
    ap.add_argument("--per-page", type=int, default=100)
    ap.add_argument("--spacing", type=float, default=3.5, help="seconds between calls (>=3)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = json.load(open(args.templates))
    con = None if args.dry_run else sqlite3.connect(args.db)
    if not args.dry_run:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS papers (
            id INTEGER PRIMARY KEY,
            arxiv_id TEXT, doi TEXT, title TEXT,
            source_file TEXT, source_type TEXT,
            layer_reached INTEGER DEFAULT 0,
            status TEXT DEFAULT 'pending',
            direction TEXT, added_by TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now')),
            UNIQUE(arxiv_id), UNIQUE(doi));
        """)
    grand_new = 0
    for t in cfg["templates"]:
        if args.only and t["name"] != args.only:
            continue
        cap = t.get("max_total", 200)
        start = 0
        new_count = exists_count = 0
        reported_total = None
        while start < cap:
            q = urllib.parse.quote(t["query"], safe="")
            url = f"{API}?search_query={q}&start={start}&max_results={min(args.per_page, cap - start)}"
            try:
                body = fetch(url)
            except Exception as e:
                print(f"  ERROR at start={start}: {e}", file=sys.stderr)
                break
            total, papers = parse_feed(body)
            if total is not None:
                reported_total = total
            if not papers:
                break
            for p in papers:
                r = "dry" if args.dry_run else ("skip" if not p["arxiv_id"] else
                    ("exists" if con.execute("SELECT 1 FROM papers WHERE arxiv_id=?",
                                         (p["arxiv_id"],)).fetchone() else "new"))
                if r == "new":
                    new_count += 1
                    if not args.dry_run:
                        con.execute(
                            "INSERT INTO papers(arxiv_id, title, source_file, source_type, status, added_by) "
                            "VALUES(?,?,?,?,?,?)",
                            (p["arxiv_id"], p["title"], p["url"], "none", "pending", "arxiv_search"))
                elif r == "exists":
                    exists_count += 1
            time.sleep(max(3.0, args.spacing))
            start += args.per_page
            if reported_total is not None and start >= reported_total:
                break
        print(f"template {t['name']}: new={new_count} exists={exists_count} "
              f"reported_total={reported_total} pages_until_start={start}")
        if not args.dry_run:
            con.commit()
    if not args.dry_run:
        con.commit()
        n = con.execute("SELECT COUNT(*) FROM papers WHERE added_by='arxiv_search'").fetchone()[0]
        print(f"\nDB check: papers added_by='arxiv_search': {n}")
        con.close()

if __name__ == "__main__":
    main()
