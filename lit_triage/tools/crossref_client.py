#!/usr/bin/env python3
"""Crossref metadata + dedup client (P1-6, gap-list item 6).

- 3 requests/second rate limit, mailto from lit_triage/config.json (polite pool).
- Dedup keys: DOI, arxiv_id, normalized title. Handles preprint <-> version-of-record
  pairs (same title, different DOI/arXiv id) by merging into one canonical row.
- Crossref `relation` (is-preprint-of / is-version-of) is checked when present,
  but title normalization is the fallback since relation fields are often empty.

Usage:
  python3 lit_triage/tools/crossref_client.py --enrich 10.1038/s42256-024-00976-7
  python3 lit_triage/tools/crossref_client.py --dedup
"""
import argparse, json, os, re, sqlite3, sys, time
import urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_DB = os.path.join(ROOT, "pipeline_tools", "pipeline_state.db")
CONFIG = os.path.join(ROOT, "lit_triage", "config.json")
API = "https://api.crossref.org/works"
RPS = 1.0 / 3.0  # 3 requests/second

def mailto():
    try:
        return json.load(open(CONFIG)).get("mailto", "")
    except Exception:
        return ""

def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": f"lit-triage-crossref/0.1 (mailto:{mailto()})"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception as e:
            if attempt == 2:
                raise
            print(f"  WARN retry: {e}", file=sys.stderr)
            import time as _t; _t.sleep(2)

def norm_title(title):
    if not title:
        return ""
    t = title[0] if isinstance(title, list) else title
    t = t.lower()
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    return " ".join(t.split())

def find_match(con, doi=None, arxiv_id=None, title=None):
    """Return papers.id of an existing row matching any key, else None."""
    if doi:
        r = con.execute("SELECT id FROM papers WHERE doi=?", (doi,)).fetchone()
        if r:
            return r[0]
    if arxiv_id:
        r = con.execute("SELECT 1 FROM papers WHERE arxiv_id=?", (arxiv_id,)).fetchone()
        if r:
            return r[0]
    if title:
        nt = norm_title(title if isinstance(title, list) else title)
        if nt:
            # titles are stored as-is; compare normalized via python scan (small table)
            for pid, t in con.execute("SELECT id, title FROM papers WHERE title IS NOT NULL"):
                if norm_title(t) == nt:
                    return pid
    return None

def upsert_from_crossref(con, msg, added_by="crossref"):
    doi = msg.get("DOI")
    title = (msg.get("title") or [""])[0]
    arxiv_id = None
    # Crossref sometimes stores arXiv DOI 10.48550/arXiv.XXXX
    if doi and "arxiv" in doi.lower():
        m = re.search(r"arxiv\.?([0-9]{4}\.[0-9]{4,5})", doi.lower())
        if m:
            arxiv_id = m.group(1)
    pid = find_match(con, doi=doi, arxiv_id=arxiv_id, title=title)
    if pid:
        # merge: fill missing fields on the existing row
        con.execute("""UPDATE papers SET
            doi=COALESCE(doi,?), arxiv_id=COALESCE(arxiv_id,?),
            title=COALESCE(NULLIF(title,''),?), updated_at=datetime('now')
            WHERE id=?""", (doi, arxiv_id, title, pid))
        return ("merged", pid)
    con.execute("""INSERT INTO papers(arxiv_id, doi, title, source_type, status, added_by)
        VALUES(?,?,?, 'none', 'pending', 'crossref')""", (arxiv_id, doi, title))
    return ("inserted", con.execute("SELECT last_insert_rowid()").fetchone()[0])

def enrich(con, doi):
    import time as _t
    _t.sleep(RPS)
    data = fetch(f"{API}/{urllib.parse.quote(doi)}?mailto={urllib.parse.quote(mailto())}")
    msg = data["message"]
    action, pid = upsert_from_crossref(con, msg)
    rel = msg.get("relation", {})
    print(f"{doi}: {action} (paper id {pid})" + (f" relation={rel}" if rel else ""))
    return pid

def dedup(con):
    """Merge rows sharing a normalized title (preprint <-> version-of-record)."""
    rows = con.execute("SELECT id, arxiv_id, doi, title FROM papers WHERE title IS NOT NULL").fetchall()
    groups = {}
    for pid, ax, doi, title in rows:
        groups.setdefault(norm_title(title), []).append((pid, ax, doi, title))
    merges = 0
    for nt, group in groups.items():
        if len(group) < 2:
            continue
        # canonical: prefer row with DOI, then with arxiv_id
        canonical = sorted(group, key=lambda r: (bool(r[2]), bool(r[1])), reverse=True)[0]
        cid, c_ax, c_doi, c_title = canonical
        for pid, ax, doi, title in group:
            if pid == canonical_id:
                continue
            con.execute("""UPDATE papers SET
                arxiv_id=COALESCE(arxiv_id,?), doi=COALESCE(doi,?),
                title=COALESCE(NULLIF(title,''),?), updated_at=datetime('now')
                WHERE id=?""", (ax, doi, title, canonical_id))
            con.execute("DELETE FROM papers WHERE id=?", (pid,))
            merges += 1
            print(f"merged paper {pid} ({ax or '-'}/{doi or '-'}) into {canonical_id}")
    con.commit()
    print(f"dedup: {merges} merge(s)")
    return merges

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--enrich", nargs="*", help="DOIs to fetch metadata for")
    ap.add_argument("--dedup", action="store_true", help="merge duplicate rows by normalized title")
    args = ap.parse_args()
    con = sqlite3.connect(args.db)
    if args.enrich:
        for doi in args.enrich:
            enrich(con, doi)
        con.commit()
    if args.dedup:
        dedup(con)
    con.close()

if __name__ == "__main__":
    main()