#!/usr/bin/env python3
"""Chain reaction — step 1: bibliography extraction + resolution to arXiv.

Input : seed PDFs (local corpus) and/or explicit arXiv ids
Output: lit_triage/output/chain/hop<N>_refs.json  (+ rows in SQLite `citations`)

Pipeline per reference:
  1. beam reads the References section of the seed PDF -> [{authors, title, year, venue}]
  2. Crossref `query.bibliographic` -> DOI + canonical title (3 rps, polite mailto)
  3. DOI -> arXiv id via Semantic Scholar batch endpoint (one POST for all DOIs);
     anything still unresolved gets an arXiv title search (>=3.5s apart)
  4. every resolution is recorded with its similarity score, nothing is guessed

Usage:
  lit_triage/venv/bin/python lit_triage/tools/chain_refs.py --seeds-from-db --hop 1
  lit_triage/venv/bin/python lit_triage/tools/chain_refs.py --pdf a.pdf --pdf b.pdf --hop 1
  lit_triage/venv/bin/python lit_triage/tools/chain_refs.py --seeds-from-db --no-arxiv-search
"""
import argparse, difflib, json, os, re, sqlite3, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DB = os.path.join(ROOT, "pipeline_tools", "pipeline_state.db")
OUT = os.path.join(ROOT, "lit_triage", "output", "chain")
ENV_FILE = os.path.join(ROOT, "lit_triage", ".env")
MAILTO = "hynkinglin@gmail.com"
UA = "lit-triage-chain/0.1 (mailto:%s)" % MAILTO
CROSSREF_LIMITER = None  # set in main()
ARXIV_LIMITER = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS citations (
    oci TEXT PRIMARY KEY,          -- normalized citing|cited key
    citing TEXT,                   -- seed key (paper key or arxiv id)
    cited_title TEXT,
    cited_doi TEXT,
    cited_arxiv_id TEXT,
    hop INTEGER,
    ref_year INTEGER,
    resolve_source TEXT,           -- bib-crossref-arxiv | bib-crossref | bib-only
    similarity REAL,
    fetched_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_cit_citing ON citations(citing);
CREATE INDEX IF NOT EXISTS idx_cit_arxiv ON citations(cited_arxiv_id);

CREATE TABLE IF NOT EXISTS paper_evidence (
    arxiv_id TEXT,
    hop INTEGER,
    hypothesis TEXT,
    related TEXT,                  -- yes|no|uncertain
    quote TEXT,
    quote_verified INTEGER,        -- 1 when the quote is a substring of the PDF text
    why TEXT,
    delivery_iv TEXT,
    planted_error TEXT,
    n_participants TEXT,
    study_type TEXT,
    title TEXT,
    score REAL,
    fetched_at TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (arxiv_id, hop, hypothesis)
);

CREATE TABLE IF NOT EXISTS chain_seeds (
    hop INTEGER,
    arxiv_id TEXT,
    title TEXT,
    score REAL,
    reason TEXT,
    selected_by TEXT,              -- rule | human
    fetched_at TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (hop, arxiv_id)
);
"""


def load_env():
    for line in open(ENV_FILE):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def norm_title(t):
    t = (t or "").lower()
    t = re.sub(r"\(.*?\)", " ", t)
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    return " ".join(t.split())


def sim(a, b):
    return difflib.SequenceMatcher(None, norm_title(a), norm_title(b)).ratio()


def http_json(url, timeout=40, attempts=3, headers=None):
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers=headers or {"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 429:
                time.sleep(15 * (i + 1))
                continue
            if e.code == 404:
                return None
            time.sleep(2)
        except Exception as e:
            last = e
            time.sleep(2)
    print(f"  WARN {url[:70]}: {last}", file=sys.stderr)
    return None


def http_text(url, timeout=40, attempts=3):
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            last = e
            time.sleep(4)
    print(f"  WARN {url[:70]}: {last}", file=sys.stderr)
    return ""


def extract_bibliography(beam, pdf_path, max_chars=25000):
    import fitz
    doc = fitz.open(pdf_path)
    text = "".join(p.get_text() for p in doc)
    doc.close()
    idx = -1
    for m in re.finditer(r"(?im)^\s*(references|bibliography|literature cited|works cited)\s*$", text):
        idx = m.start()
    if idx < 0:
        # last resort: take the final third of the document, which is where a reference list lives
        idx = int(len(text) * 0.66)
    tail = " ".join(text[idx:].split())[-max_chars:]
    if len(tail) < 500:
        return []
    # Plain-text transcription is ~5x faster than asking for JSON here: with a JSON
    # contract beam spends its whole token budget reasoning and often returns nothing
    # (measured 2026-12-10: JSON @8k -> 8191 reasoning tokens, empty content;
    #  plain lines @8k -> 3132 tokens, 13.8 s, 40 entries).
    prompt = ("Copy the bibliography below into a plain text list. One reference per line, "
              "format: YEAR | TITLE. No commentary, no JSON, no numbering, at most 90 lines.")
    out = beam(prompt, tail[:max_chars], max_tokens=8192)
    if len([l for l in (out or "").splitlines() if "|" in l]) < 3:
        # reasoning-heavy papers eat the 8k budget and return nothing useful; retry with room
        out = beam(prompt, tail[:max_chars], max_tokens=32768)
    entries = []
    for line in (out or "").splitlines():
        line = line.strip().strip("-*•").strip()
        if not line or len(line) < 12:
            continue
        m = re.match(r"^\(?(\d{4})[a-z]?\)?\s*[|:\-–]\s*(.+)$", line)
        if m:
            entries.append({"year": int(m.group(1)), "title": m.group(2).strip()})
        elif "|" in line:
            head, _, rest = line.partition("|")
            if rest.strip():
                ym = re.search(r"(\d{4})", head)
                entries.append({"year": int(ym.group(1)) if ym else None, "title": rest.strip()})
        else:
            ym = re.search(r"\b(19|20)\d{2}\b", line)
            entries.append({"year": int(ym.group(0)) if ym else None,
                            "title": re.sub(r"^\(?(19|20)\d{2}[a-z]?\)?[.\s]*", "", line).strip()})
    return [e for e in entries if len(e["title"].split()) >= 4]


def crossref_lookup(ref):
    q = urllib.parse.quote(ref["title"][:200])
    url = f"https://api.crossref.org/works?query.bibliographic={q}&rows=1&mailto={MAILTO}"
    if CROSSREF_LIMITER is not None:
        CROSSREF_LIMITER.wait()
    data = http_json(url, timeout=30)
    if not data:
        return None
    items = (data.get("message") or {}).get("items") or []
    if not items:
        return None
    it = items[0]
    title = (it.get("title") or [""])[0]
    doi = it.get("DOI")
    year = None
    for k in ("issued", "published", "published-print", "published-online"):
        parts = ((it.get(k) or {}).get("date-parts") or [[None]])
        if parts and parts[0] and parts[0][0]:
            year = parts[0][0]
            break
    score = sim(ref["title"], title)
    if score < 0.72:
        return {"doi": None, "title": title, "year": year, "similarity": score}
    return {"doi": doi, "title": title, "year": year, "similarity": score}


def s2_batch_arxiv(dois):
    """DOI -> arXiv id in one POST (Semantic Scholar batch). Returns {doi_lower: arxiv_id}."""
    if not dois:
        return {}
    out = {}
    for i in range(0, len(dois), 400):
        chunk = dois[i:i + 400]
        body = json.dumps({"ids": [f"DOI:{d}" for d in chunk]}).encode()
        req = urllib.request.Request("https://api.semanticscholar.org/graph/v1/paper/batch?fields=externalIds,title",
                                     data=body, headers={"Content-Type": "application/json", "User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.load(r)
        except Exception as e:
            print(f"  WARN s2 batch: {str(e)[:80]}", file=sys.stderr)
            time.sleep(5)
            continue
        for d, item in zip(chunk, data or []):
            if not item:
                continue
            ext = item.get("externalIds") or {}
            if ext.get("ArXiv"):
                out[d.lower()] = ext["ArXiv"]
        time.sleep(2)
    return out


def arxiv_title_search(title, min_sim=0.80):
    words = " ".join(norm_title(title).split()[:12])
    if len(words) < 12:
        return None, 0.0
    q = urllib.parse.quote(f'ti:"{words}"', safe="")
    if ARXIV_LIMITER is not None:
        ARXIV_LIMITER.wait()
    body = http_text(f"https://export.arxiv.org/api/query?search_query={q}&max_results=3")
    if not body:
        return None, 0.0
    best, best_sim = None, 0.0
    for m in re.finditer(r"<entry>(.*?)</entry>", body, re.S):
        block = m.group(1)
        t = re.search(r"<title>(.*?)</title>", block, re.S)
        i = re.search(r"<id>.*?abs/([0-9]{4}\.[0-9]{4,5})", block, re.S)
        if not (t and i):
            continue
        s = sim(title, t.group(1))
        if s > best_sim:
            best, best_sim = i.group(1), s
    if best_sim >= min_sim:
        return best, best_sim
    return None, best_sim


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="append", default=[], help="seed PDF path (repeatable)")
    ap.add_argument("--seeds-from-db", action="store_true", help="seeds = papers.added_by='ppt_seed'")
    ap.add_argument("--hop", type=int, default=1)
    ap.add_argument("--no-arxiv-search", action="store_true", help="skip the slow arXiv title search")
    ap.add_argument("--max-refs", type=int, default=400)
    ap.add_argument("--max-arxiv-searches", type=int, default=120)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    global CROSSREF_LIMITER, ARXIV_LIMITER
    load_env()
    from beam_client import Beam, SlotLimiter
    CROSSREF_LIMITER = SlotLimiter(0.34)   # Crossref polite pool: 3 rps
    ARXIV_LIMITER = SlotLimiter(3.5)       # arXiv API guideline: >=3 s
    bclient = Beam(max_tokens=32768, min_interval=3.0, max_inflight=16)

    def beam(system, user, max_tokens=32768):
        return bclient.complete(system, user, max_tokens=max_tokens)

    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    con.commit()

    seeds = []
    if args.seeds_from_db:
        for pid, title, path in con.execute(
                "SELECT id, title, source_file FROM papers WHERE added_by='ppt_seed' AND source_file LIKE '%.pdf'"):
            seeds.append({"key": f"seed:{pid}", "title": title, "pdf": os.path.join(ROOT, path)})
    for p in args.pdf:
        seeds.append({"key": os.path.basename(p)[:-4], "title": os.path.basename(p), "pdf": p if os.path.isabs(p) else os.path.join(ROOT, p)})
    if not seeds:
        ap.error("no seeds (use --seeds-from-db or --pdf)")
    print(f"hop {args.hop}: {len(seeds)} seed(s)")

    all_refs = {}
    usable = [s for s in seeds if os.path.exists(s["pdf"])]
    for s in seeds:
        if s not in usable:
            print(f"  skip missing {s['pdf']}")
    t_bib = time.time()
    with ThreadPoolExecutor(max_workers=min(8, len(usable) or 1)) as ex:
        per_seed = list(ex.map(lambda sd: extract_bibliography(beam, sd["pdf"]), usable))
    print(f"  bibliography extracted for {len(usable)} seeds in {time.time()-t_bib:.1f}s")
    for s, refs in zip(usable, per_seed):
        print(f"  {s['key']}: {len(refs)} bibliography entries")
        for r in refs:
            key = norm_title(r["title"])[:120]
            if not key:
                continue
            if key in all_refs:
                all_refs[key]["seeds"].append(s["key"])
                continue
            all_refs[key] = {"title": " ".join(r["title"].split()), "year": r.get("year"),
                             "authors": r.get("authors"), "venue": r.get("venue"),
                             "seeds": [s["key"]], "doi": None, "arxiv_id": None,
                             "resolve_source": "bib-only", "similarity": 0.0}

    refs = list(all_refs.values())[:args.max_refs]
    print(f"\nunique references: {len(refs)} — Crossref lookups (3 rps)")

    t_cr = time.time()
    with ThreadPoolExecutor(max_workers=6) as ex:
        crs = list(ex.map(crossref_lookup, refs))
    for r, cr in zip(refs, crs):
        if not cr:
            continue
        r["similarity"] = round(cr.get("similarity") or 0, 3)
        if cr.get("doi"):
            r["doi"] = cr["doi"]
            r["resolve_source"] = "bib-crossref"
            if cr.get("title"):
                r["crossref_title"] = cr["title"]
            if cr.get("year") and not r.get("year"):
                r["year"] = cr["year"]
    print(f"  crossref finished in {time.time()-t_cr:.1f}s "
          f"({sum(1 for r in refs if r.get('doi'))} DOIs)")

    dois = [r["doi"] for r in refs if r.get("doi")]
    print(f"\nDOIs found: {len(dois)} — Semantic Scholar batch for arXiv ids")
    arx = s2_batch_arxiv(dois)
    for r in refs:
        if r.get("doi") and r["doi"].lower() in arx:
            r["arxiv_id"] = arx[r["doi"].lower()]
            r["resolve_source"] = "bib-crossref-s2"
    print(f"  arXiv ids from S2: {sum(1 for r in refs if r.get('arxiv_id'))}")

    if not args.no_arxiv_search:
        todo = [r for r in refs if not r.get("arxiv_id")][:args.max_arxiv_searches]
        print(f"\narXiv title search for {len(todo)} unresolved references (>=3.5s each)")
        for n, r in enumerate(todo, 1):
            aid, s = arxiv_title_search(r["title"])
            if aid:
                r["arxiv_id"] = aid
                r["resolve_source"] = "bib-arxiv-title"
                r["similarity"] = max(r.get("similarity", 0), round(s, 3))
            if n % 20 == 0:
                print(f"  {n}/{len(todo)} resolved={sum(1 for x in refs if x.get('arxiv_id'))}")

    resolved = [r for r in refs if r.get("arxiv_id")]
    for r in refs:
        oci = norm_title(r["title"])[:100] + "|" + ",".join(r["seeds"])[:60]
        con.execute("INSERT OR REPLACE INTO citations(oci, citing, cited_title, cited_doi, cited_arxiv_id, hop, "
                    "ref_year, resolve_source, similarity) VALUES(?,?,?,?,?,?,?,?,?)",
                    (oci, ",".join(r["seeds"]), r["title"], r.get("doi"), r.get("arxiv_id"), args.hop,
                     r.get("year"), r["resolve_source"], r.get("similarity")))
    con.commit()

    os.makedirs(OUT, exist_ok=True)
    path = args.out or os.path.join(OUT, f"hop{args.hop}_refs.json")
    json.dump({"hop": args.hop, "seeds": seeds, "n_refs": len(refs),
               "n_resolved_arxiv": len(resolved),
               "coverage": round(len(resolved) / max(1, len(refs)), 3),
               "references": refs}, open(path, "w"), ensure_ascii=False, indent=1)
    print(f"\nrefs={len(refs)} resolved_arxiv={len(resolved)} "
          f"coverage={len(resolved)/max(1,len(refs))*100:.0f}% -> {path}")


if __name__ == "__main__":
    main()
